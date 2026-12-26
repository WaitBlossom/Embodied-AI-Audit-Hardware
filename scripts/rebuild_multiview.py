"""Rebuild the 26 Dec 19:03 arena survey from the project root.
Inputs: exported SLAM keyframes, rosbag scans/odometry, pre-drive laser anchor.
Only measured points vote for occupancy. The original room is a registration prior.
"""

from pathlib import Path
import yaml
from PIL import Image
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
from scipy.optimize import minimize

g = np.loadtxt("backup/arena_1903_scans.txt")
bag = np.load("backup/arena_1903_bag.npz")
s, o = bag["s"], bag["o"]
o[:, 3] = np.unwrap(o[:, 3])
start = g[0, 0]
idx = np.searchsorted(o[:, 0], s[:, 0]).clip(6, len(o) - 7)
still = np.max(abs(o[idx + 6, 1:] - o[idx - 6, 1:]), axis=1) < 0.003
groups = [
    v
    for v in np.split(np.arange(len(s)), np.where(np.diff(still))[0] + 1)
    if len(v) >= 4 and still[v[0]]
]

raw = np.array(Image.open("backup/realcar_20261226_185824/maps/realcar_map.pgm"))
j, i = np.where(raw == 0)
ref = (
    ((i + 0.5) * 0.03 - 3.06 + 1j * ((len(raw) - j - 0.5) * 0.03 - 4.85 + 2.09))
    * np.exp(-1j * np.deg2rad(85))
    + 1
    + 1j
)
from scipy.ndimage import map_coordinates


def field(ref):
    t = np.ones((400, 400), bool)
    ix = np.rint((ref.real + 3) * 50).astype(int)
    iy = np.rint((ref.imag + 3) * 50).astype(int)
    good = (ix >= 0) & (iy >= 0) & (ix < 400) & (iy < 400)
    t[iy[good], ix[good]] = False
    return distance_transform_edt(t) * 0.02


d = field(ref)
angles = np.exp(1j * np.deg2rad(np.arange(-180, 181)))


def median(r):
    r = np.where((r >= 0.12) & (r <= 5), r, np.nan)
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.where(
            np.sum(np.isfinite(r), axis=0) >= 0.4 * len(r), np.nanmedian(r, axis=0), 0
        )


rs = [g[0, 7:]] + [median(s[v[:-1], 1:]) for v in groups]


def cloud(r):
    p = r * angles
    return p[(r > 0.12) & (r < 2.95)]


def transform(p, a):
    return a[0] + 1j * a[1] + p * np.exp(1j * a[2])


def dist(p, a, d):
    q = transform(p, a)
    return map_coordinates(d, [150 + 50 * q.imag, 150 + 50 * q.real], order=1, cval=2)


def refine(p, a, d, sig=0.065):
    def f(a):
        return -np.mean(np.exp(-0.5 * (dist(p, a, d) / sig) ** 2))

    return minimize(f, a, method="Powell", options={"maxiter": 10, "xtol": 0.0003}).x


def locate(p):
    q = (
        p[:: max(1, len(p) // 100)]
        * np.exp(1j * np.deg2rad(np.arange(0, 360, 4)))[:, None]
    )
    flat = np.exp(-0.5 * (d / 0.085) ** 2).ravel()
    off = (np.rint(q.real * 50) + 400 * np.rint(q.imag * 50)).astype(int)
    xx, yy = np.meshgrid(np.arange(155, 249, 4), np.arange(155, 249, 4))
    ids = (xx + 400 * yy).ravel()
    scores = np.empty((90, len(ids)))
    for k in range(90):
        scores[k] = flat[ids[:, None] + off[k]].mean(axis=1)
    best = []
    for _ in range(4):
        k, l = np.unravel_index(scores.argmax(), scores.shape)
        a = refine(
            p,
            [
                (xx.ravel()[l] - 150) * 0.02,
                (yy.ravel()[l] - 150) * 0.02,
                np.deg2rad(k * 4),
            ],
            d,
            0.09,
        )
        a = refine(p, a, d, 0.045)
        best.append((np.mean(dist(p, a, d) < 0.075), *a))
        scores[np.arange(k - 5, k + 6) % 90] = 0
    return max(best)


poses = []
for i, r in enumerate(rs):
    hit, x, y, h = locate(cloud(r))
    poses.append([x, y, h])
    if hit < 0.8:
        raise ValueError("Unreliable scan registration")
    print(i, round(hit, 2), np.round([x, y, np.degrees(h) % 360], 2))
poses = np.array(poses)
ps = [cloud(r) for r in rs]


def xy(q):
    return np.c_[q.real, q.imag]


# Trimmed scan-to-scan ICP with a weak prior on the original room frame.

for limit in [0.09, 0.06, 0.04, 0.03, 0.025]:
    points = [transform(p, a) for p, a in zip(ps, poses)]
    trees = [cKDTree(xy(q)) for q in points]
    constraints = []
    for i, p in enumerate(points):
        for j in range(i):
            dd, ix = trees[j].query(xy(p))
            mask = dd < limit
            if mask.sum() < 40:
                continue
            constraints.append((i, j, ps[i][mask], ps[j][ix[mask]]))
    # Linearize the SE(2) increments and solve the joint normal equations.
    H = np.eye(3 * len(ps)) * 30
    b = np.zeros(3 * len(ps))
    for i, j, p, q in constraints:
        A = transform(p, poses[i])
        B = transform(q, poses[j])
        e = A - B
        J = np.column_stack(
            [
                np.ones(len(p)),
                1j * np.ones(len(p)),
                1j * p * np.exp(1j * poses[i, 2]),
                -np.ones(len(p)),
                -1j * np.ones(len(p)),
                -1j * q * np.exp(1j * poses[j, 2]),
            ]
        )
        ind = np.r_[3 * i : 3 * i + 3, 3 * j : 3 * j + 3]
        H[np.ix_(ind, ind)] += (J.conj().T @ J).real
        b[ind] -= (J.conj().T @ e).real
    poses += np.linalg.solve(H, b).reshape(-1, 3)
# Anchor to the laser TF recorded before the drive.
anchor = np.median(
    np.load("backup/realcar_20261226_185824/stationary.npz")["poses"], axis=0
)
rot = anchor[2] - poses[0, 2]
poses[:, :2] = (poses[:, :2] - poses[0, :2]) @ np.array(
    [[np.cos(rot), np.sin(rot)], [-np.sin(rot), np.cos(rot)]]
) + anchor[:2]
poses[:, 2] += rot
print("poses", poses[[0, -1]])


def render(poses, rs):
    y, x = np.mgrid[0:100, 0:100]
    z = (x + 0.5) * 0.02 + 1j * (2 - (y + 0.5) * 0.02)
    hits = []
    free = []
    endpoints = []
    for r, a in zip(rs, poses):
        r = np.where((r >= 0.12) & (r < 11.95), r, 0)
        v = (z - a[0] - 1j * a[1]) * np.exp(-1j * a[2])
        k = np.rint(np.angle(v) * 180 / np.pi).astype(int) + 180
        free.append((abs(v) < r[k] - 0.027) | (abs(v) < 0.09))
        p = transform(r * angles, a)
        ok = (r > 0) & (p.real >= 0) & (p.real < 2) & (p.imag >= 0) & (p.imag < 2)
        endpoints.append(p[ok])
        mask = np.zeros(z.shape, bool)
        for f in [0, 0.33, 0.67]:
            t = p * (1 - f) + np.roll(p, 1) * f
            q = (
                t[ok]
                if not f
                else t[ok & np.roll(ok, 1) & (abs(p - np.roll(p, 1)) < 0.055)]
            )
            mask[99 - (q.imag * 50).astype(int), (q.real * 50).astype(int)] = True
        hits.append(mask)
    return np.array(hits), np.array(free), endpoints


hits, free, ep = render(poses, rs)
from scipy.ndimage import maximum_filter, gaussian_filter

votes = maximum_filter(hits.astype(int), size=(1, 3, 3)).sum(axis=0)
h = hits.sum(axis=0)
f = free.sum(axis=0)
occupied = (h >= 1) & (votes >= 2) & (votes >= 0.6 * f)
grid = np.where(occupied, 0, np.where(f >= 2, 254, 205)).astype("uint8")


def save(grid):
    Image.fromarray(grid).resize((500, 500), 0).save(
        "maps/realcar_map_200_multiview_preview.png"
    )


save(grid)
print("occupied", occupied.sum(), np.sum(grid == 205))


def errors(grid, clouds):
    iy, ix = np.where(grid == 0)
    tree = cKDTree(np.c_[(ix + 0.5) * 0.02, 2 - (iy + 0.5) * 0.02])
    z = np.concatenate(clouds)
    z = z[(z.real > 0) & (z.real < 2) & (z.imag > 0) & (z.imag < 2)]
    dd = tree.query(xy(z))[0]
    print(len(dd), np.percentile(dd, [50, 90, 95, 99]) * 100, np.mean(dd < 0.05))


checks = [transform(cloud(s[v[-1], 1:]), a) for v, a in zip(groups, poses[1:])]
errors(grid, checks)
errors(np.array(Image.open("maps/realcar_map_200_precise.pgm")), checks)
live = cloud(median(np.load("backup/arena_1903_verify.npz")["ranges"]))
_, lx, ly, th = locate(live)
init = refine(
    live,
    [lx, ly, th],
    field(np.concatenate([transform(p, a) for p, a in zip(ps, poses)])),
    0.035,
)
print("laser xy yaw", init, np.degrees(init[2]))
errors(grid, [transform(live, init)])

out = Path("maps/realcar_map_200_multiview")
if out.with_suffix(".pgm").exists() or out.with_suffix(".yaml").exists():
    raise FileExistsError("Select a new basename to preserve the existing map")
Image.fromarray(grid).save(out.with_suffix(".pgm"))
meta = dict(
    image=out.name + ".pgm",
    mode="trinary",
    resolution=0.02,
    origin=[0.0, 0.0, 0.0],
    negate=0,
    occupied_thresh=0.65,
    free_thresh=0.19,
)
out.with_suffix(".yaml").write_text(
    yaml.safe_dump(meta, sort_keys=False, default_flow_style=None)
)
np.savetxt(
    "backup/arena_1903_poses.csv",
    poses,
    delimiter=",",
    header="laser_x_m,laser_y_m,yaw_rad",
)
