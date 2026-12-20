#!/usr/bin/env python3
"""udp_relay_route.py 的诊断版：同样的转发逻辑 + 按方向的包长/速率统计。

用法同 udp_relay_route.py：
    python udp_relay_probe.py <WSL_IP> <listen_port> <camera_ip> <wsl_demux_port> <cam_src_port> <board_src_port>
每 5 秒打印一次：每个方向的 pkts/s、bytes/s、包长 min/avg/max、分桶计数。
"""
import selectors
import socket
import sys
import time
from collections import defaultdict

if len(sys.argv) < 7:
    print(__doc__)
    sys.exit(1)

WSL_IP, LISTEN_PORT, CAMERA_IP, WSL_PORT, CAM_SRC, BOARD_SRC = sys.argv[1:7]
LISTEN_PORT, WSL_PORT, CAM_SRC, BOARD_SRC = map(int, (LISTEN_PORT, WSL_PORT, CAM_SRC, BOARD_SRC))
RCVBUF = 8 * 1024 * 1024
sel = selectors.DefaultSelector()
down = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
down.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    down.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, RCVBUF)
except OSError:
    pass
down.bind(('0.0.0.0', LISTEN_PORT))
try:
    down.ioctl(0x9800000C, 0)
except Exception:
    pass
down.setblocking(False)
sel.register(down, selectors.EVENT_READ, data=('down', None))

clients = {}
last_seen = {}
ups = {}

BUCKETS = [(0, 64), (65, 128), (129, 256), (257, 512), (513, 1024), (1025, 1500), (1501, 65535)]


def new_stats():
    return {'n': 0, 'bytes': 0, 'min': 10**9, 'max': 0, 'buckets': defaultdict(int),
            'srcs': defaultdict(int), 't0': time.time()}


stats = {('camera', 'down'): new_stats(), ('camera', 'up'): new_stats(),
         ('board', 'down'): new_stats(), ('board', 'up'): new_stats()}


SAMPLES = defaultdict(list)   # (kind, dir, len) -> [hex, ...] 最多 3 个


def rec(s, data, kind='', direction=''):
    ln = len(data)
    s['n'] += 1
    s['bytes'] += ln
    s['min'] = min(s['min'], ln)
    s['max'] = max(s['max'], ln)
    key = (kind, direction, ln)
    if len(SAMPLES[key]) < 3:
        SAMPLES[key].append(data[:64].hex())
        if len(SAMPLES[key]) == 1:
            print(f'[sample {kind}.{direction} len={ln}] {data[:64].hex()}', flush=True)
    for lo, hi in BUCKETS:
        if lo <= ln <= hi:
            s['buckets'][f'{lo}-{hi}'] += 1
            break


def get_upstream(kind):
    up = ups.get(kind)
    if up is not None:
        return up
    src = CAM_SRC if kind == 'camera' else BOARD_SRC
    up = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    up.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        up.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, RCVBUF)
    except OSError:
        pass
    up.bind(('0.0.0.0', src))
    up.connect((WSL_IP, WSL_PORT))
    up.setblocking(False)
    sel.register(up, selectors.EVENT_READ, data=('up', kind))
    ups[kind] = up
    return up


def kind_for(ip):
    return 'camera' if ip == CAMERA_IP else 'board'


print(f'probe relay listen 0.0.0.0:{LISTEN_PORT} camera={CAMERA_IP} board=other', flush=True)
_last = time.time()
try:
    while True:
        for key, _ in sel.select(timeout=0.5):
            kind, tag = key.data
            if kind == 'down':
                try:
                    data, addr = down.recvfrom(65535)
                except (ConnectionResetError, ConnectionAbortedError, OSError):
                    continue
                k = kind_for(addr[0])
                rec(stats[(k, 'down')], data, k, 'down')
                if addr not in clients:
                    print(f'[+] new client {addr[0]}:{addr[1]} as {k}', flush=True)
                clients[addr] = k
                last_seen[addr] = time.time()
                try:
                    get_upstream(k).send(data)
                except OSError:
                    pass
            else:
                try:
                    data = key.fileobj.recv(65535)
                except (ConnectionRefusedError, ConnectionResetError, OSError):
                    continue
                rec(stats[(tag, 'up')], data, tag, 'up')
                now = time.time()
                for addr, ck in list(clients.items()):
                    if ck == tag and (now - last_seen.get(addr, 0)) < 20:
                        try:
                            down.sendto(data, addr)
                        except OSError:
                            pass
        now = time.time()
        if now - _last >= 5:
            dt = now - _last
            _last = now
            parts = []
            for key in (('board', 'down'), ('board', 'up'), ('camera', 'down'), ('camera', 'up')):
                s = stats[key]
                if s['n']:
                    avg = s['bytes'] / s['n']
                    bk = ','.join(f'{k}:{v}' for k, v in sorted(s['buckets'].items()))
                    parts.append(f"{key[0]}.{key[1]} {s['n']/dt:.0f}pkt/s {s['bytes']/dt/1024:.1f}KB/s "
                                 f"len {s['min']}/{avg:.0f}/{s['max']} [{bk}]")
                stats[key] = new_stats()
            print(f'[probe {time.strftime("%H:%M:%S")}] ' + ' | '.join(parts), flush=True)
except KeyboardInterrupt:
    pass
