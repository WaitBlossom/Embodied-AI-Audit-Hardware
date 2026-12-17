#!/usr/bin/env python3
"""MicroROS-V2 出厂固件配置工具（串口协议实现，参考官方 config_robot.py）。

用法（Windows）：
  python config_v2_board.py probe          # 复位进入配置窗口并读版本/参数
  python config_v2_board.py configure      # 写 WiFi + agent + domain 并回读验证
"""
import struct
import sys
import time
import serial

PORT = sys.argv[2] if len(sys.argv) > 2 else 'COM7'
BAUD = 115200
HEAD = 0xFF
DEVICE_ID = 0xF8
RETURN_ID = 0xF7


class V2Config:
    def __init__(self, port, debug=False):
        self.ser = serial.Serial(port, BAUD, timeout=0.05)
        try:
            self.ser.setDTR(False)
            self.ser.setRTS(False)
        except Exception:
            pass
        self.debug = debug
        self.rx_flag = 0
        self.rx_count = 0
        self.rx_addr = 0
        self.rx_len = 0
        self.rx_data = bytearray(256)

    def reset_rx(self):
        self.rx_flag = 0
        self.rx_count = 0
        self.rx_addr = 0
        self.rx_len = 0
        self.rx_data = bytearray(256)

    def send_payload(self, order, payload=None):
        payload = [] if payload is None else [int(x) & 0xFF for x in payload]
        length = len(payload)
        sum_data = (HEAD + DEVICE_ID + (length + 0x05) + order + sum(payload)) % 256
        tx = [HEAD, DEVICE_ID, length + 0x05, order] + payload + [sum_data]
        self.ser.write(tx)
        self.ser.flush()
        time.sleep(0.03)
        if self.debug:
            print('TX:', ' '.join(f'{b:02X}' for b in tx))

    def send_string(self, order, text):
        b = list(str(text).encode('utf-8'))
        if not b:
            b = [0]
        self.send_payload(order, b)

    def request(self, addr, param=0):
        buf_len = 7
        sum_data = (HEAD + DEVICE_ID + buf_len + 0x50 + addr + param) % 256
        tx = [HEAD, DEVICE_ID, buf_len, 0x50, addr, param, sum_data]
        self.reset_rx()
        self.ser.flushInput()
        self.ser.flushOutput()
        self.ser.write(tx)
        for _ in range(5):
            time.sleep(0.15)
            if self.unpack(addr):
                return True
        return False

    def unpack(self, expected_addr=None):
        n = self.ser.inWaiting()
        if not n:
            return False
        data_array = self.ser.read_all()
        if self.debug:
            print('RX:', ' '.join(f'{b:02X}' for b in data_array[:80]))
        for data in data_array:
            if self.rx_flag == 0:
                if data == HEAD:
                    self.rx_flag = 1
            elif self.rx_flag == 1:
                if data == RETURN_ID:
                    self.rx_flag = 2
                elif data == HEAD:
                    self.rx_flag = 1
                else:
                    self.rx_flag = 0
            elif self.rx_flag == 2:
                self.rx_len = data
                if self.rx_len < 5 or self.rx_len - 5 > 256:
                    self.reset_rx()
                else:
                    self.rx_flag = 3
            elif self.rx_flag == 3:
                self.rx_addr = data
                self.rx_flag = 4 if self.rx_len > 5 else 5
                self.rx_count = 0
                self.rx_data = bytearray(256)
            elif self.rx_flag == 4:
                if self.rx_count < self.rx_len - 5:
                    self.rx_data[self.rx_count] = data
                    self.rx_count += 1
                if self.rx_count >= (self.rx_len - 5):
                    self.rx_flag = 5
            elif self.rx_flag == 5:
                data_len = self.rx_len - 5
                cur_addr = self.rx_addr
                cur_payload = bytes(self.rx_data[:data_len])
                rx_check = (HEAD + RETURN_ID + self.rx_len + cur_addr + sum(cur_payload)) % 256
                self.reset_rx()
                if data == rx_check:
                    if expected_addr is None or cur_addr == expected_addr:
                        self.rx_data[:data_len] = cur_payload
                        self.rx_addr = cur_addr
                        return True
        return False

    def read_version(self):
        if self.request(0x51):
            return '%d.%d.%d' % (self.rx_data[0], self.rx_data[1], self.rx_data[2])
        return None

    def reboot(self):
        self.ser.setDTR(False)
        self.ser.setRTS(True)
        time.sleep(0.10)
        self.ser.setDTR(True)
        self.ser.setRTS(True)
        time.sleep(1.80)
        self.ser.flushInput()
        self.ser.flushOutput()

    def enter_config(self, timeout=12.0):
        self.reboot()
        time.sleep(0.3)
        self.reset_rx()
        self.ser.flushInput()
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.send_payload(0x23)
            time.sleep(0.15)
            v = self.read_version()
            if v and v != '0.0.0':
                print('config window ready, firmware version:', v)
                return True
            time.sleep(0.2)
        return False

    def read_string(self, addr):
        if not self.request(addr):
            return None
        if self.rx_data[0] != 0:
            return bytes(self.rx_data).decode('utf-8', errors='ignore').rstrip('\x00')
        return None

    def read_u32ip(self, addr=0x03):
        if not self.request(addr):
            return None
        return '%d.%d.%d.%d' % tuple(self.rx_data[:4])

    def read_u16(self, addr):
        if not self.request(addr):
            return None
        return struct.unpack('<H', bytes(self.rx_data[:2]))[0]

    def read_i16(self, addr):
        if not self.request(addr):
            return None
        return struct.unpack('<h', bytes(self.rx_data[:2]))[0]

    def write_string_verified(self, addr, value, allow_empty=False, attempts=3):
        expected = '' if value is None else str(value)
        actual = None
        for _ in range(attempts):
            b = list(expected.encode('utf-8'))
            if not b:
                if not allow_empty:
                    raise ValueError('empty not allowed')
                b = [0]
            self.send_payload(addr, b)
            time.sleep(0.3)
            actual = self.read_string(addr) or ''
            if actual == expected:
                return
        raise RuntimeError(f'write verify failed addr=0x{addr:02X} expected={expected!r} actual={actual!r}')

    def print_params(self):
        print('wifi_ssid :', self.read_string(0x01))
        print('wifi_pass :', '(set)' if self.read_string(0x02) else '(empty)')
        print('agent_ip  :', self.read_u32ip(0x03))
        print('agent_port:', self.read_u16(0x04))
        print('domain_id :', self.read_i16(0x06))
        print('camera_ip :', self.read_string(0x34))
        print('cam_auto  :', self.read_string(0x32))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'probe'
    c = V2Config(PORT, debug=('-v' in sys.argv))
    if not c.enter_config():
        print('ERROR: firmware config window not responding (battery too low? official firmware needs 12V battery > 6.5V)')
        sys.exit(1)
    if mode == 'probe':
        c.print_params()
        return
    if mode == 'configure':
        ssid = 'Cool_Li'
        pwd = '123456li'
        c.write_string_verified(0x01, ssid)
        c.write_string_verified(0x02, pwd, allow_empty=True)
        c.send_payload(0x03, [10, 197, 238, 59])
        c.send_payload(0x04, [9999 & 0xFF, (9999 >> 8) & 0xFF])
        c.send_payload(0x06, list(struct.pack('<h', 20)))
        c.write_string_verified(0x0B, '', allow_empty=True)  # namespace
        time.sleep(0.3)
        print('--- readback ---')
        c.print_params()
        # 0x22 CONFIG_DONE：参数立即生效并保存
        c.send_payload(0x22)
        print('configuration done')
        return
    print('unknown mode')


if __name__ == '__main__':
    main()
