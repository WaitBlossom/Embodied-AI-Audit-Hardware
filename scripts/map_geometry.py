"""Shared map geometry for diagnostic scripts. REALCAR_MAP points to a YAML."""
import os
from pathlib import Path

import yaml


def map_geometry(path=None):
    path = Path(path or os.environ.get(
        'REALCAR_MAP', '/home/lr/ProjectLab/realcar/maps/realcar_map_200_multiview.yaml'))
    config = path.with_suffix('.yaml')
    meta = yaml.safe_load(config.read_text())
    image = config.parent / meta['image']
    x, y, yaw = meta['origin']
    if yaw != 0 or meta['resolution'] <= 0 or meta['negate'] != 0:
        raise ValueError(f'Unsupported map geometry: {config}')
    if path.suffix == '.pgm' and image.resolve() != path.resolve():
        raise ValueError(f'Image mismatch: {config}')
    return image, x, y, meta['resolution']
