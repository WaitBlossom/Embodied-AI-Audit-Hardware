import serial, time, sys

try:
    s = serial.Serial('COM7', 115200, timeout=1)
except Exception as e:
    print('OPEN FAIL:', e)
    sys.exit(1)

end = time.time() + 4.0
buf = b''
while time.time() < end:
    data = s.read(4096)
    if data:
        buf += data
s.close()

# 判断内容：二进制(雷达 AA55) vs 文本(ESP-IDF 日志)
try:
    txt = buf.decode('utf-8', errors='replace')
except Exception:
    txt = ''
print('bytes:', len(buf))
print('--- sample (text if ESP-IDF, hex if binary) ---')
if len(buf) > 0 and buf.count(0xAA) > 3 and b'55' in buf[:1000]:
    print('looks like BINARY (lidar AA55)')
    print(buf[:80].hex())
else:
    print(txt[-1200:])
