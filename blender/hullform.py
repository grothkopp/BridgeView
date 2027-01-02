"""The outer shape of the ship as one implicit surface, in ship coordinates.

x starboard, y bow, z up, metres; the floor of the main deck is z = 0. The rooms sit
at their real places inside: the bridge in the bow pod, the hangar amidships, and the
observation deck on the spine (reached by the lift). Only numpy, so that the mesh
builder (Blender) and the livery painter share it.
"""
import numpy as np


def ease(x, xp, fp):
    """Smooth curve through stations (Hermite with limited slopes, no overshoot)."""
    xp, fp = np.asarray(xp, float), np.asarray(fp, float)
    if xp[0] > xp[-1]:
        xp, fp = xp[::-1], fp[::-1]
    s = np.diff(fp) / np.diff(xp)
    m = np.r_[s[0], np.where(s[1:] * s[:-1] > 0, 2 * s[1:] * s[:-1] / (s[1:] + s[:-1] + 1e-12), 0), s[-1]]
    x = np.clip(x, xp[0], xp[-1])
    i = np.clip(np.searchsorted(xp, x) - 1, 0, len(xp) - 2)
    h = xp[i + 1] - xp[i]
    t = (x - xp[i]) / h
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * fp[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i]
            + (-2 * t ** 3 + 3 * t ** 2) * fp[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1])


BOW, STERN = 13.0, -97.0
POD = (0.0, -2.0, 1.9)                       # centre of the bridge pod
POD_R = (8.9, 12.2, 5.5)
DECK = (0.0, -24.0, 7.9)                     # centre of the observation deck, floor height
DOME = (6.7, 10.2)                           # half width and half length of its glass
NAC = (11.6, 3.4)                            # engine axis
NAC_END = -101.0


def body(x, y, z):
    Y = np.array([12, -4, -20, -36, -50, -66, -82, -97.])
    w = ease(y, Y, [10.2, 10.8, 13.8, 16.4, 16.8, 15.8, 12.6, 9.5])
    zl = ease(y, Y, [-1.1, .7, 3.5, 6.2, 7.4, 7.3, 5.9, 4.4])
    zt = ease(y, Y, [4.6, 6.2, 8.2, 9.3, 9.6, 9.3, 8.4, 6.6])
    zb = ease(y, Y, [-4.6, -4.7, -4.9, -4.9, -4.6, -3.8, -2.6, -1.4])
    e = ease(y, Y, [2, 1.9, 1.6, 1.45, 1.4, 1.45, 1.7, 1.9])
    n2 = 1 - np.where(y > -4, ((y + 4) / (BOW + 4)) ** 2, 0) - np.where(y < -84, (np.minimum(y + 84, 0) / (STERN + 84)) ** 4, 0)
    u = np.abs(x) / w
    up = z - zl
    top = u ** 2 + (np.maximum(up, 0) / (zt - zl)) ** e
    low = u ** 2 + (np.maximum(-up, 0) / (zl - zb)) ** 3
    return np.where(up > 0, top, low) - n2


def pod(x, y, z):
    a = (x / POD_R[0]) ** 2 + (z - POD[2]) ** 2 / np.where(z > POD[2], POD_R[2], 4.) ** 2
    b = (y - POD[1]) / np.where(y > POD[1], POD_R[1], 15)
    return a + b * b - 1


def spine(x, y, z):
    """Raised back from behind the pod to the root of the fin."""
    zt = ease(y, [-6, -16, -24, -38, -56, -80, -97], [6.6, 8.3, 8.95, 9.9, 10.3, 9.6, 7.4])
    w = ease(y, [-6, -16, -24, -38, -56, -80, -97], [7, 9.3, 10.4, 7.6, 5.4, 5.2, 4.6])
    n = np.where(y > -9, ((y + 9) / 8.) ** 2, 0) + np.where(y < -88, ((y + 88) / 8.) ** 2, 0)
    return (x / w) ** 2 + np.abs((z - 4) / np.where(z > 4, zt - 4, 6)) ** 2.6 + n - 1


# wing: front and rear edge, height and half thickness along the span
WX = [10, 15.5, 19, 24, 31, 40, 48, 54, 57.6, 59.2]
LE = [-30, -41, -49, -57, -65.5, -74, -81.5, -89.0, -97.0, -104.5]
TE = [-95, -92.5, -90.5, -88.8, -88.4, -91, -95.2, -99.8, -103.2, -105.6]
ZC = [7.6, 7.5, 7.2, 6.5, 5.5, 5.0, 5.9, 8.8, 13.0, 17.6]
TH = [2.1, 2.0, 1.85, 1.6, 1.2, .88, .66, .46, .30, .14]
BLUNT = .07                                  # the wing's rear edge keeps some thickness
WING_X = 24.0                                # from here outwards the wing is lofted


def foil(u, k=0.0):
    """Squared half thickness over the chord, negative outside of it; k blunts the rear."""
    v = np.clip(u, 0, 1)
    p = 5.2 * v * (1 - v) ** 1.25 * (1 - .25 * v) + k * v ** 2 * (1 - v ** 12)
    return p + np.where(u < 0, 5.2 * u, 0) - np.where(u > 1, (u - 1) * 3, 0) + .004 * (1 - v)


def wing_at(x):
    d = .05
    s = (ease(x + d, WX, ZC) - ease(x - d, WX, ZC)) / (2 * d)
    return ease(x, WX, LE), ease(x, WX, TE), ease(x, WX, ZC), ease(x, WX, TH) * np.sqrt(1 + s * s)


def wing(x, y, z):
    a = np.abs(x)
    le, te, zc, th = wing_at(a)
    out = np.maximum(a - WX[-1], 0) * 4 + np.maximum(WX[0] - a, 0) * .6
    return ((z - zc) / th) ** 2 - foil((le - y) / (le - te), BLUNT) + out


# fin: front and rear edge and half thickness by height
FZ = [7, 9, 12, 16, 21, 26, 30, 32.4, 33.6]
FL = [-33, -41, -51, -59.5, -67.5, -75.5, -83.5, -90.5, -97.5]
FT = [-91, -90, -88, -85.6, -84.6, -86.4, -90.2, -94.4, -98.6]
FH = [2.3, 1.9, 1.5, 1.2, .9, .62, .40, .25, .12]
FIN_Z = 15.0


def fin_at(z):
    return ease(z, FZ, FL), ease(z, FZ, FT), ease(z, FZ, FH)


def fin(x, y, z):
    le, te, h = fin_at(z)
    out = np.maximum(z - FZ[-1], 0) * 4 + np.maximum(FZ[0] - z, 0) * .6
    return (x / h) ** 2 - foil((le - y) / (le - te), .55) + out


def nacelle(x, y, z):
    r = ease(y, [-62, -70, -80, -92, -101], [2.2, 3.1, 3.75, 3.6, 3.15])
    n = np.where(y > -76, ((y + 76) / 15.) ** 2, 0) + np.where(y < NAC_END + .6, (NAC_END + .6 - y) * 2, 0)
    return (((np.abs(x) - NAC[0]) / r) ** 2 + ((z - NAC[1]) / r) ** 2) + n - 1


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


PRIMS = [(body, 0), (pod, .9), (spine, 2.2), (wing, 4.2), (nacelle, 2.6), (fin, 2.6)]


def _dist(f, x, y, z):
    """Value over slope. The slope is taken over half a metre, so that it has no jumps at creases."""
    e = .5
    g = np.sqrt(sum((f(x + a, y + b, z + c) - f(x - a, y - b, z - c)) ** 2 for a, b, c in ((e, 0, 0), (0, e, 0), (0, 0, e)))) / (2 * e)
    return f(x, y, z) / np.maximum(g, .02)


def F(P):
    """Signed distance, good near the surface, negative inside."""
    P = np.asarray(P, float)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    d = None
    for f, k in PRIMS:
        v = np.clip(_dist(f, x, y, z), -8, 12)
        d = v if d is None else smin(d, v, k)
    return d


def normal(P, e=.1):
    P = np.asarray(P, float)
    n = np.stack([F(P + d) - F(P - d) for d in np.eye(3) * e], -1)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def settle(P, it=4):
    """Pull points onto the surface."""
    P = np.array(P, float)
    for _ in range(it):
        P -= normal(P, .2) * .85 * np.clip(F(P), -.3, .3)[..., None]
    return P


def ray(O, D, tmax, step=.25, out=False):
    """First crossing along O + t D: entering the hull, or leaving it with out=True."""
    O, D = np.broadcast_arrays(np.asarray(O, float), np.asarray(D, float))
    t = np.zeros(O.shape[:-1])
    live = np.ones(t.shape, bool)
    sg = -1 if out else 1
    for _ in range(int(tmax / step) + 1):
        live &= sg * F(O + D * t[..., None]) > 0
        if not live.any():
            break
        t = np.where(live, t + step, t)
    a, b = t - step, t
    for _ in range(14):
        m = (a + b) / 2
        s = sg * F(O + D * m[..., None]) > 0
        a, b = np.where(s, m, a), np.where(s, b, m)
    P = O + D * ((a + b) / 2)[..., None]
    P[live] = np.nan
    return P


def top(q):
    q = np.asarray(q, float)
    return ray(np.stack([q[..., 0], q[..., 1], np.full(q.shape[:-1], 15.)], -1), [0, 0, -1.], 25)


def side(q, s=1):
    """(y, z) on the flank, s = 1 starboard, -1 port."""
    q = np.asarray(q, float)
    return ray(np.stack([np.where(q[..., 0] > -20, .6, 7.) * s, q[..., 0], q[..., 1]], -1), [s, 0, 0.], 25, out=True)


def around(q):
    """(azimuth in degrees from the bow, height) on the bridge pod."""
    q = np.asarray(q, float)
    a = np.radians(q[..., 0])
    o = np.stack([np.zeros_like(a), np.full_like(a, POD[1]), q[..., 1]], -1)
    return ray(o, np.stack([np.sin(a), np.cos(a), np.zeros_like(a)], -1), 30, out=True)


def edge(n=420):
    """The sharp line all around: chin, shoulder, leading edge of the wing (starboard half)."""
    x, out = np.r_[np.linspace(0, 15.5, 120, endpoint=False) ** 1.0], []
    # fuselage: the widest point of every frame, from the body formula
    y = -4 + (BOW + 4) * np.cos(np.linspace(0, np.pi / 2, 70))
    y = np.r_[y, np.linspace(-4, -38, 80)[1:]]
    Y = np.array([12, -4, -20, -36, -50, -66, -82, -97.])
    w = ease(y, Y, [10.2, 10.8, 13.8, 16.4, 16.8, 15.8, 12.6, 9.5])
    zl = ease(y, Y, [-1.1, .7, 3.5, 6.2, 7.4, 7.3, 5.9, 4.4])
    n2 = 1 - np.where(y > -4, ((y + 4) / (BOW + 4)) ** 2, 0)
    A = np.stack([w * np.sqrt(np.maximum(n2, 0)), y, zl], 1)
    xs = np.linspace(20.5, WX[-1] - .05, 200)
    le, _, zc, _ = wing_at(xs)
    B = np.stack([xs, le, zc], 1)
    # between them a soft curve
    p0, p1, t0, t1 = A[-1], B[0], A[-1] - A[-6], B[6] - B[0]
    L = np.linalg.norm(p1 - p0)
    t0, t1 = t0 / np.linalg.norm(t0) * L, t1 / np.linalg.norm(t1) * L
    t = np.linspace(0, 1, 26)[1:-1, None]
    C = (2 * t ** 3 - 3 * t ** 2 + 1) * p0 + (t ** 3 - 2 * t ** 2 + t) * t0 + (-2 * t ** 3 + 3 * t ** 2) * p1 + (t ** 3 - t ** 2) * t1
    P = np.concatenate([A, C, B])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, P[:, i]) for i in range(3)], 1)


# ------------------------------------------------------------------ openings
def rounded_poly(P, r, n=8):
    P = np.asarray(P, float)
    r = np.broadcast_to(r, len(P))
    out = []
    for i, p in enumerate(P):
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        ang = np.arccos(np.clip(a @ b / la / lb, -1, 1)) / 2
        d = min(r[i] / np.tan(ang), la * .48, lb * .48)
        p0, p1 = p + a / la * d, p + b / lb * d
        for t in np.linspace(0, 1, n):                       # quadratic corner, close to an arc
            out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * p + t * t * p1)
    return np.array(out)


def ell(cx, cy, a, b, deg=0, n=72, p=2.0):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    q = np.stack([a * np.sign(c) * np.abs(c) ** (2 / p), b * np.sign(s) * np.abs(s) ** (2 / p)], 1)
    g = np.radians(deg)
    return q @ np.array([[np.cos(g), np.sin(g)], [-np.sin(g), np.cos(g)]]) + (cx, cy)


def canopy():
    """Wrap-around bridge window in (azimuth, height)."""
    a = np.linspace(-1, 1, 81)
    hi = 5.15 - .55 * np.abs(a) ** 2.2
    lo = 1.55 + 1.15 * np.abs(a) ** 2.6
    A = 112 * a
    return rounded_poly(np.concatenate([np.stack([A, lo], 1), np.stack([A, hi], 1)[::-1]]), 0, 1)


def bow_panes():
    """Small display windows under the bridge window."""
    out = []
    for i in range(-3, 4):
        c, w = i * 19.5, 8.4
        a = np.linspace(-1, 1, 9)
        f = lambda A, d: 1.55 + 1.15 * np.abs(A / 112) ** 2.6 - d
        A = c + w * a
        k = 1 - .08 * abs(i)
        out.append(np.concatenate([np.stack([A, f(A, .42 + .82 * k)], 1), np.stack([A, f(A, .42)], 1)[::-1]]))
    return out


DOME_LOOP = ell(DECK[0], DECK[1], DOME[0], DOME[1], p=2.15, n=96)
GRILLE = rounded_poly([(-2.1, -12.9), (2.1, -12.9), (2.1, -10.9), (-2.1, -10.9)], .7)
LOUVRE = rounded_poly([(7.3, -61.5), (20.3, -74.6), (17.2, -78.3), (8.2, -76.2)], [1.8, 1.6, 1.3, 1.2], 10)
WING_COIL = ell(34, -80.6, 9.4, 2.15, -36, p=2.3)
HANGAR = rounded_poly([(-63.2, .12), (-63.2, 4.78), (-49.7, 4.78), (-49.7, .12)], [.9, 1.1, 1.1, .9], 8)
COIL_F = rounded_poly([(-46.6, 1.15), (-46.2, 3.35), (-30.5, 2.15), (-29.0, 1.05)], [.5, .6, .9, .4], 8)
COIL_A = rounded_poly([(-77.5, 1.3), (-65.8, 3.3), (-65.3, .9), (-75.5, .6)], [.4, .6, .6, .4], 8)
BELT = 1.25                                   # width of the grey belt round the louvres
