"""Procedural tiling textures and cloud map. Run: uv run --with numpy --with pillow --with scipy tools/textures.py"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as nd

OUT = os.path.join(os.path.dirname(__file__), '..', 'public', 'tex')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(4)
N = 1024


def spec(n, m, beta, lo=1, hi=1e9, ax=1.0, ay=1.0, seed=0):
    """Periodic noise with a power-law spectrum, normalised to 0..1."""
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(n)[:, None] * n * ay, np.fft.rfftfreq(m)[None] * m * ax
    k = np.hypot(fx, fy)
    a = np.where((k >= lo) & (k <= hi), np.maximum(k, 1e-6) ** -beta, 0)
    z = np.fft.irfft2(a * np.exp(2j * np.pi * r.random(a.shape)), (n, m))
    z -= z.mean(); z /= z.std()
    return z


def u8(a):
    return (np.clip(a, 0, 1) * 255 + .5).astype('u1')


def save(name, a, q=88):
    Image.fromarray(u8(a)).save(os.path.join(OUT, name), quality=q, method=6)


def normal(h, s):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s
    n = np.stack([-dx, dy, np.ones_like(h)], 2)
    return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def warp(img, dx, dy):
    y, x = np.mgrid[:img.shape[0], :img.shape[1]].astype(float)
    return nd.map_coordinates(img, [y + dy, x + dx], order=1, mode='grid-wrap')


# stone: soft clouding, hairline veins. R,G,B albedo factor, A roughness
def stone(seed, vein=.35, base=.22):
    c = spec(N, N, 1.55, 1, 300, seed=seed)
    f = spec(N, N, .6, 40, 500, seed=seed + 1)
    w = spec(N, N, 1.8, 1, 60, seed=seed + 2) * 26
    w2 = spec(N, N, 1.8, 1, 60, seed=seed + 3) * 26
    v = np.exp(-np.abs(warp(spec(N, N, 1.9, 1, 14, seed=seed + 4), w, w2)) * 34)
    v *= np.clip(spec(N, N, 1.8, 1, 8, seed=seed + 5) * .5 + .35, 0, 1)
    L = 1 + base * .38 * c + .035 * f
    L = L * (1 + vein * v)
    t = spec(N, N, 1.8, 1, 10, seed=seed + 6) * .022
    rgb = np.stack([L * (1 + t), L, L * (1 - t)], 2) * .62
    rough = .5 + .10 * c + .05 * f - .15 * v
    return rgb, rough


rgb, ro = stone(10)
save('stone.webp', rgb); save('stone_r.webp', np.repeat(ro[..., None], 3, 2), 80)
# deck: same stone cut into 2x2 tiles with fine joints
yy, xx = np.mgrid[:N, :N]
rgb2, ro2 = stone(30, .28)
tint = np.array([[1.0, .90], [.93, 1.05]])[(yy * 2 // N), (xx * 2 // N)]
d = np.minimum(np.minimum(xx % (N // 2), N // 2 - xx % (N // 2)), np.minimum(yy % (N // 2), N // 2 - yy % (N // 2)))
j = np.clip((d - 1.0) / 1.2, 0, 1)
for a in range(2):
    for b in range(2):
        s = (slice(a * 512, a * 512 + 512), slice(b * 512, b * 512 + 512))
        rgb2[s] = np.rot90(rgb2[s], a + 2 * b); ro2[s] = np.rot90(ro2[s], a + 2 * b)
rgb2 = rgb2 * tint[..., None] * (.35 + .65 * j[..., None])
save('deck.webp', rgb2); save('deck_r.webp', np.repeat((ro2 * j + .9 * (1 - j))[..., None], 3, 2), 80)
# marble
rgb, ro = stone(50, -.30, .16)
save('marble.webp', rgb)
# brushed metal: long streaks (roughness + faint normal)
st = spec(N, N, .55, 2, 500, ax=14, ay=1, seed=70)
bl = spec(N, N, 1.6, 1, 40, seed=71)
save('brushed_r.webp', np.repeat((.5 + .075 * st + .05 * bl)[..., None], 3, 2), 80)
save('brushed_n.webp', normal(st, .035), 85)
# pearl paint: barely visible orange peel and smudges
pe = spec(512, 512, .9, 20, 200, seed=75)
save('pearl_r.webp', np.repeat((.5 + .06 * spec(512, 512, 1.7, 1, 60, seed=76))[..., None], 3, 2), 75)
# leather: cellular pebbles plus creases
p = rng.random((1500, 2)) * 512
g = np.concatenate([p + np.array(o) * 512 for o in [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]])
from scipy.spatial import cKDTree
y, x = np.mgrid[:512, :512]
dd, _ = cKDTree(g).query(np.stack([y.ravel(), x.ravel()], 1), k=2)
cell = np.clip((dd[:, 1] - dd[:, 0]).reshape(512, 512) / 5, 0, 1) ** .6
save('leather_n.webp', normal(nd.gaussian_filter(cell, .8, mode='wrap') + .12 * spec(512, 512, 1.6, 2, 60, seed=77), .55), 88)
# twill weave for uniform and carpet
u = (x + y) % 16 / 16; v = (y % 8) / 8
tw = np.sin(np.pi * u) * .7 + .3 * np.sin(np.pi * v) + .12 * spec(512, 512, .4, 30, 250, seed=78)
save('weave_n.webp', normal(tw, .75), 88)
# walnut
gx = spec(N, N, 1.2, 1, 300, ax=1, ay=14, seed=80)
ring = np.sin((yy / N * 2 * np.pi * 9) + spec(N, N, 2, 1, 12, ax=3, ay=1, seed=81) * 2.2)
L = .60 + .10 * ring + .11 * gx
save('wood.webp', np.stack([L * 1.06, L, L * .92], 2))


# --------------------------------------------------------------- clouds
W, H = 4096, 2048
lon = (np.arange(W) + .5) / W * 2 * np.pi
lat = (.5 - (np.arange(H) + .5) / H) * np.pi
P = np.stack([np.cos(lat)[:, None] * np.cos(lon), np.cos(lat)[:, None] * np.sin(lon), np.broadcast_to(np.sin(lat)[:, None], (H, W))], 2).astype('f4')
VOL = {}


def vol(seed):
    if seed not in VOL:
        VOL[seed] = np.random.default_rng(seed).random((64, 64, 64)).astype('f4')
    return VOL[seed]


def noise(p, seed):
    q = np.moveaxis(p, 2, 0)
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    v = vol(seed)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
                r = r + w * v[(i[0] + a) & 63, (i[1] + b) & 63, (i[2] + c) & 63]
    return r


def fbm(p, f0, oct, seed, gain=.5, ridged=False):
    s = a = 0
    amp = 1
    for o in range(oct):
        n = noise(p * f0 * 2.03 ** o + 11.3 * o, seed + o % 3)
        if ridged:
            n = 1 - np.abs(2 * n - 1)
        s = s + amp * n; a += amp; amp *= gain
    return s / a


# weather: curl-like warp of latitude-stretched noise
P2 = P * np.array([1, 1, 1.7], 'f4')
wv = np.stack([fbm(P, 3.1, 4, 5 + i * 3) - .5 for i in range(3)], 2)
q = P2 + wv * .85
wv2 = np.stack([fbm(q, 9, 4, 20 + i * 3) - .5 for i in range(3)], 2)
q = q + wv2 * .22
big = fbm(q, 2.6, 5, 31, .55)
fine = fbm(q, 13, 6, 40, .58)
rid = fbm(q + wv2 * .1, 7, 6, 50, .55, True)
cov = .50 + .05 * np.cos(lat * 6)[:, None] - .05 * np.exp(-(np.abs(lat[:, None]) - .42) ** 2 / .02)
c = big * .62 + fine * .26 + (rid - .5) * .30
c = np.clip((c - (1 - cov) * .905) / .16, 0, 1)
c = c ** 1.25 * (.55 + .75 * np.clip(fine * 1.5 - .2, 0, 1))
Image.fromarray(u8(c)).save(os.path.join(OUT, 'clouds.webp'), quality=82, method=6)
print({f: os.path.getsize(os.path.join(OUT, f)) // 1024 for f in sorted(os.listdir(OUT))})
