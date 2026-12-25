import serial, time

s = serial.Serial('COM7', 115200, timeout=1)
end = time.time() + 9.0
buf = b''
while time.time() < end:
    data = s.read(8192)
    if data:
        buf += data
s.close()
txt = buf.decode('utf-8', errors='replace')
# 只打印与电机/指令/电池相关的行，以及尾部
for line in txt.splitlines():
    if any(k in line for k in ('cmd', 'duty', 'battery', 'BAT', 'first', 'S3:')):
        print(line.strip())
print('--- total bytes:', len(buf))
