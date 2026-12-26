import serial, time, sys

s = serial.Serial('COM7', 115200, timeout=0.5)
end = time.time() + 12
buf = b''
while time.time() < end:
    d = s.read(8192)
    if d:
        buf += d
s.close()
txt = buf.decode('utf-8', 'replace')
lines = [l.strip() for l in txt.splitlines() if l.strip()]
print('total lines', len(lines))
skip = ('wheel_diag', 'X3:', 'scan_diag', 'link_diag', 'rover:')
for l in lines:
    if not any(k in l for k in skip):
        print(l)
print('--- first 30 ---')
for l in lines[:30]:
    print(l)
