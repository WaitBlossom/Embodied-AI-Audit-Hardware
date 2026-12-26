#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在新 multiview 2m 地图上写入 W1–W8 航点（realcar/waypoints.yaml），并用 mission_data.validate 校验。
位置为地图上确认自由且离障碍 >=0.3m 的点；yaw 为朝向场地中心 (1.142, 0.774)。"""
import importlib.util, math, sys
from pathlib import Path
import yaml

ROOT = Path('/home/lr/ProjectLab')
spec = importlib.util.spec_from_file_location('mission_data', ROOT / 'realcar/mission_data.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

MAP = ROOT / 'realcar/maps/realcar_map_200_multiview.yaml'
WP = ROOT / 'realcar/waypoints.yaml'
CENTER = (1.142, 0.774)

pts = {
    'W1_door':   (1.650, 1.550),
    'W2_charge': (1.700, 1.200),
    'W3_podium': (1.100, 1.250),
    'W4_shelf':  (1.800, 1.000),
    'W5_window': (1.750, 0.600),
    'W6_bench':  (0.900, 0.450),
    'W7_trash':  (0.700, 0.550),
    'W8_home':   (1.142, 0.774),
}

cm, meta = m.load_map(MAP)
data = yaml.safe_load(WP.read_text())
for w in data['waypoints']:
    x, y = pts[w['id']]
    yaw = math.atan2(CENTER[1] - y, CENTER[0] - x)
    if w['id'] == 'W8_home':
        yaw = math.radians(173.9)
    w['pose'] = dict(x=round(x, 3), y=round(y, 3), yaw=round(yaw, 4))
    w['calibrated'] = True
m.validate(data, cm)
WP.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False))
print('waypoints written & validated:')
for w in data['waypoints']:
    p = w['pose']
    col, row = cm.world_to_cell(p['x'], p['y'])
    print('  %-11s (%+.3f, %+.3f) yaw=%+.1f deg  cell=(%d,%d) free=%s' % (
        w['id'], p['x'], p['y'], math.degrees(p['yaw']), col, row,
        cm.pixels[row * cm.width + col] / cm.maxval >= 0.96))
