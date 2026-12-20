#!/usr/bin/env python3
"""从板子诊断固件的串口日志里提取 UART1 RX hexdump，按 YDLIDAR X3 Pro 协议校验帧。

用法: python verify_board_hexdump.py evidence/serial_20261220_lidar_connected_a.log
帧: AA 55 CT LSN FSA(2 LE) LSA(2 LE) CS(2 LE) + LSN x raw16(LE)
CS = 0x55AA ^ (CT | LSN<<8) ^ FSA ^ LSA ^ XOR(raw16_i)
注意: 诊断固件只 dump 前 256B 一块，块与块之间有丢段，所以只校验块内完整帧。
"""
import re
import sys

HEX_RE = re.compile(r'UART1 RX len=\d+ total=\d+:\s*((?:[0-9A-Fa-f]{2}\s*)+)')


def parse_chunks(path):
    chunks = []
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            m = HEX_RE.search(line)
            if m:
                chunks.append(bytes.fromhex(m.group(1)))
    return chunks


def walk(data):
    """在数据流中滑动找帧头，返回 (ok, bad_cs, points) 和第一个错误描述。"""
    ok = bad = pts = 0
    err = None
    i = 0
    n = len(data)
    while i + 10 <= n:
        if data[i] != 0xAA or data[i + 1] != 0x55:
            i += 1
            continue
        ct, lsn = data[i + 2], data[i + 3]
        if lsn == 0 or lsn > 80:
            i += 1
            continue
        end = i + 10 + lsn * 2
        if end > n:
            break                                  # 块尾截断，不完整
        fsa = data[i + 4] | (data[i + 5] << 8)
        lsa = data[i + 6] | (data[i + 7] << 8)
        ocs = data[i + 8] | (data[i + 9] << 8)
        cs = 0x55AA ^ (ct | (lsn << 8)) ^ fsa ^ lsa
        for k in range(lsn):
            cs ^= data[i + 10 + 2 * k] | (data[i + 11 + 2 * k] << 8)
        if cs == ocs:
            ok += 1
            pts += lsn
            i = end
        else:
            bad += 1
            if err is None:
                err = (i, ct, lsn, hex(fsa), hex(lsa), hex(ocs), hex(cs))
            i += 1
    return ok, bad, pts, err


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else \
        'evidence/serial_20261220_lidar_connected_a.log'
    chunks = parse_chunks(path)
    print(f'file={path} chunks={len(chunks)} total_bytes={sum(len(c) for c in chunks)}')
    all_ok = all_bad = all_pts = 0
    for idx, c in enumerate(chunks):
        ok, bad, pts, err = walk(c)
        all_ok += ok
        all_bad += bad
        all_pts += pts
        ang = None
        if ok:
            # 打印该块第一帧的起始角/结束角，方便肉眼核对
            for i in range(len(c) - 10):
                if c[i] == 0xAA and c[i + 1] == 0x55:
                    lsn = c[i + 3]
                    if 0 < lsn <= 80 and i + 10 + lsn * 2 <= len(c):
                        fsa = (c[i + 4] | (c[i + 5] << 8)) >> 1
                        lsa = (c[i + 6] | (c[i + 7] << 8)) >> 1
                        ang = (fsa / 64.0, lsa / 64.0, lsn, c[i + 2])
                        break
        print(f'  chunk#{idx}: len={len(c)} ok_frames={ok} bad_cs={bad} pts={pts}'
              + (f' first_frame(ct=0x{ang[3]:02X}, n={ang[2]}, a={ang[0]:.2f}->{ang[1]:.2f}deg)' if ang else '')
              + (f' first_err={err}' if err else ''))
    print(f'RESULT board_stream: ok_frames={all_ok} bad_cs={all_bad} points={all_pts}')


if __name__ == '__main__':
    main()
