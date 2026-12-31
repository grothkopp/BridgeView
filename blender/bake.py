"""Lightmap baking and glTF export."""
import json
import os
import time
import bpy
import numpy as np

RANGE = 12.0


def dilate(img, mask, n=6):
    img, mask = img.copy(), mask.copy()
    for _ in range(n):
        acc = np.zeros_like(img); cnt = np.zeros(mask.shape, 'f4')
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            s = np.roll(mask, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * s[..., None]
            cnt += s
        new = ~mask & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        mask |= new
    return img, mask


def denoise(px, res):
    """Run Open Image Denoise over the atlas through a throwaway scene."""
    return px


def run(rooms, objs, out, cycles, samples, only=None):
    s = cycles(samples)
    s.cycles.use_denoising = False
    s.render.bake.use_pass_direct = True
    s.render.bake.use_pass_indirect = True
    s.render.bake.use_pass_color = False
    s.render.bake.margin = 0
    s.render.bake.use_clear = False
    for r in rooms:
        if only and r.name not in only.split(','):
            continue
        t = time.time()
        img = bpy.data.images.new('lm_' + r.name, r.res, r.res, alpha=True, float_buffer=True)
        img.pixels.foreach_set(np.zeros(r.res * r.res * 4, 'f4'))
        bpy.ops.object.select_all(action='DESELECT')
        for ob in objs[r.name]:
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            ob.data.uv_layers.active = ob.data.uv_layers['Lightmap']
            for sl in ob.material_slots:
                nt = sl.material.node_tree
                n = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage')
                n.name = 'BAKE'
                n.image = img
                nt.nodes.active = n
        bpy.ops.object.bake(type='DIFFUSE', uv_layer='Lightmap')
        px = np.empty(r.res * r.res * 4, 'f4')
        img.pixels.foreach_get(px)
        px = px.reshape(r.res, r.res, 4)
        rgb, m = px[..., :3], px[..., 3] > .5
        np.save(os.path.join(out, f'lm_{r.name}.npy'), np.concatenate([rgb * m[..., None], m[..., None]], 2).astype('f2'))
        print(f'bake {r.name}: {time.time() - t:.0f}s  mean {rgb[m].mean(0)}  p99 {np.percentile(rgb[m], 99):.2f} max {rgb[m].max():.1f} fill {m.mean():.2f}')
        bpy.data.images.remove(img)


def export(rooms, objs, out):
    meta = {}
    for r in rooms:
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs[r.name]:
            o.select_set(True)
            ob = o
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, r.name + '.glb'), use_selection=True, export_format='GLB',
                                  export_yup=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False,
                                  export_materials='EXPORT', export_image_format='NONE', export_apply=False,
                                  export_animations=False, export_extras=False)
        meta[r.name] = dict(walls=[[round(v, 3) for v in w] for w in r.walls], circles=r.circles, floors=r.floors,
                            probes=r.probes, bounds=getattr(r, 'bounds', []), doors=getattr(r, 'doors', []),
                            front=getattr(r, 'front', None), zone=getattr(r, 'zone', None),
                            pivots=getattr(r, 'pivots', {}))
        json.dump(meta[r.name], open(os.path.join(out, r.name + '.json'), 'w'))
