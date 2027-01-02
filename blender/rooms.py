"""Every compartment aft of the bridge. Deck height is z=0 throughout.

Plan (x starboard, y bow):
  corridor   spine at x=4.15 from the bridge (y -7.45) to the hangar (y -48)
  ready      port side behind the bronze doors
  mess       port, mid ship         deck      starboard, observation dome
  engine     port, aft              airlock   starboard, aft
  hangar     full beam at the stern
"""
import random
from scene import *
from home import *
from hullform import HANGAR
from bridge import channel_arch, seam, stool, rib, P3

CX = 4.15
Y0, Y1 = -7.45, -48.0
HW, CH = 1.35, 2.85           # corridor half width and height
BAY = 1.7

DOORS = {                     # name: (y or x, side), door plane on the corridor wall
    'mess': (-19.0, -1), 'deck': (-22.4, 1), 'engine': (-34.3, -1), 'airlock': (-37.7, 1),
}


def slab(poly, z0, z1, b=.012):
    poly = A(poly)
    G = np.stack([np.column_stack([offset(poly, -b), np.full(len(poly), z0)]),
                  np.column_stack([poly, np.full(len(poly), z0 + b)]),
                  np.column_stack([poly, np.full(len(poly), z1 - b)]),
                  np.column_stack([offset(poly, -b), np.full(len(poly), z1)])], 1)
    return join([grid(G, closed_u=True), fan(G[:, 0]), fan(G[:, -1])]).orient_out()


def floor(R, poly, mat='deck', z=0.0, holes=(), cell=.4):
    m = plate(poly, holes, cell=cell)
    m.V[:, 2] = z
    R.add(m.orient_to((0, 0, 99)), mat)


def ceil(R, poly, z, mat='ivory', holes=(), cell=.4):
    m = plate(poly, holes, cell=cell)
    m.V[:, 2] = z
    R.add(m.orient_to((0, 0, -99)), mat)


def walls(R, plan, top, holes=(), c=None, mat='ivory', cell=.25, closed=True):
    """Vertical wall along a plan loop; returns F with +d into the room."""
    p = A(plan)
    if closed:
        p = np.vstack([p, p[:1]])
    p = resample(p, .12)
    W = wallmap(p)
    c = A(c if c is not None else p.mean(0))
    q0 = W(A([[W.length * .37, 0]]), .1)[0, :2] - W(A([[W.length * .37, 0]]), 0)[0, :2]
    s = 1 if q0 @ (c - W(A([[W.length * .37, 0]]), 0)[0, :2]) > 0 else -1
    F = lambda q, d: W(q, s * d)
    F.at, F.length, F.path = W.at, W.length, W.path
    F.holes = holes(F) if callable(holes) else list(holes)
    out = [(0, 0), (W.length, 0), (W.length, top), (0, top)]
    R.add(plate(out, F.holes, F, cell=min(cell, .16)).orient_to((*c, top / 2)), mat)
    sb = np.arange(0, W.length, .15)
    for z0, z1 in ((-.10, .60), (top - .30, top + .30)):
        R.blockers.append(grid(np.stack([F(np.column_stack([sb, np.full(len(sb), z)]), -.04) for z in (z0, z1)], 1), closed_u=closed, maxlen=99))
    return F


def reveal(R, F, h, d, mat='ivory', lm=1.0):
    L = offset(resample(h, .08, True), .006)              # just behind the rim, never coplanar with it
    k = np.linspace(0, -d, max(2, int(d / .15) + 2))
    g = grid(np.stack([F(L, x) for x in k], 1), closed_u=True)
    R.add(g.orient_to(F(A([h.mean(0)]), -d / 2)[0]), mat, lm=lm)


def backing(R, F, h, d, holes=(), mat='ivory', lm=1.0):
    G = lambda q, e: F(q, e - d)
    m = plate(offset(h, .02), holes, G, cell=.25)
    R.add(m.orient_to(F(A([h.mean(0)]), 3)[0]), mat, lm=lm)
    return G


def win(R, F, h, d=.16, w=.08, glow=(.13, .045)):
    reveal(R, F, h, d, 'champagne')
    rim(R, F, h, w, .05, glow=glow)


def quad_screen(R, P, cell, to, mat='screen'):
    P = A(P)
    if np.cross(P[-1, 0] - P[0, 0], P[0, -1] - P[0, 0]) @ (A(to) - P[0, 0]) < 0:
        P = P[::-1]
    screen(R, P, cell, mat, toward=to)


def wall_screen(R, F, s, z, w, h, cell, d=.008, frame=.03):
    rim(R, F, rrect(w, h, .06, s, z), frame, .022)
    x = np.linspace(s - w / 2, s + w / 2, 7)
    P = np.stack([F(np.column_stack([x, np.full(7, k)]), d) for k in np.linspace(z - h / 2, z + h / 2, 3)], 1)
    quad_screen(R, P, cell, F(A([[s, z]]), 2)[0])


def wall_console(R, F, s, w=1.3, cells=(1, 6), z=.72):
    """Slanted console growing from the wall, as in the passageway renders."""
    c = rounded([(0, z - .14), (.13, z - .12), (.30, z + .06), (.09, z + .42), (0, z + .45)], [0, .05, .03, .04, 0], 4)
    n = 9
    ss = np.linspace(s - w / 2, s + w / 2, n)
    G = np.stack([F(np.column_stack([ss, np.full(n, zz)]), dd) for dd, zz in c], 1)
    R.add(join([grid(G, closed_v=True), fan(G[0]), fan(G[-1])]).orient_out(), 'champagne', lm=1.2)
    to = F(A([[s, 1.7]]), 1.2)[0]
    k = len(cells)
    for i, cell in enumerate(cells):
        x = np.linspace(s - w / 2 + .05 + (w - .1) / k * i + .015, s - w / 2 + .05 + (w - .1) / k * (i + 1) - .015, 5)
        P = np.stack([F(np.column_stack([x, np.full(5, z + .09 + .31 * t)]), .292 - .183 * t) for t in (0, .5, 1)], 1)
        quad_screen(R, P, cell, to)
    q = np.column_stack([np.linspace(s - w / 2, s + w / 2, 8), np.full(8, z - .15)])
    P = F(q, .06)
    strip(R, P, .035, up=(0, 0, -1), lip=None)


def lit_seam(R, F, s0, s1, z, w=.04, up=None):
    q = np.column_stack([np.linspace(s0, s1, max(3, int(abs(s1 - s0) / .15))), np.full(max(3, int(abs(s1 - s0) / .15)), z)])
    P = F(q, .002)
    N = (F(q, 1e-3) - F(q, 0)) / 1e-3
    b = w / 2
    R.add(sweep(rounded([(-b, -.01), (b, -.01), (b, .012), (-b, .012)], [0, 0, .008, .008], 3), P, normals=N), 'glow', lm=.25)
    for k in (-1, 1):
        c = k * (b + .012)
        R.add(sweep(rounded([(c - .012, -.01), (c + .012, -.01), (c + .012, .025), (c - .012, .025)], [0, 0, .007, .007], 2), P, normals=N), 'champagne', lm=.6)


def skirting(R, F, s0, s1):
    q = np.column_stack([np.linspace(s0, s1, max(3, int(abs(s1 - s0) / .15))), np.zeros(max(3, int(abs(s1 - s0) / .15)))])
    P = F(q, 0)
    N = (F(q, 1e-3) - P) / 1e-3
    pr = rounded([(-.16, -.01), (.0, -.01), (.0, .03), (-.13, .03), (-.16, .012)], [0, 0, .01, .01, 0], 2)
    T, S, B = frames(P, False, N)
    if S[0, 2] > 0:
        pr = pr * (-1, 1)
    R.add(sweep(pr, P, normals=N), 'steel', lm=.7)


def dress(R, F, H, ribs, hseams=(.95,), top=True, cove=0):
    """Ribs with light lines, horizontal joints and a soft wash under the ceiling."""
    for s in ribs:
        rib(R, F, s, 0, H, .11, .085)
    for z in hseams:
        n = int(F.length / 1.2)
        for i in range(n):
            a, b = F.length * (i - .5) / n, F.length * (i + .5) / n      # from joint to joint
            if any(h[:, 0].min() - .25 < b and h[:, 0].max() + .25 > a and h[:, 1].min() - .1 < z < h[:, 1].max() + .1 for h in F.holes):
                continue
            seam(R, F, [(a, z), (b, z)])
    n = int(F.length / 1.2)
    for i in range(n):                                   # upright panel joints
        a = F.length * (i + .5) / n
        if any(h[:, 0].min() - .22 < a < h[:, 0].max() + .22 for h in F.holes) or any(abs(a - s) < .2 for s in ribs):
            continue
        seam(R, F, [(a, .18), (a, H - cove - .16)])
    if cove:                                             # vaulted passage from wall to ceiling
        s = np.arange(0, F.length, .12)
        G = [F(np.column_stack([s, np.full(len(s), H - cove * (1 - math.sin(t)))]), cove * (1 - math.cos(t)) + .002) for t in np.linspace(0, math.pi / 2, 10)]
        R.add(grid(np.stack(G, 1), closed_u=True).orient_to((*F.path.mean(0)[:2], H - 1.2)), 'ivory')
        H = H - cove
    if top:
        s = np.arange(0, F.length, .15)
        P = F(np.column_stack([s, np.full(len(s), H - .07)]), .035)
        N = (F(np.column_stack([s, 0 * s]), 1e-3) - F(np.column_stack([s, 0 * s]), 0)) / 1e-3
        R.add(sweep(rounded([(-.05, -.06), (.05, -.06), (.05, .05), (-.05, .05)], .015, 2), P, normals=N, closed=True), 'champagne', lm=.7)
        dn = N * .35 + A([0, 0, -1])
        strip(R, P + A([0, 0, -.052]) + N * .01, .05, up=dn / np.linalg.norm(dn, axis=1, keepdims=True), lip=None, closed=True)


# ------------------------------------------------------------------- doors
def slide_door(R, name, x, y, axis, w=1.5, h=2.35, r=.5, port=False, mat='steel'):
    """Split door. axis 'x': plane faces +-x (corridor side doors), 'y': faces the bow."""
    t = .07
    for s in (-1, 1):
        half = w / 2 - .004
        o = rounded([(0, 0), (half, 0), (half, h), (0, h)], [0, 0, r, 0], 10) if s > 0 else \
            rounded([(-half, 0), (0, 0), (0, h), (-half, h)], [0, 0, 0, r], 10)
        b = .010
        ms = []
        G = np.stack([np.column_stack([offset(o, -b)[:, 0], np.full(len(o), -t / 2), offset(o, -b)[:, 1]]),
                      np.column_stack([o[:, 0], np.full(len(o), -t / 2 + b), o[:, 1]]),
                      np.column_stack([o[:, 0], np.full(len(o), t / 2 - b), o[:, 1]]),
                      np.column_stack([offset(o, -b)[:, 0], np.full(len(o), t / 2), offset(o, -b)[:, 1]])], 1)
        ms.append((join([grid(G, closed_u=True), fan(G[:, 0]), fan(G[:, -1])]).orient_out(), mat))
        for f in (-1, 1):
            ins = offset(resample(o, .1, True), -.11)
            P = np.column_stack([ins[:, 0], np.full(len(ins), f * (t / 2)), ins[:, 1]])
            ms.append((sweep(rounded([(-.012, -.01), (.012, -.01), (.012, .008), (-.012, .008)], .004, 1), P, up=(0, f, 0), closed=True), 'champagne'))
            hx = s * .085
            ms.append((rbox(.045, .028, .34, .012, 3, (hx, f * (t / 2 + .012), .98)), 'gold'))
            ms.append((rbox(.075, .012, .44, .006, 2, (hx, f * (t / 2 + .003), .93)), 'champagne'))
        node = f'door_{name}_{"l" if s < 0 else "r"}'
        for m, mt in ms:
            if axis == 'x':
                m = m.rot('z', 90)
            R.add(m.move(x, y, 0), mt, lm=1.0, node=node)
    d = (0, 1) if axis == 'x' else (1, 0)
    R.doors.append(dict(name=name, x=x, y=y, dir=d, w=w, room=R.name))


def bulk_opening(F, s, w=1.5, h=2.35, r=.5):
    return arch(w, h, r, s, 0)


# ---------------------------------------------------------------- corridor
def corridor():
    R = Room('corridor', 4096)
    R.doors = []
    rnd = random.Random(3)
    L = Y0 - Y1
    # cross-section: superelliptic arch, from starboard floor over to port floor
    prof = rounded([(HW, 0), (HW, CH), (-HW, CH), (-HW, 0)], [0, .85, .85, 0], 14, False)
    prof = resample(prof, .05)
    seg = np.linalg.norm(np.diff(prof, axis=0), axis=1)
    S = np.concatenate([[0], np.cumsum(seg)])
    d = np.gradient(prof, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    nn = np.stack([-d[:, 1], d[:, 0]], 1)            # points into the corridor

    def F(q, e):
        x = np.interp(q[:, 1], S, prof[:, 0]) + np.interp(q[:, 1], S, nn[:, 0]) * e
        z = np.interp(q[:, 1], S, prof[:, 1]) + np.interp(q[:, 1], S, nn[:, 1]) * e
        return np.stack([CX + x, Y0 - q[:, 0], z], 1)
    T = S[-1]
    # hull holes: side doors and portholes (u along the corridor, v along the arch)
    holes, ports = [], []
    for n, (y, sd) in DOORS.items():
        u = Y0 - y
        h = arch(1.5, 2.12, .5, u, 0)
        if sd < 0:
            h = np.column_stack([h[:, 0], T - h[:, 1]])[::-1]
        holes.append(h)
        rim(R, F, h, .10, .07)
        off = resample(offset(h, .17), .03, True)
        keep = (off[:, 1] > .03) if sd > 0 else (off[:, 1] < T - .03)
        i0 = int(np.argmax(~keep)); off, keep = np.roll(off, -i0, 0), np.roll(keep, -i0)
        off = off[keep]
        P = F(off, 0); N = (F(off, 1e-3) - P) / 1e-3
        R.add(sweep(rounded([(-.026, -.03), (.026, -.03), (.026, .040), (-.026, .040)], [0, 0, .01, .01], 3), P, normals=N), 'glow', lm=.25)
        reveal(R, F, h, .32)
    n = int(L / BAY)
    door_bays = [int(round((Y0 - y) / BAY - .5)) for y, _ in DOORS.values()]
    for i in range(n):
        u = (i + .5) * BAY
        if i % 3 == 1 and all(abs(u - (Y0 - y)) > 1.6 for y, s in DOORS.values() if s > 0):
            h = ellipse(.34, .34, u, 1.74, 48)
            holes.append(h); ports.append((u, h))
    R.add(plate([(0, 0), (L, 0), (L, T), (0, T)], holes, F, cell=.2, chart=3.4).orient_to((CX, (Y0 + Y1) / 2, 1.5)), 'ivory')
    for u, h in ports:
        reveal(R, F, h, .10, 'steel', 1.2)
        rim(R, F, h, .10, .075, 'steel', step=.04)
        rim(R, F, offset(h, .10), .028, .035, 'gold', step=.04)
    # bulkhead that joins the first arch to the frame of the bridge door
    Fb = lambda q, d: np.stack([CX + q[:, 0], np.full(len(q), Y0 + .012 - d), q[:, 1]], 1)
    R.add(plate(offset(prof, .05), [arch(1.9, 2.62, .72, 0, .001)], Fb, cell=.2).orient_to((CX, -20, 1.4)), 'ivory')
    # ribs with light bands
    for i in range(n + 1):
        u = i * BAY
        if any(abs(u - (Y0 - y)) < .95 for y, _ in DOORS.values()):
            continue
        v = np.linspace(0, T, 130)
        q = np.column_stack([np.full(130, u), v])
        P = F(q, 0); N = (F(q, 1e-3) - P) / 1e-3
        R.add(sweep(rounded([(-.22, -.02), (.22, -.02), (.19, .055), (.13, .15), (-.13, .15), (-.19, .055)], [0, 0, .03, .04, .04, .03], 4), P, normals=N), 'champagne')
        P2 = P + N * .156
        strip(R, P2, .088, up=N)
        for sg in (-.215, .215):
            R.add(sweep(rounded([(-.012, -.01), (.012, -.01), (.012, .018), (-.012, .018)], .005, 2), P + A([0, sg, 0]), normals=N), 'champagne', lm=.6)
    # consoles, info panels, spots, seams
    WS = wallmap([(CX + HW, Y0), (CX + HW, Y1)])
    WP = wallmap([(CX - HW, Y1), (CX - HW, Y0)])
    Fs = lambda q, e: WS(q, -e)
    Fp = lambda q, e: WP(q, -e)
    for i in range(n):
        u = (i + .5) * BAY
        busy = lambda sd: any(abs(u - (Y0 - y)) < 1.5 for y, s in DOORS.values() if s == sd)
        if not busy(1):
            wall_console(R, Fs, u, 1.34, ((i * 3) % 12, (i * 3 + 7) % 12), .70)
        if i % 3 == 0 and not busy(1):
            wall_screen(R, Fs, u, 1.62, .62, .42, (i * 5) % 12)
        if not busy(-1):
            if i % 4 == 2:
                h = arch(.8, 1.3, .38, L - u, .75)
                rim(R, Fp, h, .05, .04, glow=(-.075, .035))
                t = Fp(A([[L - u, .82]]), .10)[0]
                R.add(rbox(.22, .94, .045, .018, 3).move(t[0] - .0, t[1], .795), 'champagne', lm=1.2)
                v0 = vase(R, t[0] + .02, t[1], .84, .075, rnd.choice(['steel', 'gold']))
                bush(R, t[0] + .02, t[1], v0, rnd, 44, .32, .16, .045)
                lamp(R, t[0] + .01, t[1] + .30, .84, .72)
                book_stack(R, t[0] + .01, t[1] - .30, .84, rnd, 2)
            elif i % 4 == 0:
                wall_screen(R, Fp, L - u, 1.62, .70, .46, (i * 7 + 2) % 12)
        R.add(cyl(.045, .012, (CX, Y0 - u, CH - .012), .004, 18), 'spot', lm=.2)
        for sd, FF in ((1, Fs), (-1, Fp)):
            uu = u if sd > 0 else L - u
            if not busy(sd):
                lit_seam(R, FF, uu - .62, uu + .62, .13, .035)
        # lining: shallow framed panels over the vault and on the walls, parted by soft grooves
        vs = [T * k for k in (.285, .385, .615, .715)]
        for v in vs:
            seam(R, F, [(u - BAY / 2 + .20, v), (u + BAY / 2 - .20, v)], .005, 'bronze')
        for ua in (u - .30, u + .30):
            seam(R, F, [(ua, vs[1] + .01), (ua, vs[2] - .01)], .004, 'bronze')
        for sd in (1, -1):
            if busy(sd):
                continue
            va = (1.02 if sd > 0 else .30)
            if sd < 0 and i % 4 in (1, 3):                 # port side: recessed panel with a light line and a grab rail
                h = rrect(1.06, 1.18, .14, L - u, 1.42)
                rim(R, Fp, h, .05, .035)
                R.add(plate(offset(h, -.05), (), lambda q, d: Fp(q, d + .012), cell=.3).orient_to((CX, Y0 - u, 1.4)), 'steel', lm=1)
                q = np.column_stack([np.full(8, L - u - .36), np.linspace(1.0, 1.84, 8)])
                strip(R, Fp(q, .02), .035, up=(1, 0, 0))
                q = np.column_stack([np.linspace(L - u - .14, L - u + .36, 6), np.full(6, 1.30)])
                R.add(tube(Fp(q, .075), .016, 10), 'gold', lm=.6)
                for e_ in (0, -1):
                    R.add(tube(np.stack([Fp(q, .0)[e_], Fp(q, .075)[e_]]), .012, 8), 'gold', lm=.5)
                for k_ in range(3):
                    R.add(rbox(.02, .11, .05, .008, 2).move(*Fp(A([[L - u - .05 + k_ * .17, 1.62]]), .018)[0]), ('cyan', 'glowamber', 'cyan')[k_], lm=.3)
            x_ = CX + sd * HW
            R.add(rbox(.03, BAY - .42, .10, .012, 2).move(x_ - sd * .012, Y0 - u, .0), 'bronze', lm=.5)
    # floor with a light runner and brass lines
    x0, x1 = CX - HW, CX + HW
    floor(R, [(x0, Y1), (x1, Y1), (x1, Y0), (x0, Y0)])
    for x in (-.80, .80):
        R.add(rbox(.012, L, .003, .001, 1).move(CX + x, (Y0 + Y1) / 2, -.0014), 'gold', lm=.2)
    for u in np.arange(BAY, L, BAY):
        R.add(rbox(1.59, .008, .003, .001, 1).move(CX, Y0 - u, -.0014), 'gold', lm=.2)
    # collision
    def side(x, sd):
        ys = sorted([y for y, s in DOORS.values() if s == sd], reverse=True)
        a = Y0
        for y in ys:
            R.wall((x, a), (x, y + .75)); R.wall((x, y + .75), (x + sd * .5, y + .75))
            R.wall((x, y - .75), (x + sd * .5, y - .75))
            a = y - .75
        R.wall((x, a), (x, Y1))
    side(CX + HW - .16, 1); side(CX - HW + .12, -1)
    for n, (y, sd) in DOORS.items():
        slide_door(R, n, CX + sd * (HW + .20), y, 'x', 1.56, 2.2, .5)
    # stern bulkhead with the frame of the hangar door
    Fs = lambda q, d: np.stack([CX + q[:, 0], np.full(len(q), Y1 + .06 + d), q[:, 1]], 1)
    end = arch(1.62, 2.4, .5, 0, 0)
    m = plate([(-HW - .03, 0), (HW + .03, 0), (HW + .03, CH + .03), (-HW - .03, CH + .03)], [end], Fs, cell=.2)
    R.add(m.orient_to((CX, Y1 + 5, 1.2)), 'ivory')
    rim(R, Fs, end, .10, .06); reveal(R, Fs, end, .42)
    R.probes = [(CX, y, 1.5) for y in (-12, -21, -30, -39)]
    R.bounds = [(CX - HW, y - 5, 0, CX + HW, y + 5, CH) for y in (-12, -21, -30, -39)]
    return R


# -------------------------------------------------------------- ready room
def ready():
    R = Room('ready', 2048)
    R.doors = []
    rnd = random.Random(11)
    x0, x1, y0, y1, H = -8.6, 1.9, -14.0, -7.75, 3.30
    x1 = 0.4
    plan = rounded([(x1, y1), (x0, y1), (x0, y0), (x1, y0)], [.8, 1.1, 1.1, .8], 10)
    c = ((x0 + x1) / 2, (y0 + y1) / 2)

    def holes(F):
        r = {}
        r['door'] = arch(1.9, 2.5, .72, F.at(-4.15, y1), 0)
        for i, y in enumerate((-9.6, -10.9, -12.2)):
            r[f'w{i}'] = rrect(.62, 1.9, .30, F.at(x0, y), 1.62)
        r['shelf'] = rrect(3.9, 1.12, .14, F.at(-4.3, y0), 1.66)
        r['sofa'] = rrect(2.6, 1.05, .3, F.at(x1, -10.9), 1.55)
        return list(r.values())
    F = walls(R, plan, H, holes, c)
    hd, w0, w1, w2, sh, so = F.holes
    reveal(R, F, offset(hd, -.015), .48); rim(R, F, hd, .10, .07)
    channel_arch(R, F, hd.mean(0)[0], 1.9, 2.5, .72, .20)
    for w in (w0, w1, w2):
        win(R, F, w, .2, .07, (.13, .05))
    for h, d in ((sh, .34), (so, .10)):
        reveal(R, F, h, d); backing(R, F, h, d); rim(R, F, h, .05, .04)
    s = sh.mean(0)[0]
    up_ = F(A([[s, 1]]), 1)[0] - F(A([[s, 1]]), 0)[0]
    board = lambda z, w: R.add(rbox(w, .30, .028, .008, 2).move(*F(A([[s, z]]), -.17)[0][:2], z - .028), 'wood', lm=1.3)
    board(1.66, 3.88)
    for z in (2.16, 1.60):
        q = np.column_stack([np.linspace(s - 1.80, s + 1.80, 16), np.full(16, z)])
        strip(R, F(q, -.315), .035, up=up_)
    lit_seam(R, F, s - 1.9, s + 1.9, .98, .04)
    p = F(A([[s, 1.15]]), -.17)[0]
    for x_, z_, n_ in ((-1.80, 1.112, .95), (.10, 1.112, .55), (1.05, 1.112, .75), (-1.80, 1.662, .55), (-.30, 1.662, .95), (1.25, 1.662, .5)):
        book_row(R, p[0] + x_, p[1], z_, n_, rnd)
    book_stack(R, p[0] - .55, p[1], 1.112, rnd, 4)
    vase(R, p[0] + .88, p[1], 1.112, .085, 'steel')
    bowl(R, p[0] - .72, p[1], 1.662, .12)
    v = vase(R, p[0] + .95, p[1] + .04, 1.662, .10, 'steel')
    pothos(R, p[0] + .95, p[1] + .08, v, rnd, 16, 1.0, .30, .075, (0, .18), 46)
    # art panel: orbital chart opposite the windows
    s = so.mean(0)[0]
    x = np.linspace(s - 1.3, s + 1.3, 9)
    P = np.stack([F(np.column_stack([x, np.full(9, k)]), -.09) for k in np.linspace(1.03, 2.07, 3)], 1)
    quad_screen(R, P, 1, (*c, 1.5))
    dress(R, F, H, [F.at(x0, y) for y in (-8.95, -10.25, -11.55, -12.85)] + [F.at(x, y0) for x in (-6.4, -2.2)] + [F.at(x1, y) for y in (-9.1, -12.7)] + [F.at(x, y1) for x in (-6.4, -1.9)], cove=.36)
    # curved desk
    D = arc(-4.3, -14.6, 3.35, -34, 34, .1)
    D2 = arc(-4.3, -14.6, 2.50, 34, -34, .1)
    top = rounded(np.vstack([D, D2]), 0)
    R.add(slab(offset(top, .03), .735, .775, .012), 'wood', lm=1.4)
    R.add(slab(offset(top, .035), .715, .738, .006), 'champagne', lm=1.0)
    front = np.vstack([arc(-4.3, -14.6, 3.22, -32, 32, .1), arc(-4.3, -14.6, 3.12, 32, -32, .1)])
    R.add(slab(front, .06, .715), 'wood', lm=1.2)
    e = arc(-4.3, -14.6, 3.232, -31, 31, .1)
    N = np.column_stack([(e - (-4.3, -14.6)) / 3.232, np.zeros(len(e))])
    for z in (.10, .655):
        R.add(sweep([(-.018, -.01), (.018, -.01), (.018, .010), (-.018, .010)], P3(e, z), normals=N), 'glow', lm=.25)
    for a in (-32, 32):
        m = rbox(.10, .78, .70, .03, 3).move(0, 2.86, .02).rot('z', -a).move(-4.3, -14.6, 0)
        R.add(m, 'steel')
    R.wall(*D[::3], *D2[::3], closed=True)
    # desk dressing
    wd = lambda a, r: (-4.3 + r * math.sin(math.radians(a)), -14.6 + r * math.cos(math.radians(a)))
    lx, ly = wd(-24, 2.85); lamp(R, lx, ly, .775, 1.25, True)
    mx, my = wd(12, 3.0); mug(R, mx, my, .787, 120)
    R.add(cyl(.05, .012, (mx, my, .775), .004, 24), 'gold', lm=1)
    bx, by = wd(23, 2.8); book_stack(R, bx, by, .775, rnd, 2)
    a = np.linspace(-14, 2, 9)
    con = [(2.60, .78), (2.66, .80), (2.98, .985), (3.02, .96), (3.02, .78)]
    G = np.stack([np.stack([-4.3 + r * np.sin(np.radians(a)), -14.6 + r * np.cos(np.radians(a)), np.full(9, z)], 1) for r, z in con], 1)
    R.add(join([grid(G, closed_v=True), fan(G[0]), fan(G[-1])]).orient_out(), 'bronze')
    for i, (p0, p1) in enumerate(((-13.6, -6.3), (-5.7, 1.6))):
        b = np.linspace(p0, p1, 5)
        P = np.stack([np.stack([-4.3 + r * np.sin(np.radians(b)), -14.6 + r * np.cos(np.radians(b)), np.full(5, z)], 1)
                      for r, z in ((2.675, .812), (2.965, .981))], 1)
        quad_screen(R, P, 3 + i * 5, (-4.3, -13.9, 1.8))
    office_chair(R, -4.3, -13.05 + .35, 0, 0)
    # lounge corner below the chart
    sofa(R, [(x1 - .55, -12.5), (x1 - .55, -9.3)], (-1, 0))
    table(R, x1 - 1.75, -10.9, .45)
    cushion(R, x1 - .84, -12.05, .46, -84, (.10, .23, .15)); cushion(R, x1 - .84, -9.75, .46, -97, (.62, .33, .11))
    cushion(R, x1 - .82, -10.05, .46, -88, (.10, .23, .15), .34)
    book_stack(R, x1 - 1.60, -11.08, .468, rnd, 2)
    cup(R, x1 - 1.92, -10.76, .468, 30)
    candles(R, x1 - 1.58, -10.70, .468, 3)
    drape(R, (x1 - .55, -11.35), (-1, 0), .60, CREAM, (RUST, GREEN), 2)
    floor_lamp(R, x1 - .62, -12.98)
    rug(R, x1 - 1.9, -10.9, 1.15, cols=(WINE, CREAM, WINE, NIGHT, OCHRE, WINE))
    px, py = wd(-13, 2.78); pot(R, px, py, .775, rnd, .06, CLAY, .17)
    px, py = wd(2, 3.12); open_book(R, px, py, .776, -4)
    v = vase(R, -8.0, -13.35, 0, .24, 'darkmetal')
    bush(R, -8.0, -13.35, v, rnd, 150, .8, .5, .10)
    R.disc(-8.0, -13.35, .3)
    # ceiling: raised oval tray with cove
    tray = rounded([(x0 + 1.4, y0 + 1.3), (x1 - 1.4, y0 + 1.3), (x1 - 1.4, y1 - 1.3), (x0 + 1.4, y1 - 1.3)], 1.3, 14)
    coffer(R, plan, tray, H, .16)
    spots(R, [(-7.2, -12.6), (-7.2, -9.1), (-1.0, -12.6), (-1.0, -9.1), (-4.3, -13.0)], lambda x, y: H)
    spots(R, [(-5.6, -10.8), (-3.0, -10.8)], lambda x, y: H + .16)
    skirting(R, F, 0, F.length)
    floor(R, plan)
    R.add(slab(rrect(3.4, 2.4, .5, -4.3, -10.0), 0, .022, .008), 'carpet')
    R.add(slab(rrect(2.95, 1.95, .34, -4.3, -10.0), .010, .026, .006), 'carpet', col=(1.9, 1.75, 1.5))
    R.add(slab(rrect(2.80, 1.80, .28, -4.3, -10.0), .012, .029, .006), 'carpet')
    for k in range(3):
        R.add(sweep(ring_xy(0, 0, 0, .010, .004, 6)[:, :2], P3(resample(ellipse(.95 - .28 * k, .62 - .18 * k, -4.3, -10.0), .06, True), .030), up=(0, 0, 1), closed=True), 'carpet', lm=.5, col=(3.2, 2.6, 1.8))
    R.add(sweep(ring_xy(0, 0, 0, .014, .010, 8)[:, :2], P3(resample(rrect(3.4, 2.4, .5, -4.3, -10.0), .08, True), .012), up=(0, 0, 1), closed=True), 'gold', lm=.6)
    collide(R, F, [hd])
    slide_door(R, 'ready', -4.15, -7.45, 'y', 1.94, 2.66, .74)
    R.probes = [(-4.2, -10.8, 1.6)]
    R.bounds = [(x0, y0, 0, x1, y1, H + .1)]
    return R


def collide(R, F, gaps):
    p = resample(F.path, .5)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for i in range(len(p) - 1):
        m = (s[i] + s[i + 1]) / 2
        if any(h[:, 0].min() - .2 < m < h[:, 0].max() + .2 for h in gaps):
            continue
        R.walls.append((*map(float, p[i]), *map(float, p[i + 1])))
    for h in gaps:                       # jambs through the bulkhead
        for e in (h[:, 0].min(), h[:, 0].max()):
            a, b = F(A([[e, 0]]), .0)[0], F(A([[e, 0]]), -.45)[0]
            R.wall(a, b)
            o = F(A([[e + (.45 if e > h[:, 0].mean() else -.45), 0]]), 0)[0]
            R.wall(a, o)


def coffer(R, plan, tray, H, up, mat='ivory'):
    ceil(R, plan, H, mat, [tray])
    L = resample(tray, .1, True)
    G = np.stack([np.column_stack([L, np.full(len(L), H)]), np.column_stack([L, np.full(len(L), H + up)])], 1)
    R.add(grid(G, closed_u=True).orient_to((*L.mean(0), H + up / 2)), mat)
    ceil(R, offset(tray, .01), H + up, mat)
    channel_loop(R, offset(L, .10), H, .055)
    P = np.column_stack([offset(L, -.13), np.full(len(L), H + up)])
    R.add(sweep([(-.012, -.004), (.012, -.004), (.012, .008), (-.012, .008)], P, up=(0, 0, -1), closed=True), 'champagne', lm=.5)
    c = L.mean(0)
    for k in (-1, 0, 1):
        x = c[0] + k * (np.ptp(L[:, 0]) / 4.2)
        ys = (c[1] - np.ptp(L[:, 1]) * .42, c[1] + np.ptp(L[:, 1]) * .42)
        R.add(sweep([(-.003, -.002), (.003, -.002), (.003, .002), (-.003, .002)], [(x, ys[0], H + up), (x, ys[1], H + up)]), 'darkmetal', lm=.2)


def channel_loop(R, L, z, w=.055, dn=-1):
    P = np.column_stack([L, np.full(len(L), z)])
    strip(R, P, w, up=(0, 0, dn), closed=True)


def office_chair(R, x, y, z, yaw):
    ms = []
    ms.append((lathe([(0, 0), (.27, 0), (.27, .02), (.05, .05), (.028, .08), (.028, .42), (0, .42)], step=.03).orient_out(), 'champagne'))
    o = rounded([(-.24, -.22), (.24, -.22), (.25, .26), (-.25, .26)], .07, 5)
    ms.append((pillow(o, .09, .02, .035).move(0, 0, .42), 'leatherdark'))
    # shell with four pads, wrap-around arms on gold posts
    def back(q, t, puff, edge, y0, mat):
        m = pillow(rounded(q, min(.07, edge * 1.6), 6), t, puff, edge)
        n = m.copy(); n.V = np.stack([-m.V[:, 0], m.V[:, 2] + y0, m.V[:, 1]], 1)
        ms.append((n.rot('x', 10).move(0, -.26, .48), mat))
    back([(-.25, -.02), (.25, -.02), (.22, .80), (-.22, .80)], .045, .0, .02, -.015, 'bronze')
    for z0, z1, w in ((.01, .19, .222), (.20, .38, .218), (.39, .57, .212), (.59, .78, .20)):
        back([(-w, z0), (w, z0), (w - .004, z1), (-w + .004, z1)], .075, .022, .030, .02, 'leatherdark')
    for sx in (-1, 1):
        ms.append((rbox(.075, .34, .045, .020, 4, (sx * .30, .02, .665)), 'leatherdark'))
        ms.append((rbox(.050, .30, .018, .007, 2, (sx * .30, .02, .648)), 'gold'))
        ms.append((rbox(.022, .05, .22, .008, 2, (sx * .295, .06, .435)), 'champagne'))
        ms.append((rbox(.12, .05, .020, .008, 2, (sx * .245, .06, .425)), 'champagne'))
    for m, mat in ms:
        R.add(m.rot('z', yaw).move(x, y, z), mat, lm=1.3)
    R.disc(x, y, .32)


def table(R, x, y, h, r=.42, top='counter'):
    R.add(cyl(r, .022, (x, y, h - .004), .006, 60), top, lm=1.4)
    R.add(cyl(r + .012, .012, (x, y, h - .016), .004, 60), 'gold', lm=1)
    R.add(lathe(spline([(.23, 0), (.22, .015), (.05, .05), (.035, h * .5), (.05, h - .04), (.12, h - .016)], .02), (x, y), step=.03).orient_to((x + 9, y, 1)), 'champagne', lm=1.2)
    R.disc(x, y, r * .95)


def drape(R, p, face, w, base, bands, seed, back=.86, h=.44):
    """Blanket thrown over the back of a sofa, down to the seat and over its front edge."""
    f = A(face) / np.linalg.norm(face)
    pr = [(-.085, .42), (-.095, .66), (-.085, back + .01), (.02, back + .058), (.12, back + .040), (.185, back - .16), (.235, h + .11), (.34, h + .060), (.55, h + .062), (.655, h + .030), (.682, h - .08), (.682, .24)]
    throw(R, [(p[0] + f[0] * u, p[1] + f[1] * u, z) for u, z in pr], (-f[1], f[0], 0), w, base, bands, seed)


def sofa(R, path, face, h=.44, back=.86, depth=.62, closed=False, glow=True):
    """Upholstered bench along a plan path. face: side the sitter looks to (sign via dot)."""
    p = resample(spline(path, .1) if len(path) > 2 else A(path), .1)
    T, S, B = frames(P3(p, 0), closed, (0, 0, 1))
    s = 1 if S[len(S) // 2, :2] @ A(face) > 0 else -1
    pr = lambda q: A(q) * (s, 1)
    P = P3(p, 0)
    R.add(sweep(pr([(-.02, 0), (depth - .10, 0), (depth - .10, .07), (-.02, .07)]), P), 'darkmetal', lm=.6)
    R.add(sweep(pr(rounded([(-.03, .07), (depth - .03, .07), (depth - .03, .26), (-.03, .26)], .02, 2)), P), 'champagne')
    if glow:
        edge = P + S * s * (depth - .085) + (0, 0, .035)
        R.add(sweep([(-.016, -.01), (.016, -.01), (.016, .012), (-.016, .012)], edge, normals=S * s), 'glow', lm=.25)
    # cushions cut into seats
    Lg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(1, int(round(Lg[-1] / .85)))
    for i in range(n):
        u = np.linspace(Lg[-1] * i / n + .005, Lg[-1] * (i + 1) / n - .005, 15)
        q = P3(np.column_stack([np.interp(u, Lg, p[:, k]) for k in (0, 1)]), 0)
        pf = np.sqrt(np.maximum(0, 1 - np.abs(np.linspace(-1, 1, 15)) ** 7))
        seat = rounded([(.10, .25), (depth + .01, .25), (depth + .03, h + .03), (.10, h + .01)], [.02, .07, .085, .03], 7)
        bk = rounded([(-.06, .27), (.16, .27), (.21, h + .04), (.11, back + .03), (-.06, back + .03)], [.02, .02, .10, .085, .06], 7)
        for c in (seat, bk):
            m0 = c.mean(0)
            TT, SS, _ = frames(q, False, (0, 0, 1))
            G = np.stack([q + SS * s * ((m0[0] + (c0[0] - m0[0]) * (.88 + .12 * pf)))[:, None]
                          + A([0, 0, 1]) * ((m0[1] + (c0[1] - m0[1]) * (.90 + .10 * pf)))[:, None] for c0 in c], 1)
            R.add(join([grid(G, closed_v=True), fan(G[0]), fan(G[-1])]).orient_out(), 'leather', lm=1.2)
    e = P + S * s * (depth + .02)
    R.wall(*e[::3, :2], e[-1, :2]); R.wall(P[0, :2], e[0, :2]); R.wall(P[-1, :2], e[-1, :2])



def cushion(R, x, y, z, yaw, col, s=.46):
    """Scatter cushion: full belly, thin seams, pinched corners, leaning back a little."""
    u = np.sin(np.linspace(-1, 1, 19) * math.pi / 2)
    U, W = np.meshgrid(u, u, indexing='ij')
    X = U * s / 2 * (1 - .11 * (1 - W ** 2)); Z = W * s / 2 * (1 - .11 * (1 - U ** 2))
    Z = Z - .05 * s * (1 - U ** 2) * (W > 0) * W                     # karate-chop dent in the top edge
    T = .088 * (np.maximum(0, (1 - U ** 4) * (1 - W ** 4))) ** .55 + .003
    for sg in (-1, 1):
        g = grid(np.stack([X, sg * T, Z], 2), maxlen=9).orient_to((0, sg * 9, 0))
        R.add(g.rot('x', -20).rot('z', yaw).move(x, y, z + s / 2 - .01), 'fabric', lm=1.5, col=col)
    e = np.vstack([np.column_stack([X[:, 0], Z[:, 0]]), np.column_stack([X[-1], Z[-1]])[1:], np.column_stack([X[:, -1], Z[:, -1]])[::-1][1:], np.column_stack([X[0], Z[0]])[::-1][1:-1]])
    m = tube(np.column_stack([e[:, 0], 0 * e[:, 0], e[:, 1]]), .0055, 6, closed=True, up=(0, 1, 0))
    R.add(m.rot('x', -20).rot('z', yaw).move(x, y, z + s / 2 - .01), 'fabric', lm=.6, col=tuple(.55 * c for c in col))


# --------------------------------------------------------------------- mess
def mess():
    R = Room('mess', 4096)
    R.doors = []
    rnd = random.Random(5)
    xa, xb, ya, yb, H = -9.2, 2.35, -23.6, -15.6, 3.45
    plan = rounded([(xb, yb), (xa, yb), (xa, ya), (xb, ya)], [.8, 1.6, 1.6, .8], 12)
    c = ((xa + xb) / 2, (ya + yb) / 2)

    def holes(F):
        s = F.at(xa, (ya + yb) / 2)
        big = [resample(rounded([(s - 3.35, .98), (s + 3.35, .98), (s + 3.05, 2.76), (s - 3.05, 2.76)], [.40, .40, .55, .55], 10), .12, True)]
        r = [arch(1.5, 2.12, .5, F.at(xb, -19.0), 0)] + big
        r += [rrect(2.2, .62, .2, F.at(-5.6, ya), 1.75), rrect(2.8, .62, .2, F.at(-.9, yb), 1.82)]
        return r
    F = walls(R, plan, H, holes, c)
    hd = F.holes[0]
    reveal(R, F, hd, .3); rim(R, F, hd, .10, .07)
    channel_arch(R, F, hd.mean(0)[0], 1.5, 2.12, .5, .18)
    h = F.holes[1]
    s = F.at(xa, (ya + yb) / 2)
    reveal(R, F, h, .12, 'champagne'); reveal(R, lambda q, d: F(q, d - .12), offset(h, -.04), .14, 'steel')
    m = F(offset(h, 0), -.12), F(offset(h, -.04), -.12)
    R.add(grid(np.stack(m, 1), closed_u=True).orient_to((*c, 1.8)), 'champagne')
    rim(R, F, h, .09, .06); channel(R, F, offset(h, .155), .055); rim(R, F, offset(h, .235), .04, .03)
    for k in (-1.62, 0, 1.62):
        q = np.column_stack([np.full(14, s + k), np.linspace(.96, 2.78, 14)])
        P = F(q, -.17); N = (F(q, 1e-3) - F(q, 0)) / 1e-3
        R.add(sweep(rounded([(-.045, -.06), (.045, -.06), (.032, .07), (-.032, .07)], .018, 3), P, normals=N), 'champagne')
    for k in range(4):                                   # display band under the glass
        x = np.linspace(s - 2.9 + k * 1.47, s - 1.53 + k * 1.47, 9)
        P = np.stack([F(np.column_stack([x, np.full(9, z)]), d) for z, d in ((.70, .012), (.79, .012))], 1)
        quad_screen(R, P, 12 + k % 4, (*c, 1.5), 'desk')
    for h in F.holes[2:]:
        reveal(R, F, h, .3); backing(R, F, h, .3); rim(R, F, h, .05, .04)
        q = np.column_stack([np.linspace(h[:, 0].min() + .1, h[:, 0].max() - .1, 10), np.full(10, h[:, 1].max() - .06)])
        strip(R, F(q, -.27), .04, up=(0, 0, -1), lip=None)
    dress(R, F, H, [F.at(x, y0_) for y0_ in (ya,) for x in (-7.4, -3.8, -1.2, 1.4)] + [F.at(x, yb) for x in (-7.2, -4.9, -3.0, 1.2)] + [F.at(xb, y) for y in (-17.0, -21.2)], cove=.38)
    # shelf dressing behind the counter
    p = F(A([[F.at(-.9, yb), 1.51]]), -.15)[0]
    for i in range(7):
        mug(R, p[0] - 1.1 + i * .17, p[1], 1.512, rnd.uniform(0, 360))
    vase(R, p[0] + .35, p[1], 1.512, .085, 'gold')
    book_row(R, p[0] + .65, p[1], 1.512, .4, rnd)
    p = F(A([[F.at(-5.6, ya), 1.45]]), -.14)[0]
    book_row(R, p[0] - 1.0, p[1], 1.446, .7, rnd)
    pothos(R, p[0] + .5, p[1] + .04, 1.50, rnd, 18, .8, .4, .075, (0, .15), 46)
    # counter island near the bow wall
    cnt = rounded([(-3.6, -17.35), (1.0, -17.35), (1.0, -16.65), (-3.6, -16.65)], [.33, .33, .33, .33], 10)
    R.add(slab(offset(cnt, .07), .905, .95, .012), 'counter', lm=1.6)
    R.add(slab(offset(cnt, .08), .885, .906, .005), 'gold', lm=1)
    R.add(slab(cnt, .10, .885, .01), 'ivory', lm=1.2)
    R.add(slab(offset(cnt, -.06), 0, .10, .004), 'darkmetal', lm=.6)
    for z, o in ((.83, .008), (.13, .008)):
        L = resample(offset(cnt, o), .08, True)
        t = np.roll(L, -1, 0) - np.roll(L, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True)
        N = np.column_stack([t[:, 1], -t[:, 0], np.zeros(len(t))])
        R.add(sweep([(-.02, -.01), (.02, -.01), (.02, .01), (-.02, .01)], P3(L, z), normals=N, closed=True), 'glow', lm=.25)
    for i in range(1, 8):
        x = -3.3 + i * .53
        for yy in (-17.352, -16.648):
            R.add(rbox(.006, .006, .62, .002, 1).move(x, yy, .18), 'darkmetal', lm=.3)
    R.wall(*offset(cnt, .06)[::3], closed=True)
    coffee(R, .15, -16.95, .95)
    for x, a in ((-.52, 40), (-.72, 200)):
        mug(R, x, -17.1, .95, a)
    fruit(R, -1.25, -17.05, .95, rnd)
    for x in (-3.0, -2.2, -1.4, -.6):
        bar_stool(R, x, -17.95)
    # lounge: curved benches along the windows and a booth ring
    sofa(R, arc(-6.0, -19.6, 2.75, -28, -152, .3), (1, 0))
    rug(R, -6.72, -19.62, 1.75)
    drum(R, -6.98, -19.62, .56, .42)
    pot(R, -7.12, -19.42, .42, rnd, .085, CREAM, .22)
    cup(R, -6.72, -19.42, .42, 60); cup(R, -6.80, -19.95, .42, 200)
    candles(R, -7.16, -19.84, .42, 1); book_stack(R, -6.86, -19.68, .42, rnd, 2)
    drape(R, (-6.0 - 2.75 * math.sin(math.radians(58)), -19.6 + 2.75 * math.cos(math.radians(58))), (math.sin(math.radians(58)), -math.cos(math.radians(58))), .66, CREAM, (RUST, GREEN), 4)
    drape(R, (-2.6 + 1.55 * math.sin(math.radians(232)), -21.6 + 1.55 * math.cos(math.radians(232))), (-math.sin(math.radians(232)), -math.cos(math.radians(232))), .56, GREEN, (OCHRE, CREAM), 6)
    for s_, k_ in ((-2.95, 0), (-2.05, 1)):
        picture(R, F, F.at(s_, ya), 1.86, .66, .84, k_)
    sofa(R, arc(-2.6, -21.6, 1.55, 100, 260, .2), (0, 1))
    tub_chair(R, -5.55, -18.75, 100); tub_chair(R, -5.6, -20.55, 78)
    table(R, -2.6, -21.4, .70, .55)
    lamp(R, -2.6, -21.35, .718, .8, True)
    cup(R, -2.28, -21.55, .718, 20); cup(R, -2.92, -21.18, .718, 150); candles(R, -2.50, -21.80, .718, 5); open_book(R, -2.95, -21.55, .718, 24)
    lamp(R, -3.28, -16.98, .95, 1.0); pot(R, -2.72, -16.86, .95, rnd, .07, CLAY, .18); cup(R, -2.30, -17.16, .95, 75); candles(R, .72, -17.02, .95, 8)
    cushion(R, -3.05, -22.68, .46, 16, (.10, .23, .15)); cushion(R, -2.05, -22.72, .46, -14, (.62, .33, .11))
    cushion(R, -8.28, -19.2, .46, 96, (.62, .33, .11)); cushion(R, -8.20, -20.3, .46, 80, GREEN); cushion(R, -8.05, -20.68, .46, 66, CREAM, .38); cushion(R, -7.15, -21.72, .46, 30, WINE); cushion(R, -3.62, -22.42, .46, 40, CREAM, .40)
    v = vase(R, -8.15, -16.6, 0, .26, 'darkmetal'); bush(R, -8.15, -16.6, v, rnd, 190, 1.15, .62, .11); R.disc(-8.15, -16.6, .35)
    v = vase(R, 1.5, -22.8, 0, .26, 'darkmetal'); bush(R, 1.5, -22.8, v, rnd, 190, 1.05, .6, .11); R.disc(1.5, -22.8, .35)
    s = F.at(-1.0, ya)
    wall_screen(R, F, F.at(.2, ya), 1.75, 1.3, .7, 9)
    for x, c_ in ((-6.05, 2), (-3.95, 7)):               # galley displays beside the shelf
        wall_screen(R, F, F.at(x, yb), 1.80, 1.35, .74, c_)
    v = vase(R, -4.55, -16.15, 0, .24, 'darkmetal'); bush(R, -4.55, -16.15, v, rnd, 170, 1.05, .52, .11); R.disc(-4.55, -16.15, .33)
    # flowing ceiling: tray plus two swooping light bands
    tray = rounded([(xa + 1.2, ya + 1.2), (xb - 1.3, ya + 1.2), (xb - 1.3, yb - 2.0), (xa + 1.2, yb - 2.0)], 1.9, 18)
    coffer(R, plan, tray, H, .20)
    sw = resample(rounded([(-6.7, -21.3), (-.2, -21.3), (-.2, -18.7), (-6.7, -18.7)], 1.28, 16), .1, True)
    strip(R, P3(sw, H + .198), .06, up=(0, 0, -1), closed=True)
    spots(R, [(x, -17.0) for x in (-3, -1.6, -.2, 1.2)] + [(-8.3, -18), (-8.3, -21.2), (-2.6, -23.0), (1.5, -22.8)], lambda x, y: H if y > -17.5 or x < -8 or y < -22.3 else H + .2)
    spots(R, [(-6.9, -19.6), (-2.6, -20.9), (-.4, -19.2)], lambda x, y: H + .2)
    skirting(R, F, 0, F.length)
    floor(R, plan)
    collide(R, F, [hd])
    R.probes = [(-5.4, -19.4, 1.6), (-.3, -19.3, 1.6)]
    R.bounds = [(xa, ya, 0, xb, yb, H + .15)] * 2
    return R


def prism(poly, x0, x1, b=.006):
    """Side silhouette (y, z) extruded along x with softened edges."""
    poly = resample(poly, .03, True)
    at = lambda q, x: np.column_stack([np.full(len(q), x), q])
    inn = offset(poly, -b)
    G = np.stack([at(inn, x0), at(poly, x0 + b), at(poly, x1 - b), at(inn, x1)], 1)
    c = poly.mean(0)
    caps = [plate(inn, (), lambda q, d, x=x: at(q, x), cell=.08).orient_to((x + sg * 9, *c)) for x, sg in ((x0, -1), (x1, 1))]
    side = grid(G, closed_u=True)
    # orient by the winding of the silhouette: it may be concave, so a centre point will not do
    e = np.roll(poly, -1, 0) - poly
    if (poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]).sum() < 0:
        e = -e
    n = A([0, e[0, 1], -e[0, 0]])
    f = side.F[0]
    if np.cross(side.V[f[1]] - side.V[f[0]], side.V[f[2]] - side.V[f[1]]) @ n < 0:
        side = side.flip()
    return [side] + caps


def coffee(R, x, y, z):
    """Black and gold espresso machine with bean hopper, front towards -y."""
    k = 1.22
    def add(m, mat, lm=1.8):
        for q in (m if isinstance(m, list) else [m]):
            q = q.copy(); q.V = q.V * k; q.UV = q.UV * k
            R.add(q.move(x, y, z), mat, lm=lm)
    body = rounded([(-.25, .0), (.20, .0), (.20, .55), (.15, .60), (-.07, .60), (-.19, .40), (-.19, .355), (.00, .335), (.02, .06), (-.25, .055)],
                   [.015, .02, .04, .05, .03, .02, .02, .03, .02, .015], 5)
    add(prism(body, -.17, .17), 'blackglass')
    cheek = rounded([(-.02, .0), (.212, .0), (.212, .56), (.155, .615), (-.072, .615), (-.205, .395), (-.205, .335), (-.03, .315)],
                    [.02, .02, .045, .05, .04, .03, .03, .05], 6)
    for sg in (-1, 1):
        a, b = sorted((sg * .170, sg * .196))
        add(prism(cheek, a, b, .007), 'brass')
        q = rounded([(.03, .05), (.17, .05), (.17, .50), (.12, .55), (-.04, .55), (-.14, .39), (.03, .35)], .03, 4)
        a, b = sorted((sg * .190, sg * .199))
        add(prism(q, a, b, .003), 'darkmetal')
        L = resample(rounded([(-.155, .405), (-.055, .575), (.13, .575)], [0, .04, 0], 5, False), .02)
        pth = np.column_stack([np.full(len(L), sg * .200), L])
        add(tube(pth, .0035, 6, up=(1, 0, 0)), 'glowsoft', .3)
    # slanted touch display
    X = np.linspace(-.150, .150, 5) * k + x
    n_ = A([-.20, .12]) / math.hypot(.20, .12)
    f0, f1 = A([-.19, .40]) + A([.12, .20]) * .14 + n_ * .003, A([-.19, .40]) + A([.12, .20]) * .90 + n_ * .003
    P = np.stack([np.column_stack([X, np.full(5, f[0] * k + y), np.full(5, f[1] * k + z)]) for f in (f0, f1)], 1)
    quad_screen(R, P, 2, (x, y - 2, z + 1.5))
    # brew group with portafilter, spouts and cup
    add(cyl(.050, .030, (0, -.115, .320), .006, 40), 'steel')
    add(cyl(.056, .016, (0, -.115, .308), .005, 40), 'champagne')
    add(cyl(.043, .045, (0, -.115, .262), .008, 40), 'steel')
    add(tube([(0, -.150, .288), (0, -.20, .284), (0, -.30, .262)], .013, 14), 'blackglass')
    add(tube([(0, -.150, .288), (0, -.185, .286)], .016, 14), 'gold')
    for sg in (-1, 1):
        add(tube([(0, -.115, .262), (sg * .014, -.115, .245), (sg * .018, -.115, .228)], .006, 8, up=(0, 1, 0)), 'steel')
    # steam wand with cool-touch grip, dials
    add(tube(spline([(-.125, -.13, .345), (-.130, -.20, .325), (-.135, -.225, .24), (-.140, -.235, .13)], .012), .0065, 10, up=(1, 0, 0)), 'steel')
    add(tube([(-.1335, -.218, .262), (-.1365, -.229, .20)], .011, 10, up=(1, 0, 0)), 'blackglass')
    for sx, r_ in ((.118, .020), (-.10, .014)):
        m = cyl(r_, .022, b=.004, n=28).rot('x', 90)
        add(m.move(sx, -.188, .378), 'gold')
    # tray with slotted steel grid, feet
    add(rbox(.31, .215, .010, .004, 2, (0, -.125, .056)), 'steel')
    for i_ in range(11):
        add(rbox(.27, .006, .003, .001, 1, (0, -.212 + i_ * .0165, .0655)), 'darkmetal', .8)
    # hopper: gold collar and lid, clear drum, beans
    add(cyl(.115, .022, (0, .055, .598), .006, 44), 'gold')
    add(lathe(rounded([(.100, .620), (.128, .735), (.124, .735), (.096, .620)], .002, 2), (0, .055), step=.02), 'clear', .2)
    add(lathe([(.0, .685), (.07, .684), (.108, .676), (.098, .622)], (0, .055), step=.03).orient_out(), 'paint', 4)
    R.parts[-1]['col'] = (.16, .070, .030)
    rnd = random.Random(4)
    for i_ in range(230):                                # beans on top and against the glass
        a = rnd.uniform(0, TAU)
        if i_ < 80:
            r_, h_ = .10 * math.sqrt(rnd.random()), .687
        else:
            h_ = rnd.uniform(.626, .684); r_ = .092 + (h_ - .62) * .22
        t = np.linspace(0, math.pi, 6)
        m = lathe(np.column_stack([.0062 * np.sin(t), -.0095 * np.cos(t)]), step=.008).orient_out()
        m = m.rot('x', rnd.uniform(50, 130)).rot('z', rnd.uniform(0, 360)).move(r_ * math.cos(a), .055 + r_ * math.sin(a), h_)
        add(m, 'gloss', 6)
        R.parts[-1]['col'] = (.34, .155, .065)
    add(cyl(.134, .016, (0, .055, .735), .005, 48), 'gold')
    add(cyl(.126, .012, (0, .055, .750), .005, 48), 'blackglass')
    add(cyl(.018, .016, (0, .055, .762), .005, 24), 'gold')
    mug(R, x, y - .115 * k, z + .066 * k, 110)


def tub_chair(R, x, y, yaw):
    """Swivel armchair: cream shell in a champagne band over a lit plinth. Faces -y before yaw."""
    put = lambda m, mt, lm=1.2: R.add(m.rot('z', yaw).move(x, y, 0), mt, lm=lm)
    put(cyl(.36, .05, (0, 0, 0), .01, 48), 'darkmetal', .6)
    put(lathe([(.372, .052), (.372, .082)], step=.05, maxlen=9).orient_out(), 'glowsoft', .3)
    put(lathe(rounded([(0, .085), (.43, .085), (.455, .12), (.455, .20), (0, .20)], [0, .02, .03, .01, 0], 4, False), step=.05).orient_out(), 'champagne')
    # wrap-around shell: thickness and height taper to the front edges of the arms
    th = np.sort(np.r_[np.linspace(-118, 118, 41), [q * k for q in (121, 123.5, 125.5, 127, 128) for k in (-1, 1)]])
    def wrap(ro, ri, z0, hi, lo, r):
        G = []
        for a in th:
            f = (abs(a) / 128) ** 2.2
            top = hi + (lo - hi) * f
            sec = rounded([(ri, z0), (ro, z0), (ro + .02, top), (ri + .015, top)], [.01, .01, r, r], 7)
            if r > .03 and abs(a) > 118:               # padded arms end in a soft curve
                e, c_ = math.sqrt(max(0, 1 - ((abs(a) - 118) / 10) ** 2)), sec.mean(0)
                sec = c_ + (sec - c_) * (.45 + .55 * e)
            t = math.radians(a)
            G.append(np.column_stack([np.sin(t) * sec[:, 0], np.cos(t) * sec[:, 0], sec[:, 1]]))
        G = A(G)
        return grid(G, closed_v=True), fan(G[0]), fan(G[-1])
    for (ro, ri, z0, hi, lo, r), mt in (((.475, .452, .16, .66, .47, .008), 'champagne'), ((.450, .305, .18, .80, .60, .068), 'leather')):
        g, a, b = wrap(ro, ri, z0, hi, lo, r)
        if g.V[g.F[0][:3]].size:
            f = g.F[len(g.F) // 2]; v = g.V
            cen = v[f[f >= 0]].mean(0)
            rad = np.hypot(cen[0], cen[1]); mid = (ro + ri) / 2
            want = A([cen[0] / rad, cen[1] / rad, 0]) * (1 if rad > mid else -1)
            nn = np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[1]])
            if abs(nn @ want) > 1e-12 and nn @ want < 0:
                g = g.flip()
        put(g, mt)
        for c, sg in ((a, -1), (b, 1)):
            e = c.V.mean(0); t = math.radians(128 * sg)
            put(c.orient_to(e + A([math.cos(t) * sg, -math.sin(t) * sg, 0]) * 3), mt)
    s = A([(.288 * math.sin(t), -.05 + (.30 if math.cos(t) > 0 else .36) * math.cos(t)) for t in np.linspace(0, -TAU, 64, endpoint=False)])
    put(pillow(s, .205, .050, .055, rings=8).move(0, -.03, .20), 'leather', 1.4)
    put(tube(P3(s * (.985, .985), .332) - (0, .03, 0), .0055, 6, closed=True), 'leather', .5)
    R.disc(x, y, .50)


def fruit(R, x, y, z, rnd):
    bowl(R, x, y, z, .19, 'steel')
    def ball(r, p, col):
        t = np.linspace(0, math.pi, 12)
        R.add(lathe(np.column_stack([r * np.sin(t), -r * np.cos(t) * .94]), step=.012).orient_out().move(*p), 'gloss', lm=1.3, col=col)
    ball(.042, (x - .07, y - .03, z + .11), (.75, .30, .03)); ball(.043, (x + .02, y + .07, z + .115), (.50, .03, .025))
    ball(.040, (x - .05, y + .06, z + .12), (.60, .08, .03)); ball(.040, (x + .02, y - .06, z + .10), (.72, .34, .04))
    for i in range(22):
        ball(.013, (x + .09 + rnd.uniform(-.04, .04), y + rnd.uniform(-.05, .05), z + .10 + rnd.uniform(0, .05)), (.26, .36, .05))


def bar_stool(R, x, y):
    R.add(lathe([(0, 0), (.20, 0), (.20, .015), (.04, .04), (.022, .06), (.022, .64), (0, .64)], (x, y), step=.03).orient_out(), 'champagne')
    R.add(lathe(rounded([(.15, .24), (.17, .24), (.17, .26), (.15, .26)], .006, 2), (x, y), step=.03), 'champagne', lm=.6)
    R.add(pillow(ellipse(.19, .19), .07, .02, .03).move(x, y, .64), 'leather', lm=1.3)
    R.add(cyl(.194, .02, (x, y, .632), .006, 40), 'gold', lm=.8)
    R.disc(x, y, .2)


# --------------------------------------------------------- observation deck
def deck():
    R = Room('deck', 4096)
    R.doors = []
    rnd = random.Random(8)
    cx, cy, r = 14.0, -22.4, 5.6
    vx = CX + HW + .42                       # vestibule start
    H = .98                                  # parapet height
    # parapet with consoles, full circle except the entrance
    a0, a1 = -90 + 13.2, 270 - 13.2          # degrees from +Y clockwise
    mk = lambda pr, mat, lm=1.0, b0=a0, b1=a1: R.add(lathe(pr, (cx, cy), a0=b0, a1=b1, step=.12, maxlen=3).orient_to((cx, cy, 1.4)), mat, lm=lm)
    mk([(r, 0), (r, .06)], 'champagne')
    mk([(r, .06), (r, .60), (r - .05, .64)], 'ivory')
    mk(rounded([(r - .05, .64), (r - .10, .64), (r - .11, .70), (r - .06, .745)], [0, .015, .02, 0], 3, False), 'champagne')
    mk([(r - .06, .745), (r + .30, 1.06)], 'rubber', .3)
    mk(rounded([(r + .29, 1.055), (r + .32, 1.10), (r + .62, 1.10)], [0, .02, 0], 4, False), 'champagne', 1.2)
    n = 24
    for i in range(n):
        w = (a1 - a0) / n
        if i % 4 == 3:
            mk(rounded([(r - .058, .748), (r - .065, .765), (r + .285, 1.075), (r + .30, 1.06)], [0, .01, .01, 0], 2, False), 'champagne', 1, a0 + i * w, a0 + (i + 1) * w)
            continue
        th = np.radians(np.linspace(a0 + i * w + .3, a0 + (i + 1) * w - .3, 6))
        t = np.linspace(0, 1, 3)
        rr, zz = r - .058 + .345 * t, .752 + .306 * t
        P = np.stack([cx + np.outer(np.sin(th), rr), cy + np.outer(np.cos(th), rr), np.broadcast_to(zz, (6, 3))], 2)
        quad_screen(R, P, (i * 5 + 1) % 12, (cx, cy, 2.2))
    e = arc(cx, cy, r - .005, a0, a1, .1)
    N = np.column_stack([-(e - (cx, cy)) / r, np.zeros(len(e))])
    for z in (.61, .10):
        R.add(sweep([(-.02, -.01), (.02, -.01), (.02, .012), (-.02, .012)], P3(e, z), normals=N), 'glow' if z < .3 else 'glowsoft', lm=.25)
    # dome skeleton: meridians and parallels; the outer shell of the ship has its own
    R.node = 'ribs'
    dr, dz, z0 = r + .55, 5.0, 1.08
    for k in range(12):
        a = math.radians(k * 30 + 15)
        t = np.linspace(0, math.pi / 2 * .86, 30)
        P = np.column_stack([cx + dr * np.cos(t) * math.sin(a), cy + dr * np.cos(t) * math.cos(a), z0 + dz * np.sin(t)])
        c = A([cx, cy, z0 + 1])
        N = c - P; N /= np.linalg.norm(N, axis=1, keepdims=True)
        R.add(sweep(rounded([(-.15, -.06), (.15, -.06), (.10, .15), (-.10, .15)], .035, 4), P, normals=N), 'champagne')
        R.add(sweep(rounded([(-.018, .148), (.018, .148), (.018, .158), (-.018, .158)], .003, 1), P, normals=N), 'gold', lm=.4)
    for t in (.30, .72, 1.35):
        rr, z = dr * math.cos(t), z0 + dz * math.sin(t)
        L = arc(cx, cy, rr, 0, 360, .12)[:-1]
        P = P3(L, z)
        N = A([cx, cy, z0 + 1]) - P; N /= np.linalg.norm(N, axis=1, keepdims=True)
        R.add(sweep(rounded([(-.12, -.06), (.12, -.06), (.08, .13), (-.08, .13)], .03, 4), P, normals=N, closed=True), 'champagne')
        if t > .5:
            R.add(sweep([(-.028, .128), (.028, .128), (.028, .142), (-.028, .142)], P, normals=N, closed=True), 'glow', lm=.3)
    # lift cabin: it comes up from the corridor to the back of the ship
    R.node = 'cabin'
    x1 = cx - r * math.cos(math.radians(13.2)) + .06
    hw = r * math.sin(math.radians(13.2))
    pr = rounded([(-hw, 0), (-hw, 2.55), (hw, 2.55), (hw, 0)], [0, .6, .6, 0], 10, False)
    xs = np.linspace(vx, x1 + .3, 12)
    G = np.stack([np.column_stack([np.full(len(pr), x), cy + pr[:, 0], pr[:, 1]]) for x in xs], 0)
    R.add(grid(resample_g(G)).orient_to((vx + .5, cy, 1.2)), 'ivory')
    oo = np.vstack([pr, rounded([(hw + .20, 0), (hw + .20, 2.75), (-hw - .20, 2.75), (-hw - .20, 0)], [0, .7, .7, 0], 10, False)])
    m = plate(oo, cell=.2, fmap=lambda q, d: np.stack([np.full(len(q), x1 + .3 + d), cy + q[:, 0], q[:, 1]], 1))
    R.add(m.orient_to((cx, cy, 1.5)), 'champagne')
    xd = x1 - .05                            # plane of the upper door
    for x in (vx + .62, xd - .72):
        P = np.column_stack([np.full(len(pr), x), cy + pr[:, 0], pr[:, 1]])
        N = A([x, cy, 1.25]) - P; N[:, 0] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True)
        R.add(sweep(rounded([(-.10, -.02), (.10, -.02), (.08, .05), (-.08, .05)], .015, 2), P, normals=N), 'ivory')
        strip(R, P + N * .052, .05, up=N)
    end = arch(1.5, 2.12, .5, 0, 0)
    m = plate(rounded([(-hw - .05, 0), (hw + .05, 0), (hw + .05, 2.6), (-hw - .05, 2.6)], 0), [end], cell=.2, fmap=lambda q, d: np.stack([np.full(len(q), vx + d), cy + q[:, 0], q[:, 1]], 1))
    R.add(m.orient_to((cx, cy, 1.2)), 'ivory')
    Fe = lambda q, d: np.stack([np.full(len(q), vx + d), cy + q[:, 0], q[:, 1]], 1)
    rim(R, Fe, end, .10, .06); reveal(R, Fe, offset(end, -.010), .44)   # reaches past the door leaf
    for sd in (-1, 1):
        Fd = lambda q, d, sd=sd: np.stack([np.full(len(q), xd + sd * (.14 + d)), cy + q[:, 0], q[:, 1]], 1)
        R.add(plate(rounded([(-hw - .05, 0), (hw + .05, 0), (hw + .05, 2.6), (-hw - .05, 2.6)], 0), [end], cell=.2, fmap=Fd).orient_to((xd + sd * 3, cy, 1.2)), 'ivory')
        rim(R, Fd, end, .10, .06)
        if sd < 0:
            reveal(R, Fd, offset(end, -.010), .28)
    # cabin: padded wall panels, a hand rail and a call panel on both sides
    for sd in (-1, 1):
        Fw = lambda q, d, sd=sd: np.stack([vx + q[:, 0], np.full(len(q), cy + sd * (hw - d)), q[:, 1]], 1)
        for k in range(3):
            o = rrect(.56, 1.24, .10, .98 + k * .66, 1.34)
            R.add(plate(offset(o, -.02), (), lambda q, d: Fw(q, d + .02), cell=.2).orient_to((vx + 1.5, cy, 1.3)), 'leather')
            rim(R, Fw, o, .035, .03)
        R.add(tube(Fw(A([(.66, .98), (1.64, .98), (2.62, .98)]), .09), .022, 12), 'gold', lm=.6)
        for q in (.72, 1.64, 2.56):
            R.add(tube(np.concatenate([Fw(A([(q, .98)]), .0), Fw(A([(q, .98)]), .09)]), .012, 8), 'gold', lm=.5)
        lit_seam(R, Fw, .55, 2.45, .2, .04)
    R.add(lathe([(.30, 2.535), (.34, 2.50), (.40, 2.50), (.42, 2.55)], (vx + 1.55, cy), step=.06).orient_to((vx + 1.5, cy, 0)), 'champagne', lm=.6)
    R.add(cyl(.30, .02, (vx + 1.55, cy, 2.52), .004, 48), 'glow', lm=.5)
    # its housing, seen from the deck
    po = resample(rounded([(hw + .20, 0), (hw + .20, 2.75), (-hw - .20, 2.75), (-hw - .20, 0)], [0, .7, .7, 0], 10, False), .2)
    G = np.stack([np.column_stack([np.full(len(po), x), cy + po[:, 0], po[:, 1]]) for x in np.linspace(vx + .1, x1 + .3, 8)], 0)
    m = grid(G); m = m.orient_to((vx + 1.5, cy, 1.2)); R.add(Mesh(m.V, m.F[:, ::-1].copy() if (m.F >= 0).all() else m.F, m.UV[:, ::-1].copy(), m.C), 'champagne', lm=.4)
    R.node = ''
    # floor, inlays, centre bench and sculpted pedestals
    floor(R, arc(cx, cy, r + .02, 0, 360, .3)[:-1], 'stone')
    floor(R, [(vx - .3, cy - hw), (x1 + .4, cy - hw), (x1 + .4, cy + hw), (vx - .3, cy + hw)], 'stone', -.001)
    for rr in (1.9, 3.6, 3.68):
        R.add(lathe([(rr, .0015), (rr + .014, .0015)], (cx, cy), step=.1).orient_to((cx, cy, 9)), 'gold', lm=.3)
    sofa(R, arc(cx, cy, .72, 0, 180, .12), (1, 0), back=.70)
    sofa(R, arc(cx, cy, .72, 180, 360, .12), (-1, 0), back=.70)
    R.add(cyl(.67, .05, (cx, cy, .66), .015, 80), 'champagne')
    rug(R, cx, cy, 2.05, cols=(NIGHT, CREAM, NIGHT, RUST, OCHRE, NIGHT))
    for a_, c_, s_ in ((-62, RUST, .44), (-40, CREAM, .38), (118, GREEN, .44), (200, OCHRE, .42)):
        cushion(R, cx + 1.02 * math.sin(math.radians(a_)), cy + 1.02 * math.cos(math.radians(a_)), .46, -a_ + 180, c_, s_)
    t_ = math.radians(-118); drape(R, (cx + .72 * math.sin(t_), cy + .72 * math.cos(t_)), (math.sin(t_), math.cos(t_)), .55, CREAM, (NIGHT, RUST), 9, back=.70)
    lamp(R, cx - .40, cy + .22, .71, .9); candles(R, cx - .36, cy - .28, .71, 11); cup(R, cx + .30, cy - .40, .71, 50); book_stack(R, cx + .34, cy + .36, .71, rnd, 3)
    v = vase(R, cx, cy, .70, .20, 'steel'); bush(R, cx, cy, v, rnd, 170, .75, .5, .09)
    for a in (50, 130, 230, 310):
        x, y = cx + 4.3 * math.sin(math.radians(a)), cy + 4.3 * math.cos(math.radians(a))
        R.add(lathe(spline([(.26, 0), (.25, .05), (.17, .16), (.14, .5), (.20, .86), (.30, .96), (.30, 1.0), (0, 1.0)], .03), (x, y), step=.03).orient_out(), 'champagne', lm=1.2)
        R.add(lathe([(.18, .165), (.195, .165), (.195, .185), (.18, .185)], (x, y), step=.03), 'glow', lm=.3)
        R.add(cyl(.11, .05, (x, y, 1.0), .015, 32), 'steel', lm=1.2)
        R.add(cyl(.05, .02, (x, y, 1.05), .006, 24), 'shade', lm=.4)
        for k in range(8):                               # vertical light slots
            q = math.radians(45 * k)
            d_ = A([math.sin(q), math.cos(q), 0])
            P = np.stack([A([x, y, zz]) + d_ * rr for zz, rr in ((.30, .1475), (.50, .1405), (.70, .163))])
            strip(R, P, .016, up=d_, lip=None)
        R.disc(x, y, .30)
    q = arc(cx, cy, r - .10, a0, a1, .5)
    R.wall(*q)
    R.wall((vx - .4, cy - hw), (x1, cy - hw)); R.wall((vx - .4, cy + hw), (x1, cy + hw))
    for s in (-1, 1):
        for x in (vx, xd):
            R.wall((x, cy + s * .75), (x, cy + s * hw))
    slide_door(R, 'lift', xd, cy, 'x', 1.56, 2.2, .5)
    R.probes = [(cx - 2.6, cy, 1.7)]
    R.bounds = [(cx - r - .4, cy - r - .4, 0, cx + r + .4, cy + r + .4, 6)]
    return R


def resample_g(G):
    return np.stack([resample(g, .15) for g in G], 0)


# -------------------------------------------------------------- engineering
def engine():
    R = Room('engine', 4096)
    R.doors = []
    cx, cy, r, H = -5.6, -34.3, 7.4, 9.2
    x1 = CX - HW - .42
    hw = 1.25
    ah = math.degrees(math.asin(hw / r))
    a0, a1 = 90 + ah, 450 - ah
    mk = lambda pr, mat, lm=1.0, b0=a0, b1=a1, st=.2: R.add(lathe(pr, (cx, cy), a0=b0, a1=b1, step=st, maxlen=4).orient_to((cx, cy, 4)), mat, lm=lm)
    # stepped drum wall
    mk(rounded([(r, 0), (r, 3.05), (r + .5, 3.05)], [0, .1, 0], 4, False), 'bronze')
    mk([(r + .5, 3.05), (r + .5, 6.15)], 'darkmetal')
    mk(rounded([(r + .5, 6.15), (r - .2, 6.3), (r - .2, 6.9), (r - .9, 7.6), (r - 2.6, 8.7), (2.2, H)], [0, .1, .2, .3, .3, 0], 5, False), 'darkmetal', 1, 0, 360)
    mk([(r + .5, 3.05), (r + .5, 6.15)], 'darkmetal', .8, 90 - ah, 90 + ah)
    mk([(r, 2.55), (r, 3.05), (r + .5, 3.05)], 'bronze', 1, 90 - ah, 90 + ah)
    for i in range(24):                                # structural ribs
        a = 15 * i + 7.5
        inn = [(r - .02, 0), (r - .22, .12), (r - .22, 2.7), (r + .05, 3.0)]
        if abs((a - 90 + 180) % 360 - 180) < ah + 4:
            continue
        up = [(r - .18, 6.3), (r - .42, 6.8), (r - 1.1, 7.5), (r - 2.8, 8.55), (2.4, H - .12)]
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        for q in (inn, up) if i % 2 == 0 else (inn,):
            L = resample(rounded(q, .18, 4, False), .15)
            P = np.column_stack([cx + L[:, 0] * s, cy + L[:, 0] * c, L[:, 1]])
            t = np.gradient(L, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
            n = np.column_stack([-t[:, 1] * s, -t[:, 1] * c, t[:, 0]])
            R.add(sweep(rounded([(-.10, -.10), (.10, -.10), (.07, .07), (-.07, .07)], [0, 0, .02, .02], 3), P, normals=n), 'champagne')
        if i % 2 == 0:
            L = np.column_stack([np.full(12, r - .225 - .07), np.linspace(.35, 2.6, 12)])
            P = np.column_stack([cx + L[:, 0] * s, cy + L[:, 0] * c, L[:, 1]])
            strip(R, P, .04, up=(-s, -c, 0))
    # upper gallery ring
    g0, g1 = r - 1.25, r + .5
    z = 3.55
    mk2 = lambda pr, mat, lm=1.0: R.add(lathe(pr, (cx, cy), step=.2, maxlen=4), mat, lm=lm)
    R.add(lathe([(g0, z), (g1, z)], (cx, cy), step=.2, maxlen=4).orient_to((cx, cy, 99)), 'grate')
    R.add(lathe([(g0, z - .16), (g1, z - .16)], (cx, cy), step=.2, maxlen=4).orient_to((cx, cy, -99)), 'steel')
    R.add(lathe(rounded([(g0, z - .20), (g0 + .04, z - .20), (g0 + .04, z + .05), (g0 - .04, z + .05), (g0 - .04, z - .20)], .01, 2), (cx, cy), step=.15, maxlen=4), 'champagne')
    e = arc(cx, cy, g0 - .045, 0, 360, .15)[:-1]
    N = np.column_stack([-(e - (cx, cy)) / (g0 - .045), np.zeros(len(e))])
    R.add(sweep([(-.03, -.01), (.03, -.01), (.03, .012), (-.03, .012)], P3(e, z - .07), normals=N, closed=True), 'glow', lm=.25)
    rail(R, P3(arc(cx, cy, g0 + .03, 0, 360, .25)[:-1], z), 1.0, 1.5, closed=True)
    z2 = 6.32                                            # narrow service gallery under the dome
    for (ra, rb, za, up_, mt) in ((r - 1.05, r + .1, z2, 99, 'grate'), (r - 1.05, r + .1, z2 - .12, -99, 'steel')):
        R.add(lathe([(ra, za), (rb, za)], (cx, cy), step=.2, maxlen=4).orient_to((cx, cy, up_)), mt)
    R.add(lathe(rounded([(r - 1.09, z2 - .16), (r - 1.01, z2 - .16), (r - 1.01, z2 + .05), (r - 1.09, z2 + .05)], .01, 2), (cx, cy), step=.15, maxlen=4), 'champagne')
    e = arc(cx, cy, r - 1.095, 0, 360, .15)[:-1]
    N = np.column_stack([-(e - (cx, cy)) / (r - 1.095), np.zeros(len(e))])
    R.add(sweep([(-.025, -.01), (.025, -.01), (.025, .012), (-.025, .012)], P3(e, z2 - .055), normals=N, closed=True), 'glowsoft', lm=.25)
    rail(R, P3(arc(cx, cy, r - 1.02, 0, 360, .25)[:-1], z2), .9, 1.5, closed=True)
    # gallery wall panels and amber conduits
    for i in range(12):
        a = 30 * i
        th = np.radians(np.linspace(a - 5, a + 5, 6))
        P = np.stack([cx + np.outer(np.sin(th), [r + .47] * 2), cy + np.outer(np.cos(th), [r + .47] * 2), np.broadcast_to([4.5, 5.2], (6, 2))], 2)
        quad_screen(R, P, (i * 7) % 12, (cx, cy, 5))
        for off, rad, mat in ((7.5, .045, 'glowamber'), (9.4, .07, 'champagne'), (11.2, .05, 'steel'), (13, .085, 'champagne'), (15, .04, 'gold'), (-7.4, .06, 'steel'), (-9.4, .09, 'champagne'), (-11.4, .045, 'glowamber'), (-13.2, .05, 'steel')):
            q = math.radians(a + off)
            L = rounded([(r + .38, 3.6), (r + .38, 5.9), (r - .55, 6.6), (r - .55, 6.9)], .2, 4, False)
            P = np.column_stack([cx + L[:, 0] * math.sin(q), cy + L[:, 0] * math.cos(q), L[:, 1]])
            R.add(tube(P, rad, 10, up=(math.cos(q), -math.sin(q), .01)), mat, lm=.6 if mat != 'glowamber' else .25)
    # the core
    cz = [(1.05, 3.15), (3.45, 5.75), (6.05, 8.2)]
    base = rounded([(3.0, 0), (3.0, .16), (2.55, .20), (2.45, .62), (1.95, .82), (1.75, 1.05), (1.25, 1.05)], [0, .03, .05, .08, .08, .05, 0], 4, False)
    R.add(lathe(base, (cx, cy), step=.12, maxlen=3).orient_to((cx, cy + 50, 30)), 'steel', lm=1.2)
    for zz, rr in ((.10, 3.006), (.40, 2.505)):
        e = arc(cx, cy, rr, 0, 360, .12)[:-1]
        N = np.column_stack([(e - (cx, cy)) / rr, np.zeros(len(e))])
        R.add(sweep([(-.03, -.01), (.03, -.01), (.03, .014), (-.03, .014)], P3(e, zz), normals=N, closed=True), 'glow', lm=.25)
    for i in range(12):                                # base readouts
        a = 30 * i + 15
        th = np.radians(np.linspace(a - 9, a + 9, 7))
        P = np.stack([cx + np.outer(np.sin(th), [2.40, 2.04]), cy + np.outer(np.cos(th), [2.40, 2.04]), np.broadcast_to([.655, .795], (7, 2))], 2)
        out_ = A([math.sin(math.radians(a)), math.cos(math.radians(a)), 2.4]) / 2.6
        quad_screen(R, P + out_ * .030, (i * 5) % 12, (cx + 9 * math.sin(math.radians(a)), cy + 9 * math.cos(math.radians(a)), 6))
        L = resample(np.vstack([P[:, 0], P[::-1, 1]]), .05, True)      # raised bezel
        R.add(sweep(rounded([(-.026, -.03), (.026, -.03), (.020, .052), (-.020, .052)], [0, 0, .008, .008], 2), L, normals=np.tile(out_, (len(L), 1)), closed=True), 'darkmetal', lm=.6)
    for z0, z1 in cz:
        R.add(lathe([(1.02, z0), (1.02, z1)], (cx, cy), step=.1, maxlen=9).orient_to((cx, cy + 60, 2)), 'core', lm=.1, uv0=None, node='core')
        for k in range(4):
            zz = z0 + (z1 - z0) * (k + .5) / 4
            R.add(lathe(rounded([(1.03, zz - .015), (1.10, zz - .015), (1.10, zz + .015), (1.03, zz + .015)], .005, 1), (cx, cy), step=.1).orient_out(), 'champagne', lm=.4)
        for k in range(8):
            a = math.radians(45 * k)
            wide = k % 2 == 0                            # four broad frame posts, four slim ones
            b_ = lambda m, mt, lm=1.0: R.add(m.rot('z', math.degrees(-a)).move(cx, cy), mt, lm=lm)
            b_(rbox(.34 if wide else .13, .20 if wide else .12, z1 - z0 + .1, .04, 3).move(0, 1.25, z0 - .05), 'champagne' if wide else 'steel')
            if wide:
                b_(rbox(.20, .03, z1 - z0 - .30, .012, 2).move(0, 1.35, z0 + .15), 'bronze', .8)
                for zz in (z0 + .30, z1 - .42):
                    b_(rbox(.10, .02, .12, .006, 2).move(0, 1.366, zz), 'glow', .3)
    for zz, h in ((3.15, .30), (5.75, .30)):
        ring = rounded([(1.0, zz), (1.42, zz), (1.55, zz + .05), (1.55, zz + h - .05), (1.42, zz + h), (1.0, zz + h)], [0, .03, .04, .04, .03, 0], 3)
        R.add(lathe(ring, (cx, cy), step=.12).orient_out(), 'champagne', lm=1)
        for k in range(6):
            t = np.linspace(k * 60 + 8, k * 60 + 40, 10)
            e = np.stack([cx + 1.555 * np.sin(np.radians(t)), cy + 1.555 * np.cos(np.radians(t))], 1)
            N = np.column_stack([(e - (cx, cy)) / 1.555, np.zeros(10)])
            R.add(sweep([(-.025, -.01), (.025, -.01), (.025, .01), (-.025, .01)], P3(e, zz + h / 2), normals=N), 'glow', lm=.25)
    R.add(lathe(rounded([(1.0, 8.2), (1.5, 8.2), (2.3, 8.6), (2.4, H + .05)], [0, .05, .1, 0], 4, False), (cx, cy), step=.12).orient_to((cx, cy, -20)), 'champagne')
    # radial braces and conduits from core to gallery
    for i in range(6):
        a = 60 * i + 30
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        L = rounded([(1.5, 5.9), (2.6, 5.9), (3.6, 6.7), (r - .5, 6.7)], .5, 6, False)
        P = np.column_stack([cx + L[:, 0] * s, cy + L[:, 0] * c, L[:, 1]])
        R.add(tube(P, .13, 14, up=(c, -s, .01)), 'champagne', lm=.8)
        R.add(tube(P + A([c * .22, -s * .22, .02]), .045, 10, up=(c, -s, .01)), 'glowamber', lm=.25)
        for q in (2.2, 4.4, 5.8):
            i0 = np.argmin(abs(L[:, 0] - q)); d = A([s, c, 0])
            R.add(tube(np.stack([P[i0] - d * .06, P[i0] + d * .06]), .165, 16), 'steel', lm=.6)
    # floor: stone ring, grate moat with glow, inner rail
    floor(R, arc(cx, cy, r + .02, 0, 360, .3)[:-1], 'deck', 0, [arc(cx, cy, 4.55, 0, 360, .3)[:-1]])
    R.add(lathe([(2.95, -.002), (4.55, -.002)], (cx, cy), step=.15, maxlen=4).orient_to((cx, cy, 99)), 'grate')
    R.add(lathe([(4.50, .002), (4.60, .002)], (cx, cy), step=.12, maxlen=4).orient_to((cx, cy, 99)), 'gold', lm=.6)
    rail(R, P3(arc(cx, cy, 4.0, 0, 360, .2)[:-1], 0), 1.02, 1.55, closed=True, lower=(.33, .62))
    # wall stations
    W = wallmap(arc(cx, cy, r - .0, 90 + ah + 2, 450 - ah - 2, .12))
    c0 = W(A([[5, 0]]), 1)[0, :2]
    sg = 1 if np.hypot(*(c0 - (cx, cy))) < r else -1
    Fw = lambda q, d: W(q, sg * d)
    arcl = math.radians(15) * r
    for i in range(24):
        a = 15 * i + 15
        rel = (a - (90 + ah + 2)) % 360
        s = math.radians(rel) * r
        if s < .9 or s > W.length - .9:
            continue
        if i % 2 == 0:
            wall_console(R, Fw, s, 1.35, ((i * 3) % 12, (i * 3 + 5) % 12), .78)
            wall_screen(R, Fw, s, 1.92, 1.05, .62, (i * 7 + 3) % 12)
        else:
            rim(R, Fw, rrect(1.15, 1.9, .12, s, 1.45), .05, .035)
            R.add(plate(rrect(1.0, 1.70, .06, s, 1.45), (), lambda q, d: Fw(q, d + .004), cell=.2).orient_to((cx, cy, 1.5)), 'rubber', lm=.6)
            for k in range(9):
                q = np.column_stack([np.linspace(s - .47, s + .47, 5), np.full(5, .74 + k * .178)])
                P = Fw(q, .0); N = (Fw(q, 1e-3) - P) / 1e-3
                R.add(sweep(rounded([(-.055, -.01), (.055, -.01), (.035, .035), (-.035, .035)], .008, 2), P, normals=N), 'steel', lm=.7)
        lit_seam(R, Fw, s - .72, s + .72, .10, .04)
    # vestibule
    vestibule(R, cx + r * math.cos(math.radians(ah)) - .02, x1, cy, hw, 2.55)
    xm = cx + r * math.cos(math.radians(ah)) - .02
    Fm = lambda q, d: np.stack([np.full(len(q), xm - d), cy + q[:, 0], q[:, 1]], 1)
    mouth = rounded([(-hw, 0), (hw, 0), (hw, 2.55), (-hw, 2.55)], [0, 0, .6, .6], 10)
    m = plate([(-hw - .01, 0), (hw + .01, 0), (hw + .01, 2.56), (-hw - .01, 2.56)], [mouth], Fm, cell=.2)
    R.add(m.orient_to((cx, cy, 1.5)), 'ivory')
    e = np.linspace(-hw, hw, 15)                          # soffit up to the round wall above the portal
    R.add(grid(np.stack([np.column_stack([np.full(15, xm), cy + e, np.full(15, 2.555)]),
                         np.column_stack([cx + np.sqrt(r * r - e * e) + .01, cy + e, np.full(15, 2.555)])], 1)).orient_to((cx, cy, -9)), 'ivory', lm=.5)
    portal = resample(rounded([(-hw - .02, .02), (-hw - .02, 2.58), (hw + .02, 2.58), (hw + .02, .02)], [0, .62, .62, 0], 12, False), .08)
    P = Fm(portal, .0); N = np.tile(A([-1., 0, 0]), (len(P), 1))
    R.add(sweep(rounded([(-.075, -.05), (.075, -.05), (.06, .07), (-.06, .07)], [0, 0, .025, .025], 3), P, normals=N), 'champagne', lm=.8)
    floor(R, [(cx + r * .97, cy - hw), (x1 + .3, cy - hw), (x1 + .3, cy + hw), (cx + r * .97, cy + hw)], 'deck', -.001)
    R.wall(*arc(cx, cy, r - .34, 90 + ah + 1, 450 - ah - 1, .7))
    R.disc(cx, cy, 4.08)
    R.pivots = {'core': [cx, cy]}
    rnd_ = random.Random(3)
    for a_ in (30, 150, 210, 330):
        planter(R, cx + 6.55 * math.sin(math.radians(a_)), cy + 6.55 * math.cos(math.radians(a_)), 0, rnd_)
    R.probes = [(cx + 5.6, cy, 1.7), (cx - 5.6, cy, 1.7)]
    R.bounds = [(cx - r, cy - r, 0, cx + r, cy + r, 8)] * 2
    return R


def vestibule(R, xa, xb, cy, hw, h, fit=.6):
    """Short lit passage between a corridor door (at xb) and a room (at xa)."""
    pr = resample(rounded([(-hw, 0), (-hw, h), (hw, h), (hw, 0)], [0, fit, fit, 0], 10, False), .15)
    xs = np.linspace(xa, xb, max(3, int(abs(xb - xa) / .2)))
    G = np.stack([np.column_stack([np.full(len(pr), x), cy + pr[:, 0], pr[:, 1]]) for x in xs], 0)
    R.add(grid(G).orient_to(((xa + xb) / 2, cy, 1.2)), 'ivory')
    x = (xa + xb) / 2
    P = np.column_stack([np.full(len(pr), x), cy + pr[:, 0], pr[:, 1]])
    N = A([x, cy, h / 2]) - P; N[:, 0] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True)
    strip(R, P + N * .004, .055, up=N)
    end = arch(1.5, 2.12, .5, 0, 0)
    sg = 1 if xa > xb else -1
    Fe = lambda q, d: np.stack([np.full(len(q), xb + sg * d), cy + q[:, 0], q[:, 1]], 1)
    m = plate([(-hw - .05, 0), (hw + .05, 0), (hw + .05, h + .05), (-hw - .05, h + .05)], [end], Fe, cell=.2)
    R.add(m.orient_to((xa, cy, 1.2)), 'ivory')
    rim(R, Fe, end, .10, .06); reveal(R, Fe, offset(end, -.010), .44)   # reaches past the door leaf
    for s in (-1, 1):
        R.wall((xa, cy + s * (hw - .02)), (xb, cy + s * (hw - .02)))
        R.wall((xb, cy + s * .75), (xb, cy + s * hw))


# ------------------------------------------------------------------ airlock
def airlock():
    R = Room('airlock', 2048)
    R.doors = []
    cy = -37.7
    xa = CX + HW + .42
    xb = xa + 5.6
    r, cz = 1.95, 1.45
    ang = np.radians(np.linspace(-138, 138, 46))          # open at the floor
    ring = lambda rr: np.stack([rr * np.sin(ang), cz + rr * np.cos(ang)], 1)
    n = 5
    for i in range(n):                                   # heavy segments
        x0, x1 = xa + (xb - xa) * i / n, xa + (xb - xa) * (i + 1) / n
        for xs, rr, mat in (((x0 + .10, x1 - .10), r, 'steel'),):
            G = np.stack([np.column_stack([np.full(46, x), cy + ring(rr)[:, 0], ring(rr)[:, 1]]) for x in np.linspace(*xs, 5)], 0)
            R.add(grid(G).orient_to(((x0 + x1) / 2, cy, cz)), mat)
        for k in np.radians(np.arange(-120, 121, 30)):   # panel ribs
            P = np.column_stack([np.linspace(x0 + .12, x1 - .12, 4), np.full(4, cy + (r - .004) * math.sin(k)), np.full(4, cz + (r - .004) * math.cos(k))])
            R.add(sweep([(-.006, -.004), (.006, -.004), (.006, .004), (-.006, .004)], P, up=(0, -math.sin(k), -math.cos(k))), 'darkmetal', lm=.2)
        c = ring(r)
        P = np.column_stack([np.full(46, x0), cy + c[:, 0], c[:, 1]])
        N = np.column_stack([np.zeros(46), -np.sin(ang), -np.cos(ang)])
        R.add(sweep(rounded([(-.13, -.02), (.13, -.02), (.10, .13), (-.10, .13)], [0, 0, .03, .03], 4), P, normals=N), 'champagne')
        strip(R, P + N * .132, .05, up=N)
    # inner side: bulkhead towards the corridor
    disc = resample(np.vstack([ring(r + .03)]), .2)
    disc[:, 1] = np.maximum(disc[:, 1], -.02)
    end = arch(1.5, 2.12, .5, 0, 0)
    Fe = lambda q, d: np.stack([np.full(len(q), xa + d), cy + q[:, 0], q[:, 1]], 1)
    R.add(plate(disc, [end], Fe, cell=.2).orient_to((xb, cy, 1.4)), 'steel')
    rim(R, Fe, end, .10, .06); reveal(R, Fe, offset(end, -.010), .44)   # reaches past the door leaf
    # outer hatch: round door with radial bolts and porthole
    Fd = lambda q, d: np.stack([np.full(len(q), xb - d), cy + q[:, 0], cz + q[:, 1]], 1)
    big = ellipse(1.62, 1.62, 0, 0, 64)
    frame = ellipse(2.3, 2.3, 0, 0, 64)
    R.add(plate(frame, [big], Fd, cell=.25).orient_to((xa, cy, cz)), 'steel')
    reveal(R, Fd, big, .16, 'darkmetal')
    rim(R, Fd, big, .10, .06)
    port = ellipse(.40, .40, 0, 0, 40)
    Fh = lambda q, d: Fd(q, d - .10)
    R.add(plate(ellipse(1.60, 1.60, 0, 0, 64), [port], Fh, cell=.25).orient_to((xa, cy, cz)), 'steel', lm=1.3)
    for rr, w, h, mat in ((1.40, .14, .05, 'steel'), (1.02, .05, .03, 'darkmetal'), (.62, .10, .05, 'steel'), (.47, .10, .09, 'gold')):
        rim(R, Fh, ellipse(rr, rr, 0, 0, 56), w, h, mat, inset=w / 2)
    reveal(R, Fh, port, .20, 'champagne')
    for k in range(8):
        a = math.radians(45 * k + 22.5)
        tp = lambda z, w, d: ring_xy(0, 0, z, w, d, 28, 5)
        m = loft([tp(.70, .075, .08), tp(.72, .085, .10), tp(1.18, .115, .12), tp(1.20, .11, .11)])
        m2 = loft([tp(1.20, .15, .13), tp(1.22, .165, .15), tp(1.50, .185, .16), tp(1.52, .175, .15)])
        for mm, mt in ((m, 'gold'), (m2, 'steel')):
            R.add(mm.rot('z', 90).rot('x', math.degrees(-a)).move(xb + .06, cy, cz), mt, lm=1.4)
    # control panels and status lights
    for s in (-1, 1):
        k = math.radians(78 * s)
        for i, zz in enumerate((1.25, 1.75)):
            yy = cy + s * math.sqrt(r * r - (zz - cz) ** 2) - s * .05
            X = np.linspace(xb - 2.00, xb - 1.36, 5)
            P = np.stack([np.column_stack([X, np.full(5, yy), np.full(5, z)]) for z in (zz - .2, zz + .2)], 1)
            quad_screen(R, P, 2 + i * 5 + (s > 0) * 3, (xb - 1.68, cy, zz))
            R.add(rbox(.72, .05, .46, .015, 2).move(xb - 1.68, yy + s * .034, zz - .23), 'champagne')
        for zz, mt in ((1.72, 'cyan'), (1.50, 'red')):
            yy = cy + s * 1.80
            R.add(rbox(.05, .09, .15, .012, 2).move(xb - .03, yy, zz - .075), mt, lm=.3)
            R.add(rbox(.04, .12, .19, .012, 2).move(xb - .015, yy, zz - .095), 'champagne', lm=.8)
    zf = .16
    y = math.sqrt(r * r - (cz - 0) ** 2)
    floor(R, [(xa - .3, cy - y - .1), (xb + .1, cy - y - .1), (xb + .1, cy + y + .1), (xa - .3, cy + y + .1)], 'grate')
    for s in (-1, 1):
        strip(R, P3([(xa + .1, cy + s * (y - .10)), (xb - .1, cy + s * (y - .10))], .003), .04)
        rail(R, [(xa + .4, cy + s * 1.42), (xb - .35, cy + s * 1.42)], .95, 1.6, lower=())
    R.wall((xa, cy - 1.35), (xb - .3, cy - 1.35)); R.wall((xa, cy + 1.35), (xb - .3, cy + 1.35))
    R.wall((xb - .3, cy - 1.4), (xb - .3, cy + 1.4))
    for s in (-1, 1):
        R.wall((xa, cy + s * .75), (xa, cy + s * 1.4))
    R.probes = [(xb - 2.4, cy, 1.45)]
    R.bounds = [(xa, cy - r, 0, xb, cy + r, cz + r)]
    return R


# ------------------------------------------------------------------- hangar
def hangar():
    R = Room('hangar', 4096)
    R.doors = []
    X0, X1, YA, YB, H = -12.5, 12.5, -72.0, -48.4, 7.6
    cx = (X0 + X1) / 2
    # chamfered hull section swept bow to stern
    sec = rounded([(X1, 0), (X1, 5.2), (X1 - 2.4, H), (X0 + 2.4, H), (X0, 5.2), (X0, 0)], [0, .8, .9, .9, .8, 0], 6, False)
    sec = resample(sec, .5)
    ys = np.linspace(YB, YA, 48)
    zw = 4.86                                            # the walls below are sheets with the two gates
    up = np.vstack([[X1, zw], sec[sec[:, 1] > zw + .01], [X0, zw]])
    G = np.stack([np.column_stack([up[:, 0], np.full(len(up), y), up[:, 1]]) for y in ys], 0)
    R.add(grid(G).orient_to((cx, (YA + YB) / 2, 2)), 'ivory')
    T = np.gradient(sec, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    nrm = np.column_stack([-T[:, 1], np.zeros(len(sec)), T[:, 0]])
    bays = 6
    for i in range(bays + 1):                            # portal frames
        y = YB - .35 - (YB - YA - .7) * i / bays
        g_ = sec[:, 1] > (5.02 if 1 <= i <= 3 else -1)   # the frames at the gates start above them
        P = np.column_stack([sec[:, 0], np.full(len(sec), y), sec[:, 1]])[g_]
        s, nr = sec[g_], nrm[g_]
        R.add(sweep(rounded([(-.34, -.05), (.34, -.05), (.24, .42), (-.24, .42)], [0, 0, .06, .06], 4), P, normals=nr), 'champagne')
        k = (s[:, 1] > .5)
        R.add(sweep([(-.05, -.01), (.05, -.01), (.05, .014), (-.05, .014)], (P + nr * .42)[k], normals=nr[k]), 'glow', lm=.25)
        for q in (-.25, .25):
            R.add(sweep(rounded([(q - .02, .38), (q + .02, .38), (q + .02, .43), (q - .02, .43)], .006, 1), P, normals=nr), 'steel', lm=.4)
    # vault lining: framed panels and louvres on both slopes, vents between the light strips
    ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))]
    Fv = lambda q, d: np.column_stack([np.interp(q[:, 1], ls, sec[:, 0]) + d * np.interp(q[:, 1], ls, nrm[:, 0]), q[:, 0],
                                       np.interp(q[:, 1], ls, sec[:, 1]) + d * np.interp(q[:, 1], ls, nrm[:, 2])])
    for i in range(bays):
        y = YB - .35 - (YB - YA - .7) * (i + .5) / bays
        for sm in (6.87, ls[-1] - 6.87):
            o = rounded([(y - 1.15, sm - 1.15), (y + 1.15, sm - 1.15), (y + 1.15, sm + .75), (y + .75, sm + 1.15), (y - .75, sm + 1.15), (y - 1.15, sm + .75)] if sm < 10 else
                        [(y - 1.15, sm - .75), (y - .75, sm - 1.15), (y + .75, sm - 1.15), (y + 1.15, sm - .75), (y + 1.15, sm + 1.15), (y - 1.15, sm + 1.15)], .12, 4)
            m = plate(offset(o, -.03), (), lambda q, d: Fv(q, d + .018), cell=.5)
            R.add(m.orient_to((cx, y, 2)), 'steel' if i % 2 else 'champagne', lm=.8)
            pw, nw = outline_on(Fv, o, .0, .12)
            R.add(swp_n(rounded([(-.045, -.01), (.045, -.01), (.03, .05), (-.03, .05)], .012, 2), pw, nw), 'darkmetal', lm=.6)
            sv = sm + (.62 if sm < 10 else -.62)
            if i % 2 == 0:
                for k_ in range(5):                  # louvre slats
                    z_ = np.column_stack([np.linspace(y - .62, y + .62, 6), np.full(6, sv - .22 + k_ * .11)])
                    pz = Fv(z_, .03); nz = Fv(z_, .04) - Fv(z_, .03)
                    R.add(sweep([(-.035, -.01), (.035, -.01), (.020, .028), (-.035, .012)], pz, normals=nz / .01), 'darkmetal', lm=.5)
            else:
                z_ = np.column_stack([np.linspace(y - .8, y + .8, 6), np.full(6, sm)])
                pz = Fv(z_, .02)
                R.add(sweep(rounded([(-.07, -.01), (.07, -.01), (.05, .03), (-.05, .03)], .01, 2), pz, normals=(Fv(z_, .03) - pz) / .01), 'bronze', lm=.5)
        for x in (cx - 6.0, cx - 2.5, cx + 2.5, cx + 6.0):
            R.add(rbox(1.10, 1.50, .05, .02, 2).move(x, y, H - .05), 'champagne', lm=.7)
            R.add(rbox(.96, 1.36, .02, .006, 2).move(x, y, H - .064), 'grate' if i % 2 else 'bronze', lm=.6)
    # ceiling light strips along the ship, ducts, vents
    for x in (cx - 8.3, cx - 4.2, cx + 4.2, cx + 8.3):
        for i in range(bays):
            y = YB - .35 - (YB - YA - .7) * (i + .5) / bays
            strip(R, P3([(x, y - 1.35), (x, y + 1.35)], H - .02), .13, up=(0, 0, -1))
            R.add(rbox(.62, 2.95, .07, .02, 2).move(x, y, H - .075), 'steel', lm=.7) if False else None
    for x in (cx - 1.0, cx + 1.0):
        R.add(tube(P3([(x, YB), (x, YA + .3)], H - .22), .14, 14), 'steel', lm=.6)
    R.add(rbox(1.3, YB - YA - .5, .16, .04, 3).move(cx, (YA + YB) / 2, H - .17), 'champagne', lm=.7)
    # bow bulkhead with the corridor door
    door = arch(2.0, 2.6, .7, CX, 0)
    Fb = lambda q, d: np.stack([q[:, 0], np.full(len(q), YB - d), q[:, 1]], 1)
    wn = rrect(7.4, 1.35, .35, -2.9, 5.0)
    R.add(plate(sec, [door, wn], Fb, cell=.4).orient_to((cx, YA, 2)), 'ivory')
    reveal(R, Fb, door, .4); rim(R, Fb, door, .16, .1)
    channel_arch(R, Fb, CX, 2.0, 2.6, .7, .28)
    reveal(R, Fb, wn, .8, 'champagne'); backing(R, Fb, wn, .8, mat='ivory'); rim(R, Fb, wn, .12, .08, glow=(.18, .06))
    for i in range(6):                                   # control gallery screens
        X = np.linspace(-6.3 + i * 1.18, -5.2 + i * 1.18, 5)
        P = np.stack([np.column_stack([X, np.full(5, YB + .3), np.full(5, z)]) for z in (4.5, 5.25)], 1)
        quad_screen(R, P, (i * 5) % 12, (0, -60, 5))
    Fbl = lambda q, d: Fb(q, d)
    for s, cells in ((8.4, (3, 8)),):
        wall_console(R, Fbl, s, 1.9, cells, .78)
    wall_screen(R, Fbl, 8.4, 2.0, 1.9, .95, 9)
    for s in (-3.6, -.4, 10.4):
        lit_seam(R, Fbl, s - .55, s + .55, .2, .05)
    # stern bulkhead: closed, with the workshop along it
    Fs = lambda q, d: np.stack([q[:, 0], np.full(len(q), YA + d), q[:, 1]], 1)
    R.add(plate(sec, [], Fs, cell=.4).orient_to((cx, YB, 2)), 'ivory')
    # a gate in either side, with its force field
    for sd in (-1, 1):
        x = X1 if sd > 0 else X0
        Fg = lambda q, d, x=x, sd=sd: np.stack([np.full(len(q), x - sd * d), q[:, 0], q[:, 1]], 1)
        R.add(plate([(YA, 0), (YB, 0), (YB, zw), (YA, zw)], [HANGAR], Fg, cell=.4).orient_to((cx, -60, 2)), 'ivory')
        reveal(R, Fg, HANGAR, .12, 'darkmetal'); rim(R, Fg, HANGAR, .24, .16)
        channel(R, Fg, offset(HANGAR, .34), .05, mat='blueglow', lip='champagne')
        m = plate(HANGAR, (), lambda q, d: Fg(q, d - .05), cell=1.2)
        lo, hi = m.UV.reshape(-1, 2).min(0), m.UV.reshape(-1, 2).max(0)
        R.add(m.orient_to((cx, -56, 2)), 'forcefield', lm=.01, uv0=(m.UV - lo) / (hi - lo), node='forcefield')
    # deck with landing marks
    floor(R, [(X0, YA), (X1, YA), (X1, YB), (X0, YB)], 'deck', cell=.8)
    lx, ly = cx - 1.0, -60.6
    for rr in (5.2, 5.45):
        R.add(lathe([(rr, .002), (rr + .06, .002)], (lx, ly), step=.2, maxlen=4).orient_to((lx, ly, 9)), 'gold', lm=.3)
    R.add(lathe([(5.31, .003), (5.40, .003)], (lx, ly), step=.2, maxlen=4).orient_to((lx, ly, 9)), 'glowsoft', lm=.3)
    t24 = math.radians(24)                               # work lights in the deck below the shuttle
    for u, v in ((-2.9, .55), (-2.9, -.55), (-.9, .55), (-.9, -.55), (1.1, .55), (1.1, -.55), (3.1, .45), (3.1, -.45)):
        a_, b_ = [(lx + q * math.cos(t24) - v * math.sin(t24), ly + q * math.sin(t24) + v * math.cos(t24)) for q in (u - .62, u + .62)]
        strip(R, P3([a_, b_], .004), .07, up=(0, 0, 1))
    for a in range(0, 360, 45):
        R.add(rbox(.10, .9, .003, .001, 1).move(0, 5.95, 0).rot('z', a).move(lx, ly), 'marking', lm=.3)
    for x in (X0 + 2.2, X1 - 2.2):
        R.add(rbox(.09, YB - YA - 3, .003, .001, 1).move(x, (YA + YB) / 2, 0), 'marking', lm=.3)
    for sd in (-1, 1):                                   # hazard stripes before the gates
        x = X1 if sd > 0 else X0
        for i in range(12):
            R.add(rbox(.85, .14, .003, .001, 1).rot('z', 35 * sd).move(x - sd * 1.15, -50.9 - i * .94, 0), 'marking', lm=.3)
        for y in np.arange(-61.5, -50.4, .9):
            R.add(cyl(.045, .008, (x - sd * 1.75, y, 0), .003, 14), 'cyan', lm=.2)
    # side walls: lockers, consoles, crates
    def unit(F, s, i):
        if i % 2 == 0:
            rim(R, F, rrect(2.3, 2.5, .2, s, 1.75), .08, .06, glow=(-.11, .05))
            for k in range(3):
                seam(R, F, [(s - .95, 1.0 + k * .62), (s + .95, 1.0 + k * .62)])
            wall_screen(R, F, s + .55, 2.35, .8, .5, (i * 5 + 1) % 12)
        else:
            wall_console(R, F, s, 2.0, ((i * 3) % 12, (i * 3 + 4) % 12), .78)
            wall_screen(R, F, s, 2.1, 1.7, .8, (i * 7 + 2) % 12)
        lit_seam(R, F, s - 1.2, s + 1.2, .2, .05)
    for sd in (-1, 1):                                   # aft of the gates
        x = X1 if sd > 0 else X0
        W = wallmap([(x, YB), (x, YA)])
        F = (lambda q, d, W=W, sd=sd: W(q, -d * sd))
        for i in (4, 5):
            unit(F, .35 + (YB - YA - .7) * (i + .5) / bays, i)
    for i in range(6):
        unit(Fs, cx - 9.25 + 3.7 * i, i + 1)
    # upper gallery along the stern
    ga, gb, gy, gz = X0 + .7, X1 - .7, YA + 1.75, 3.35
    xm = np.linspace(ga, gb, 40)
    R.add(rbox(gb - ga, 1.95, .16, .03, 3).move(cx, YA + .8, gz - .16), 'steel')
    R.add(rbox(gb - ga + .02, .10, .24, .03, 3).move(cx, gy, gz - .20), 'champagne')
    strip(R, np.column_stack([xm, np.full(40, gy + .052), np.full(40, gz - .08)]), .045, up=(0, 1, 0), lip=None)
    strip(R, np.column_stack([xm, np.full(40, gy - .5), np.full(40, gz - .162)]), .07, up=(0, 0, -1))
    rail(R, np.column_stack([xm, np.full(40, gy), np.full(40, gz)]), 1.0, 1.5)
    for x in cx + 3.7 * A([-3, -2, -1, 0, 1, 2, 3]):
        b = [(x, YA + .02, gz - .72), (x, YA + .42, gz - .36), (x, gy - .35, gz - .19)]
        R.add(sweep(rounded([(-.06, -.07), (.06, -.07), (.06, .07), (-.06, .07)], .02, 2), spline(b, .1), up=(1, 0, 0)), 'champagne')
    for i in range(12):
        x = cx - 9.25 + 3.7 * (i // 2) + (.75 if i % 2 else -.75)
        X = np.linspace(x - .6, x + .6, 5)
        quad_screen(R, np.stack([np.column_stack([X, np.full(5, YA + .05 + .12 * k), np.full(5, gz + .22 + .62 * k)]) for k in (0, 1)], 1), (i * 5 + 2) % 12, (x, -60, 4))
    # deck fittings: joints, tie-downs, hatches
    for x in np.arange(X0 + 3.5, X1 - 2, 3.0):
        R.add(rbox(.022, YB - YA - 1.4, .003, .001, 1).move(x, (YA + YB) / 2, -.0012), 'rubber', lm=.3)
    for y in np.arange(YB - 3, YA + 2, -3.0):
        R.add(rbox(X1 - X0 - 1.2, .022, .003, .001, 1).move(cx, y, -.0012), 'rubber', lm=.3)
        for x in np.arange(X0 + 3.5, X1 - 2, 3.0):
            R.add(lathe([(.10, .001), (.13, .004), (.13, .0)], (x, y), step=.05).orient_to((x, y, 9)), 'steel', lm=1)
            R.add(cyl(.10, .002, (x, y, .001), .0005, 20), 'darkmetal', lm=1)
    for (x, y) in ((8.0, -53.6), (8.0, -66.6), (-4.4, -54.4)):
        R.add(rbox(1.5, 2.1, .008, .003, 1).move(x, y, 0), 'champagne', lm=.8)
        R.add(rbox(1.34, 1.94, .010, .002, 1).move(x, y, .001), 'grate', lm=.8)
        for q in (-1, 1):
            R.add(rbox(1.9, .10, .003, .001, 1).move(x, y + q * 1.25, 0), 'marking', lm=.4)
    rnd = random.Random(2)
    for (x, y, n) in ((X0 + 2.7, -50.5, 3), (X0 + 1.4, -67.6, 4), (X1 - 1.4, -67.8, 4)):
        for k in range(n):
            crate(R, x + rnd.uniform(-.15, .15) + (k % 2) * .1, y + (k % 2) * 1.0, .62 * (k // 2), rnd.uniform(-6, 6), rnd)
        R.box(x, y + .5, 1.3, 2.2)
    sofa(R, [(-4.6, YB - .62), (-1.4, YB - .62)], (0, -1))          # waiting corner beside the door
    rug(R, -3.0, YB - 2.1, 1.2, 1.9, cols=(GREEN, CREAM, GREEN, OCHRE, CREAM, RUST))
    drum(R, -3.0, YB - 2.15, .46, .40); cup(R, -2.82, YB - 2.02, .40, 40); candles(R, -3.18, YB - 2.28, .40, 21); pot(R, -3.12, YB - 1.96, .40, rnd, .07, CLAY, .18)
    picture(R, Fbl, -3.0, 1.75, 1.15, .80, 2)
    drape(R, (-1.95, YB - .62), (0, -1), .60, CREAM, (GREEN, RUST), 23)
    cushion(R, -4.2, YB - .92, .46, 4, OCHRE); cushion(R, -3.78, YB - .94, .46, -6, GREEN, .40)
    floor_lamp(R, -5.1, YB - .85); planter(R, -.75, YB - .75, 0, rnd)
    hangar_kit(R, rnd, X0, X1, YA, YB, lx, ly)
    shuttle(R, lx, ly, 0, 24)
    R.wall((X0 + .5, YB), (X0 + .5, YA + .9)); R.wall((X1 - .5, YB), (X1 - .5, YA + .9)); R.wall((X0, YA + .9), (X1, YA + .9))
    R.wall((X0, YB - .12), (CX - 1.0, YB - .12)); R.wall((CX + 1.0, YB - .12), (X1, YB - .12))
    for s in (-1, 1):
        R.wall((CX + s * 1.0, YB - .12), (CX + s * 1.0, YB + .6))
    slide_door(R, 'hangar', CX, -48.18, 'y', 2.06, 2.68, .72)
    R.probes = [(CX, -53.5, 1.8), (cx + 6.5, -64.5, 1.9)]
    R.bounds = [(X0, YA, 0, X1, YB, H)] * 2
    # collar between corridor and hangar door
    pr = resample(rounded([(-1.02, 0), (-1.02, 2.62), (1.02, 2.62), (1.02, 0)], [0, .7, .7, 0], 10, False), .15)
    Gc = np.stack([np.column_stack([CX + pr[:, 0], np.full(len(pr), y), pr[:, 1]]) for y in (-47.98, -48.42)], 0)
    R.add(grid(Gc).orient_to((CX, -48.2, 1.2)), 'steel')
    prof = np.column_stack([A([HW + .05, HW + .05, -HW - .05, -HW - .05]) + CX, A([0, CH + .05, CH + .05, 0])])
    Fc = lambda q, d: np.stack([q[:, 0], np.full(len(q), -47.99 + d), q[:, 1]], 1)
    dh = arch(2.0, 2.6, .7, CX, 0)
    R.add(plate(prof, [dh], Fc, cell=.3).orient_to((CX, -40, 1.4)), 'ivory')
    rim(R, Fc, dh, .10, .07)
    for sx in (-.45, .45):
        R.add(cyl(.05, .012, (CX + sx, -48.07, 2.605), .004, 18), 'spot', lm=.2)
    floor(R, [(CX - 1.02, -48.42), (CX + 1.02, -48.42), (CX + 1.02, -47.95), (CX - 1.02, -47.95)], 'champagne', .001)
    return R


def crate(R, x, y, z, a, rnd):
    w, d, h = .95, .85, .60
    put = lambda m, mt, lm=1.0: R.add(m.rot('z', a).move(x, y, z), mt, lm=lm)
    put(rbox(w, d, h, .04, 3), rnd.choice(['steel', 'ivory', 'darkmetal']))
    for sx in (-1, 1):
        put(rbox(.07, d + .02, h + .012, .02, 2, (sx * (w / 2 - .12), 0, -.004)), 'champagne', .7)
    put(rbox(.24, .02, .05, .008, 2, (0, -d / 2 - .008, h * .55)), 'gold', .7)
    put(rbox(.24, .02, .05, .008, 2, (0, d / 2 + .008, h * .55)), 'gold', .7)


def hangar_kit(R, rnd, X0, X1, YA, YB, lx, ly):
    """Floor markings and ground equipment around the landing circle."""
    flat = lambda w, l, x, y, a=0, mt='marking', z=0: R.add(rbox(w, l, .003, .001, 1).rot('z', a).move(x, y, z), mt, lm=.4)
    # walkway from the door to the circle, edged in yellow with chevrons
    for sx in (-1, 1):
        flat(.07, 5.0, CX + sx * 1.05, YB - 2.9)
    for i in range(4):
        for sg in (-1, 1):
            flat(.13, .62, CX + sg * .20, YB - 1.5 - i * 1.15, -sg * 52)
    # drain channels across the deck with a thin light line
    for y in (-54.0, -67.2):
        flat(X1 - X0 - 1.6, .46, (X0 + X1) / 2, y, 0, 'champagne', -.0006)
        flat(X1 - X0 - 1.7, .36, (X0 + X1) / 2, y, 0, 'grate', .0008)
        for sg in (-1, 1):
            flat(X1 - X0 - 1.6, .05, (X0 + X1) / 2, y + sg * .36)
    # parking bays along both walls: hatched corners
    for x, sd in ((X0 + 2.9, 1), (X1 - 2.9, -1)):
        for y in (-52.2, -57.2, -62.2, -66.4):
            flat(1.0, .07, x - sd * .5, y); flat(.07, .5, x, y)
    put = None
    def kit(x, y, a):
        return lambda m, mt, lm=1.0: R.add(m.rot('z', a).move(x, y, 0), mt, lm=lm)
    # tool trolley
    for x, y, a in ((X1 - 2.3, -64.3, 8), (X0 + 2.4, -63.3, -12)):
        put = kit(x, y, a)
        put(rbox(1.00, .56, .70, .035, 4, (0, 0, .20)), 'steel')
        for i in range(4):
            for sg in (-1, 1):
                put(rbox(.90, .014, .135, .012, 2, (0, sg * .281, .235 + i * .158)), 'hullgreen' if i == 3 else 'ivory')
                put(rbox(.40, .020, .018, .006, 2, (0, sg * .292, .335 + i * .158)), 'gold', .6)
        put(rbox(1.06, .62, .045, .018, 3, (0, 0, .90)), 'champagne')
        put(rbox(.96, .52, .012, .006, 2, (0, 0, .942)), 'rubber')
        put(tube([(-.53, -.22, .86), (-.64, -.20, .90), (-.66, 0, .91), (-.64, .20, .90), (-.53, .22, .86)], .016, 10), 'champagne', .6)
        for wx in (-.38, .38):
            for wy in (-.20, .20):
                put(tube([(wx, wy - .025, .095), (wx, wy + .025, .095)], .095, 24), 'rubber', .7)
                put(rbox(.05, .09, .12, .01, 2, (wx, wy, .10)), 'darkmetal', .6)
        put(rbox(.30, .20, .035, .01, 2, (.28, .05, .954)), 'darkmetal'); put(rbox(.06, .26, .03, .01, 2, (-.05, -.02, .954)), 'steel')
        put(cyl(.045, .15, (-.33, .10, .954), .01, 24), 'gold'); put(cyl(.035, .11, (-.22, .12, .954), .01, 24), 'steel')
        R.box(x, y, 1.25, .75, a)
    # coolant cart: lying tank in a frame, hose drum
    x, y, a = X0 + 3.6, -65.3, 78
    put = kit(x, y, a)
    t = np.linspace(0, math.pi, 22)
    prof = [(.42 * min(1, math.sin(q) * 1.9) ** .6, -.98 * math.cos(q)) for q in t]
    rings = [np.column_stack([np.full(40, zq), r_ * np.cos(w_), .80 + r_ * np.sin(w_)]) for r_, zq in prof for w_ in [np.linspace(0, TAU, 40, endpoint=False)]]
    put(loft([q for q in rings if np.ptp(q[:, 1]) > .01]), 'pearl')
    for px in (-.52, 0, .52):
        put(tube(np.column_stack([np.full(49, px), .424 * np.cos(np.linspace(0, TAU, 49)), .80 + .424 * np.sin(np.linspace(0, TAU, 49))]), .016, 8, up=(1, 0, 0)), 'gold', .5)
    put(rbox(1.9, .74, .10, .03, 3, (0, 0, .26)), 'darkmetal')
    for px in (-.6, .6):
        put(rbox(.10, .66, .30, .03, 3, (px, 0, .33)), 'steel', .7)
        for wy in (-.34, .34):
            put(tube([(px, wy - .05, .15), (px, wy + .05, .15)], .15, 28), 'rubber', .7); put(tube([(px, wy - .055, .15), (px, wy + .055, .15)], .07, 20), 'steel', .6)
    put(rbox(.05, .30, .22, .02, 2, (1.0, 0, .68)), 'darkmetal'); put(rbox(.012, .20, .05, .004, 1, (1.03, 0, .80)), 'cyan', .3)
    R.box(x, y, 2.2, .95, a)
    # service post with a charge cable to the shuttle
    x, y = lx + 3.1, ly + 4.3
    put = kit(x, y, 0)
    put(cyl(.30, .04, b=.012, n=40), 'champagne'); put(rbox(.34, .26, 1.06, .07, 5, (0, 0, .03)), 'ivory'); put(rbox(.36, .28, .05, .02, 3, (0, 0, .72)), 'gold', .6)
    X = np.linspace(-.13, .13, 5) + x
    quad_screen(R, np.stack([np.column_stack([X, np.full(5, y + .134), np.full(5, h_)]) for h_ in (.82, 1.03)], 1), 6, (x, y + 3, 1))
    put(rbox(.22, .012, .016, .004, 1, (0, .132, .66)), 'cyan', .3)
    R.disc(x, y, .32)
    put(tube(spline([(0, -.13, .50), (0, -.34, .44), (-.10, -.62, .10), (-.35, -1.0, .035), (-.62, -1.7, .035), (-.50, -2.25, .035), (-.62, -2.60, .30), (-.70, -2.75, .92)], .06), .024, 10), 'rubber', .6)
    # travel cases next to the ramp side and by the door
    for x, y, a, n in ((lx - 3.7, ly + 4.6, 28, 3), (X1 - 2.0, -49.4, 0, 3)):
        for i in range(n):
            w, d, h = ((.80, .46, .34), (.74, .42, .28), (.56, .40, .44))[i % 3]
            px, pz = (0, 0) if i == 0 else (.02, .345) if i == 1 else (.82, 0)
            b = a + (0, 5, -14)[i % 3]
            pos = A([x + px * math.cos(math.radians(a)), y + px * math.sin(math.radians(a))])
            pc = lambda m, mt, lm=1.0: R.add(m.rot('z', b).move(pos[0], pos[1], pz), mt, lm=lm)
            pc(rbox(w, d, h, .035, 4), 'steel')
            for q in np.linspace(-w * .36, w * .36, 5):
                pc(rbox(.016, d + .008, h * .80, .003, 1, (q, 0, h * .10)), 'champagne', .5)
            pc(rbox(w + .010, d + .010, .022, .006, 2, (0, 0, h * .62)), 'darkmetal', .5)
            for cx_ in (-1, 1):
                for cy_ in (-1, 1):
                    pc(rbox(.07, .07, h + .012, .025, 3, (cx_ * (w / 2 - .028), cy_ * (d / 2 - .028), -.004)), 'darkmetal', .5)
            pc(tube([(-.10, -d / 2 - .012, h * .45), (-.08, -d / 2 - .035, h * .45), (.08, -d / 2 - .035, h * .45), (.10, -d / 2 - .012, h * .45)], .009, 8), 'gold', .5)
        R.box(x + .38 * math.cos(math.radians(a)), y + .38 * math.sin(math.radians(a)), 1.7, .62, a)


def shuttle(R, x, y, z, yaw):
    """Pearl and green courier shuttle, nose along +X before yaw."""
    put = lambda m, mt, lm=1.0: R.add(m.rot('z', yaw).move(x, y, z), mt, lm=lm)
    gz = .72                                        # belly height
    #  x,   half width, z-bottom, z-top, exponent
    st = [(-4.3, .62, 1.22, 1.80), (-4.1, .98, 1.05, 2.05), (-3.2, 1.45, .86, 2.52), (-1.8, 1.62, .76, 2.82), (0, 1.66, gz, 2.92),
          (1.4, 1.62, gz, 2.78), (2.6, 1.50, .77, 2.26), (3.7, 1.25, .87, 1.74), (4.5, .98, 1.0, 1.40), (4.85, .80, 1.10, 1.28)]
    S = A(st)
    xs = np.unique(np.concatenate([np.linspace(-4.3, -3.6, 8), np.linspace(-3.5, -.95, 17), np.linspace(-.95, .45, 10), np.linspace(.45, 4.0, 22), np.linspace(4.1, 4.85, 10)]))
    from_spl_at = lambda x_, k: smooth_interp(x_, S[:, 0], S[:, k])
    from_spl = lambda k: smooth_interp(xs, S[:, 0], S[:, k])
    hw, zb, zt = (from_spl(k) for k in (1, 2, 3))
    # faceted section: roof edge, shoulder, chine and belly, in units of half width and height
    pg = rounded([(1, 0), (.84, .62), (.46, 1), (-.46, 1), (-.84, .62), (-1, 0), (-.94, -.62), (-.64, -1), (.64, -1), (.94, -.62)],
                 [.07, .12, .22, .22, .12, .07, .12, .2, .2, .12], 5)
    pa = np.unwrap(np.arctan2(pg[:, 1], pg[:, 0])); pr_ = np.hypot(pg[:, 0], pg[:, 1])
    k_ = np.argsort(np.mod(pa, TAU)); pa, pr_ = np.mod(pa, TAU)[k_], pr_[k_]
    rad = lambda a: np.interp(np.mod(a, TAU), np.r_[pa[-1] - TAU, pa, pa[0] + TAU], np.r_[pr_[-1], pr_, pr_[0]])
    n = 120
    t = np.linspace(0, TAU, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    P = np.zeros((len(xs), n, 3))
    for i in range(len(xs)):
        zc = zb[i] + (zt[i] - zb[i]) * .42
        yy, up = hw[i] * rad(t) * c, rad(t) * s
        zz = np.where(s > 0, zc + (zt[i] - zc) * up, zc + (zc - zb[i]) * up)
        P[i] = np.column_stack([np.full(n, xs[i]), yy, zz])
    hull = join([grid(P, closed_v=True, maxlen=3), fan(P[0]), fan(P[-1])])
    ic = int(np.argmin(abs(xs - .62)))                # from here forward the upper hull is cut for the windows
    cen = hull.V[np.where(hull.F < 0, 0, hull.F)].mean(1)
    dx0, dx1 = -.95, .45                             # boarding door on the port side (+y)
    dz0, dz1 = .82, 2.42
    dr = (cen[:, 0] > dx0) & (cen[:, 0] < dx1) & (cen[:, 1] > .5) & (cen[:, 2] > dz0) & (cen[:, 2] < dz1)
    rel = (cen[:, 2] - np.interp(cen[:, 0], xs, zb)) / (np.interp(cen[:, 0], xs, zt) - np.interp(cen[:, 0], xs, zb))
    flat_ = np.zeros(len(cen), bool); flat_[-len(fan(P[-1]).F):] = True
    glass = np.zeros(len(cen), bool)
    zc_ = zb + (zt - zb) * .42
    row = np.arange(n + 1)
    low = [j for j in row[:n] if rad(t[j]) * s[j] < -.69]      # rows of the green belly
    j0, j1 = low[0], low[-1] + 1
    ta = np.arctan2(cen[:, 2] - np.interp(cen[:, 0], xs, zc_), cen[:, 1])
    up_ = (cen[:, 2] - np.interp(cen[:, 0], xs, zc_)) / (np.interp(cen[:, 0], xs, zc_) - np.interp(cen[:, 0], xs, zb))
    green = (up_ < -.69) | (cen[:, 0] < -3.9)
    glass = (cen[:, 0] > xs[ic]) & ~green & ~flat_    # replaced by the cut sheet below
    hull_o = hull.orient_out()
    F, UV, C = hull_o.F, hull_o.UV, hull_o.C
    for sel, mt in ((dr, None), (~dr & glass, None), (~dr & ~glass & green, 'hullgreen'), (~dr & ~glass & ~green, 'pearl')):
        if mt and sel.any():
            put(Mesh(hull_o.V, F[sel], UV[sel], C[sel]), mt, 1.0)
    # glazing: smooth patches lifted off the hull
    tt = np.linspace(0, TAU, n + 1)
    Pc = np.concatenate([P, P[:, :1]], 1)

    def surf(q, d):
        def at(x, t):
            if True:                                 # the exact skin, not the mesh: glass needs even normals
                x = np.clip(x, xs[0], xs[-1])
                h_, b_, t_ = (from_spl_at(x, k) for k in (1, 2, 3))
                c_ = b_ + (t_ - b_) * .42
                up = rad(t) * np.sin(t)
                return np.column_stack([x, h_ * rad(t) * np.cos(t), np.where(up > 0, c_ + (t_ - c_) * up, c_ + (c_ - b_) * up)])
            fi = np.clip(np.interp(x, xs, np.arange(len(xs))), 0, len(xs) - 1.001)
            fj = np.clip(np.mod(t, TAU) / TAU * n, 0, n - .001)
            i0, j0 = fi.astype(int), fj.astype(int)
            a, b = (fi - i0)[:, None], (fj - j0)[:, None]
            return ((Pc[i0, j0] * (1 - a) + Pc[i0 + 1, j0] * a) * (1 - b) + (Pc[i0, j0 + 1] * (1 - a) + Pc[i0 + 1, j0 + 1] * a) * b)
        x, t = q[:, 0], q[:, 1]
        p = at(x, t)
        nn_ = np.cross(at(x, t + .06) - at(x, t - .06), at(x - .08, t) - at(x + .08, t))
        nn_ /= np.linalg.norm(nn_, axis=1, keepdims=True) + 1e-9
        nn_ *= np.sign((nn_ * (p - np.column_stack([p[:, 0], 0 * x, 0 * x + 1.5]))).sum(1))[:, None]
        return p + nn_ * (d + .012)

    def fair(o, d, n_=10):
        """Outline on the hull, evenly spaced in space and smoothed across the facets."""
        Lw = resample(o, .02, True); Pw = surf(Lw, d); Nw = surf(Lw, d + .01) - Pw
        keep = np.r_[True, np.linalg.norm(np.diff(Pw, axis=0), axis=1) > .004]; Pw, Nw = Pw[keep], Nw[keep]
        L3 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([Pw, Pw[:1]]), axis=0), axis=1))]
        u_ = np.linspace(0, L3[-1], int(L3[-1] / .03), endpoint=False)
        Pw, Nw = (np.stack([np.interp(u_, L3, np.r_[Q_[:, k], Q_[0, k]]) for k in range(3)], 1) for Q_ in (Pw, Nw))
        for _ in range(n_):
            Pw = (np.roll(Pw, 1, 0) + 2 * Pw + np.roll(Pw, -1, 0)) / 4
            Nw = (np.roll(Nw, 1, 0) + 2 * Nw + np.roll(Nw, -1, 0)) / 4
        return Pw, Nw / np.linalg.norm(Nw, axis=1, keepdims=True)
    hp_ = math.pi / 2
    wind = rounded([(1.95, hp_ - .66), (3.30, hp_ - .98), (4.10, hp_ - .62), (4.22, hp_), (4.10, hp_ + .62), (3.30, hp_ + .98), (1.95, hp_ + .66), (1.80, hp_)],
                   [.10, .16, .16, .3, .16, .16, .10, .3], 5)
    ha = np.linspace(-.9, .62, 200)                  # side window: straight edges on the upper flank facet
    hz = rad(ha) * np.sin(ha)
    e_ = resample(rounded([(.86, .50), (3.30, .47), (2.62, .765), (1.12, .765)], [.13, .07, .13, .11], 9), .03, True)
    sidew = np.column_stack([e_[:, 0], np.interp((e_[:, 1] - .42) / .58, hz, ha)])
    sidep = np.column_stack([sidew[:, 0], math.pi - sidew[:, 1]])[::-1]
    sheet = [(xs[ic], t[j1] - TAU), (xs[-1], t[j1] - TAU), (xs[-1], t[j0]), (xs[ic], t[j0])]
    skin = lambda d: (lambda q, e: surf(q, e + d))
    m_ = plate(sheet, [wind, sidew, sidep], skin(-.012), cell=.045)
    put(m_.orient_out(), 'pearl')
    lin = plate([(xs[ic] + .42, -.75), (4.25, -.75), (4.25, math.pi + .75), (xs[ic] + .42, math.pi + .75)], [wind, sidew, sidep], skin(-.075), cell=.12)
    put(lin.orient_out().flip(), 'liner', .6)
    for o in (wind, sidew, sidep):
        g_ = plate(o, (), lambda q, d: surf(q, d + .002), cell=.05)
        ct = g_.V.mean(0)
        put(g_.orient_to(ct + (ct - A([ct[0] - .6, 0, 1.6])) * 9), 'cockglass', .1)
        Pw, Nw = fair(o, .006)
        put(swp_n(rounded([(-.039, -.06), (.036, -.06), (.036, .006), (-.039, .006)], [0, 0, .004, .004], 2), Pw, Nw), 'rubber', .4)     # gasket
        put(swp_n(rounded([(-.030, -.09), (.030, -.09), (.030, .020), (-.030, .020)], [0, 0, .010, .010], 3), Pw, Nw), 'champagne', .6)
    q = surf(np.column_stack([np.full(400, xs[-1] - .004), np.linspace(0, TAU, 401)[:-1]]), .0)
    q = A([np.interp(np.linspace(0, 1, 120, endpoint=False), np.cumsum(np.r_[0, np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1)]) / np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1).sum(), np.r_[q[:, k], q[0, k]]) for k in range(3)]).T
    put(tube(q, .011, 8, up=(1, 0, 0), closed=True), 'champagne', .6)   # rim around the nose lamp
    # cockpit: floor, two seats, glare shield with displays, bulkhead lights
    put(rbox(3.0, 2.2, .04, .01, 1, (2.55, 0, .98)), 'darkmetal', .5)
    for sy in (-.48, .48):
        put(rbox(.30, .30, .22, .05, 3, (1.95, sy, 1.02)), 'darkmetal', .6)
        put(rbox(.56, .54, .15, .06, 4, (1.98, sy, 1.24)), 'leather', 1)
        put(rbox(.15, .52, .70, .06, 4).rot('y', -14).move(1.66, sy, 1.34), 'leather', 1)
        put(rbox(.12, .30, .20, .05, 4).rot('y', -14).move(1.47, sy, 2.04), 'leather', 1)
        for ay in (-.30, .30):
            put(rbox(.42, .07, .05, .02, 2, (1.98, sy + ay, 1.50)), 'champagne', .6)
    dash = [(2.72, 1.02), (3.55, 1.02), (3.55, 1.34), (3.05, 1.50), (2.78, 1.36)]
    for q in [grid(np.stack([np.column_stack([A(dash)[:, 0], np.full(5, yy), A(dash)[:, 1]]) for yy in (-.98, .98)], 1), closed_u=True)]:
        put(q.orient_out(), 'darkmetal', .8)
    for k_ in range(4):                              # displays lean towards the crew
        y0_ = -.86 + k_ * .44
        Ps = np.stack([np.column_stack([np.full(4, X_), np.linspace(y0_ + .40, y0_, 4), np.full(4, Z_)]) for X_, Z_ in ((2.795, 1.375), (3.035, 1.500))], 1)
        Ps = Mesh(Ps.reshape(-1, 3), np.zeros((0, 4), int), np.zeros((0, 4, 2)), []).rot('z', yaw).move(x, y, z + .008).V.reshape(4, 2, 3)
        quad_screen(R, Ps, (k_ * 5 + 1) % 12, Ps.mean((0, 1)) + (0, 0, 3))
    put(rbox(.03, 1.8, .03, .008, 2, (2.74, 0, 1.30)), 'glow', .3)
    for sy in (-.62, .62):
        put(rbox(1.5, .05, .03, .01, 2, (2.2, sy, 1.035)), 'glowsoft', .3)
    put(rbox(.05, 2.2, 1.55, .02, 2, (1.16, 0, 1.0)), 'steel', .7)
    put(rbox(.04, 1.3, .09, .01, 2, (1.21, 0, 2.26)), 'glow', .3)
    for sy in (-.95, .95):
        put(rbox(.03, .05, 1.0, .01, 2, (1.20, sy, 1.15)), 'glow', .3)
    for tq in (-.34, .34):                           # canopy mullions
        q = np.column_stack([np.linspace(1.90, 4.13, 24), hp_ + tq * np.linspace(.92, 1.0, 24)])
        Pw, Nw = surf(q, 0), surf(q, 1e-2) - surf(q, 0)
        put(sweep(rounded([(-.03, -.03), (.03, -.03), (.022, .022), (-.022, .022)], .006, 2), Pw, normals=Nw / np.linalg.norm(Nw, axis=1, keepdims=True)), 'champagne', .5)
    for sd in (0, 1):                                # green flank panels, amber running lights
        fl = (lambda o: A(o)) if sd == 0 else (lambda o: np.column_stack([A(o)[:, 0], math.pi - A(o)[:, 1]])[::-1])
        ha = np.linspace(-.9, .9, 200)
        hz = rad(ha) * np.sin(ha)
        th_ = lambda h: float(np.interp((h - .42) / (.58 if h > .42 else .42), hz, ha))      # flank height (0 keel, 1 roof) to section angle
        for x0_, x1_, h0, h1, hl in ((-3.45, -1.30, .20, .60, .68), (.75, 4.05, .17, .38, .30)):
            e_ = resample(rounded([(x0_, h0), (x1_ - .25, h0), (x1_, h1), (x0_ + .28, h1)], .035, 4), .04, True)
            o = fl(np.column_stack([e_[:, 0], [th_(h) for h in e_[:, 1]]]))      # straight in height, not in angle
            g_ = plate(o, (), surf, cell=.09)
            ct = g_.V.mean(0)
            put(g_.orient_to(ct + (ct - A([ct[0], 0, 1.5])) * 9), 'hullgreen')
            Pw, Nw = fair(o, .004, 5)
            put(swp_n(rounded([(-.016, -.05), (.016, -.05), (.016, .018), (-.016, .018)], [0, 0, .005, .005], 2), Pw, Nw), 'gold', .5)
            q = fl(np.column_stack([np.linspace(x0_ + .35, x1_ - .45, 16), np.full(16, th_(hl))]))
            put(tube(surf(q, .004), .020, 8), 'glowamber', .3)
    for sd in (0, 1):                                # hull plating: joints, hatches, vents
        fl = (lambda o: A(o)) if sd == 0 else (lambda o: np.column_stack([A(o)[:, 0], math.pi - A(o)[:, 1]])[::-1])
        for o in ([(3.62, .30), (4.30, .30), (4.30, 1.02), (3.95, 1.02)], [(-3.35, .78), (-1.45, .78), (-1.45, 1.22), (-3.10, 1.22)], [(-2.55, .86), (-1.95, .86), (-1.95, 1.12), (-2.55, 1.12)]):
            q = fl(resample(rounded(o, .05, 4), .05, True)); q = np.vstack([q, q[:1]])
            put(tube(surf(q, -.0115), .0032, 6), 'rubber', .2)
        for k_ in range(5):
            q = fl(np.column_stack([np.linspace(-1.80 + k_ * .07, -1.86 + k_ * .07, 5), np.linspace(.88, 1.10, 5)]))
            put(tube(surf(q, -.006), .011, 6), 'darkmetal', .3)
        for hx, ht in ((3.75, .36), (4.18, .36), (4.18, .95), (-3.2, .84), (-1.52, .84), (-1.52, 1.16)):
            q = fl([(hx, ht)])
            p0, p1 = surf(q, -.012)[0], surf(q, .0)[0]
            put(tube([p0, p1], .013, 10), 'steel', .3)
    for xq in (-2.75, -1.15, .62, 1.62):             # panel joints over the back
        q = np.column_stack([np.full(40, xq), np.linspace(.95 if -1.2 < xq < .7 else .62, math.pi - .62, 40)])
        put(tube(surf(q, -.010), .008, 6), 'rubber', .2)
    i_ = int(np.argmin(abs(xs + 3.9)))                # trim where the green tail begins
    q = np.vstack([P[i_], P[i_][:1]])
    put(tube(resample(q, .05), .016, 8), 'gold', .5)
    # gold waterline
    for sd in (0, n // 2):
        for off in (0,):
            jj = []
            for i in range(4, len(xs) - 4):
                r_ = (P[i, :, 2] - zb[i]) / (zt[i] - zb[i])
                tgt = .13
                side = P[i, :, 1] > 0 if sd == 0 else P[i, :, 1] < 0
                k = np.argmin(np.where(side, abs(r_ - tgt), 9))
                jj.append((P[i, k, 0], P[i, k, 1], zb[i] + tgt * (zt[i] - zb[i])))
            jj = spline(A(jj)[::3], .15)
            seg = jj if sd else [q for q in (jj[jj[:, 0] < dx0 - .1], jj[jj[:, 0] > dx1 + .1])]
            for q in ([seg] if sd else seg):
                if len(q) > 2:
                    put(tube(q, .018, 8), 'gold', .5)
    # door frame, cabin and ramp
    yo = float(np.interp(0, xs, hw)) + .06
    fr = rounded([(dx0 - .02, dz0 - .02), (dx1 + .02, dz0 - .02), (dx1 + .02, dz1 + .02), (dx0 - .02, dz1 + .02)], [.06, .06, .34, .34], 8)
    Fy = lambda q, d: np.stack([q[:, 0], yo - .10 + d + 0 * q[:, 1] - np.clip(q[:, 1] - 1.55, 0, 9) ** 2 * .37, q[:, 1]], 1)
    H_ = resample(fr, .08, True)
    Pp, Nn = outline_on(Fy, H_, .06, .08)
    put(swp_n(rounded([(-.10, -.36), (.10, -.36), (.08, .07), (-.08, .07)], .02, 3), Pp, Nn), 'steel', .8)
    Pp, Nn = outline_on(Fy, offset(H_, -.115), .02, .08)
    put(swp_n([(-.018, -.01), (.018, -.01), (.018, .012), (-.018, .012)], Pp, Nn), 'glow', .3)
    cab = rrect(3.0, 1.8, .1, -.4, -.15)
    # walls run from one door jamb around the cabin to the other
    cw = resample(A([(dx0, yo - .30), (dx0, .75), (-1.9, .75), (-1.9, -1.05), (1.1, -1.05), (1.1, .75), (dx1, .75), (dx1, yo - .30)]), .2)
    G = np.stack([np.column_stack([cw, np.full(len(cw), zz)]) for zz in (.86, 1.4, 1.9, 2.42)], 1)
    put(grid(G).orient_to((-.25, -.2, 1.6)), 'ivory', .8)
    m = plate([(dx0, .6), (dx1, .6), (dx1, yo - .3), (dx0, yo - .3)], cell=.4); m.V[:, 2] = 2.418
    put(m.orient_to((0, 0, -9)), 'ivory', .8)
    for k in range(3):                               # lockers over the bench, grab rail, bulkhead door
        put(rbox(.72, .07, .50, .02, 3, (-1.2 + k * .80, -1.02, 1.82)), 'steel', .8)
        put(rbox(.16, .02, .025, .006, 2, (-1.2 + k * .80, -.98, 1.88)), 'gold', .6)
    put(tube([(-1.7, .55, 2.30), (.9, .55, 2.30)], .018, 10), 'gold', .5)
    put(rbox(.05, .80, 1.42, .02, 3, (1.08, -.15, .88)), 'steel', .8)
    put(rbox(.02, .60, .34, .02, 3, (1.05, -.15, 1.72)), 'blackglass', .8)
    put(rbox(.02, .05, .20, .008, 2, (1.045, .16, 1.42)), 'cyan', .3)
    for zz, tw, mt in ((.86, 9, 'stone'), (2.42, -9, 'ivory')):
        m = plate(cab, cell=.4); m.V[:, 2] = zz
        put(m.orient_to((0, 0, tw)), mt, .8)
    m = plate([(dx0, .6), (dx1, .6), (dx1, yo), (dx0, yo)], cell=.4); m.V[:, 2] = .862
    put(m.orient_to((0, 0, 9)), 'stone', .8)
    put(rbox(2.4, .5, .40, .08, 4, (-.4, -.74, .86)), 'leather', 1); put(rbox(2.4, .16, .55, .07, 4, (-.4, -.98, 1.2)), 'leather', 1)
    put(rbox(2.98, .05, .03, .008, 2, (-.4, -.60, 2.395)), 'glow', .3)
    put(rbox(2.98, .11, .02, .006, 2, (-.4, -.60, 2.408)), 'champagne', .5)
    for x_ in (-1.7, -.4, .9):                       # rail brackets
        put(rbox(.03, .03, .12, .006, 1, (x_, .55, 2.30)), 'gold', .5)
    # aft wall: framed locker doors with a light line; second bench by the door
    for y_ in (-.62, .10):
        put(rbox(.05, .66, 1.16, .03, 3, (-1.885, y_, 1.10)), 'steel', .9)
        put(rbox(.03, .60, 1.10, .03, 3, (-1.868, y_, 1.13)), 'ivory', .9)
        put(rbox(.03, .025, .18, .006, 2, (-1.845, y_ + (.20 if y_ < 0 else -.20), 1.62)), 'gold', .6)
    put(rbox(.03, 1.70, .03, .008, 2, (-1.885, -.15, .905)), 'glow', .3)
    put(rbox(.72, .42, .40, .07, 4, (-1.48, .52, .86)), 'leather', 1)
    put(rbox(.72, .14, .55, .06, 4, (-1.48, .68, 1.2)), 'leather', 1)
    put(rbox(1.0, .02, .02, .005, 1, (-.4, -1.04, 1.79)), 'champagne', .5)
    # ramp: hinged at the sill, resting on the deck
    L = 1.55
    ang = math.degrees(math.asin(.80 / L))
    rm = [(rbox(1.18, L, .05, .015, 2, (0, L / 2, -.05)), 'steel')]
    for k in range(8):
        rm.append((rbox(1.0, .045, .014, .004, 1, (0, .16 + k * .18, 0)), 'champagne'))
    for sx in (-1, 1):
        rm.append((rbox(.035, L, .03, .008, 1, (sx * .57, L / 2, 0)), 'champagne'))
        rm.append((rbox(.018, L - .1, .008, .002, 1, (sx * .50, L / 2, .001)), 'glow'))
    for m, mt in rm:
        put(m.rot('x', -ang).move((dx0 + dx1) / 2, yo + .02, .84), mt, .8 if mt != 'glow' else .3)
    # fins, engine pods, landing gear
    for sd in (-1, 1):
        fin = [(-2.9, 0), (-4.15, 0), (-4.8, .95), (-4.4, .95)]
        o = resample(rounded(fin, [.05, .05, .08, .08], 3), .3, True)
        th = lambda q: .055 * (1 - .5 * q[:, 1])
        G = np.stack([np.column_stack([o[:, 0], -th(o), o[:, 1]]), np.column_stack([o[:, 0], th(o), o[:, 1]])], 1)
        f = join([grid(G, closed_u=True), fan(G[:, 0]), fan(G[:, 1])]).orient_out().rot('x', -24 * sd).move(0, sd * .92, 2.38)
        put(f, 'hullgreen')
        e = tube(np.column_stack([A([[-3.0, 0], [-4.42, .92]])[:, 0], [0, 0], A([[0, .08], [0, .95]])[:, 1]]), .02, 8)
        put(e.rot('x', -24 * sd).move(0, sd * .92, 2.38), 'gold', .5)
        pod = [(-3.6, .10), (-3.5, .24), (-2.8, .33), (-1.2, .33), (.2, .22), (.7, .06)]
        pp = spline(pod, .1)
        rings = [np.column_stack([np.full(24, px), sd * 1.72 + 1.25 * pr * np.cos(np.linspace(0, TAU, 24, endpoint=False)),
                                  1.12 + .8 * pr * np.sin(np.linspace(0, TAU, 24, endpoint=False))]) for px, pr in pp]
        if sd > 0:                                   # shorter pod beside the door
            rings = [r_ * (0, 1, 1) + np.column_stack([-3.6 + (r_[:, 0] + 3.6) * .55, 0 * r_[:, 0], 0 * r_[:, 0]]) for r_ in rings]
        put(loft(rings), 'pearl')
        rr = [np.column_stack([np.full(20, px), sd * 1.72 + .20 * k * np.cos(np.linspace(0, TAU, 20, endpoint=False)),
                               1.12 + .13 * k * np.sin(np.linspace(0, TAU, 20, endpoint=False))]) for px, k in ((-3.58, 1.0), (-3.70, .94))]
        put(loft(rr), 'darkmetal', .8)
        rr = [q_ * (1, .66, .66) + (-.02, sd * 1.72 * .34, 1.12 * .34) for q_ in rr]
        put(loft(rr), 'cyan', .4)
        for px in (-2.2, 2.2):
            put(tube([(px, sd * .85, .95), (px + .1, sd * 1.0, .20)], .095, 16), 'steel', .8)
            put(tube([(px - .45, sd * .85, .92), (px + .06, sd * 1.0, .34)], .045, 12), 'champagne', .6)
            put(rbox(.62, .16, .12, .03, 3, (px + .1, sd * 1.0, .13)), 'darkmetal', .8)
            for w in (-1, 1):
                for v_ in (-1, 1):
                    yw = sd * 1.0 + v_ * .15
                    put(tube([(px + .1 + w * .22, yw - .055, .17), (px + .1 + w * .22, yw + .055, .17)], .17, 28), 'rubber', .8)
                    put(tube([(px + .1 + w * .22, yw - .062, .17), (px + .1 + w * .22, yw + .062, .17)], .085, 20), 'steel', .8)
    put(rbox(.10, .98, .20, .04, 3, (-4.30, 0, 1.42)), 'darkmetal', .8)
    put(rbox(.03, .84, .09, .012, 2, (-4.355, 0, 1.475)), 'cyan', .4)
    put(rbox(.10, 1.30, .11, .03, 3, (4.84, 0, 1.135)), 'steel', .8)          # light bar across the nose
    put(rbox(.03, 1.18, .035, .010, 2, (4.885, 0, 1.17)), 'glow', .3)
    # raised spine with a clerestory
    X_ = np.linspace(-3.0, 1.45, 26)
    e_ = np.clip(np.minimum((X_ + 3.0) / 1.3, (1.45 - X_) / .75), 0, 1); e_ = e_ * e_ * (3 - 2 * e_)
    zr, w_, h_ = np.interp(X_, xs, zt), .34 + .24 * e_, .03 + .22 * e_
    put(loft([np.column_stack([np.full(len(q), a), q]) for a, q in ((a, rounded([(-w, b - .12), (w, b - .12), (w, b), (w * .74, b + h), (-w * .74, b + h), (-w, b)], [0, 0, .03, .06, .06, .03], 4)) for a, b, w, h in zip(X_, zr, w_, h_))]), 'pearl')
    for sd in (-1, 1):
        for i0, i1 in ((7, 13), (14, 20)):
            q = np.column_stack([X_, sd * w_ * .872, zr + h_ * .5])[i0:i1]
            put(sweep(rounded([(-.060, -.01), (.060, -.01), (.050, .010), (-.050, .010)], .004, 2), q, normals=np.tile([[0, sd * .84, .54]], (i1 - i0, 1))), 'blackglass', .8)
    # collision hull in plan
    t = math.radians(yaw)
    hp = [(-4.4, -.8), (-3.4, -2.15), (.8, -1.95), (2.8, -1.6), (4.95, -.85), (4.95, .85), (2.8, 1.6), (.8, 1.75), (dx1 + .15, 1.75),
          (dx1 + .15, 3.05), (dx0 - .15, 3.05), (dx0 - .15, 2.1), (-3.4, 2.15), (-4.4, .8)]
    R.wall(*[(x + a * math.cos(t) - b * math.sin(t), y + a * math.sin(t) + b * math.cos(t)) for a, b in hp], closed=True)


def smooth_interp(x, xp, fp):
    """Monotone-ish cubic through the stations."""
    m = np.gradient(fp, xp)
    i = np.clip(np.searchsorted(xp, x) - 1, 0, len(xp) - 2)
    h = xp[i + 1] - xp[i]
    t = (x - xp[i]) / h
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * fp[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i]
            + (-2 * t ** 3 + 3 * t ** 2) * fp[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1])


BUILD = dict(corridor=corridor, ready=ready, mess=mess, deck=deck, engine=engine, airlock=airlock, hangar=hangar)
