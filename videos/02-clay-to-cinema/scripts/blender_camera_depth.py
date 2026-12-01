# Blender: blender -b scene.blend --python blender_camera_depth.py  (edit the scene name, camera and NEAR/FAR for your shot).
# Camera-Z depth control video for LTX union control: every surface replaced by an emission of normalised view depth (near 0.8 m = white, far 16 m = black),
# EEVEE, 1920x1080, 120 frames. Volumes/lights/neon hidden so only geometry drives the control.
import bpy
from pathlib import Path
R = Path('.')
sc = bpy.data.scenes['Red Corridor']
NEAR, FAR = 0.8, 16.0
m = bpy.data.materials.new('DEPTH_override'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); cdat = nt.nodes.new('ShaderNodeCameraData')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = NEAR; mr.inputs[2].default_value = FAR; mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.4
nt.links.new(cdat.outputs['View Z Depth'], mr.inputs[0]); nt.links.new(mr.outputs[0], pw.inputs[0]); nt.links.new(pw.outputs[0], em.inputs['Strength'])
em.inputs['Color'].default_value = (1, 1, 1, 1); nt.links.new(em.outputs[0], out.inputs[0])
for vl in sc.view_layers:
    vl.material_override = m
for o in sc.objects:
    if o.type == 'LIGHT' or o.name.startswith(('FX_haze', 'FX_')):
        o.hide_render = True
w = bpy.data.worlds.new('DEPTH_world'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.use_motion_blur = False; sc.camera.data.dof.use_dof = False
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'BW'; sc.render.image_settings.color_depth = '8'
sc.render.filepath = str(R / 'frames_depth' / 'd_')
sc.camera = bpy.data.objects['CAM_club']
bpy.ops.render.render(animation=True, scene=sc.name)
print('DEPTH DONE')

