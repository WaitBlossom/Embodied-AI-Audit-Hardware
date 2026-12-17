#!/usr/bin/env python3
"""WSL 侧 UDP 解复用：监听 0.0.0.0:9999（Hyper-V 防火墙唯一放行的 UDP 端口）。

来自 Windows 中转的包按源端口分流到本机两个 micro-ROS agent：
  源端口 42001（相机） → 127.0.0.1:10001
  源端口 42002（板子） → 127.0.0.1:10002
agent 的回复经对应的本机 socket 原路发回 Windows 源地址。
"""
import selectors
import socket
import sys
import time

LISTEN_PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9999
CAM_SRC = int(sys.argv[2]) if len(sys.argv) > 2 else 42001
BOARD_SRC = int(sys.argv[3]) if len(sys.argv) > 3 else 42002
CAM_LOCAL = int(sys.argv[4]) if len(sys.argv) > 4 else 10001
BOARD_LOCAL = int(sys.argv[5]) if len(sys.argv) > 5 else 10002

MAP = {CAM_SRC: CAM_LOCAL, BOARD_SRC: BOARD_LOCAL}

sel = selectors.DefaultSelector()
front = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
front.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    front.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 * 1024 * 1024)
except OSError:
    pass
front.bind(('0.0.0.0', LISTEN_PORT))
front.setblocking(False)
sel.register(front, selectors.EVENT_READ, data=('front', None))

backs = {}
for src_port, local_port in MAP.items():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(('127.0.0.1', 0))
    s.connect(('127.0.0.1', local_port))
    s.setblocking(False)
    sel.register(s, selectors.EVENT_READ, data=('back', src_port))
    backs[src_port] = s

last_src = {}
stats = {p: {'in': 0, 'out': 0} for p in MAP}
print(f'demux udp :{LISTEN_PORT}  ' + '  '.join(f'{s}->127.0.0.1:{l}' for s, l in MAP.items()), flush=True)

_last = time.time()
_unknown = 0
_samples = {42001: 0, 42002: 0}
while True:
    for key, _ in sel.select(timeout=2.0):
        kind, tag = key.data
        if kind == 'front':
            data, addr = front.recvfrom(65535)
            src_port = addr[1]
            local_port = MAP.get(src_port)
            if local_port is None:
                _unknown += 1
                continue
            last_src[src_port] = addr
            stats[src_port]['in'] += 1
            if _samples.get(src_port, 0) < 4:
                _samples[src_port] = _samples.get(src_port, 0) + 1
                print(f'[pkt {src_port} #{_samples[src_port]}] len={len(data)} hex={data[:48].hex()}', flush=True)
            try:
                backs[src_port].send(data)
            except OSError as exc:
                print(f'[!] send to agent failed ({src_port}): {exc}', flush=True)
        else:
            try:
                data = key.fileobj.recv(65535)
            except (ConnectionRefusedError, OSError):
                continue
            stats[tag]['out'] += 1
            addr = last_src.get(tag)
            if addr:
                try:
                    front.sendto(data, addr)
                except OSError:
                    pass
    now = time.time()
    if now - _last >= 5:
        _last = now
        print('[stat] ' + ' '.join(f'{p}: in={stats[p]["in"]} out={stats[p]["out"]}' for p in MAP) + f' unknown={_unknown}', flush=True)
