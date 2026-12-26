import numpy as np
from PIL import Image

a = np.array(Image.open('/home/lr/ProjectLab/realcar/maps/realcar_map_200_multiview.pgm'))
H, W = a.shape
# 逆时针90°: new[r][c] = old[c][W-1-r]
new = np.array([[a[c, W - 1 - r] for c in range(W)] for r in range(H)], dtype=a.dtype)
Image.fromarray(new).save('/mnt/d/ClaudeCode/projects/ProLab/maps/_multiview_ccw.pgm')
rgb = np.full((H, W, 3), 255, np.uint8)
rgb[new < 100] = (0, 0, 0)
rgb[new == 205] = (200, 200, 200)
ox, oy, res = -0.3446, 0.0527, 0.02
col = (0.8 - ox) / res
row = (H - 1) - (0.8 - oy) / res
# rot90ccw: new[r][c] = old[c][W-1-r] ; old(r0,c0) -> new: c= r0 ; r = W-1-c0
nr = int(round(W - 1 - col)); nc = int(round(row))
print('rot90ccw start new pixel row=%d col=%d' % (nr, nc))
print('offset from top-right corner: left=%.2fm down=%.2fm' % ((W - 1 - nc) * res, nr * res))
for dr in range(-3, 4):
    for dc in range(-3, 4):
        if 0 <= nr + dr < H and 0 <= nc + dc < W:
            rgb[nr + dr, nc + dc] = (255, 0, 0)
Image.fromarray(rgb).resize((W * 4, H * 4), Image.NEAREST).save('/mnt/d/ClaudeCode/projects/ProLab/maps/_multiview_ccw_preview.png')
print('saved')
