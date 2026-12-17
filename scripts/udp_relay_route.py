#!/usr/bin/env python3
"""Windows 侧 UDP 中转（按客户端 IP 分流，全部发往 WSL 同一个放行端口 9999）。

用法（Windows 上运行）：
    python udp_relay_route.py <WSL_IP> <listen_port> <camera_ip> <wsl_demux_port> <cam_src_port> <board_src_port>

示意：
  局域网相机 10.197.238.131 ──► Windows:9999 ──(本机源端口 42001)──► WSL:9999 demux ──► agent 127.0.0.1:10001
  局域网板子 10.197.238.173 ──► Windows:9999 ──(本机源端口 42002)──► WSL:9999 demux ──► agent 127.0.0.1:10002

WSL 侧 demux 用“源端口 42001/42002”区分两路；Windows 防火墙/Hyper-V 防火墙只需放行 UDP 9999。
"""
import selectors
import socket
import sys
import time

if len(sys.argv) < 7:
    print(__doc__)
    sys.exit(1)

WSL_IP = sys.argv[1]
LISTEN_PORT = int(sys.argv[2])
CAMERA_IP = sys.argv[3]
WSL_PORT = int(sys.argv[4])
CAM_SRC = int(sys.argv[5])
BOARD_SRC = int(sys.argv[6])

RCVBUF = 8 * 1024 * 1024
sel = selectors.DefaultSelector()
down = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
down.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    down.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, RCVBUF)
except OSError:
    pass
down.bind(('0.0.0.0', LISTEN_PORT))
# Windows: 关闭 SIO_UDP_CONNRESET（避免 ICMP 端口不可达把 recvfrom 变成 10054）
try:
    down.ioctl(0x9800000C, 0)
except Exception:
    pass
down.setblocking(False)
sel.register(down, selectors.EVENT_READ, data=('down', None))

clients = {}   # client addr -> (upstream socket, kind)
last_seen = {}
stats = {'camera': {'down': 0, 'up': 0}, 'board': {'down': 0, 'up': 0}}
ups = {}       # kind -> socket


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
    print(f'[+] upstream {kind}: local udp {src} -> {WSL_IP}:{WSL_PORT}', flush=True)
    return up


def kind_for(ip):
    return 'camera' if ip == CAMERA_IP else 'board'


print(f'listen 0.0.0.0:{LISTEN_PORT} | camera {CAMERA_IP} -> src {CAM_SRC} -> WSL:{WSL_PORT} | others -> src {BOARD_SRC} -> WSL:{WSL_PORT}', flush=True)
_last = time.time()
try:
    while True:
        for key, _ in sel.select(timeout=2.0):
            kind, tag = key.data
            if kind == 'down':
                # Windows: 向已消失的客户端 sendto 后可能在下一次 recvfrom 抛
                # ConnectionResetError (WinError 10054)，必须吞掉否则中转会退出
                try:
                    data, addr = down.recvfrom(65535)
                except (ConnectionResetError, ConnectionAbortedError, OSError):
                    continue
                k = kind_for(addr[0])
                stats[k]['down'] += 1
                if addr not in clients:
                    clients[addr] = k
                    print(f'[+] new client {addr[0]}:{addr[1]} as {k}', flush=True)
                clients[addr] = k
                last_seen[addr] = time.time()
                try:
                    get_upstream(k).send(data)
                except OSError as exc:
                    print(f'[!] forward failed {addr}: {exc}', flush=True)
            else:
                try:
                    data = key.fileobj.recv(65535)
                except (ConnectionRefusedError, ConnectionResetError, OSError):
                    continue
                stats[tag]['up'] += 1
                # 只回给最近 20s 内活跃且同组的客户端（同组只有一台设备）；
                # 旧客户端地址已失效时 sendto 会触发 ICMP 不可达，避免反复发
                now = time.time()
                for addr, ck in list(clients.items()):
                    if ck == tag and (now - last_seen.get(addr, 0)) < 20:
                        try:
                            down.sendto(data, addr)
                        except OSError:
                            pass
        now = time.time()
        dead = [a for a, t in last_seen.items() if now - t > 60]
        for a in dead:
            clients.pop(a, None)
            last_seen.pop(a, None)
            print(f'[-] client expired {a}', flush=True)
        if now - _last >= 10:
            _last = now
            print(f"[stat] camera down={stats['camera']['down']} up={stats['camera']['up']} | board down={stats['board']['down']} up={stats['board']['up']}", flush=True)
except KeyboardInterrupt:
    print('[stop] ' + str(stats), flush=True)
