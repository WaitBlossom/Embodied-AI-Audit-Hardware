#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按用户修正：W8_home 出发点 = (0.8, 0.8)（新地图），yaw=+90°（+y）。同步到 bundle。"""
import importlib.util, math
from pathlib import Path
import yaml

ROOT = Path('/home/lr/ProjectLab')
spec = importlib.util.spec_from_file_location('mission_data', ROOT / 'realcar/mission_data.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
MAP = ROOT / 'realcar/maps/realcar_map_200_multiview.yaml'
cm, meta = m.load_map(MAP)
WP = ROOT / 'realcar/waypoints.yaml'
data = yaml.safe_load(WP.read_text())
for w in data['waypoints']:
    if w['id'] == 'W8_home':
        w['pose'] = dict(x=0.8, y=0.8, yaw=round(math.pi / 2, 4))
m.validate(data, cm)
WP.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False))
bundle_wp = ROOT / 'lab10_11_交付数据/data/realcar_v1/waypoints.yaml'
bundle_wp.write_text(WP.read_text())
print('W8_home updated to (0.8, 0.8, yaw=+90deg); synced to bundle')
for w in data['waypoints']:
    p = w['pose']
    col, row = cm.world_to_cell(p['x'], p['y'])
    print('  %-11s (%+.3f, %+.3f) yaw=%+6.1f  free=%s' % (
        w['id'], p['x'], p['y'], math.degrees(p['yaw']),
        cm.pixels[row * cm.width + col] / cm.maxval >= 0.96))
