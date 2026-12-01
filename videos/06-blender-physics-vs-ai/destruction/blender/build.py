import bpy, math, random, json
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
random.seed(19)
s = bpy.context.scene
# New background process only; do not execute in an occupied live scene.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
s.frame_start, s.frame_end = 1, 120
s.render.fps = 24
s.unit_settings.system = 'METRIC'
s.render.engine = 'CYCLES'
s.cycles.samples = 24
s.cycles.use_denoising = True
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices: d.use = d.type == 'OPTIX'
s.cycles.device = 'GPU'
s.render.resolution_x, s.render.resolution_y = 960, 540
s.render.resolution_percentage = 100
s.render.image_settings.file_format = 'PNG'
s.world.color = (.12,.12,.12)

def mat(name, color, metallic=0, rough=.6, texture=False):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    n=m.node_tree.nodes; p=n.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metallic
    if texture:
        noise=n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=34
        noise.inputs['Detail'].default_value=3
        bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.35; bump.inputs['Distance'].default_value=.045
        m.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height']); m.node_tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
    return m
concretes=[mat('Concrete_%02d'%i,(.37+i*.012,.36+i*.012,.33+i*.012),texture=True) for i in range(6)]
steel=mat('Impact / burnt orange steel',(.48,.065,.012),.72,.27,True)
floor=mat('Charcoal concrete',(.075,.087,.105),rough=.82,texture=True)
def rigid(o,typ='ACTIVE',mass=1):
    bpy.context.view_layer.objects.active=o; o.select_set(True)
    bpy.ops.rigidbody.object_add(); o.select_set(False)
    r=o.rigid_body; r.type=typ; r.mass=mass; r.collision_shape='CONVEX_HULL'
    r.use_margin=True; r.collision_margin=.002; r.friction=.68; r.restitution=.06
    return r
def cube(name,loc,scale,material):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name
    o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material); o.select_set(False); return o
ground=cube('Ground',(0,0,-.16),(200,200,.3),floor); rigid(ground,'PASSIVE')

# Deterministic planar Voronoi clipping, extruded into genuine convex fragments.
seeds=[(-3+(i+.5+random.uniform(-.36,.36))*6/15,(j+.5+random.uniform(-.36,.36))*3.7/9) for j in range(9) for i in range(15)]
def clip(poly,a,b,c):
    out=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        dp=a*p[0]+b*p[1]-c; dq=a*q[0]+b*q[1]-c
        if dp<=0: out.append(p)
        if (dp<0)!=(dq<0):
            t=dp/(dp-dq); out.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
    return out
pieces=[]
for i,(x,z) in enumerate(seeds):
    poly=[(-3,0),(3,0),(3,3.7),(-3,3.7)]
    for xx,zz in seeds:
        if (xx,zz)==(x,z): continue
        poly=clip(poly,2*(xx-x),2*(zz-z),xx*xx+zz*zz-x*x-z*z)
    cx=sum(p[0] for p in poly)/len(poly); cz=sum(p[1] for p in poly)/len(poly)
    poly=[(cx+(px-cx)*.991,cz+(pz-cz)*.991) for px,pz in poly]
    n=len(poly); verts=[(px-cx,y,pz-cz) for y in [-.18,.18] for px,pz in poly]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
    mesh=bpy.data.meshes.new('fracture'); mesh.from_pydata(verts,[],faces); mesh.update()
    o=bpy.data.objects.new('Concrete shard %03d'%i,mesh); s.collection.objects.link(o); o.location=(cx,0,cz+.015)
    mesh.materials.append(random.choice(concretes))
    bevel=o.modifiers.new('Chipped edges','BEVEL'); bevel.width=.009; bevel.segments=2
    area=abs(sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(poly,poly[1:]+poly[:1])))/2
    r=rigid(o,mass=area*.36*2200); r.linear_damping=.12; r.angular_damping=.16
    # Art-directed fracture release travels outward from the impact, then Bullet solves motion.
    release=36+int(math.hypot(cx,cz-1.8)*2.2)
    r.kinematic=True; r.keyframe_insert('kinematic',frame=1); r.keyframe_insert('kinematic',frame=release-1)
    r.kinematic=False; r.keyframe_insert('kinematic',frame=release)
    pieces.append(o)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=.66,location=(0,-6,1.8))
ball=bpy.context.object; ball.name='Driven impact sphere'; ball.data.materials.append(steel)
for p in ball.data.polygons:p.use_smooth=True
r=rigid(ball,mass=1700); r.kinematic=True; r.collision_shape='SPHERE'
for f,y in [(1,-6),(22,-6),(44,2.0),(65,5.5),(120,5.5)]:
    ball.location=(0,y,1.8); ball.keyframe_insert('location',frame=f)

world=s.rigidbody_world; world.substeps_per_frame=12; world.solver_iterations=35
world.point_cache.frame_start=1; world.point_cache.frame_end=120
bpy.ops.object.camera_add(location=(8,-13,6.2)); cam=bpy.context.object; cam.name='Camera Hero'; s.camera=cam; cam.data.lens=43
for f in range(1,121):
    t=(f-1)/119; shake=math.exp(-max(0,f-38)/10)*.06 if f>=38 else 0
    cam.location=(8-.5*t+shake*math.sin(f*2.7),-13+.4*t,6.2+shake*math.cos(f*2.1))
    cam.rotation_euler=(Vector((0,.5,1.25))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
def light(name,loc,power,color,size,target=(0,0,1)):
    bpy.ops.object.light_add(type='AREA',location=loc); o=bpy.context.object; o.name=name
    o.data.energy=power; o.data.color=color; o.data.shape='DISK'; o.data.size=size
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Warm key',(-3,-4,8),2400,(1,.79,.56),7)
light('Cool rim',(2,4,6),3300,(.50,.69,1),5)
light('Front fill',(6,-5,3),700,(.8,.88,1),5)
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'wall_physics.blend'))
motion={o.name:[] for o in pieces}
for f in range(1,121):
    s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
    for o in pieces: motion[o.name].append(o.evaluated_get(dg).matrix_world.copy())
    if f%20==0: print('SIM_FRAME',f,flush=True)
for o in pieces:
    bpy.context.view_layer.objects.active=o
    bpy.ops.rigidbody.object_remove()
    o.animation_data_clear(); o.rotation_mode='QUATERNION'
    for f,m in enumerate(motion[o.name],1):
        o.location=m.to_translation(); o.rotation_quaternion=m.to_quaternion()
        o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'wall_animation.blend'))
stats={'shards':len(pieces),'frames':120,'fps':24,'engine':'Cycles OPTIX','release':'art-directed kinematic release; Bullet collision simulation; transforms baked for portable playback','final_bounds_z':[min(m[-1].translation.z for m in motion.values()),max(m[-1].translation.z for m in motion.values())]}
(ROOT/'simulation.json').write_text(json.dumps(stats,indent=2))
(ROOT/'checks').mkdir(exist_ok=True)
for f in [1,38,46,65,95,120]:
    s.frame_set(f); s.render.filepath=str(ROOT/'checks'/('%04d.png'%f)); bpy.ops.render.render(write_still=True)
print('BUILD_COMPLETE',flush=True)
