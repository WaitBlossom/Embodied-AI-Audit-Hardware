import serial, time

s = serial.Serial('COM7', 115200, timeout=0.2)
end = time.time() + 10.0
buf = b''
while time.time() < end:
    d = s.read(4096)
    if d:
        buf += d
s.close()
txt = buf.decode('utf-8', 'replace')
for line in txt.splitlines():
    if any(k in line for k in ('cmd', 'CMD', 'agent', 'first', 'lost', 'connected', 'entities')):
        print(line.strip()[:200])
print('--- total bytes:', len(buf))
