"""Turn baked .npy irradiance into range-compressed webp. usage: lightmaps.py <srcdir>"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

src = sys.argv[1]
only = sys.argv[2].split(',') if len(sys.argv) > 2 else None
out = os.path.join(os.path.dirname(__file__), '..', 'public', 'ship')
os.makedirs(out, exist_ok=True)
RANGE = 8.0


def srgb(x):
    return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)


for f in sorted(os.listdir(src)):
    if not (f.startswith('lm_') and f.endswith('.npy')):
        continue
    name = f[3:-4]
    if only and name not in only:
        continue
    a = np.load(os.path.join(src, f)).astype('f4')
    rgb, m = np.nan_to_num(a[..., :3]), a[..., 3] > .5
    # fireflies: clamp to the local median, inside islands only
    lum = rgb.max(2)
    med = nd.median_filter(np.where(m, lum, 0), 3)
    k = np.where(lum > 2.2 * med + .05, (2.2 * med + .05) / np.maximum(lum, 1e-6), 1)
    rgb = rgb * k[..., None]
    # edge-aware smoothing in log space (a-trous), never across islands. Weights come from a
    # pre-blurred guide, so bake noise is averaged out while contact shadows stay crisp.
    L = np.log2(rgb + .03)
    ker = [(-2, 1 / 16), (-1, 4 / 16), (0, 6 / 16), (1, 4 / 16), (2, 1 / 16)]

    def blur(x):
        w = nd.gaussian_filter(m.astype('f4'), 1.1, truncate=2.5)
        return np.stack([nd.gaussian_filter(np.where(m, x[..., c], 0), 1.1, truncate=2.5) / np.maximum(w, 1e-4) for c in range(3)], 2)
    for step, sg in ((1, .30), (2, .16), (4, .10), (8, .07)):
        G = blur(L)
        acc = np.zeros_like(L); w = np.zeros(L.shape[:2], 'f4')
        for dy, wy in ker:
            for dx, wx in ker:
                sh = (dy * step, dx * step)
                sm = np.roll(m, sh, (0, 1))
                for h in {step // 2, step} - {0}:     # stay on the same island
                    sm = sm & np.roll(m, (int(np.sign(dy)) * h, int(np.sign(dx)) * h), (0, 1))
                d = ((np.roll(G, sh, (0, 1)) - G) ** 2).sum(2)
                ww = wy * wx * sm * np.exp(-d / (2 * sg * sg))
                acc += np.roll(L, sh, (0, 1)) * ww[..., None]; w += ww
        L = np.where(m[..., None], acc / np.maximum(w, 1e-6)[..., None], L)
    rgb = np.maximum(2 ** L - .03, 0)
    # flood the gutters so filtering and mips never pull in black
    idx = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    rgb = rgb[idx[0], idx[1]]
    q = srgb(np.clip(rgb / RANGE, 0, 1))
    im = (q * 255 + np.random.default_rng(0).random(q.shape[:2])[..., None]).clip(0, 255).astype('u1')[::-1]
    p = os.path.join(out, name + '.webp')
    Image.fromarray(im).save(p, quality=92, method=4)
    print(name, a.shape, os.path.getsize(p) // 1024, 'KB', 'fill %.2f' % m.mean())
