import bpy
from pathlib import Path
root=Path(__file__).resolve().parent
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=1;s.cycles.use_denoising=False
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
for d in p.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU'
s.view_settings.view_transform='Raw'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='16';s.render.image_settings.color_mode='RGB'
m=bpy.data.materials.new('Metric depth near6 far30');m.use_nodes=True
n=m.node_tree.nodes;n.clear();links=m.node_tree.links
cam=n.new('ShaderNodeCameraData');mapper=n.new('ShaderNodeMapRange')
mapper.inputs['From Min'].default_value=6;mapper.inputs['From Max'].default_value=30
mapper.inputs['To Min'].default_value=1;mapper.inputs['To Max'].default_value=0;mapper.clamp=True
emit=n.new('ShaderNodeEmission');out=n.new('ShaderNodeOutputMaterial')
links.new(cam.outputs['View Z Depth'],mapper.inputs['Value']);links.new(mapper.outputs['Result'],emit.inputs['Color']);links.new(emit.outputs[0],out.inputs['Surface'])
s.view_layers[0].material_override=m
s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(0,0,0,1)
(root/'depth').mkdir(exist_ok=True)
for f in range(1,121):
    dest=root/'depth'/('depth_%04d.png'%f)
    if dest.exists():continue
    s.frame_set(f);s.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
print('DEPTH_COMPLETE',flush=True)
