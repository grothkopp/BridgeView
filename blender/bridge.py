import random
from scene import *
from home import *

PZ = .32                      # command platform height above the deck
CEIL = lambda y: 4.0 + .13 * np.maximum(y, -4.5) + .048 * np.maximum(y, 0) ** 2


def P3(xy, z):
    xy = A(xy)
    return np.column_stack([xy, np.full(len(xy), z)])


def chair(room, x, y, z, yaw=0):
    """Captain's chair facing +Y."""
    parts = []
    add = lambda m, mat, lm=1.5: parts.append((m, mat, lm))
    # base plate, pedestal
    add(lathe(rounded([(0, 0), (.44, 0), (.44, .03), (.36, .045), (0, .045)], [0, .008, .012, .01, 0], 3, False), step=.05).orient_out(), 'darkmetal')
    add(lathe(rounded([(.385, .03), (.43, .03), (.43, .052), (.385, .052)], .006, 2), step=.05), 'steel')
    add(loft([ring_xy(0, 0, .045, .19, .17, 36, 7), ring_xy(0, 0, .07, .19, .17, 36, 7),
              ring_xy(0, 0, .29, .245, .21, 36, 7), ring_xy(0, 0, .31, .245, .21, 36, 7)]), 'darkmetal')
    add(rbox(.5, .5, .05, .02, 3, (0, .02, .30)), 'champagne')
    # seat
    o = rounded([(-.30, -.27), (.30, -.27), (.33, .32), (-.33, .32)], [.05, .05, .12, .12], 7)
    add(pillow(o, .15, .022, .05).move(0, .05, .345), 'leather')
    ox = rounded([(-.22, -.21), (.22, -.21), (.235, .25), (-.235, .25)], .06, 5)
    add(pillow(ox, .02, .012, .012).move(0, .05, .487), 'leather')
    # back, built upright in the xz plane then tilted
    def up(m):                       # pad (xy, +z) -> (xz, facing +y)
        n = m.copy()
        n.V = np.stack([-m.V[:, 0], m.V[:, 2], m.V[:, 1]], 1)
        return n
    def rear(m):                     # same, bulging to the back
        n = m.copy()
        n.V = np.stack([m.V[:, 0], -m.V[:, 2], m.V[:, 1]], 1)
        return n
    shell = rounded([(-.29, .0), (.29, .0), (.41, .34), (.385, .52), (.25, .93), (.19, 1.01), (-.19, 1.01), (-.25, .93),
                     (-.385, .52), (-.41, .34)], [.06, .06, .16, .16, .10, .09, .09, .10, .16, .16], 8)
    back = []
    back.append((up(pillow(shell, .085, .0, .035)), 'leather'))
    back.append((rear(pillow(shell, .115, .035, .050, rings=10)), 'bronze'))
    path = np.column_stack([resample(shell, .03, True), np.zeros(len(resample(shell, .03, True)))])
    piping = sweep(ring_xy(0, 0, 0, .010, .010, 10)[:, :2], path, up=(0, 0, 1), closed=True)
    back.append((up(piping), 'champagne'))
    for sx in ():
        t = np.linspace(.10, .80, 18)
        q = np.column_stack([np.full(18, sx * .115), t, np.full(18, .134)])
        back.append((rear(sweep(ring_xy(0, 0, 0, .0025, .006, 8)[:, :2], q, up=(0, 0, 1))), 'rubber'))
    # quilted centre, bolsters, headrest
    for y0, y1, w0, w1 in ((.03, .425, .175, .218), (.432, .70, .218, .172)):
        ctr = rounded([(-w0, y0), (w0, y0), (w1, y1), (-w1, y1)], .035, 5)
        back.append((up(pillow(ctr, .055, .026, .028).move(0, 0, .075)), 'leather'))
    for s in (-1, 1):
        bo = [(s * .215, .05), (s * .275, .05), (s * .398, .345), (s * .37, .52), (s * .262, .82), (s * .195, .72), (s * .232, .40)]
        bo = rounded(bo if s > 0 else bo[::-1], .035, 4)
        back.append((up(pillow(bo, .095, .03, .035).move(0, 0, .06)), 'leather'))
    hd = rounded([(-.185, .72), (.185, .72), (.17, .965), (-.17, .965)], .06, 6)
    back.append((up(pillow(hd, .085, .018, .035).move(0, 0, .075)), 'leather'))
    for m, mat in back:
        add(m.rot('x', 11).move(0, -.235, .40), mat)
    # armrests
    for s in (-1, 1):
        add(rbox(.135, .60, .07, .024, 4).rot('x', -3).move(s * .435, .06, .60), 'champagne')
        add(rbox(.09, .50, .235, .03, 4).move(s * .425, .045, .375), 'darkmetal')
        add(rbox(.022, .54, .28, .009, 3).move(s * .480, .05, .345), 'champagne')
        add(rbox(.105, .34, .018, .008, 2).rot('x', -3).move(s * .435, -.03, .673), 'leather')
        g = rbox(.06, .14, .006, .002, 1).rot('x', -3).move(s * .435, .24, .660)
        add(g, 'blackglass')
    for m, mat, lm in parts:
        m.V[:, :2] *= 1.10
        room.add(m.rot('z', yaw).move(x, y, z), mat, lm=lm)
    room.disc(x, y, .46)


def stool(room, x, y, z, yaw=0):
    pr = []
    ring = lathe(rounded([(.19, .02), (.225, .02), (.225, .045), (.19, .045)], .01, 3), step=.03)
    pr.append((ring, 'champagne'))
    pr.append((lathe([(0, 0), (.06, 0), (.055, .05), (.022, .07), (.022, .42), (.05, .455), (0, .455)], step=.02).orient_out(), 'champagne'))
    for k in range(4):
        pr.append((rbox(.19, .022, .014, .005, 1, (.11, 0, .026)).rot('z', 90 * k + 45), 'champagne'))
    # moulded shell: seat curves up into the backrest
    t = np.linspace(0, 1, 26)
    cl = spline([(.22, .455), (.10, .47), (-.08, .462), (-.17, .50), (-.215, .62), (-.25, .80), (-.262, .86)], .02)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))])
    L /= L[-1]
    cy, cz = np.interp(t, L, cl[:, 0]), np.interp(t, L, cl[:, 1])
    w = np.interp(t, [0, .06, .3, .5, .75, .95, 1], [.12, .185, .215, .20, .20, .165, .12])
    dy, dz = np.gradient(cy), np.gradient(cz)
    n = np.hypot(dy, dz)
    ny, nz = -dz / n, dy / n
    if nz[3] < 0:
        ny, nz = -ny, -nz
    u = np.linspace(-1, 1, 13)
    top, bot = [], []
    for i in range(len(t)):
        lift = .05 * np.abs(u) ** 2.6
        top.append(np.stack([u * w[i], cy[i] + ny[i] * (lift + .022), cz[i] + nz[i] * (lift + .022)], 1))
        bot.append(np.stack([u * w[i] * 1.02, cy[i] + ny[i] * (lift - .018), cz[i] + nz[i] * (lift - .018)], 1))
    P = np.concatenate([A(top), A(bot)[:, ::-1]], 1)
    sh = join([grid(P, closed_v=True), fan(P[0]), fan(P[-1])]).orient_out()
    pr.append((sh, 'leather'))
    for m, mat in pr:
        room.add(m.rot('z', yaw).move(x, y, z), mat, lm=1.4)
    room.disc(x, y, .24)


def console(room, a0, a1, side=False):
    """One curved console bank, angles from the bow clockwise."""
    z = PZ
    L = lambda pr, mat, lm=1.0: room.add(lathe(pr, a0=a0, a1=a1, step=.1, maxlen=3), mat, lm=lm)
    solid = lambda pr, mat, lm=1.0: room.add(sweep(A(pr) * (1, 1), P3(arc(0, 0, 1, a0, a1, .02), 0)), mat, lm=lm)
    toward = (0, 0, 2.2)

    def band(pr, mat, lm=1.0):
        m = lathe(pr, a0=a0, a1=a1, step=.1, maxlen=3)
        # orient by the profile: left-hand side of travel is the room side
        room.add(m.orient_to(toward), mat, lm=lm)
    if side:
        band([(4.02, z), (4.02, z + .05)], 'champagne')
        band(rounded([(4.02, z + .05), (4.05, z + .10), (4.0, z + .50), (4.0, z + .575)], [0, .03, .06, 0], 4, False), 'steel')
        body = rounded([(4.0, z + .635), (3.93, z + .635), (3.93, z + .71), (4.06, z + .80)], [0, .02, .05, 0], 5, False)
        band(body, 'champagne', 1.2)
        gz = z + .605
        s0, s1 = (4.075, z + .81), (4.62, z + 1.135)
        band(rounded([(4.06, z + .80), (4.075, z + .81)], 0, 1, False), 'champagne', .4)
        band(rounded([(s1[0], s1[1]), (4.68, z + 1.175), (4.80, z + 1.165)], [0, .03, 0], 4, False), 'champagne', 1.2)
        n = 3
    else:
        band([(4.42, z), (4.42, z + .05)], 'champagne')
        band([(4.42, z + .05), (4.42, z + .60), (4.36, z + .66), (4.02, z + .66)], 'steel')
        band(rounded([(4.02, z + .60), (3.95, z + .60), (3.93, z + .655), (3.95, z + .73), (4.12, z + .765)],
                     [0, .012, .02, .03, 0], 4, False), 'champagne', 1.2)
        band([(4.02, z + .60), (4.02, z + .66)], 'champagne', .4)
        gz = z + .628
        s0, s1 = (4.70, z + .875), (4.93, z + 1.19)
        band([(4.12, z + .765), (4.13, z + .768)], 'gold', .4)
        band([(4.62, z + .852), (4.70, z + .872)], 'champagne', .6)
        band(rounded([s1, (4.95, z + 1.225), (5.05, z + 1.25)], [0, .02, 0], 4, False), 'champagne', 1.2)
        n = max(1, int(round((a1 - a0) / 11.5)))
    # light under the nose, kick light at the floor
    r = 4.0 if side else 4.0
    e = arc(0, 0, r - (.012 if side else .055), a0, a1, .08)
    nor = np.column_stack([-e / np.linalg.norm(e, axis=1, keepdims=True), np.zeros(len(e))])
    room.add(sweep([(-.024, -.01), (.024, -.01), (.024, .012), (-.024, .012)], P3(e, gz), normals=nor), 'glow', lm=.25)
    if not side:
        k = arc(0, 0, 4.405, a0, a1, .08)
        room.add(sweep([(-.022, -.01), (.022, -.01), (.022, .012), (-.022, .012)], P3(k, z + .085), normals=np.column_stack(
            [-k / np.linalg.norm(k, axis=1, keepdims=True), np.zeros(len(k))])), 'glow', lm=.25)
    # screens
    w = (a1 - a0) / n
    for i in range(n):
        g = .35
        th = np.radians(np.linspace(a0 + i * w + g, a0 + (i + 1) * w - g, 9))
        t = np.linspace(0, 1, 5)
        rr = s0[0] + (s1[0] - s0[0]) * t
        zz = s0[1] + (s1[1] - s0[1]) * t
        bulge = np.sin(t * np.pi) * .012
        P = np.stack([np.outer(np.sin(th), rr - bulge), np.outer(np.cos(th), rr - bulge),
                      np.broadcast_to(zz + bulge, (9, 5))], 2)
        cell = (i * 5 + 2) % 12 if not side else [3, 0, 6][i % 3]
        screen(room, P, cell, toward=toward)
        if not side:
            rr = np.linspace(4.135, 4.615, 5)
            zz = np.linspace(z + .769, z + .851, 5)
            P = np.stack([np.outer(np.sin(th), rr), np.outer(np.cos(th), rr), np.broadcast_to(zz, (9, 5))], 2)
            screen(room, P, 12 + i % 4, 'desk', toward=(0, 0, 9))
    band([(s0[0] + .004, s0[1] - .004), (s1[0] + .008, s1[1] - .008)], 'rubber', .2)
    if not side:
        band([(4.125, z + .764), (4.63, z + .846)], 'rubber', .2)
        for a in np.arange(a0 + 6, a1 - 3, 11.5):
            for da, rr, q in ((0, 4.27, .055), (3.1, 4.33, .034)):
                x, y = rr * math.sin(math.radians(a + da)), rr * math.cos(math.radians(a + da))
                zz = z + .769 + (rr - 4.135) * .171
                room.add(cyl(q, .034, (x, y, zz), .006, 36), 'gold', lm=1.5)
                room.add(cyl(q * 1.18, .008, (x, y, zz), .002, 36), 'champagne', lm=1)
    room.wall(*arc(0, 0, 3.95, a0, a1, .4))


def cap(room, a, r0=3.86, r1=4.95, w=5.0, h=1.23):
    """Sculpted end block of a console bank."""
    z = PZ
    # runs down to the lower floor: the aft blocks reach over the edge of the platform
    pr = rounded([(r0, -PZ), (r1, -PZ), (r1, h), (r0 + .42, h), (r0, h - .42)], [.02, .02, .06, .30, .12], 8)
    def inset(i, r=.05):
        k = i * (math.sqrt(2) - 1)
        return rounded([(r0 + i, i), (r1 - i, i), (r1 - i, h - i), (r0 + .42 + k, h - i), (r0 + i, h - .42 - k)], [r, r, r, .16, .10], 8)
    e = math.degrees(.075 / 4.4)              # edge radius seen as an angle
    rows = []
    for k in np.linspace(0, math.pi / 2, 6):
        rows.append((a - w / 2 - .6 + e * (1 - math.sin(k)), -.075 * (1 - math.cos(math.pi / 2 - k))))
    rows = [(x, -.075 * (1 - math.sin(k))) for k, x in ((k, a - w / 2 - .6 + e * (1 - math.cos(k))) for k in np.linspace(0, math.pi / 2, 6))]
    mid = [(x, 0) for x in np.linspace(rows[-1][0], 2 * a - rows[-1][0], 6)[1:-1]]
    rows = rows + mid + [(2 * a - x, o) for x, o in rows[::-1]]
    def body(rows, grow, mat, lm=1.2):
        G = []
        for x, o in rows:
            q, th = offset(pr, o + grow), math.radians(x)
            G.append(np.column_stack([math.sin(th) * q[:, 0], math.cos(th) * q[:, 0], q[:, 1] + z]))
        c, d = G[0].mean(0), G[-1].mean(0)
        room.add(grid(A(G), closed_v=True).orient_out(), mat, lm=lm)
        room.add(fan(G[0]).orient_to(c + (c - d) * 5), mat, lm=lm); room.add(fan(G[-1]).orient_to(d + (d - c) * 5), mat, lm=lm)
    body(rows, 0, 'steel')
    for x, sg in ((rows[0][0], -1), (rows[-1][0], 1)):       # ivory inlay with a gold line on both end faces
        for ins, mat, k in ((-.17, 'ivory', .10), (-.155, 'gold', .06)):
            q, th = inset(-ins), math.radians(x + sg * k)
            G = np.column_stack([math.sin(th) * q[:, 0], math.cos(th) * q[:, 0], q[:, 1] + z])
            to = G.mean(0) + A([sg * math.cos(th), -sg * math.sin(th), 0]) * 3
            room.add(fan(G).orient_to(to), mat, lm=1.0 if mat == 'ivory' else .5)
    for sg in (-1, 1):
        x = a + sg * w * .30
        body([(x - .10, .004), (x + .10, .004)], 0, 'gold', .4)
    t0, t1 = math.radians(a - w / 2), math.radians(a + w / 2)
    c = lambda t, r: (r * math.sin(t), r * math.cos(t))
    room.wall(c(t0, r1 + .9), c(t0, r0), c(t1, r0), c(t1, r1 + .9))


def build():
    R = Room('bridge', 4096)
    rnd = random.Random(7)
    z = PZ

    # ------------------------------------------------------------- floors
    edge_c, r1, r2 = 2.1, 6.72, 7.17          # aft step arcs
    R.floors = [('arc', edge_c, r1, r2, PZ)]
    flat = lambda r0, r1, col=None, a0=0, a1=360: lathe([(r0, z), (r1, z)], a0=a0, a1=a1, step=.1).orient_to((0, 0, 9))
    P = plate(arc(0, 0, 1.441, 0, 360, .06)[:-1], cell=.2)
    P.V[:, 2] = z
    R.add(P.orient_to((0, 0, 9)), 'marble')
    rings = [(1.45, 2.12, 12), (2.13, 2.78, 16), (3.10, 4.46, 24)]
    for r0, r1_, n in rings:
        for i in range(n):
            a = 360 / n * i + (7 if n == 16 else 0)
            v = rnd.uniform(.86, 1.12)
            R.add(flat(r0, r1_, a0=a, a1=a + 360 / n), 'stone', col=(v, v * rnd.uniform(.97, 1.02), v * rnd.uniform(.95, 1.03)))
            if r1_ < 3:
                t = math.radians(a)
                q = rbox(.007, r1_ - r0, .0016, .0003, 1).move(0, (r0 + r1_) / 2, z - .0004).rot('z', -a)
                R.add(q, 'gold', lm=.3)
    R.add(flat(2.79, 3.09), 'marble')
    for a, b in ((1.441, 1.45), (2.12, 2.13), (2.78, 2.79), (3.09, 3.10)):
        R.add(flat(a, b), 'gold', lm=.6)
    # aft apron of the platform between the circle and the step edge
    ap = np.vstack([arc(0, edge_c, r1, 180 - 57, 180 + 57, .12), arc(0, 0, 4.46, 240, 120, .12)])
    P = plate(ap, cell=.2)
    P.V[:, 2] = z
    R.add(P.orient_to((0, 0, 9)), 'stone')

    def step_edge(r, zt, mat='champagne'):
        p = arc(0, edge_c, r, 180 - 57, 180 + 57, .08)
        n = np.column_stack([(p - (0, edge_c)) / r, np.zeros(len(p))])
        # nosing, lit riser, toe
        nose = rounded([(-.03, -.10), (.03, -.10), (.03, .012), (-.03, .012)], [0, 0, .01, .01], 3)
        q = P3(p, zt - .03)
        R.add(sweep(rounded([(-.030, -.036), (.033, -.036), (.033, .014), (-.030, .014)], [0, 0, .012, .008], 3), q, normals=n), mat, lm=1.2)
        R.add(sweep(rounded([(-.026, -.02), (.026, -.02), (.026, .027), (-.026, .027)], [0, 0, .008, .008], 2), P3(p, zt - .088), normals=n), 'glow', lm=.25)
        R.add(sweep([(-.055, -.05), (.0, -.05), (.0, -.012), (-.055, -.012)], P3(p, zt - .108), normals=n), mat, lm=.6)
    step_edge(r1, PZ)
    step_edge(r2, PZ / 2)
    tread = np.vstack([arc(0, edge_c, r2, 180 - 57, 180 + 57, .12), arc(0, edge_c, r1 - .02, 180 + 57, 180 - 57, .12)])
    P = plate(tread, cell=.15)
    P.V[:, 2] = PZ / 2
    R.add(P.orient_to((0, 0, 9)), 'stone')

    # -------------------------------------------------------- side/rear wall
    half = rounded([(5.10, 1.46), (5.62, .1), (5.85, -1.6), (5.85, -7.15), (0, -7.15)], [0, 1.2, 1.2, .9, 0], 10, False)
    plan = np.vstack([half, (half * (-1, 1))[::-1][1:]])
    plan = resample(plan, .1)
    W = wallmap(plan)                       # path runs clockwise, room on the right
    F = lambda q, d: W(q, -d)               # +d now points into the room
    F.at, F.length = W.at, W.length
    mid = W.length / 2
    top = 4.45
    H = {}
    sA = W.at(5.80, -.75)
    H['low'] = arch(2.75, 1.17, .58, sA, 1.52, .06)
    H['up'] = rrect(2.6, .66, .31, sA, 3.19)
    corr = mid - 4.15                        # starboard: corridor
    door = mid + 4.15                        # port: ready room
    H['corr'] = arch(1.9, 2.62, .72, corr, 0)
    H['door'] = arch(1.9, 2.62, .72, door, 0)
    H['rear'] = rrect(4.7, 1.62, .22, mid, 1.92)
    for i, s in enumerate((mid - 2.735, mid + 2.735)):
        H['ni%d' % i] = rrect(.31, 1.72, .10, s, 1.92)
    H['low2'] = H['low'] * (-1, 1) + (W.length, 0)
    H['up2'] = H['up'] * (-1, 1) + (W.length, 0)
    outer = [(0, 0), (W.length, 0), (W.length, top), (0, top)]
    R.add(plate(outer, [h for h in H.values()], F, cell=.2, depth=.0).orient_to((0, -2, 2)), 'ivory')
    # reveals per opening
    def reveal(h, d, mat='ivory', lm=1.0, flip=False):
        L = resample(h, .08, True)
        k = np.linspace(0, -d, max(2, int(d / .12) + 2))
        g = grid(np.stack([F(offset(L, .006), x) for x in k], 1), closed_u=True)   # just behind the rim
        c = F(A([h.mean(0)]), -d / 2)[0]
        R.add(g.orient_to(c), mat, lm=lm)
    back = lambda h, d, holes=(), mat='ivory', lm=1.0: R.add(
        plate(offset(h, .02), holes, lambda q, e: F(q, e - d), cell=.2).orient_to((0, -2, 2)), mat, lm=lm)
    for k in ('low', 'low2'):
        s = H[k].mean(0)[0]
        reveal(H[k], .52)
        win = rrect(1.7, .66, .30, s, 2.04)
        back(H[k], .52, [win])
        G = lambda q, e, d=.52: F(q, e - d)
        rim(R, G, win, .06, .035)
        rim(R, F, H[k], .075, .05, 'champagne', glow=(.135, .05))
        gl = resample(offset(win, .10), .06, True)
    for k in ('up', 'up2'):
        reveal(H[k], .42)
        back(H[k], .42)
        rim(R, F, H[k], .06, .04)
        s = H[k].mean(0)[0]
        q = np.column_stack([np.linspace(s - 1.05, s + 1.05, 24), np.full(24, 2.905)])
        strip(R, F(q, -.38), .045, up=(F(q[:1], .1) - F(q[:1], 0))[0] * 10 + (0, 0, .3))
    # aft side bays: lit arch, info console, rib lines
    for sg in (0, 1):
        fl = (lambda s: s) if sg == 0 else (lambda s: W.length - s)
        s = fl(W.at(5.85, -4.75))
        side_bay(R, F, s, desk=sg == 0)
        for y0 in (-2.62, -3.05):
            rib(R, F, fl(W.at(5.85, y0)), 1.45 if y0 > -3 else .0, 3.40)
        rib(R, F, fl(W.at(5.85, -6.45)), 0, 3.32)
    for zz in (.16, 2.98):
        q = np.column_stack([np.linspace(W.at(5.85, -3.3), W.at(5.85, -6.3), 20), np.full(20, zz)])
        for m in (0, 1):
            qq = q if m == 0 else q * (-1, 1) + (W.length, 0)
            seam(R, F, qq)
    q = [(mid - 5.75, 3.05), (mid - 3.2, 3.18), (mid, 3.20), (mid + 3.2, 3.18), (mid + 5.75, 3.05)]
    seam(R, F, spline(q, .15))
    for s in (mid - 5.33, mid + 5.33):
        seam(R, F, [(s, .15), (s, 3.0)])

    # niches flanking the screen
    for i in (0, 1):
        h = H['ni%d' % i]
        s = h.mean(0)[0]
        reveal(h, .30, 'champagne')
        back(h, .30, mat='ivory')
        rim(R, F, h, .05, .035)
        q = lambda zz, d: F(A([[s, zz]]), d)[0]
        for zz in (1.95,):
            c = q(zz, -.15)
            R.add(rbox(.31, .28, .035, .01, 2).move(c[0], c[1], zz - .035), 'champagne', lm=1.2)
        for zz in (2.755, 1.905):
            c = q(zz, -.15)
            R.add(cyl(.035, .01, (c[0], c[1], zz), .003, 16), 'spot', lm=.2)
    # rear mission screen
    h = H['rear']
    reveal(h, .10, 'champagne')
    s0 = mid - 2.35
    sg, zg = np.linspace(mid + 2.37, mid - 2.37, 25), np.linspace(1.10, 2.74, 9)
    PP = np.stack([F(np.stack([sg, np.full_like(sg, v)], 1), -.07) for v in zg], 1)
    m = grid(PP, maxlen=99).orient_to((0, 0, 2))
    lo, hi = m.UV.reshape(-1, 2).min(0), m.UV.reshape(-1, 2).max(0)
    q = (m.UV - lo) / (hi - lo)
    R.add(m, 'rear', lm=.1, uv0=q, node='rearscreen')
    rim(R, F, h, .11, .07, 'champagne', glow=(.155, .03))
    # openings: corridor and bronze doors
    for s, k in ((corr, 'corr'), (door, 'door')):
        reveal(H[k], .30)
        rim(R, F, H[k], .10, .07, 'champagne', step=.06)
        ped = offset(H[k], .22)
        channel_arch(R, F, s, 1.9, 2.62, .72, .20)

    # low cabinet below the mission screen
    cab = rounded([(-2.62, -7.12), (2.62, -7.12), (2.62, -6.62), (-2.62, -6.62)], [0, 0, .16, .16], 8)
    def slab(poly, z0, z1, b=.012):
        G = np.stack([np.column_stack([offset(poly, -b), np.full(len(poly), z0)]),
                      np.column_stack([poly, np.full(len(poly), z0 + b)]),
                      np.column_stack([poly, np.full(len(poly), z1 - b)]),
                      np.column_stack([offset(poly, -b), np.full(len(poly), z1)])], 1)
        return join([grid(G, closed_u=True), fan(G[:, 0]), fan(G[:, -1])]).orient_out()
    R.add(slab(offset(cab, -.05), 0, .10), 'darkmetal')
    for i in range(6):
        w = 5.24 / 6
        x0 = -2.62 + i * w
        r = [.012] * 4
        if i == 0: r[3] = .16
        if i == 5: r[2] = .16
        c = rounded([(x0 + .004, -7.12), (x0 + w - .004, -7.12), (x0 + w - .004, -6.62), (x0 + .004, -6.62)], r, 6)
        R.add(slab(c, .10, .70), 'steel', lm=1.2)
    R.add(slab(offset(cab, .02), .70, .745, .015), 'champagne', lm=1.3)
    strip(R, P3([(-2.35, -6.665), (0, -6.665), (2.35, -6.665)], .05), .04, up=(0, 1, 0), lip=None)
    R.wall((-2.65, -7.2), (-2.65, -6.6), (2.65, -6.6), (2.65, -7.2))

    # niche dressing
    x = 2.735
    pothos(R, x, -7.28, 2.02, rnd, 9, .55, .2, .05, (0, .1), 20)
    vase(R, x, -7.28, 1.95, .075)
    bowl(R, x, -7.28, 1.06 + .0, .115)
    book_row(R, -x - .13, -7.30, 1.95, .25, rnd)
    t = vase(R, -x, -7.28, 1.06, .10)
    bush(R, -x, -7.28, t - .05, rnd, 70, .34, .24, .045)

    # -------------------------------------------------------- side counters
    for sgn in (1, -1):
        ins = arc(0, 0, 4.66, 79, 126, .15)
        wl = half[(half[:, 1] < 1.0) & (half[:, 1] > -3.0)]
        wl = resample(half, .1)
        wl = wl[(wl[:, 1] < .92) & (wl[:, 1] > -2.72)]
        poly = np.vstack([ins, wl[::-1] + (.02, 0)])
        m = plate(poly, cell=.2)
        m.V[:, 2] = z + 1.17
        m = m.orient_to((0, 0, 9))
        R.add(m if sgn > 0 else mirror_x(m), 'champagne', lm=1.2)
        # shelf floor inside the alcove
    yA = -.75
    lx = -5.62
    book_row(R, lx - .10, yA - .95, z + 1.20, .62, rnd, axis=1)
    book_stack(R, -5.25, yA - .12, z + 1.17, rnd, 3)
    lamp(R, -5.12, yA + .42, z + 1.17, 1.0)
    t = vase(R, lx - .05, yA + .85, z + 1.17, .085, 'steel')
    bush(R, lx - .05, yA + .85, t - .04, rnd, 70, .30, .22, .045)
    pothos(R, -5.98, yA + .3, 2.90, rnd, 26, 1.15, .55, .085, (.36, .0), 60)
    pothos(R, -5.98, yA - .55, 2.90, rnd, 12, .7, .4, .08, (.32, .0), 40)
    bowl(R, 5.38, yA + .45, z + 1.17, .21)
    t = vase(R, 5.42, yA - .5, z + 1.17, .15)
    bush(R, 5.42, yA - .5, t - .05, rnd, 130, .42, .34, .06)
    vase(R, 6.0, yA + .4, 2.86, .1, 'gold')
    book_row(R, -5.99, yA + .62, 2.86, .42, rnd, axis=1)
    vase(R, -6.0, yA - 1.05, 2.86, .1, 'gold')
    book_row(R, 5.99, yA - .75, 2.86, .5, rnd, axis=1)

    # starboard counter gets its own reading corner
    lamp(R, 5.12, yA - 1.30, z + 1.17, 1.05)
    book_row(R, 5.70, yA - 1.62, z + 1.20, .62, rnd, axis=1)
    book_stack(R, 5.30, yA + .98, z + 1.17, rnd, 4)
    pothos(R, 5.98, yA + .25, 2.90, rnd, 22, 1.05, .5, .085, (-.36, .0), 54)
    # port counter: second plant and more books
    t = vase(R, -5.36, yA - 1.45, z + 1.17, .13)
    bush(R, -5.36, yA - 1.45, t - .05, rnd, 110, .40, .32, .06)
    book_stack(R, -5.02, yA - .62, z + 1.17, rnd, 4)
    # on the console end blocks, next to the steps
    zt = z + 1.262
    t = vase(R, -3.72, -2.66, zt, .13)
    bush(R, -3.72, -2.66, t - .05, rnd, 150, .46, .38, .066)
    pothos(R, -4.45, -2.86, zt + .02, rnd, 16, .85, .36, .075, (0, -.26), 40)
    lamp(R, 3.62, -2.58, zt, 1.0)
    book_stack(R, 3.98, -2.80, zt, rnd, 4)
    pothos(R, 4.60, -2.88, zt + .02, rnd, 14, .8, .34, .075, (0, -.26), 36)
    # low cabinet below the mission screen
    book_stack(R, -1.55, -6.86, .745, rnd, 4)
    book_row(R, -2.35, -6.90, .745, .52, rnd)
    lamp(R, -2.47, -6.80, .745, .62, True)
    book_row(R, 1.62, -6.90, .745, .42, rnd)
    pothos(R, 2.36, -6.86, .78, rnd, 9, .42, .22, .055, (.04, .16), 30)
    # what the watch left lying around
    cup(R, 3.42, -2.90, zt, 30); candles(R, 4.22, -2.62, zt, 31)
    cup(R, -5.06, yA + .10, z + 1.17, 120); candles(R, -5.10, yA + .84, z + 1.17, 33); pot(R, -5.14, yA - 1.06, z + 1.17, rnd, .07, CLAY, .17)
    pot(R, 5.06, yA - .05, z + 1.17, rnd, .07, CREAM, .18); cup(R, 5.02, yA - .78, z + 1.17, 200); open_book(R, 5.10, yA + .52, z + 1.17, 78, NIGHT)
    lamp(R, 5.96, yA - 1.08, 2.86, .62, True); lamp(R, -5.96, yA + 1.02 - .62, 2.86, .62, True)
    candles(R, -.95, -6.84, .745, 35); pot(R, .95, -6.86, .745, rnd, .07, CREAM, .17); lamp(R, 2.06, -6.82, .745, .62, True)
    # window seat in the port bay, where the watch sits down between shifts
    from rooms import sofa, cushion, drape
    sofa(R, [(-5.76, -5.80), (-5.76, -3.90)], (1, 0), back=.80)
    cushion(R, -5.44, -5.48, .46, 82, (.07, .12, .27)); cushion(R, -5.42, -5.12, .46, 98, OCHRE, .40); cushion(R, -5.44, -4.12, .46, 99, GREEN)
    drape(R, (-5.76, -4.60), (1, 0), .56, CREAM, (RUST, NIGHT), 41, back=.80)
    drum(R, -4.72, -5.32, .34, .40); cup(R, -4.64, -5.20, .40, 15); pot(R, -4.82, -5.44, .40, rnd, .06, CREAM, .17); lamp(R, -4.66, -5.42, .40, .85)
    # floor plants in the aft corners
    for sg in (1, -1):
        planter(R, sg * 5.28, -6.28, 0, rnd)
        planter(R, sg * 5.42, -3.42, 0, rnd, .16, .38, .72, .36, 130)

    # ------------------------------------------------- consoles and seating
    console(R, -64, 64)
    for a, b in ((74, 122), (-122, -74)):
        console(R, a, b, True)
    for a in (69, -69):
        cap(R, a, 3.90, 4.95, 9.0, 1.215)
    for a in (125.5, -125.5):
        cap(R, a, 3.80, 5.15, 6.0, 1.26)
    R.wall((4.3, -2.6), (5.9, -2.9)); R.wall((-4.3, -2.6), (-5.9, -2.9))
    # close the gap from the end block to the wall
    for s in (1, -1):
        m = rbox(1.35, .30, 1.21, .05, 4).rot('z', -8).move(5.15, -2.80, z - .0)
        R.add(m if s > 0 else mirror_x(m), 'ivory')
        m = rbox(1.40, .36, .05, .02, 3).rot('z', -8).move(5.15, -2.80, z + 1.19)
        R.add(m if s > 0 else mirror_x(m), 'champagne')
        m = rbox(1.40, .34, .34, .02, 3).rot('z', -8).move(5.15, -2.80, 0)
        R.add(m if s > 0 else mirror_x(m), 'champagne')
    R.node = 'chair'; chair(R, 0, 0, z, 180); R.node = ''
    for s in (-1, 1):
        a = 33 * s
        stool(R, 3.05 * math.sin(math.radians(a)), 3.05 * math.cos(math.radians(a)), z, -a + 14 * s)

    # ---------------------------------------------------------- front wall
    RR = 5.2
    fp = rounded([(5.03, z - .30), (5.03, z + 1.24), (5.34, z + 1.27), (5.43, z + 1.86), (4.86, 4.42), (4.55, 4.60), (4.46, 4.60)],
                 [0, .03, .05, .40, .22, .05, 0], 8, False)
    seg = np.linalg.norm(np.diff(fp, axis=0), axis=1)
    S = np.concatenate([[0], np.cumsum(seg)])
    fr, fz = lambda s: np.interp(s, S, fp[:, 0]), lambda s: np.interp(s, S, fp[:, 1])
    s_of_z = lambda v: np.interp(v, fp[:, 1], S)

    def FM(q, d):
        th, s = q[:, 0] / RR, q[:, 1]
        r, zz = fr(s), fz(s)
        e = .01
        dr, dz = fr(np.minimum(s + e, S[-1])) - fr(np.maximum(s - e, 0)), fz(np.minimum(s + e, S[-1])) - fz(np.maximum(s - e, 0))
        n = np.hypot(dr, dz) + 1e-9
        r, zz = r - dz / n * d, zz + dr / n * d
        k = np.clip((zz - 2.4) / 2.2, 0, 1)
        y = 4.5 * np.cos(th)
        zz = zz + k * (CEIL(y) + .03 - 4.60)
        return np.stack([r * np.sin(th), r * np.cos(th), zz], 1)
    al = math.radians(77.5) * RR
    lows = []
    zl0, zl1 = s_of_z(z + 1.33), s_of_z(z + 1.71)
    ed = np.linspace(-66, 66, 6)
    for i in range(5):
        a, b = math.radians(ed[i]) * RR, math.radians(ed[i + 1]) * RR
        slant = lambda e: .10 * np.sign(e) * min(1, abs(e) / 2)
        g = .075
        lows.append(rounded([(a + g + slant(a), zl0), (b - g + slant(b), zl0), (b - g - slant(b) * .6, zl1), (a + g - slant(a) * .6, zl1)], .09, 6))
    wb, wt = math.radians(60.5) * RR, math.radians(70.0) * RR
    zb, zt = s_of_z(2.36), s_of_z(4.43)
    big = rounded([(-wb, zb), (0, zb), (wb, zb), (wt, zt - .42), (wt - .42, zt), (0, zt + .05), (-wt + .42, zt), (-wt, zt - .42)],
                  [.62, 0, .62, .55, .55, 0, .55, .55], 12)
    outer = [(-al, 0), (al, 0), (al, S[-1]), (-al, S[-1])]
    R.add(plate(outer, lows + [big], FM, cell=.08, depth=0).orient_to((0, 0, 2)), 'ivory', lm=1.1)
    for h in lows:
        L = resample(h, .06, True)
        R.add(plate(offset(h, .01), (), lambda q, d: FM(q, d - .09), cell=.25).orient_to((0, 0, 2)), 'tint', lm=.02)
        R.add(grid(np.stack([FM(L, 0), FM(L, -.10)], 1), closed_u=True).orient_to(FM(A([h.mean(0)]), 0)[0]), 'champagne')
        rim(R, FM, h, .035, .018, 'champagne', step=.05)
    # deep stepped frame of the main window
    c0 = FM(A([big.mean(0)]), .3)[0]
    L = resample(big, .07, True)
    prev = L
    steps = [(0.00, 0.0, -.16, 'ivory'), (-.0, -.16, -.16, 'champagne')]
    lp, dp = L, 0.0
    for depth, inset, mat in ((-.12, .05, 'champagne'), (-.23, .05, 'steel'), (-.34, .0, 'champagne')):
        R.add(grid(np.stack([FM(lp, dp), FM(lp, depth)], 1), closed_u=True).orient_to(c0), mat, lm=1.2)
        if inset:
            n2 = offset(lp, -inset)
            R.add(grid(np.stack([FM(lp, depth), FM(n2, depth)], 1), closed_u=True).orient_to(c0 * (.2, .2, 1)), 'steel' if mat == 'champagne' else 'champagne')
            e_ = offset(lp, -.012)
            P_, N_ = outline_on(FM, e_, depth, .07)
            R.add(swp_n([(-.004, -.004), (.004, -.004), (.004, .004), (-.004, .004)], P_, N_), 'rubber', lm=.2)
            lp = n2
        dp = depth
    rim(R, FM, big, .085, .055, 'champagne', step=.07)
    # the light follows sides and top only; below the glass runs a plain metal sill
    a = resample(offset(big, .165), .05, True)
    a = np.roll(a, -int(np.argmin(np.abs(a[:, 0]) + 9 * (a[:, 1] > zb + .5))), 0)
    a = a[a[:, 1] > zb - .105]                       # the ends slip under the sill
    P_ = FM(a, 0); N_ = (FM(a, 1e-3) - P_) / 1e-3
    for (w0, w1, h_), mt in (((-.030, .030, .012), 'glow'), ((-.062, -.032, .034), 'champagne'), ((.032, .062, .034), 'champagne')):
        R.add(sweep(rounded([(w0, -.012), (w1, -.012), (w1, h_), (w0, h_)], [0, 0, .008, .008], 3), P_, normals=N_), mt, lm=.25 if mt == 'glow' else .7)
    for e in (a[:4], a[-4:]):                        # metal end caps
        P_ = FM(e, 0); N_ = (FM(e, 1e-3) - P_) / 1e-3
        m_ = sweep(rounded([(-.062, -.012), (.062, -.012), (.062, .036), (-.062, .036)], [0, 0, .010, .010], 3), P_, normals=N_)
        R.add(m_, 'champagne', lm=.7)
    for sd in (-1, 1):                               # second, softer line down the inside of the frame
        b_ = resample(big, .05, True); b_ = b_[(b_[:, 0] * sd > 0) & (b_[:, 1] > zb + .30) & (b_[:, 1] < zt - .30)]
        b_ = b_[np.argsort(b_[:, 1])] - A([sd * .012, 0])
        P_ = FM(b_, -.06); I_ = FM(b_ - A([sd * .01, 0]), -.06) - P_
        strip(R, P_, .035, up=I_.mean(0) / np.linalg.norm(I_.mean(0)), mat='glowsoft')
    o_ = resample(offset(big, .262), .05, True); o_[:, 1] = np.maximum(o_[:, 1], zb - .135)
    rim(R, FM, resample(o_, .06, True), .05, .040, 'champagne', step=.06)
    R.front = [[float(v) for v in p] for p in FM(resample(offset(big, -.10), .15, True), -.30)]
    m = plate(offset(big, .0), (), lambda q, d: FM(q, d - .30), cell=.25).orient_to((0, 0, 2))
    lo, hi = m.UV.reshape(-1, 2).min(0), m.UV.reshape(-1, 2).max(0)
    q0 = (m.UV - lo) / (hi - lo)
    R.add(m, 'frontglass', lm=.02, uv0=q0, node='frontscreen')

    # sweeping pilaster between the front and the side alcoves
    for s in (1, -1):
        base = A([[4.98, 1.62], [5.20, 1.40], [5.32, .98]])
        rings, front = [], []
        for zz, inn, wd in ((z + .30, .0, 1.0), (2.0, .03, .95), (2.8, .10, .95), (3.4, .24, 1.0), (3.9, .48, 1.15), (4.3, .85, 1.5)):
            d = A([-.95, -.31])
            c = A([5.22, 1.42]) + d * inn
            t = A([.35, -.94]) * wd
            pts = rounded([c - t * .34 - d * (.3 + inn), c + t * .34 - d * (.3 + inn), c + t * .26 + d * .10, c - t * .26 + d * .10], .06, 4)
            rings.append(P3(pts, zz)); front.append(c + d * .10)
        rr = A(rings)
        zz = rr[:, 0, 2]
        zs = np.linspace(zz[0], zz[-1], 22)
        G = np.stack([np.stack([np.interp(zs, zz, rr[:, i, k]) for k in range(3)], 1) for i in range(rr.shape[1])], 1)
        sm = G.copy()
        for _ in range(6):
            sm[1:-1] = (sm[:-2] + 2 * sm[1:-1] + sm[2:]) / 4
        m = loft(sm)
        R.add(m if s > 0 else mirror_x(m), 'ivory')
        mid_i = [i for i in range(sm.shape[1])]
        # light line on its inner face
        n = A([-.95, -.31, .12])
        fc = np.stack([np.interp(zs, zz, A(front)[:, k]) for k in range(2)] + [zs], 1)
        for _ in range(6):
            fc[1:-1] = (fc[:-2] + 2 * fc[1:-1] + fc[2:]) / 4
        ln = fc + n * .004
        strip(R, ln if s > 0 else ln * (-1, 1, 1), .045, up=n if s > 0 else n * (-1, 1, 1))

    # ------------------------------------------------------------- ceiling
    tilt = lambda m: (m.V.__setitem__((slice(None), 2), m.V[:, 2] + CEIL(m.V[:, 1])), m)[1]
    prof = [
        ('ivory', rounded([(4.52, .0), (4.40, -.035), (3.72, -.035), (3.62, .0)], [0, .03, .06, 0], 4, False)),
        ('glow', [(3.61, .012), (3.52, .012)]),
        ('champagne', rounded([(3.62, .0), (3.615, .014)], 0, 1, False)),
        ('ivory', rounded([(3.51, .0), (3.47, -.015), (3.44, .02), (3.44, .15), (3.38, .19), (2.55, .19), (2.46, .21)], [0, .012, .02, .04, .05, .04, 0], 4, False)),
        ('glow', [(2.45, .222), (2.36, .222)]),
        ('ivory', rounded([(2.35, .21), (2.31, .195), (2.28, .23), (2.28, .36), (2.20, .42), (1.50, .50), (.90, .56)], [0, .012, .02, .05, .10, .4, 0], 6, False)),
    ]
    for mat, p in prof:
        R.add(tilt(lathe(p, step=.12, maxlen=3)).orient_to((0, 0, -50)), mat, lm=.25 if mat == 'glow' else 1.0)
    for r in (3.63, 3.505, 2.47, 2.345):
        zz = {3.63: 0, 3.505: 0, 2.47: .21, 2.345: .21, 1.26: .41, 1.145: .41}[r]
        c = arc(0, 0, r, 0, 360, .1)[:-1]
        path = np.column_stack([c, zz + CEIL(c[:, 1])])
        R.add(sweep(rounded([(-.011, -.012), (.011, -.012), (.011, .02), (-.011, .02)], .005, 2), path, up=(0, 0, 1), closed=True), 'champagne', lm=.6)
    m = plate(arc(0, 0, .902, 0, 360, .06)[:-1], cell=.15)      # flat rosette in the centre
    m.V[:, 2] = .56 + CEIL(m.V[:, 1])
    R.add(m.orient_to((0, 0, -50)), 'ivory')
    for r_, w_, mt in ((.90, .010, 'gold'),):
        c = arc(0, 0, r_, 0, 360, .04)[:-1]
        R.add(sweep(rounded([(-w_, -.004), (w_, -.004), (w_, .008), (-w_, .008)], .003, 2), np.column_stack([c, .56 + CEIL(c[:, 1])]), up=(0, 0, -1), closed=True), mt, lm=.6)
    # panel seams
    for r0, r1_, zz, n, off in ((3.74, 4.40, -.036, 20, 0), (2.56, 3.37, .189, 16, 11)):
        for i in range(n):
            a = math.radians(360 / n * i + off)
            p = A([[r0 * math.sin(a), r0 * math.cos(a)], [r1_ * math.sin(a), r1_ * math.cos(a)]])
            R.add(sweep([(-.003, -.002), (.003, -.002), (.003, .002), (-.003, .002)], np.column_stack([p, zz + CEIL(p[:, 1])])), 'darkmetal', lm=.2)
    pts = [(3.0 * math.sin(math.radians(a)), 3.0 * math.cos(math.radians(a))) for a in range(30, 360, 60)]
    spots(R, pts, lambda x, y: CEIL(y) + .19)
    # soffit between the round ceiling and the walls
    fr_arc = arc(0, 0, 4.60, -77, 77, .15)
    outer = np.vstack([fr_arc, resample(half, .15)[1:] , (resample(half, .15) * (-1, 1))[::-1][1:-1]])
    P = plate(outer, [arc(0, 0, 4.515, 0, 360, .12)[:-1]], cell=.25)
    P.V[:, 2] = CEIL(P.V[:, 1])
    R.add(P.orient_to((0, 0, -50)), 'ivory')
    # cove where wall meets ceiling
    wl = resample(half, .08)
    wl = wl[wl[:, 1] < 1.2]
    wl = np.vstack([wl, (wl * (-1, 1))[::-1][1:]])
    W2 = wallmap(wl)
    s = np.arange(0, W2.length, .1)
    b = W2(np.column_stack([s, 0 * s]), -.09)
    path = np.column_stack([b[:, :2], CEIL(b[:, 1]) - .10])
    cor = np.stack([W2(np.column_stack([s, 0 * s]), -.0)[:, :2]], 0)[0]
    a_ = np.linspace(0, math.pi / 2, 7)
    G = []
    for t in a_:
        off = .20 * (1 - math.sin(t))
        q = W2(np.column_stack([s, 0 * s]), -off)
        zc = CEIL(q[:, 1]) - .20 * (1 - math.cos(t))
        G.append(np.column_stack([q[:, :2], zc]))
    R.add(grid(np.stack(G, 1)).orient_to((0, -2, 2)), 'ivory')
    q = W2(np.column_stack([s, 0 * s]), -.004)               # moulding over the joint of wall and cove
    P_ = np.column_stack([q[:, :2], CEIL(q[:, 1]) - .205])
    N_ = W2(np.column_stack([s, 0 * s]), -.1) - W2(np.column_stack([s, 0 * s]), 0); N_[:, 2] = 0
    N_ = N_ / np.linalg.norm(N_, axis=1, keepdims=True)
    R.add(sweep(rounded([(-.022, -.03), (.022, -.03), (.022, .018), (-.022, .018)], .008, 3), P_, normals=N_), 'champagne', lm=.7)
    # outer light ring sweeping over the aft deck
    c = arc(0, .35, 5.42, 108, 252, .1)
    strip(R, np.column_stack([c, CEIL(c[:, 1]) - .018]), .075, up=(0, 0, -1))
    spots(R, [(x, -5.0) for x in (-4.2, 4.2)] + [(x, -6.0) for x in (-1.6, 0, 1.6)], lambda x, y: float(CEIL(y)))

    # ---------------------------------------------------------- aft floor
    outer = np.vstack([resample(half, .2), (resample(half, .2) * (-1, 1))[::-1][1:-1]])
    outer = outer[outer[:, 1] < -.6]
    outer = np.vstack([half[half[:, 1] < -.6], (half[half[:, 1] < -.6] * (-1, 1))[::-1]])
    P = plate(outer, cell=.25)
    R.add(P.orient_to((0, 0, 9)), 'deck')
    # door sills
    for s in (-4.15, 4.15):
        R.add(rbox(1.9, .30, .004, .001, 1).move(s, -7.30, -.001), 'champagne')

    # --------------------------------------------------------- collision
    pl = resample(half, .5)
    L = [p for p in np.vstack([pl, (pl * (-1, 1))[::-1][1:]])]
    R.wall(*arc(0, 0, 5.0, -75, 75, .4))                # nobody leaves through the bow window
    for a, b in zip(L[:-1], L[1:]):
        m = (a + b) / 2
        if m[1] < -7.0 and 3.2 < abs(m[0]) < 5.1:
            continue
        R.walls.append((*map(float, a), *map(float, b)))
    for s in (-1, 1):
        for e in (3.28, 5.02):
            R.wall((s * e, -7.1), (s * e, -7.5))
        R.wall((s * 5.02, -7.1), (s * 5.4, -7.1)); R.wall((s * 3.28, -7.1), (s * 2.9, -7.1))
    R.probes = [(0, -.2, 1.95), (0, -5.0, 1.7)]
    R.bounds = [(-5.9, -7.15, 0, 5.9, 5.3, 4.5), (-5.9, -7.15, 0, 5.9, 5.3, 4.1)]
    return R


def seam(R, F, q, w=.0035, mat='darkmetal'):
    P = F(resample(q, .08), 0.0)
    N = F(resample(q, .08), 1e-3) - P
    R.add(sweep([(-w, -.012), (w, -.012), (w, .006), (-w, .006)], P, normals=N / 1e-3), mat, lm=.2)


def rib(R, F, s, z0, z1, w=.09, d=.075):
    q = np.column_stack([np.full(30, s), np.linspace(z0, z1, 30)])
    P = F(q, 0.0)
    N = (F(q, 1e-3) - P) / 1e-3
    R.add(sweep(rounded([(-w, -.02), (w, -.02), (w * .8, d), (-w * .8, d)], [0, 0, .03, .03], 4), P, normals=N), 'ivory')
    strip(R, P + N * (d + .002), .030, up=N, mat='glowsoft')


def side_bay(R, F, s, desk=True):
    """Framed wall bay with a small slanted console, used aft of the platform."""
    h = arch(1.75, 2.45, .7, s, .30, .10)
    rim(R, F, h, .07, .05, 'champagne', glow=(-.10, .045))
    if desk:
        c = rounded([(.0, .72), (.16, .74), (.30, .82), (.06, 1.16), (0, 1.16)], [0, .05, .03, .03, 0], 4)
        ss = np.linspace(s - .62, s + .62, 9)
        G = np.stack([F(np.column_stack([ss, np.full(9, zz)]), dd) for dd, zz in c], 1)
        R.add(join([grid(G, closed_v=True), fan(G[0]), fan(G[-1])]).orient_out(), 'champagne', lm=1.2)
        for i, (a, b) in enumerate(((-.58, -.02), (.02, .58))):
            x = np.linspace(s + a, s + b, 5)
            t = np.linspace(0, 1, 3)
            P = np.stack([F(np.column_stack([x, np.full(5, .845 + .285 * k)]), .292 - .215 * k) for k in t], 1)
            to = F(A([[s, 1.7]]), 2)[0]
            if np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ (to - P[0, 0]) < 0:
                P = P[::-1]
            screen(R, P, 4 + i * 3, toward=to)
    rim(R, F, rrect(.95, .62, .10, s, 1.86), .03, .02)
    x = np.linspace(s - .47, s + .47, 7)
    P = np.stack([F(np.column_stack([x, np.full(7, k)]), .006) for k in np.linspace(1.555, 2.165, 3)], 1)
    to = F(A([[s, 1.7]]), 2)[0]
    if np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ (to - P[0, 0]) < 0:
        P = P[::-1]
    screen(R, P, 9, toward=to)


def channel_arch(R, F, s, w, h, r, off, plain=False):
    """Open arch line (no line across the floor) around a doorway."""
    x = w / 2 + off
    pts = rounded([(s - x, .02), (s - x, h + off), (s + x, h + off), (s + x, .02)], [0, r + off, r + off, 0], 14, False)
    L = resample(pts, .07)
    P = F(L, 0.0)
    N = F(L, 1e-3) - P
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    if plain:
        b = rounded([(-.03, -.02), (.03, -.02), (.03, .035), (-.03, .035)], [0, 0, .012, .012], 3)
        R.add(sweep(b, P, normals=N), 'champagne')
        return
    b = .034
    R.add(sweep(rounded([(-b, -.01), (b, -.01), (b, .014), (-b, .014)], [0, 0, .01, .01], 3), P, normals=N), 'glow', lm=.25)
    for k in (-1, 1):
        c = k * (b + .014)
        R.add(sweep(rounded([(c - .014, -.01), (c + .014, -.01), (c + .014, .03), (c - .014, .03)], [0, 0, .008, .008], 2), P, normals=N), 'champagne', lm=.7)
