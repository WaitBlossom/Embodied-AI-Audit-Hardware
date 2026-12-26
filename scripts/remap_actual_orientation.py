#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把新 2m 地图旋转成"实际地图"方向（对当前 PGM 做逆时针 90°），并把坐标系改为：
   右上角 = (0,0)，全图落在 x∈[-2,0]、y∈[-2,0]（ROS 右手系，y 向上）。
   （用户视角：从右上角出发向左/向下均为正距离，小车起始点距右上角 0.8m × 0.8m）
同时变换 waypoints（坐标 + 朝向 +90°）并同步 bundle。
"""
import importlib.util, math
from pathlib import Path
import numpy as np
from PIL import Image
import yaml

ROOT = Path('/home/lr/ProjectLab')
MAP_PGM = ROOT / 'realcar/maps/realcar_map_200_multiview.pgm'
MAP_YAML = MAP_PGM.with_suffix('.yaml')
BUNDLE = ROOT / 'lab10_11_交付数据/data/realcar_v1'

# ---- 1) 图像：逆时针 90°：new[r][c] = old[c][W-1-r] ----
old = np.array(Image.open(MAP_PGM))
H, W = old.shape
assert old.shape == (100, 100), old.shape
new = np.array([[old[c, W - 1 - r] for c in range(W)] for r in range(H)], dtype=old.dtype)
Image.fromarray(new).save(MAP_PGM)

# ---- 2) yaml：origin [-2,-2,0] ----
meta = yaml.safe_load(MAP_YAML.read_text())
meta['origin'] = [-2.0, -2.0, 0.0]
MAP_YAML.write_text(yaml.safe_dump(meta, sort_keys=False))
Image.fromarray(new).save(BUNDLE / 'map.pgm')
bmeta = yaml.safe_load((BUNDLE / 'map.yaml').read_text())
bmeta['origin'] = [-2.0, -2.0, 0.0]
(BUNDLE / 'map.yaml').write_text(yaml.safe_dump(bmeta, sort_keys=False))

# ---- 3) 坐标映射：old(ox=-0.3446, oy=0.0527) → new ----
# 由像素推导：new_x = oy_old - old_y ; new_y = old_x - (ox_old + 2)
OX_OLD, OY_OLD = -0.3446, 0.0527
def tf(x, y):
    return round(OY_OLD - y, 3), round(x - (OX_OLD + 2.0), 3)

START_OLD = (0.8, 0.8)          # 起始点在旧帧的坐标（上一轮已标定）
START_OLD_YAW = math.radians(173.9)
sx, sy = tf(*START_OLD)
syaw = START_OLD_YAW + math.pi / 2
syaw = math.atan2(math.sin(syaw), math.cos(syaw))
print('start: old (0.8,0.8) yaw 173.9° -> new (%.3f, %.3f) yaw %.1f°  [距右上角 0.8×0.8]' % (sx, sy, math.degrees(syaw)))

spec = importlib.util.spec_from_file_location('mission_data', ROOT / 'realcar/mission_data.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
cm, _ = m.load_map(MAP_YAML)
WP = ROOT / 'realcar/waypoints.yaml'
data = yaml.safe_load(WP.read_text())
for w in data['waypoints']:
    if w['id'] == 'W8_home':
        w['pose'] = dict(x=sx, y=sy, yaw=round(syaw, 4))
    else:
        x, y = w['pose']['x'], w['pose']['y']
        nx, ny = tf(x, y)
        nyaw = w['pose']['yaw'] + math.pi / 2
        nyaw = math.atan2(math.sin(nyaw), math.cos(nyaw))
        w['pose'] = dict(x=nx, y=ny, yaw=round(nyaw, 4))
m.validate(data, cm)
txt = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
WP.write_text(txt)
(BUNDLE / 'waypoints.yaml').write_text(txt)
print('waypoints transformed:')
for w in data['waypoints']:
    p = w['pose']
    col, row = cm.world_to_cell(p['x'], p['y'])
    print('  %-11s (%+.3f, %+.3f) yaw=%+6.1f  free=%s' % (
        w['id'], p['x'], p['y'], math.degrees(p['yaw']),
        cm.pixels[row * cm.width + col] / cm.maxval >= 0.96))
print('map domain:', cm.domain(), 'res', cm.resolution)
