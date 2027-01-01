"""Blender entry: blender -b --factory-startup -P build.py -- [--rooms a,b] [--preview name] [--bake] [--export]"""
import json
import math
import os
import sys
import time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from scene import MATS, A
from kit import pack, join
import importlib

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
OUT = opt('--out', os.path.join(HERE, '..', 'assets-src'))
os.makedirs(OUT, exist_ok=True)
MATS.setdefault('frontglass', ((0, 0, 0), 0, 1, None, 0))


def materials():
    r = {}
    for n, (c, met, rough, em, es) in MATS.items():
        m = bpy.data.materials.new(n)
        try:
            m.use_nodes = True
        except Exception:
            pass
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        if n in ('frontglass', 'forcefield', 'clear', 'cockglass'):
            s = nt.nodes.new('ShaderNodeBsdfTransparent')
            nt.links.new(s.outputs[0], out.inputs[0])
            r[n] = m
            continue
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        att = nt.nodes.new('ShaderNodeVertexColor')
        att.layer_name = 'Color'
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        mix.inputs[0].default_value = 1
        mix.inputs[6].default_value = (*(v * (.55 if met and '--bake' in argv else 1) for v in c), 1)
        nt.links.new(att.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        # baking treats metal as a diffuse bounce so light still spreads
        b.inputs['Metallic'].default_value = 0 if '--bake' in argv else met
        b.inputs['Roughness'].default_value = rough
        if em:
            b.inputs['Emission Color'].default_value = (*em, 1)
            b.inputs['Emission Strength'].default_value = es
        nt.links.new(b.outputs[0], out.inputs[0])
        r[n] = m
    return r


def make_objects(room, mats):
    groups = {}
    for p in room.parts:
        groups.setdefault(p['node'], []).append(p)
    # one shared lightmap atlas per room
    charts, pads = [], []
    for p in room.parts:
        m = p['m']
        k = int(m.C.max()) + 1
        lo, hi = np.full((k, 2), 1e9), np.full((k, 2), -1e9)
        for i in range(4):
            np.minimum.at(lo, m.C, m.UV[:, i]); np.maximum.at(hi, m.C, m.UV[:, i])
        used = lo[:, 0] < 1e8
        lo[~used] = hi[~used] = 0
        p['lo'], p['first'], p['used'] = lo, len(charts), used
        for a, b, u in zip(lo, hi, used):
            charts.append((b - a) * p['lm'] if u else (0, 0))
            pads.append((2 if p["mat"] == "leaf" else 4) / room.res if u else 0)
    pads = A(pads)
    k, pos, swap = pack(charts, pads)
    print(f'[{room.name}] charts {len(charts)}  texel {1000 / (k * room.res):.1f} mm')
    objs = []
    for node, parts in groups.items():
        V, Q, U0, U1, M, COL = [], [], [], [], [], []
        nv = 0
        names = []
        for p in parts:
            m = p['m']
            c = m.C + p['first']
            uv = (m.UV - p['lo'][m.C][:, None]) * p['lm'] * k
            sw = swap[c]
            uv[sw] = uv[sw][:, :, ::-1]
            U1.append(uv + pos[c][:, None] + pads[c][:, None, None] / 2)
            U0.append(m.UV if p['uv0'] is None else p['uv0'])
            f = m.F.copy(); f[f >= 0] += nv
            Q.append(f); V.append(m.V); nv += len(m.V)
            if p['mat'] not in names:
                names.append(p['mat'])
            M.append(np.full(len(f), names.index(p['mat'])))
            COL.append(np.broadcast_to(A(p['col'] or (1, 1, 1)), (len(f), 3)))
        V, Q, U0, U1, M, COL = map(np.concatenate, (V, Q, U0, U1, M, COL))
        tot = np.where(Q[:, 3] < 0, 3, 4)
        mask = np.arange(4)[None] < tot[:, None]
        me = bpy.data.meshes.new(room.name + ('_' + node if node else ''))
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel())
        me.loops.add(int(tot.sum())); me.loops.foreach_set('vertex_index', Q[mask].astype('i4'))
        me.polygons.add(len(Q))
        me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(tot)[:-1]]).astype('i4'))
        me.polygons.foreach_set('material_index', M.astype('i4'))
        for nm, U in (('UVMap', U0), ('Lightmap', U1)):
            l = me.uv_layers.new(name=nm)
            l.data.foreach_set('uv', U[mask].astype('f4').ravel())
        ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
        cc = np.repeat(np.column_stack([COL, np.ones(len(COL))]), tot, 0)
        ca.data.foreach_set('color', cc.astype('f4').ravel())
        for n in names:
            me.materials.append(mats[n])
        me.update(calc_edges=True)
        me.validate()
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        me.set_sharp_from_angle(angle=math.radians(38))
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(ob)
        ob['room'] = room.name
        objs.append(ob)
    for m in room.blockers:
        me = bpy.data.meshes.new('blocker')
        me.from_pydata(m.V.tolist(), [], [[int(i) for i in f if i >= 0] for f in m.F])
        me.materials.append(mats['rubber'])
        bpy.context.collection.objects.link(bpy.data.objects.new('blocker', me))
    return objs


def cycles(samples, w=1600, h=900):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    s.cycles.device = 'GPU'
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 10
    s.cycles.diffuse_bounces = 8
    s.cycles.sample_clamp_indirect = 8
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = w, h
    return s


def planet_light():
    """Blue planet glow through the bow windows, only for baking and previews."""
    import mathutils
    def area(loc, target, size, col, power):
        l = bpy.data.lights.new('planet', 'AREA')
        l.shape, l.size, l.size_y = 'RECTANGLE', size[0], size[1]
        l.color, l.energy = col, power
        o = bpy.data.objects.new('planet', l)
        o.location = loc
        o.rotation_euler = (mathutils.Vector(target) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.collection.objects.link(o)
    area((2.5, 11, 2.2), (0, 0, 1.6), (13, 5), (.16, .42, 1.0), 700)
    # faint starlight and planet shine for the dome, the hangar mouth and side windows
    area((14, -18, 9), (12, -22.4, 0), (9, 9), (.30, .50, 1.0), 420)
    area((2, -76, 5), (2, -60, 1), (16, 6), (.25, .48, 1.0), 380)
    area((-14, -19.6, 3), (-6, -19.6, 1), (8, 3), (.30, .52, 1.0), 120)
    area((-3.6, -19.3, 2.75), (-3.6, -19.3, 0), (4.5, 3), (1, .78, .55), 70)          # soft fill over the lounge
    area((-12, -10.9, 3), (-5, -10.9, 1), (4, 3), (.30, .52, 1.0), 90)


def bridge_light():
    """Warm pool of light on the captain's circle."""
    l = bpy.data.lights.new('circle', 'SPOT')
    l.color, l.energy, l.spot_size, l.spot_blend, l.shadow_soft_size = (1, .74, .47), 420, math.radians(62), .75, .25
    o = bpy.data.objects.new('circle', l)
    o.location = (0, 0, 3.42)
    bpy.context.collection.objects.link(o)


def door_lights(rooms):
    """Each door belongs to one room; light its far side as if the neighbour were there."""
    import mathutils
    for room in rooms:
        lo, hi = A(room.bounds)[:, :3].min(0), A(room.bounds)[:, 3:].max(0)
        for d in getattr(room, 'doors', []):
            n = A([d['dir'][1], d['dir'][0], 0]).astype(float)
            c = A([d['x'], d['y'], 1.2])
            if n @ (c - (lo + hi) / 2 * (1, 1, 0)) < 0:
                n = -n
            l = bpy.data.lights.new('door', 'AREA')
            l.shape, l.size, l.size_y, l.color, l.energy = 'RECTANGLE', 1.4, 1.6, (1, .74, .48), 12
            o = bpy.data.objects.new('door', l)
            o.location = c + n * 1.5 + A([0, 0, .5])
            o.rotation_euler = (mathutils.Vector(c) - o.location).to_track_quat('-Z', 'Y').to_euler()
            bpy.context.collection.objects.link(o)


CAMS = {
    'pano': ((0, -5.9, 1.72), (0, 0, 1.70), 24.5),
    'rear': ((0, 4.3, 2.0), (0, -7, 1.45), 23),
    'top': ((2.6, -2.6, 3.45), (0, .45, .3), 17),
    'nav': ((1.6, 2.6, 1.75), (-.2, 6, 2.15), 26),
    'side': ((-5.2, -2.0, 1.95), (1.3, .7, 1.35), 24),
}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials()
    names = opt('--rooms', 'bridge').split(',')
    import ship
    rooms = ship.build(names)
    objs = {}
    for r in rooms:
        objs[r.name] = make_objects(r, mats)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for v in objs.values() for o in v)
    print('triangles', tris)
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    w.node_tree.nodes['Background'].inputs[1].default_value = 0
    planet_light()
    bridge_light()
    door_lights(rooms)
    if hasattr(ship, 'lights'):
        ship.lights(names)
    pv = opt('--preview')
    if pv:
        s = cycles(int(opt('--samples', '96')), *map(int, opt('--size', '1280x720').split('x')))
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(opt('--exp', '0.3'))
        cams = {**CAMS, **getattr(ship, 'CAMS', {})}
        for n in pv.split(','):
            loc, tgt, lens = cams[n]
            c = bpy.data.cameras.new(n); c.lens = lens; c.clip_start = .02
            o = bpy.data.objects.new(n, c); o.location = loc
            import mathutils
            o.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            bpy.context.collection.objects.link(o)
            s.camera = o
            s.render.filepath = os.path.join(OUT, 'pv_' + n + '.png')
            t = time.time()
            bpy.ops.render.render(write_still=True)
            print('render', n, round(time.time() - t, 1), 's')
    if '--bake' in argv:
        import bake
        bake.run(rooms, objs, OUT, cycles, int(opt('--samples', '256')), opt('--only'))
    if '--export' in argv:
        import bake
        bake.export(rooms, objs, OUT)


main()
