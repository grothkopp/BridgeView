import importlib


def build(names):
    out = []
    for n in names:
        if n in ('bridge', 'captain'):
            r = importlib.import_module(n).build()
        else:
            r = importlib.import_module('rooms').BUILD[n]()
        out.append(r)
    return out


CX = 4.15
CAMS = {
    'cap': ((-1.5, 3.0, 1.5), (0, 0, .95), 50),
    'capeye': ((0, .10, 1.70), (0, .42, .0), 20),
    'corridor': ((CX, -8.6, 1.65), (CX, -24, 1.35), 22),
    'ready': ((-2.6, -8.6, 1.65), (-5.2, -13.6, 1.25), 20),
    'ready2': ((-6.6, -12.4, 1.65), (-.5, -10.2, 1.35), 20),
    'mess': ((1.6, -19.4, 1.65), (-6, -18.8, 1.2), 20),
    'mess2': ((-7.2, -21.9, 1.65), (.2, -17.0, 1.2), 20),
    'deck': ((9.6, -22.4, 1.65), (15, -21.4, 2.1), 18),
    'engine': ((.9, -34.3, 1.65), (-6, -33.6, 3.0), 18),
    'airlock': ((6.6, -37.7, 1.6), (12, -37.7, 1.4), 20),
    'hangar': ((CX, -49.4, 1.7), (.6, -62, 1.9), 20),
    'shuttle': ((5.4, -55.2, 1.7), (.6, -61, 1.6), 22),
}


def lights(names):
    if names != ['captain']:
        return
    import bpy
    import mathutils
    for loc, e, c in (((-2.5, 3, 3), 160, (1, .8, .6)), ((3, 1, 2.5), 90, (.6, .8, 1)), ((0, -3, 3), 80, (1, .9, .8))):
        l = bpy.data.lights.new('l', 'AREA'); l.energy, l.color, l.size = e, c, 1.5
        o = bpy.data.objects.new('l', l); o.location = loc
        o.rotation_euler = (mathutils.Vector((0, 0, 1)) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.collection.objects.link(o)
