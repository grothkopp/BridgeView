"""Small numpy mesh kit for the Agentic Excellence.

Every generator returns plain arrays with metric chart UVs, so one set of UVs
serves tiling materials (uv0) and, after packing, the lightmap (uv1).
Units are metres, Z is up, +Y points to the bow.
"""
import math
import numpy as np
from mathutils import Vector, geometry

TAU = math.tau


def A(x):
    return np.asarray(x, dtype=np.float64)


class Mesh:
    """Triangle/quad soup. F is (k,4) with -1 in the last slot for triangles."""
    strip = 0                 # 1: closed sweep, so light strips know their centre line

    def __init__(self, V, F, UV, C):
        self.V = A(V).reshape(-1, 3)
        self.F = np.asarray(F, dtype=np.int64).reshape(-1, 4)
        self.UV = A(UV).reshape(-1, 4, 2)
        self.C = np.asarray(C, dtype=np.int64).reshape(-1)

    def copy(self):
        m = Mesh(self.V.copy(), self.F.copy(), self.UV.copy(), self.C.copy())
        m.strip = self.strip
        return m

    def flip(self):
        F, UV = self.F.copy(), self.UV.copy()
        q = F[:, 3] >= 0
        F[q], UV[q] = F[q][:, ::-1], UV[q][:, ::-1]
        F[~q, :3], UV[~q, :3] = F[~q][:, 2::-1], UV[~q][:, 2::-1]
        m = Mesh(self.V, F, UV, self.C)
        m.strip = self.strip
        return m

    def normals(self):
        a, b, c = (self.V[self.F[:, i]] for i in range(3))
        return np.cross(b - a, c - a)

    def orient_out(self):
        """Make a closed solid face outwards (positive signed volume)."""
        o = self.V.mean(0)
        a = self.V[self.F[:, 0]] - o
        vol = (a * self.normals()).sum()
        return self.flip() if vol < 0 else self

    def orient_to(self, p):
        """Make an open sheet face the point p."""
        a = self.V[self.F[:, :3]].mean(1)
        s = (self.normals() * (A(p) - a)).sum()
        return self.flip() if s < 0 else self

    def move(self, x=0, y=0, z=0):
        m = self.copy()
        m.V += (x, y, z)
        return m

    def rot(self, axis, deg, o=(0, 0, 0)):
        t = math.radians(deg)
        c, s = math.cos(t), math.sin(t)
        R = {'x': [[1, 0, 0], [0, c, -s], [0, s, c]],
             'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]],
             'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]
        m = self.copy()
        m.V = (m.V - A(o)) @ A(R).T + A(o)
        return m

    def scale(self, s):
        m = self.copy()
        m.V = m.V * A(s)
        if np.prod(np.broadcast_to(A(s), 3)) < 0:
            m = m.flip()
        return m


def cap_agrees(body, cap):
    """False if the cap's faces wind against the solid it closes, None if they do not touch."""
    k = len(body.F)
    q = body.F[:, 3] >= 0
    E = np.concatenate([body.F[:, :2], body.F[:, 1:3], body.F[q][:, 2:4], body.F[q][:, [3, 0]], body.F[~q][:, [2, 0]]])
    for f in cap.F[:4]:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            pa, pb = cap.V[f[a]], cap.V[f[b]]
            if np.abs(pa - pb).max() < 1e-5:
                continue
            A_ = np.abs(body.V - pa).max(1) < 1e-6
            B_ = np.abs(body.V - pb).max(1) < 1e-6
            if (A_[E[:, 1]] & B_[E[:, 0]]).any():
                return True
            if (A_[E[:, 0]] & B_[E[:, 1]]).any():
                return False
    return None


def join(ms):
    if len(ms) > 1 and any(getattr(m, 'is_cap', 0) for m in ms[1:]):
        ms = [ms[0]] + [m.flip() if getattr(m, 'is_cap', 0) and cap_agrees(ms[0], m) is False else m for m in ms[1:]]
    V, F, UV, C = [], [], [], []
    nv = nc = 0
    for m in ms:
        f = m.F.copy()
        f[f >= 0] += nv
        V.append(m.V); F.append(f); UV.append(m.UV); C.append(m.C + nc)
        nv += len(m.V); nc += int(m.C.max()) + 1 if len(m.C) else 0
    return Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(UV), np.concatenate(C))


def mirror_x(m):
    return m.scale((-1, 1, 1))


# ---------------------------------------------------------------- 2D outlines
def rounded(pts, r, seg=6, closed=True):
    """Round polygon corners. r is a number or one radius per point."""
    pts = [A(p) for p in pts]
    n = len(pts)
    rs = [r] * n if np.isscalar(r) else list(r)
    out = []
    for i, p in enumerate(pts):
        if not closed and i in (0, n - 1) or rs[i] <= 0:
            out.append(p); continue
        a, b = pts[i - 1], pts[(i + 1) % n]
        u, v = a - p, b - p
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-9 or lv < 1e-9:
            out.append(p); continue
        u, v = u / lu, v / lv
        ang = math.acos(max(-1, min(1, float(u @ v))))
        if ang > math.pi - 1e-3:
            out.append(p); continue
        t = min(rs[i] / math.tan(ang / 2), lu * .499, lv * .499)
        rr = t * math.tan(ang / 2)
        w = u + v
        c = p + w / np.linalg.norm(w) * (rr / math.sin(ang / 2))
        s, e = p + u * t - c, p + v * t - c
        sw = math.pi - ang
        k = max(1, int(math.ceil(seg * sw / (math.pi / 2))))
        for j in range(k + 1):
            f = j / k
            q = (math.sin((1 - f) * sw) * s + math.sin(f * sw) * e) / math.sin(sw) if sw > 1e-4 else s
            out.append(c + q)
    return A(out)


def rrect(w, h, r, cx=0, cy=0, seg=8):
    x, y = w / 2, h / 2
    return rounded([(cx - x, cy - y), (cx + x, cy - y), (cx + x, cy + y), (cx - x, cy + y)], r, seg)


def arch(w, h, r, cx=0, base=0, rb=0.0, seg=10):
    x = w / 2
    return rounded([(cx - x, base), (cx + x, base), (cx + x, base + h), (cx - x, base + h)],
                   [rb, rb, r, r], seg)


def ellipse(rx, ry, cx=0, cy=0, n=48):
    t = np.linspace(0, TAU, n, endpoint=False)
    return np.stack([cx + rx * np.cos(t), cy + ry * np.sin(t)], 1)


def resample(P, step, closed=False):
    """Insert points so no segment is longer than step; keeps the corners."""
    P = A(P)
    Q = np.vstack([P, P[:1]]) if closed else P
    out = []
    for a, b in zip(Q[:-1], Q[1:]):
        k = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        out += [a + (b - a) * j / k for j in range(k)]
    if not closed:
        out.append(Q[-1])
    return A(out)


def spline(pts, step=.12, closed=False):
    """Centripetal-ish Catmull-Rom through the points."""
    P = A(pts)
    n = len(P)
    out = []
    rng = range(n if closed else n - 1)
    for i in rng:
        p0 = P[(i - 1) % n] if closed or i > 0 else 2 * P[0] - P[1]
        p1, p2 = P[i], P[(i + 1) % n]
        p3 = P[(i + 2) % n] if closed or i < n - 2 else 2 * P[-1] - P[-2]
        k = max(2, int(math.ceil(np.linalg.norm(p2 - p1) / step)))
        for j in range(k):
            t = j / k
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                             + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(P[-1])
    return A(out)


def arc(cx, cy, r, a0, a1, step=.12):
    """Plan arc, angle measured from +Y towards +X, in degrees."""
    k = max(2, int(math.ceil(abs(math.radians(a1 - a0)) * r / step)))
    t = np.radians(np.linspace(a0, a1, k + 1))
    return np.stack([cx + r * np.sin(t), cy + r * np.cos(t)], 1)


def inside(P, poly):
    x, y = P[:, 0], P[:, 1]
    r = np.zeros(len(P), bool)
    a = poly
    b = np.roll(poly, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        c = (y0 > y) != (y1 > y)
        with np.errstate(divide='ignore', invalid='ignore'):
            r ^= c & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-30) + x0)
    return r


# ------------------------------------------------------------------- surfaces
def grid(P, closed_u=False, closed_v=False, maxlen=5.0):
    """Surface from an (n,m,3) lattice; charts are cut every maxlen along u."""
    P = A(P)
    n, m = P.shape[:2]
    Pu = np.concatenate([P, P[:1]], 0) if closed_u else P
    Pv = np.concatenate([Pu, Pu[:, :1]], 1) if closed_v else Pu
    N, M = Pv.shape[:2]
    du = np.linalg.norm(np.diff(Pv, axis=0), axis=2).max(1)
    dv = np.linalg.norm(np.diff(Pv, axis=1), axis=2).max(0)
    U = np.concatenate([[0], np.cumsum(du)])
    W = np.concatenate([[0], np.cumsum(dv)])
    i, j = np.meshgrid(np.arange(N - 1), np.arange(M - 1), indexing='ij')
    i, j = i.ravel(), j.ravel()
    idx = lambda a, b: (a % n) * m + (b % m)
    F = np.stack([idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)], 1)
    UV = np.stack([np.stack([U[a], W[b]], 1) for a, b in
                   ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))], 1)
    cu = (U[:-1] / maxlen).astype(int)[i]
    cv = (W[:-1] / maxlen).astype(int)[j]
    C = cu * (cv.max() + 1) + cv
    V = P.reshape(-1, 3)
    ar = np.linalg.norm(np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]), axis=1)
    ok = ar > 1e-10
    return Mesh(V, F[ok], UV[ok], C[ok])


def lathe(prof, c=(0, 0), a0=0, a1=360, step=.15, maxlen=5.0):
    """Revolve (r,z) points around the vertical axis at c."""
    prof = A(prof)
    full = abs(a1 - a0) >= 359.99
    R = prof[:, 0].max()
    k = max(12 if full else 2, int(math.ceil(math.radians(abs(a1 - a0)) * R / step)))
    t = np.radians(np.linspace(a0, a1, k + 1))
    if full:
        t = t[:-1]
    P = np.stack([c[0] + np.outer(np.sin(t), prof[:, 0]),
                  c[1] + np.outer(np.cos(t), prof[:, 0]),
                  np.broadcast_to(prof[:, 1], (len(t), len(prof)))], 2)
    return grid(P, closed_u=full, maxlen=maxlen)


def frames(path, closed, up):
    d = np.roll(path, -1, 0) - np.roll(path, 1, 0)
    if not closed:
        d[0], d[-1] = path[1] - path[0], path[-1] - path[-2]
    T = d / np.linalg.norm(d, axis=1, keepdims=True)
    up = np.broadcast_to(A(up), T.shape)
    S = np.cross(T, up)
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    return T, S, np.cross(S, T)


def sweep(prof, path, up=(0, 0, 1), closed=False, solid=True, normals=None, maxlen=4.0):
    """Sweep a 2D profile (a: sideways, b: up). solid closes profile and ends."""
    path, prof = A(path), A(prof)
    T, S, B = frames(path, closed, up if normals is None else normals)
    # widen at corners so the profile keeps its width (mitre)
    P = path[:, None] + S[:, None] * prof[None, :, :1] + B[:, None] * prof[None, :, 1:]
    m = grid(P, closed_u=closed, closed_v=solid, maxlen=maxlen)
    if solid and not closed:
        caps = []
        for ring in (P[0], P[-1]):
            caps.append(fan(ring))
        m = join([m] + caps)
    m = m.orient_out() if solid else m
    m.strip = 1 if solid else 0
    return m


def fan(ring):
    """Flat cap for a (possibly concave) planar ring."""
    ring = A(ring)
    o = ring.mean(0)
    n = np.zeros(3)
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        n += np.cross(a - o, b - o)
    n /= np.linalg.norm(n) + 1e-12
    e = ring[1] - ring[0]
    e = e - n * (e @ n)
    e /= np.linalg.norm(e) + 1e-12
    f = np.cross(n, e)
    uv = np.stack([(ring - o) @ e, (ring - o) @ f], 1)
    tris = geometry.tessellate_polygon([[Vector((*p, 0)) for p in uv]])
    F = A([[*t, -1] for t in tris]).astype(int)
    if not len(F):
        return Mesh(np.zeros((0, 3)), np.zeros((0, 4)), np.zeros((0, 4, 2)), [])
    m = Mesh(ring, F, uv[np.where(F < 0, F[:, :1], F)], np.zeros(len(F)))
    nn = m.normals()
    bad = (nn @ n) < 0
    m.F[bad, :3], m.UV[bad, :3] = m.F[bad][:, 2::-1], m.UV[bad][:, 2::-1]
    m = m
    m.is_cap = True
    return m


def plate(outer, holes=(), fmap=None, cell=.25, depth=0.0, chart=4.0):
    """Sheet with holes. fmap(uv, d) -> xyz bends it; depth adds hole reveals."""
    fmap = fmap or (lambda q, d: np.stack([q[:, 0], q[:, 1], np.full(len(q), d)], 1))
    loops = [resample(outer, cell, True)] + [resample(h, cell, True) for h in holes]
    pts, edges = [], []
    for L in loops:
        k = len(pts)
        pts += [tuple(p) for p in L]
        edges += [(k + i, k + (i + 1) % len(L)) for i in range(len(L))]
    lo, hi = loops[0].min(0), loops[0].max(0)
    gx = np.arange(lo[0] + cell / 2, hi[0], cell)
    gy = np.arange(lo[1] + cell / 2, hi[1], cell)
    G = np.stack(np.meshgrid(gx, gy, indexing='ij'), 2).reshape(-1, 2)
    if len(G):
        keep = inside(G, loops[0])
        for h in loops[1:]:
            keep &= ~inside(G, h)
        allp = A(pts)
        G = G[keep]
        if len(G):
            d = np.min(np.linalg.norm(G[:, None] - allp[None], axis=2), 1) if len(G) * len(allp) < 4e7 \
                else np.concatenate([np.min(np.linalg.norm(g[:, None] - allp[None], axis=2), 1)
                                     for g in np.array_split(G, 1 + len(G) * len(allp) // 20000000)])
            pts += [tuple(p) for p in G[d > cell * .35]]
    # cut the sheet along the lightmap chart lines, so that no triangle straddles two charts
    for ax in (0, 1):
        for v0 in np.arange(lo[ax] + chart, hi[ax] - 1e-6, chart):
            t = np.linspace(lo[1 - ax] - .01, hi[1 - ax] + .01, max(3, int((hi[1 - ax] - lo[1 - ax]) / cell) + 1))
            k = len(pts)
            pts += [(v0, x) if ax == 0 else (x, v0) for x in t]
            edges += [(k + i, k + i + 1) for i in range(len(t) - 1)]
    v, _, f, *_ = geometry.delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-6)
    v = A([tuple(p) for p in v])
    f = np.asarray([t for t in f if len(t) == 3], dtype=int)
    c = v[f].mean(1)
    keep = inside(c, loops[0])
    for h in loops[1:]:
        keep &= ~inside(c, h)
    f, c = f[keep], c[keep]
    F = np.concatenate([f, np.full((len(f), 1), -1)], 1)
    ch = ((c - lo) / chart).astype(int)
    C = ch[:, 0] * (ch[:, 1].max() + 1) + ch[:, 1]
    V = fmap(v, 0.0)
    m = Mesh(V, F, v[np.where(F < 0, F[:, :1], F)], C)
    out = [m]
    if depth:
        for L in loops[1:]:
            out.append(grid(np.stack([fmap(L, 0.0), fmap(L, -depth)], 1), closed_u=True))
    return join(out)


def outline_on(fmap, loop, d=0.0, step=.08, eps=1e-3):
    """Lift a 2D loop to the bent sheet; returns path and surface normals."""
    L = resample(loop, step, True)
    P = fmap(L, d)
    N = fmap(L, d + eps) - P
    return P, N / np.linalg.norm(N, axis=1, keepdims=True)


def offset(loop, d):
    """Grow (d>0) a closed loop outwards."""
    L = A(loop)
    a, b = np.roll(L, 1, 0), np.roll(L, -1, 0)
    t = b - a
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    n = np.stack([t[:, 1], -t[:, 0]], 1)
    area = (L[:, 0] * b[:, 1] - b[:, 0] * L[:, 1]).sum()
    return L + n * d * (1 if area > 0 else -1)


def autochart(V, faces):
    """Charts by dominant axis for polygon soups such as bevelled boxes."""
    V = A(V)
    F, UV, C = [], [], []
    for f in faces:
        p = V[list(f)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        ax = int(np.argmax(np.abs(n)))
        key = ax * 2 + (n[ax] > 0)
        uv = np.delete(p, ax, 1)
        f, uv = list(f), list(uv)
        while len(f) < 4:
            f.append(-1); uv.append(uv[0])
        F.append(f); UV.append(uv); C.append(key)
    C = np.asarray(C)
    _, C = np.unique(C, return_inverse=True)
    return Mesh(V, F, UV, C)


def rbox(sx, sy, sz, r=.02, seg=3, at=(0, 0, 0)):
    """Box with rounded edges, centred in x/y, standing on z=0."""
    r = min(r, sx / 2.01, sy / 2.01, sz / 2.01)
    k = seg + 1
    t = np.tan(np.linspace(-1, 1, 2 * seg + 1) * math.pi / 4)
    # cube-sphere lattice pushed out to the box corners
    q = np.concatenate([t[:k], t[k - 1:]])
    core = A([sx / 2 - r, sy / 2 - r, sz / 2 - r])
    sg = np.concatenate([-np.ones(k), np.ones(k)])
    ms = []
    for ax in range(3):
        for s in (-1, 1):
            u, v = np.meshgrid(q, q, indexing='ij')
            su, sv = np.meshgrid(sg, sg, indexing='ij')
            d = np.zeros((2 * k, 2 * k, 3))
            c = np.zeros_like(d)
            a, b = [i for i in range(3) if i != ax]
            d[..., ax], d[..., a], d[..., b] = s, u, v
            c[..., ax], c[..., a], c[..., b] = s, su, sv
            d /= np.linalg.norm(d, axis=2, keepdims=True)
            ms.append(grid(c * core + d * r))
    m = weld(join([x.orient_to(x.V.mean(0) * 100) for x in ms]))
    m.V += A(at) + (0, 0, sz / 2)
    return m


def weld(m, eps=1e-5):
    _, i, inv = np.unique(np.round(m.V / eps).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    F = np.where(m.F < 0, -1, inv[np.where(m.F < 0, 0, m.F)])
    return Mesh(m.V[i], F, m.UV, m.C)


def tube(path, r, n=10, closed=False, up=(0, 0, 1)):
    t = np.linspace(0, TAU, n, endpoint=False)
    return sweep(np.stack([r * np.cos(t), r * np.sin(t)], 1), path, up=up, closed=closed)


def cyl(r, h, at=(0, 0, 0), b=.01, n=None):
    """Upright cylinder with bevelled rims."""
    b = min(b, r * .45, h * .45)
    pr = rounded([(0, 0), (r, 0), (r, h), (0, h)], [0, b, b, 0], 3, closed=False)
    return lathe(pr, step=TAU * r / (n or max(16, int(r * 90)))).orient_out().move(*at)


def loft(rings, cap=True, closed_v=True):
    """Skin through equal-length rings of 3D points."""
    m = grid(A(rings), closed_v=closed_v)
    if cap:
        m = join([m, fan(rings[0]), fan(rings[-1])])
    return m.orient_out()


def ring_xy(cx, cy, z, rx, ry, n=20, p=2.0, tilt=0.0):
    """Superellipse ring; tilt drops the front."""
    t = np.linspace(0, TAU, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    x = rx * np.sign(c) * np.abs(c) ** (2 / p)
    y = ry * np.sign(s) * np.abs(s) ** (2 / p)
    return np.stack([cx + x, cy + y, z + tilt * y], 1)


# --------------------------------------------------------------------- layout
def pack(sizes, pad):
    """Skyline-pack boxes into the unit square. pad: number or one per box.
    Returns scale, positions, swap."""
    s = A(sizes)
    pad = np.broadcast_to(A(pad), len(s))
    swap = s[:, 1] > s[:, 0]
    s = np.where(swap[:, None], s[:, ::-1], s)
    area = s.prod(1).sum()

    def attempt(k):
        W = s * k + pad[:, None]
        if W.max() > 1:
            return None
        order = np.lexsort((-W[:, 0], -W[:, 1]))
        pos = np.zeros_like(s)
        sky = [[0.0, 0.0, 1.0]]                  # x, height, width
        for i in order:
            w, h = W[i]
            best = None
            for a in range(len(sky)):
                x = sky[a][0]
                if x + w > 1 + 1e-12:
                    break
                y, b, left = 0.0, a, w
                while left > 1e-12:
                    y = max(y, sky[b][1])
                    if best and y >= best[0]:
                        break
                    left -= sky[b][2]; b += 1
                else:
                    best = (y, a, x)
            if best is None or best[0] + h > 1:
                return None
            y, a, x = best
            pos[i] = x, y
            end = x + w
            new = [x, y + h, w]
            b = a
            while b < len(sky) and sky[b][0] + sky[b][2] <= end + 1e-12:
                b += 1
            tail = []
            if b < len(sky) and sky[b][0] < end:
                tail = [[end, sky[b][1], sky[b][0] + sky[b][2] - end]]; b += 1
            sky[a:b] = [new] + tail
            if a and abs(sky[a - 1][1] - sky[a][1]) < 1e-12:
                sky[a - 1][2] += sky[a][2]; del sky[a]
        return pos
    lo, hi, best = 0.0, min(1.0 / max(1e-6, s[:, 0].max()), (1 / max(area, 1e-9)) ** .5), None
    for _ in range(11):
        mid = (lo + hi) / 2
        p = attempt(mid)
        if p is None:
            hi = mid
        else:
            lo, best = mid, p
    return lo, best, swap
