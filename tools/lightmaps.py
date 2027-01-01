"""Turn baked .npy irradiance into range-compressed webp. usage: lightmaps.py <srcdir>"""
import json
import os
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image
from scipy import ndimage as nd

src = sys.argv[1]
only = sys.argv[2].split(',') if len(sys.argv) > 2 else None
out = os.path.join(os.path.dirname(__file__), '..', 'public', 'ship')
os.makedirs(out, exist_ok=True)
RANGE = 8.0
LUM = np.array([.25, .60, .15])
DENOISE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender', 'denoise.py')


def srgb(x):
    return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)


def push_pull(x, m):
    """Fill texels outside m smoothly from coarser and coarser averages."""
    w = m.astype('f4')
    v = x * w[..., None]
    levels = [(v, w)]
    while v.shape[0] > 4:
        h = v.shape[0] // 2
        v = v.reshape(h, 2, h, 2, 3).sum((1, 3))
        w = w.reshape(h, 2, h, 2).sum((1, 3))
        k = np.minimum(1, 1 / np.maximum(w, 1e-6))
        v, w = v * k[..., None], w * k
        levels.append((v, w))
    fill = v / np.maximum(w, 1e-6)[..., None]
    for v, w in levels[-2::-1]:
        up = nd.zoom(fill, (2, 2, 1), order=1, grid_mode=True, mode='nearest')
        fill = v + up * (1 - np.minimum(w, 1))[..., None]
    return fill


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
    # texels buried inside other parts are black: treat them like the gutters and fill
    # both smoothly, because hard streaks there read as texture to the denoiser
    m &= lum > .003
    rgb = push_pull(rgb, m)
    with tempfile.TemporaryDirectory() as t:
        np.save(t + '/a.npy', rgb)
        subprocess.run(['blender', '-b', '--factory-startup', '-noaudio', '-P', DENOISE, '--', t + '/a.npy', t + '/b.npy'],
                       check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rgb = np.maximum(np.load(t + '/b.npy'), 0)
        np.save(t + '/a.npy', rgb)                       # once more: the first pass leaves grain in places
        subprocess.run(['blender', '-b', '--factory-startup', '-noaudio', '-P', DENOISE, '--', t + '/a.npy', t + '/b.npy'],
                       check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rgb = np.maximum(np.load(t + '/b.npy'), 0)
    # what the denoiser mistook for texture: small steps blur away, real edges stay
    for step in (1, 2, 4, 2, 1):
        l0 = nd.gaussian_filter(np.log(rgb @ LUM + .02), .9)
        acc, ws = rgb.copy(), np.ones(l0.shape, 'f4')
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            for sg in (-1, 1):
                sh = (dy * step * sg, dx * step * sg)
                w = np.exp(-((np.roll(l0, sh, (0, 1)) - l0) / .16) ** 2)
                acc += np.roll(rgb, sh, (0, 1)) * w[..., None]
                ws += w
        rgb = acc / ws[..., None]
    idx = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    near = np.hypot(*(idx - np.indices(m.shape))) < 4
    rgb = np.where(near[..., None], rgb[idx[0], idx[1]], rgb)
    # white balance: every room ends at the same warm grey, however much light its walls bounced
    mean = rgb[m & (rgb.max(2) < 4)].mean(0)
    gain = np.clip(np.array([.87, .765, .67]) * mean[1] / .765 / mean, .78, 1.45)
    if name == 'engine':                                 # keep the reactor's teal
        gain = gain ** .4
    rgb *= gain * (mean @ LUM) / ((mean * gain) @ LUM)
    print(name, 'white balance', gain.round(2))
    rgb = np.clip(rgb / RANGE, 0, 1)
    n = rgb.shape[0] // 2
    small = rgb.reshape(n, 2, n, 2, 3).mean((1, 3))      # for phones: a quarter of the memory
    for lin, suffix, ql in ((small, '_s', 95), (rgb, '', 96)):
        q = srgb(lin)
        im = (q * 255 + np.random.default_rng(0).random(q.shape[:2])[..., None]).clip(0, 255).astype('u1')[::-1]
        p = os.path.join(out, name + suffix + '.webp')
        Image.fromarray(im).save(p, quality=ql, method=4)
    print(name, a.shape, os.path.getsize(p) // 1024, 'KB', 'fill %.2f' % m.mean())
