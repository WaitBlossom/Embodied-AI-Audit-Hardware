#!/usr/bin/env python3
"""持续抓取串口日志到文件（带主机时间戳前缀的逐行写入）。
断电/拔插 COM 口时不会退出，每 1 秒重试打开，恢复后继续追加。
用法: python serial_log.py COM7 115200 evidence/xxx.log
"""
import sys, time
import serial

port = sys.argv[1] if len(sys.argv) > 1 else 'COM7'
baud = int(sys.argv[2]) if len(sys.argv) > 2 else 115200
out = sys.argv[3] if len(sys.argv) > 3 else 'evidence/serial_live.log'


def logline(f, text):
    f.write(f'[{time.strftime("%H:%M:%S")}] {text}\n')
    f.flush()


with open(out, 'a', encoding='utf-8', errors='replace') as f:
    logline(f, f'=== serial_log start on {port}@{baud} ===')
    while True:
        s = None
        try:
            s = serial.Serial(port, baud, timeout=0.2)
            try:
                s.setDTR(False)
                s.setRTS(False)
            except Exception:
                pass
            logline(f, f'=== opened {port} ===')
            buf = b''
            while True:
                data = s.read(4096)
                if not data:
                    continue
                buf += data
                while b'\n' in buf:
                    line, buf = buf.split(b'\n', 1)
                    text = line.decode('utf-8', 'replace').rstrip('\r')
                    logline(f, text)
        except KeyboardInterrupt:
            break
        except Exception as exc:
            logline(f, f'=== serial error ({exc}); retry in 1s ===')
            if s is not None:
                try:
                    s.close()
                except Exception:
                    pass
            time.sleep(1)
    if s is not None:
        try:
            s.close()
        except Exception:
            pass
