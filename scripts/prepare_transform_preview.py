import numpy as np
from PIL import Image

a = np.array(Image.open('/home/lr/ProjectLab/realcar/maps/realcar_map_200_multiview.pgm'))
H, W = a.shape
# 水平翻转(左右镜像) → 顺时针转90°
flip = a[:, ::-1]
new = np.empty_like(flip)
for r in range(H):
    for c in range(W):
        new[r, c] = flip[H - 1 - c][r]
# 验证向量化: new[r,c] = old[H-1-c, W-1-r]
vec = np.array([[a[H - 1 - c, W - 1 - r] for c in range(W)] for r in range(H)], dtype=a.dtype)
print('formula match:', np.array_equal(new, vec))
Image.fromarray(new).save('/mnt/d/ClaudeCode/projects/ProLab/maps/_multiview_transformed.pgm')
rgb = np.full((H, W, 3), 255, np.uint8)
rgb[new < 100] = (0, 0, 0)
rgb[new == 205] = (200, 200, 200)
# 标出旧 start（旧帧 (0.8,0.8)）经变换后的像素
ox, oy, res = -0.3446, 0.0527, 0.02
col = (0.8 - ox) / res
row = (H - 1) - (0.8 - oy) / res
print('old start pixel col=%.1f row=%.1f' % (col, row))
nr = int(round(H - 1 - col)); nc = int(round(W - 1 - row))
print('new start pixel row=%d col=%d -> offset from top-right: dx=%.2fm(left) dy=%.2fm(down)' % (nr, nc, (W - 1 - nc) * res, nr * res))
for dr in range(-3, 4):
    for dc in range(-3, 4):
        if 0 <= nr + dr < H and 0 <= nc + dc < W:
            rgb[nr + dr, nc + dc] = (255, 0, 0)
Image.fromarray(rgb).resize((W * 4, H * 4), Image.NEAREST).save('/mnt/d/ClaudeCode/projects/ProLab/maps/_multiview_transformed_preview.png')
print('saved')
