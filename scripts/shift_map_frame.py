#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把新 map 的坐标系平移，使现场标注的起始点（当前帧 (1.1446, 0.7473)）读数为 (0.8, 0.8)。
- realcar_map_200_multiview.yaml origin += (dx, dy)
- bundle realcar_v1/map.yaml origin 同步
- realcar/waypoints.yaml 与 bundle waypoints.yaml：W8_home 固定 (0.8,0.8,yaw=+90°)，其余点位 += (dx, dy)
"""
import importlib.util, math
from pathlib import Path
import yaml

ROOT = Path('/home/lr/ProjectLab')
MAP_YAML = ROOT / 'realcar/maps/realcar_map_200_multiview.yaml'
BUNDLE = ROOT / 'lab10_11_交付数据/data/realcar_v1'
OLD_START = (1.1446, 0.7473)      # 实测（扫描配准 + survey anchor）起始点旧坐标
NEW_START = (0.8, 0.8)
DX, DY = NEW_START[0] - OLD_START[0], NEW_START[1] - OLD_START[1]
print('shift dx=%.4f dy=%.4f' % (DX, DY))

# 1) map yaml origins
for p in (MAP_YAML, BUNDLE / 'map.yaml'):
    meta = yaml.safe_load(p.read_text())
    ox, oy, oyaw = meta['origin'][:3]
    meta['origin'] = [round(ox + DX, 4), round(oy + DY, 4), oyaw]
    p.write_text(yaml.safe_dump(meta, sort_keys=False))
    print(p, '->', meta['origin'])

# 2) waypoints
spec = importlib.util.spec_from_file_location('mission_data', ROOT / 'realcar/mission_data.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
cm, meta = m.load_map(MAP_YAML)
WP = ROOT / 'realcar/waypoints.yaml'
data = yaml.safe_load(WP.read_text())
for w in data['waypoints']:
    if w['id'] == 'W8_home':
        w['pose'] = dict(x=NEW_START[0], y=NEW_START[1], yaw=round(math.pi / 2, 4))
    else:
        x, y = w['pose']['x'], w['pose']['y']
        w['pose']['x'] = round(x + DX, 3)
        w['pose']['y'] = round(y + DY, 3)
m.validate(data, cm)
txt = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
WP.write_text(txt)
(BUNDLE / 'waypoints.yaml').write_text(txt)
print('waypoints shifted & synced:')
for w in data['waypoints']:
    p = w['pose']
    col, row = cm.world_to_cell(p['x'], p['y'])
    print('  %-11s (%+.3f, %+.3f) yaw=%+6.1f  free=%s' % (
        w['id'], p['x'], p['y'], math.degrees(p['yaw']),
        cm.pixels[row * cm.width + col] / cm.maxval >= 0.96))
print('map domain:', cm.domain())
