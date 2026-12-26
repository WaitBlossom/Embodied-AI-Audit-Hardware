#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第二次坐标系/朝向修正（用户）：当前看板地图左右翻转后，左下角=(0,0)，小车在 (0.8,0.8)。
   对当前 PGM 做 180° 旋转（= 左右翻转再上下翻转；等价于把最初 PGM 顺时针 90°）；
   yaml origin → [0,0,0]；waypoints 坐标取反 (-x,-y)、朝向 +180°；W8_home=(0.8,0.8) yaw 83.9°。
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

old = np.array(Image.open(MAP_PGM))
H, W = old.shape
new = old[::-1, ::-1].copy()          # 180°
Image.fromarray(new).save(MAP_PGM)
Image.fromarray(new).save(BUNDLE / 'map.pgm')
for y in (MAP_YAML, BUNDLE / 'map.yaml'):
    meta = yaml.safe_load(y.read_text())
    meta['origin'] = [0.0, 0.0, 0.0]
    y.write_text(yaml.safe_dump(meta, sort_keys=False))

spec = importlib.util.spec_from_file_location('mission_data', ROOT / 'realcar/mission_data.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
cm, _ = m.load_map(MAP_YAML)
WP = ROOT / 'realcar/waypoints.yaml'
data = yaml.safe_load(WP.read_text())
for w in data['waypoints']:
    if w['id'] == 'W8_home':
        w['pose'] = dict(x=0.8, y=0.8, yaw=round(math.radians(83.9), 4))
    else:
        x, y, yaw = w['pose']['x'], w['pose']['y'], w['pose']['yaw']
        nyaw = math.atan2(math.sin(yaw + math.pi), math.cos(yaw + math.pi))
        w['pose'] = dict(x=round(-x, 3), y=round(-y, 3), yaw=round(nyaw, 4))
m.validate(data, cm)
txt = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
WP.write_text(txt)
(BUNDLE / 'waypoints.yaml').write_text(txt)
print('map origin -> [0,0,0]; waypoints:')
for w in data['waypoints']:
    p = w['pose']
    col, row = cm.world_to_cell(p['x'], p['y'])
    print('  %-11s (%+.3f, %+.3f) yaw=%+6.1f  free=%s' % (
        w['id'], p['x'], p['y'], math.degrees(p['yaw']),
        cm.pixels[row * cm.width + col] / cm.maxval >= 0.96))
print('map domain:', cm.domain())
# 机器人当前位置（上一帧实测 (-0.800,-0.864,263.9°)）→ 新帧
print('robot expected new pose: (0.800, 0.864, yaw 83.9°)')
