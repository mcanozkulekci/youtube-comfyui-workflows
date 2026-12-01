import bpy
from pathlib import Path
root=Path(__file__).resolve().parent
s=bpy.context.scene
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'; p.get_devices()
for d in p.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU'
(root/'frames').mkdir(exist_ok=True)
for f in range(1,121):
    path=root/'frames'/('frame_%04d.png'%f)
    if path.exists():continue
    s.frame_set(f); s.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
print('RENDER_COMPLETE',flush=True)
