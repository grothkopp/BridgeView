"""Open Image Denoise for a lightmap atlas, through Blender's compositor.
usage: blender -b --factory-startup -P denoise.py -- in.npy out.npy"""
import os
import sys
import bpy
import numpy as np

src, dst = sys.argv[-2:]
a = np.load(src).astype('f4')
n = a.shape[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
img = bpy.data.images.new('lm', n, n, alpha=False, float_buffer=True)
img.colorspace_settings.name = 'Linear Rec.709'
px = np.ones((n, n, 4), 'f4')
px[..., :3] = a[..., :3]
img.pixels.foreach_set(px.ravel())
img.update()
s.render.resolution_x = s.render.resolution_y = n
s.render.resolution_percentage = 100
s.render.engine = 'BLENDER_WORKBENCH'
g = bpy.data.node_groups.new('denoise', 'CompositorNodeTree')
s.compositing_node_group = g
g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
i, d, o = (g.nodes.new(k) for k in ('CompositorNodeImage', 'CompositorNodeDenoise', 'NodeGroupOutput'))
i.image = img
g.links.new(i.outputs[0], d.inputs[0])
g.links.new(d.outputs[0], o.inputs[0])
s.camera = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
s.collection.objects.link(s.camera)
s.render.image_settings.file_format = 'OPEN_EXR'
s.render.image_settings.color_depth = '32'
s.render.filepath = dst + '.exr'
bpy.ops.render.render(write_still=True)
r = bpy.data.images.load(dst + '.exr')
r.colorspace_settings.name = 'Linear Rec.709'
px = np.empty(n * n * 4, 'f4')
r.pixels.foreach_get(px)
np.save(dst, px.reshape(n, n, 4)[..., :3])
os.remove(dst + '.exr')
