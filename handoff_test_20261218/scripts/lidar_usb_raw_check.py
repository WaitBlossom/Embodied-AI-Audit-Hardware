#!/usr/bin/env python3
"""用 PC + USB 串口转接板直接读雷达原始字节（绕开主控板，验证雷达 TX 是否真的在输出）。

接线（验证雷达本体）：
  雷达 4 芯排线 -> 亚博雷达串口转接板 -> Type-C 数据线 -> 电脑 USB 口
  注意：转接板由 USB 供电给雷达，X3 Pro 工作电流 350~500mA；若一直 0 字节需考虑
  电脑 USB 带载不足（可换带供电的 USB Hub，或对比板子 5V 供电时的表现）。

用法（Windows）:
  python lidar_usb_raw_check.py                 # 自动选非 COM7、非蓝牙的串口
  python lidar_usb_raw_check.py --wait 900      # 等待新串口出现（最多 900s）再读
  python lidar_usb_raw_check.py COM8 115200 30  # 指定端口 / 波特率 / 秒数
"""
import sys
import time
import serial
import serial.tools.list_ports


def pick_port():
    cands = []
    for p in serial.tools.list_ports.comports():
        desc = (p.description or '')
        name = p.device
        if name.upper() == 'COM7':
            continue                      # 板子板载 CP210x，跳过
        if 'Bluetooth' in desc or '蓝牙' in desc or 'BTHENUM' in (p.hwid or ''):
            continue
        cands.append((name, desc, p.hwid))
    return cands


def run(port, baud, secs, max_keep=200):
    print(f'open {port} @ {baud} 8N1 for {secs}s ...', flush=True)
    s = serial.Serial(port, baud, timeout=0.05)
    try:
        s.setDTR(False)
        s.setRTS(False)
    except Exception:
        pass
    total = 0
    kept = bytearray()
    aa55 = 0
    prev = 0
    t0 = time.time()
    last_print = t0
    while time.time() - t0 < secs:
        data = s.read(4096)
        if not data:
            continue
        total += len(data)
        if len(kept) < max_keep:
            kept += data[:max_keep - len(kept)]
        for b in data:
            if prev == 0xAA and b == 0x55:
                aa55 += 1
            prev = b
        if time.time() - last_print >= 2.0:
            last_print = time.time()
            print(f'  t={time.time()-t0:4.1f}s rx_bytes={total} aa55={aa55}', flush=True)
    s.close()
    print(f'RESULT port={port} baud={baud} seconds={secs:.1f} rx_bytes={total} aa55_frames={aa55}', flush=True)
    print('first_bytes:', ' '.join(f'{b:02X}' for b in kept[:128]), flush=True)
    return total


def main():
    args = sys.argv[1:]
    wait_s = 0
    if args and args[0] == '--wait':
        wait_s = int(args[1]) if len(args) > 1 else 900
        args = []
    if args:
        port = args[0]
        baud = int(args[1]) if len(args) > 1 else 115200
        secs = float(args[2]) if len(args) > 2 else 15
        run(port, baud, secs)
        return
    cands = pick_port()
    if not cands:
        if wait_s <= 0:
            print('未发现转接板串口：请把 USB 串口转接板插到电脑，确认设备管理器里出现新 COM 口')
            print('（现有端口：', [(p.device, p.description) for p in serial.tools.list_ports.comports()], '）')
            return
        print(f'等待新串口出现（最多 {wait_s}s），请把转接板 Type-C 插到电脑 USB ...', flush=True)
        t0 = time.time()
        while time.time() - t0 < wait_s:
            time.sleep(1)
            cands = pick_port()
            if cands:
                break
        if not cands:
            print('等待超时，未发现新串口。现有端口：',
                  [(p.device, p.description) for p in serial.tools.list_ports.comports()], flush=True)
            return
    print('发现候选串口：', cands, flush=True)
    port = cands[0][0]
    n = run(port, 115200, 12)
    if n == 0:
        run(port, 230400, 8)


if __name__ == '__main__':
    main()
