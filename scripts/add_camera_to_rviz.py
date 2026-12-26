#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 nav_live.rviz 增加相机 Image 显示（/image_raw），没有则追加。"""
import sys
import yaml

p = sys.argv[1] if len(sys.argv) > 1 else '/home/lr/ProjectLab/realcar/nav_live.rviz'
doc = yaml.safe_load(open(p))
displays = None
for k, v in doc.items():
    if k == 'Visualization Manager':
        displays = v['Displays']
if displays is None:
    raise SystemExit('no Visualization Manager')
displays = [d for d in displays if isinstance(d, dict)]
names = [d.get('Name') for d in displays]
if 'Camera /image_raw' not in names:
    displays.append({
        'Class': 'rviz_default_plugins/Image',
        'Enabled': True,
        'Max Value': 1.0,
        'Median window': 5,
        'Min Value': 0.0,
        'Name': 'Camera /image_raw',
        'Normalize Range': True,
        'Topic': {
            'Depth': 5,
            'Durability Policy': 'Volatile',
            'History Policy': 'Keep Last',
            'Reliability Policy': 'Best Effort',
            'Value': '/image_raw',
        },
        'Value': True,
    })
    for k, v in doc.items():
        if k == 'Visualization Manager':
            v['Displays'] = displays
    with open(p, 'w') as f:
        yaml.safe_dump(doc, f, allow_unicode=True, sort_keys=False)
    print('added Camera display ->', p)
else:
    print('already has camera display')
