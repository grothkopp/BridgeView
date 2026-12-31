"""First-person body of the captain: no head, separate limbs for the walk cycle.

Stands at the origin facing +Y, 1.80 m tall, eye height 1.68 m.
"""
from scene import *

GREEN = (.022, .078, .047)
SHOULDER = (.030, .028, .030)
TROUSER = (.016, .050, .031)


def stations(rows, n=40):
    """rows: (z, cx, cy, rx, ry_front, ry_back, exponent)"""
    out = []
    t = np.linspace(0, TAU, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    for z, cx, cy, rx, rf, rb, p in rows:
        x = rx * np.sign(c) * np.abs(c) ** (2 / p)
        y = np.where(s > 0, rf, rb) * np.sign(s) * np.abs(s) ** (2 / p)
        out.append(np.stack([cx + x, cy + y, np.full(n, z)], 1))
    return A(out)


def smooth_rows(rows, step=.02):
    r = A(rows)
    z = np.arange(r[0, 0], r[-1, 0] + 1e-6, step * np.sign(r[-1, 0] - r[0, 0]))
    from rooms import smooth_interp
    if r[0, 0] > r[-1, 0]:
        rr = r[::-1]
        return [[v] + [float(smooth_interp(A([v]), rr[:, 0], rr[:, k])[0]) for k in range(1, 7)] for v in z]
    return [[v] + [float(smooth_interp(A([v]), r[:, 0], r[:, k])[0]) for k in range(1, 7)] for v in z]


def build():
    R = Room('captain', 1024)
    U = lambda m, col, node, mat='uniform', lm=1.0: R.add(m, mat, lm=lm, col=col, node=node)
    # ------------------------------------------------------------ jacket
    rows = [(.80, 0, .0, .215, .150, .150, 2.3), (.90, 0, .0, .208, .148, .142, 2.3), (1.02, 0, .005, .196, .148, .125, 2.3),
            (1.14, 0, .005, .200, .150, .118, 2.35), (1.28, 0, .0, .220, .150, .125, 2.4), (1.38, 0, -.005, .222, .138, .128, 2.4),
            (1.45, 0, -.012, .195, .105, .118, 2.3), (1.50, 0, -.02, .135, .078, .095, 2.1), (1.535, 0, -.022, .085, .066, .078, 2.0)]
    P = stations(smooth_rows(rows, .0125), 96)
    # cloth folds around the waist
    ang = np.arctan2(P[..., 1], P[..., 0])
    fold = .0035 * np.sin(ang * 5 + P[..., 2] * 31) * np.exp(-((P[..., 2] - 1.03) / .13) ** 2)
    P[..., :2] *= (1 + fold / .18)[..., None]
    body = grid(P, closed_v=True, maxlen=2).orient_to((0, 0, 1.2)).flip()
    c = body.V[np.where(body.F < 0, 0, body.F)].mean(1)
    col_ = np.arctan2(c[:, 1] + .012, c[:, 0])
    yoke = (c[:, 2] > 1.40) & (np.abs(np.cos(np.round(col_ / (TAU / 96) - .5) * TAU / 96 + TAU / 192)) > .60)
    for sel, col in ((yoke, SHOULDER), (~yoke, GREEN)):
        U(Mesh(body.V, body.F[sel], body.UV[sel], body.C[sel]), col, 'torso')
    lin = grid(P[:, ::-1] * (.985, .97, 1), closed_v=True)       # dark lining at the hem and neck
    U(lin.orient_to((0, 0, 1.2)), (.015, .015, .015), 'torso')

    def on_body(x, z, lift=.004):
        i = np.clip(np.interp(z, P[:, 0, 2], np.arange(len(P))), 0, len(P) - 1.001)
        i0 = int(i); a = i - i0
        ring = P[i0] * (1 - a) + P[i0 + 1] * a
        fr = ring[ring[:, 1] > -.03]
        fr = fr[np.argsort(fr[:, 0])]
        y = np.interp(x, fr[:, 0], fr[:, 1])
        return A([x, y + lift, z])
    # asymmetric closure with gold piping: collar, step to the wearer's right, straight down
    line = rounded([(-.022, 1.525), (-.03, 1.455), (.105, 1.385), (.090, 1.10), (.082, .80)], [0, .015, .02, .3, 0], 5, False)
    line = resample(line, .02)
    q = A([on_body(x, z, .003) for x, z in line])
    U(tube(q, .0032, 8, up=(0, 1, 0)), None, 'torso', 'gold')
    flap = q + (0, .0035, 0)
    # shoulder seams
    for s in (-1, 1):
        q = A([on_body(s * x, 1.402 - .0 * x, .003) for x in np.linspace(.080, .198, 14)])
        U(tube(q, .0022, 6, up=(0, 1, 0)), None, 'torso', 'gold')
    # stand collar
    cr = [(1.505, 0, -.022, .083, .070, .080, 2.0), (1.53, 0, -.022, .079, .067, .077, 2.0), (1.56, 0, -.024, .077, .064, .076, 2.0)]
    for k, f in ((0, 1.0), (1, .95)):
        Q = stations(cr, 48) * (1, 1, 1)
        Q[..., :2] = (Q[..., :2] - (0, -.022)) * f + (0, -.022)
        g = grid(Q, closed_v=True).orient_to((0, -.02, 1.53))
        U(g.flip() if k == 0 else g, GREEN if k == 0 else (.02, .02, .02), 'torso')
    U(tube(stations(cr, 48)[-1], .003, 6, closed=True), None, 'torso', 'gold')
    for i in range(4):
        U(rbox(.0055, .003, .021, .001, 1).move(.026 + i * .0105, .046 - i * .0028, 1.52), None, 'torso', 'gold')
    # communicator: three bevelled segments around an open hexagon
    R0, R1 = .0295, .0185
    hexa = lambda r: A([[r * math.sin(math.radians(60 * k)), r * math.cos(math.radians(60 * k))] for k in range(6)])
    o, n_ = hexa(R0), hexa(R1)
    cen = on_body(-.105, 1.315, .004)
    segs = [([5.93, 5, 4.15], 1.0), ([.07, 1, 1.85], 1.0), ([1.97, 2, 3, 4.03], 1.0)]

    def hp(h, t):
        i = int(math.floor(t)) % 6; f = t - math.floor(t)
        return h[i] * (1 - f) + h[(i + 1) % 6] * f
    for ks, _ in segs:
        poly = A([hp(o, k) for k in ks] + [hp(n_, k) for k in ks[::-1]])
        b = .0018
        a = (poly * np.roll(poly, -1, 0)[:, ::-1] * (1, -1)).sum()
        inner = offset(poly, -b)
        G = np.stack([np.column_stack([poly, np.zeros(len(poly))]), np.column_stack([poly, np.full(len(poly), .0026)]),
                      np.column_stack([inner, np.full(len(poly), .0046)])], 1)
        m = join([grid(G, closed_u=True), fan(G[:, 0]), fan(G[:, -1])]).orient_out()
        m.V = np.stack([m.V[:, 0], m.V[:, 2], m.V[:, 1]], 1)
        m = m.flip().rot('x', 4).rot('z', 22)
        U(m.move(*cen), None, 'torso', 'champagne', 1)
    # ------------------------------------------------------------- arms
    for s, nm in ((-1, 'l'), (1, 'r')):
        up = [(1.44, s * .205, -.012, .060, .062, .066, 2.1), (1.36, s * .232, -.012, .062, .064, .064, 2.1), (1.25, s * .246, -.010, .055, .058, .058, 2.1),
              (1.13, s * .256, -.004, .051, .053, .053, 2.1)]
        lo = [(1.165, s * .255, -.006, .048, .050, .050, 2.1), (1.13, s * .256, -.004, .0505, .0525, .0525, 2.1), (1.02, s * .262, .016, .046, .048, .048, 2.1), (.90, s * .262, .040, .039, .041, .041, 2.1),
              (.875, s * .262, .045, .0385, .0405, .0405, 2.1)]
        for part, rw in (('arm', up), ('fore', lo)):
            Q = stations(smooth_rows(rw, .015), 28)
            z_ = Q[..., 2]
            a_ = np.arctan2(Q[..., 1] - Q[..., 1].mean(1, keepdims=True), Q[..., 0] - Q[..., 0].mean(1, keepdims=True))
            w = .0022 * np.sin(z_ * 150 + 1.4 * np.sin(a_ * 2)) * np.exp(-((z_ - 1.13) / .05) ** 2)
            ctr = Q.mean(1, keepdims=True)
            Q = ctr + (Q - ctr) * (1 + w[..., None] / .05)
            U(join([grid(Q, closed_v=True), fan(Q[0]), fan(Q[-1])]).orient_out(), GREEN, f'{part}_{nm}')
        cap = stations([(1.475, s * .155, -.015, .045, .05, .055, 2), (1.455, s * .19, -.013, .066, .068, .072, 2.1), (1.41, s * .213, -.012, .067, .068, .070, 2.1), (1.37, s * .228, -.012, .0645, .066, .067, 2.1)], 28)
        U(join([grid(cap, closed_v=True), fan(cap[0])]).orient_out(), SHOULDER, f'arm_{nm}')
        U(tube(cap[-1], .002, 6, closed=True), None, f'arm_{nm}', 'gold')
        cf = stations([(.905, s * .262, .039, .0405, .0425, .0425, 2.1)], 28)[0]
        U(tube(cf, .0024, 6, closed=True), None, f'fore_{nm}', 'gold')
        hand(R, s, f'fore_{nm}')
        R.pivots = getattr(R, 'pivots', {})
        R.pivots[f'arm_{nm}'] = [s * .205, -.012, 1.42]
        R.pivots[f'fore_{nm}'] = [s * .256, -.004, 1.13]
    # ------------------------------------------------------------- legs
    for s, nm in ((-1, 'l'), (1, 'r')):
        th = [(.92, s * .092, .0, .104, .110, .112, 2.2), (.80, s * .098, .004, .096, .100, .100, 2.2), (.65, s * .100, .008, .082, .088, .086, 2.2),
              (.49, s * .100, .012, .066, .071, .070, 2.2)]
        sh = [(.50, s * .100, .012, .066, .071, .070, 2.2), (.36, s * .100, .0, .062, .063, .070, 2.2), (.20, s * .100, -.004, .058, .062, .062, 2.2),
              (.095, s * .100, -.002, .060, .068, .062, 2.2)]
        for part, rw in (('thigh', th), ('shin', sh)):
            Q = stations(smooth_rows(rw, .02), 32)
            U(join([grid(Q, closed_v=True), fan(Q[0]), fan(Q[-1])]).orient_out(), TROUSER, f'{part}_{nm}')
        crease = [(s * .100, y_, z_) for y_, z_ in ((.077, .46), (.066, .36), (.0635, .22), (.066, .11))]
        U(tube(crease, .0016, 5, up=(1, 0, 0)), TROUSER, f'shin_{nm}')
        # officer boot
        prof = []
        for y_, w_, h0, h1, p in ((-.092, .020, .010, .10, 2.2), (-.075, .036, .004, .155, 2.4), (-.03, .041, .003, .165, 2.5), (.02, .042, .005, .150, 2.5),
                                  (.07, .044, .005, .098, 2.5), (.12, .047, .004, .070, 2.5), (.165, .045, .004, .058, 2.5), (.20, .034, .008, .048, 2.3), (.216, .015, .014, .038, 2.1)):
            t = np.linspace(0, TAU, 28, endpoint=False)
            c, sn = np.cos(t), np.sin(t)
            zc = h0 + (h1 - h0) * .35
            prof.append(np.stack([s * .102 + w_ * np.sign(c) * np.abs(c) ** (2 / p), np.full(28, y_),
                                  np.where(sn > 0, zc + (h1 - zc) * np.abs(sn) ** (2 / p), zc - (zc - h0) * np.abs(sn) ** (2 / p))], 1))
        Q = A(prof)
        ys = Q[:, 0, 1]
        yy = np.linspace(ys[0], ys[-1], 26)
        from rooms import smooth_interp
        Q = np.stack([np.stack([smooth_interp(yy, ys, Q[:, i, k]) for k in range(3)], 1) for i in range(28)], 1)
        U(join([grid(Q, closed_v=True), fan(Q[0]), fan(Q[-1])]).orient_out(), (.022, .020, .019), f'foot_{nm}', 'boot')
        sole = np.column_stack([Q[:, :, 0].max(1), yy]); sole2 = np.column_stack([Q[:, :, 0].min(1), yy])
        o = np.vstack([sole, sole2[::-1]])
        from rooms import slab
        U(slab(offset(o, .003), 0, .018, .003), None, f'foot_{nm}', 'rubber')
        R.pivots[f'thigh_{nm}'] = [s * .095, 0, .90]
        R.pivots[f'shin_{nm}'] = [s * .100, .012, .50]
        R.pivots[f'foot_{nm}'] = [s * .100, -.004, .10]
    return R


def hand(R, s, node):
    """Relaxed hand with separate fingers hanging from the cuff."""
    skin = (.56, .31, .21)
    ox, oy, oz = s * .262, .048, .885
    palm = [(.0, 0, 0, .026, .030, .030, 2.2), (-.03, 0, .002, .022, .034, .032, 2.3), (-.07, 0, .006, .0165, .043, .038, 2.4), (-.098, 0, .008, .014, .042, .038, 2.4)]
    P = stations(palm, 24) + (ox, oy, oz)
    R.add(join([grid(P, closed_v=True), fan(P[0]), fan(P[-1])]).orient_out(), 'skin', col=skin, node=node)
    for i, (dy, L, r) in enumerate(((.036, .070, .0085), (.014, .078, .0088), (-.008, .073, .0084), (-.028, .058, .0075))):
        c = spline([(ox, oy + dy + .004, oz - .088), (ox - s * .002, oy + dy + .008, oz - .088 - L * .45),
                    (ox - s * .010, oy + dy + .010, oz - .088 - L * .8), (ox - s * .022, oy + dy + .010, oz - .088 - L)], .008)
        finger(R, c, r, skin, node)
    c = spline([(ox - s * .006, oy + .030, oz - .022), (ox - s * .018, oy + .052, oz - .050), (ox - s * .022, oy + .060, oz - .078), (ox - s * .024, oy + .062, oz - .098)], .008)
    finger(R, c, .0105, skin, node)


def finger(R, c, r, skin, node):
    n = len(c)
    k = np.linspace(0, 1, n)
    rad = r * (1.08 - .22 * k + .05 * np.cos(k * TAU * 1.5))
    T, S, B = frames(c, False, (.2, 1, .1))
    t = np.linspace(0, TAU, 12, endpoint=False)
    G = c[:, None] + rad[:, None, None] * (S[:, None] * np.cos(t)[None, :, None] + B[:, None] * np.sin(t)[None, :, None])
    e = [G[-1] * f + c[-1] * (1 - f) + T[-1] * rad[-1] * h for f, h in ((.85, .5), (.5, .85), (.1, 1.0))]
    G = np.concatenate([G, A(e)])
    R.add(join([grid(G, closed_v=True), fan(G[-1])]).orient_out(), 'skin', col=skin, node=node)
