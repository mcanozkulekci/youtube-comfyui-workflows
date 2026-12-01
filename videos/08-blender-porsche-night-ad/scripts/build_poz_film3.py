"""v3 (motion_poz2 physics, car lamps, fog, far city, puddles/spray). Poznań night film scene for the 911 spot (30 fps car timeline, EEVEE, 2.39:1 1920x804).
Opens poznan_stary_rynek/blend/stary_rynek_hero.blend (hero façades), applies the project's own night look
(render_realistic_win.py prelude: lookdev swaps, photoreal pass, W_night, lamps, lit windows, wet cobbles),
clears café terraces / lamps / parked cars from the swept drift corridor, adds the 911 rig with the motion_poz
drift (3 s idle before launch), tyre smoke per slide window, wet tyre marks, head/tail light keys and one camera
per shot.  Shot list -> notes/shots.json (name, camera, car frame range).  Saves blend/poz_film.blend.
  blender -b <poznan>/blend/stary_rynek_hero.blend --python build_poz_film.py"""
import bpy, bmesh, json, math, os, sys
import numpy as np
from mathutils import Vector

POZ = '<HOME>/Desktop/02_Blender_3D/poznan_stary_rynek'
W = '<HOME>/Desktop/02_Blender_3D/porsche_911_ad'
sys.path.insert(0, W + '/scripts')
HOLD = 90                                                     # idle frames before launch (engine start)

# ------------------------------------------------------------------ night look (the Poznań project's own pipeline)
os.environ['PHOTOREAL'] = '1'
sys.argv = [sys.argv[0], '--', 'test']
exec(open(POZ + '/scripts/render_realistic_win.py', encoding='utf-8').read().split('for n in CAMS:')[0])
set_mode(True)
sc = bpy.context.scene
for cname in ('PLAYER', 'ASSET_LIB'):
    c = bpy.data.collections.get(cname)
    if c:
        c.hide_render = True

# ------------------------------------------------------------------ car + drift
import car_rig, motion_poz2 as M
car, body, rig = car_rig.build()
samples = M.simulate(f0=HOLD + 1)
first = samples[0]
hold = []
for f in range(1, HOLD + 1):                                  # parked, engine idling
    o = dict(first); o['f'] = f; o['v'] = 0.0; o['s'] = 0.0; o['beta'] = 0.0; o['steer'] = 0.0
    o['roll'] = math.radians(0.06) * math.sin(f * 2.3) * (f > 30); o['pitch'] = math.radians(0.05) * math.sin(f * 1.9) * (f > 30)
    o['heave'] = 0.0; o['wheel_bump'] = np.zeros(4); o['yaw'] = first['vhead']; hold.append(o)
samples = M.bake(car, body, rig, hold + samples)
END = samples[-1]['f']
sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, END
for key, seq in [('HEAD_ON', [(1, 0.0), (24, 0.0), (26, 9.0), (28, 0.6), (31, 12.0), (END, 12.0)]),
                 ('TAIL_ON', [(1, 0.0), (26, 0.0), (31, 1.2)])]:
    for f, v in seq:
        sc[key] = v; sc.keyframe_insert(f'["{key}"]', frame=f)
braking = False
for i in range(1, len(samples) - 1):                          # brake lights on hard deceleration
    a = (samples[i + 1]['v'] - samples[i - 1]['v']) * M.FPS / 2
    if (a < -3.0) != braking:
        braking = not braking; f = samples[i]['f']
        sc['TAIL_ON'] = 7.0 if braking else 1.2; sc.keyframe_insert('["TAIL_ON"]', frame=f)

# ------------------------------------------------------------------ clear the drift corridor
corr = np.array([[o['x'], o['y']] for o in samples[::3]])
hidden = []
for ob in bpy.data.objects:
    if ob.type not in ('MESH', 'EMPTY') or ob.name.startswith(('BLD_', 'FAC_', 'LMK_', 'SQR_', 'ENV_', 'CAR', 'BODY', 'WHEEL_', 'CALIPER_')):
        continue
    if ob.hide_render or any(c.name in ('BUILDINGS', 'HERO_FACADES', 'TERRAIN', 'SQUARE', 'NORTH_BUILDINGS', 'NORTH_STREETS') for c in ob.users_collection):
        continue
    if ob.type == 'MESH' and max(ob.dimensions) > 25:
        continue
    p = ob.matrix_world.translation
    if ob.type == 'MESH':
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]; p = sum(bb, Vector()) / 8
        if min(v.z for v in bb) > 3.5:
            continue
    d = np.min(np.hypot(corr[:, 0] - p.x, corr[:, 1] - p.y))
    if d < 4.2:
        ob.hide_render = True; ob.hide_viewport = True; hidden.append(ob.name)
print('CORRIDOR hidden', len(hidden), hidden[:30], flush=True)


# ------------------------------------------------------------------ wet tyre marks (revealed at the frame they are laid)
def ribbon(points, name, mat, width=0.27):
    bm = bmesh.new(); tl = bm.verts.layers.float.new('t'); prev = None
    for (x, y, t) in points:
        if prev is not None:
            dx, dy = x - prev[0], y - prev[1]; L = math.hypot(dx, dy)
            if L < 1e-3:
                continue
            nx, ny = -dy / L * width / 2, dx / L * width / 2
            if prev[3] is None:
                prev = (prev[0], prev[1], prev[2], [bm.verts.new((prev[0] - nx, prev[1] - ny, 0.012)), bm.verts.new((prev[0] + nx, prev[1] + ny, 0.012))])
                for v in prev[3]:
                    v[tl] = prev[2]
            a, b = bm.verts.new((x - nx, y - ny, 0.012)), bm.verts.new((x + nx, y + ny, 0.012)); a[tl] = b[tl] = t
            bm.faces.new([prev[3][0], prev[3][1], b, a]); prev = (x, y, t, [a, b])
        else:
            prev = (x, y, t, None)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(mat); return ob


skid = bpy.data.materials.new('M_skid_wet'); skid.use_nodes = True; sn = skid.node_tree; sb = sn.nodes['Principled BSDF']
sb.inputs['Base Color'].default_value = (0.004, 0.004, 0.004, 1); sb.inputs['Roughness'].default_value = 0.42
at = sn.nodes.new('ShaderNodeAttribute'); at.attribute_name = 't'
fr = sn.nodes.new('ShaderNodeValue'); fr.outputs[0].driver_add('default_value').driver.expression = 'frame'
sub = sn.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sn.links.new(fr.outputs[0], sub.inputs[0]); sn.links.new(at.outputs['Fac'], sub.inputs[1])
cl = sn.nodes.new('ShaderNodeMath'); cl.operation = 'MULTIPLY'; cl.use_clamp = True; cl.inputs[1].default_value = 4.0
sn.links.new(sub.outputs[0], cl.inputs[0]); op = sn.nodes.new('ShaderNodeMath'); op.operation = 'MULTIPLY'; op.inputs[1].default_value = 0.55
sn.links.new(cl.outputs[0], op.inputs[0]); sn.links.new(op.outputs[0], sb.inputs['Alpha'])
try:
    skid.surface_render_method = 'BLENDED'
except (AttributeError, TypeError):
    pass
for w in (0, 1):
    seg = []
    for o in samples:
        if o['smoke'] > 0.3 and o['v'] > 1:
            seg.append((o['rear'][w][0], o['rear'][w][1], float(o['f'])))
        elif seg:
            if len(seg) > 4:
                ribbon(seg, f'SKID_{w}_{int(seg[0][2])}', skid)
            seg = []
    if len(seg) > 4:
        ribbon(seg, f'SKID_{w}_{int(seg[0][2])}', skid)

# ------------------------------------------------------------------ tyre smoke: volume puffs emitted from the rear axle in each slide window
puff = bpy.data.meshes.new('PUFF'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0); bm.to_mesh(puff); bm.free()
puff_ob = bpy.data.objects.new('SMOKE_PUFF', puff); sc.collection.objects.link(puff_ob); puff_ob.location = (0, 0, -60)
vm = bpy.data.materials.new('M_smoke'); vm.use_nodes = True; vn = vm.node_tree; vn.nodes.remove(vn.nodes['Principled BSDF'])
pvol = vn.nodes.new('ShaderNodeVolumePrincipled'); pvol.inputs['Color'].default_value = (0.95, 0.95, 0.97, 1); pvol.inputs['Anisotropy'].default_value = 0.45
gco = vn.nodes.new('ShaderNodeTexCoord'); grad = vn.nodes.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'
noise = vn.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 2.2; noise.inputs['Detail'].default_value = 4
vn.links.new(gco.outputs['Object'], grad.inputs['Vector']); vn.links.new(gco.outputs['Object'], noise.inputs['Vector'])
m1 = vn.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; vn.links.new(grad.outputs['Fac'], m1.inputs[0]); vn.links.new(noise.outputs['Fac'], m1.inputs[1])
m2 = vn.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 0.65; vn.links.new(m1.outputs[0], m2.inputs[0])
pinfo = vn.nodes.new('ShaderNodeParticleInfo'); agef = vn.nodes.new('ShaderNodeMath'); agef.operation = 'DIVIDE'
vn.links.new(pinfo.outputs['Age'], agef.inputs[0]); vn.links.new(pinfo.outputs['Lifetime'], agef.inputs[1])
fade = vn.nodes.new('ShaderNodeMath'); fade.operation = 'SUBTRACT'; fade.use_clamp = True; fade.inputs[0].default_value = 1.0
vn.links.new(agef.outputs[0], fade.inputs[1]); f2 = vn.nodes.new('ShaderNodeMath'); f2.operation = 'POWER'; f2.inputs[1].default_value = 1.6
vn.links.new(fade.outputs[0], f2.inputs[0]); m3 = vn.nodes.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'
vn.links.new(m2.outputs[0], m3.inputs[0]); vn.links.new(f2.outputs[0], m3.inputs[1]); vn.links.new(m3.outputs[0], pvol.inputs['Density'])
vn.links.new(pvol.outputs[0], vn.nodes['Material Output'].inputs['Volume']); puff.materials.append(vm)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); em = bpy.context.object; em.name = 'SMOKE_EMIT'
em.scale = (0.5, 1.75, 1); em.location = (rig['RL']['hub'].x - 0.1, 0, 0.15); em.parent = car
grow = bpy.data.textures.new('SMOKE_GROW', 'BLEND')
wins = []; on = None
for o in samples:
    if o['smoke'] > 0.35 and on is None:
        on = o['f']
    if o['smoke'] <= 0.35 and on is not None:
        if o['f'] - on > 6:
            wins.append((on, o['f']))
        on = None
for i, (fa, fb) in enumerate(wins):
    mod = em.modifiers.new(f'smoke_{i}', 'PARTICLE_SYSTEM'); ps = mod.particle_system.settings
    ps.count = int((fb - fa) * 7); ps.frame_start, ps.frame_end = fa, fb; ps.lifetime = 120; ps.lifetime_random = 0.5
    ps.emit_from = 'FACE'; ps.normal_factor = 0.15; ps.object_factor = 0.08; ps.factor_random = 1.1
    ps.effector_weights.gravity = -0.006; ps.damping = 0.12; ps.use_rotations = True; ps.rotation_factor_random = 1.0
    ps.render_type = 'OBJECT'; ps.instance_object = puff_ob; ps.particle_size = 1.7; ps.size_random = 0.5
    sl = ps.texture_slots.add(); sl.texture = grow; sl.texture_coords = 'STRAND'; sl.use_map_time = False; sl.use_map_size = True; sl.size_factor = 0.7
em.show_instancer_for_render = False
print('SMOKE windows', wins, flush=True)

# ------------------------------------------------------------------ v3 look: fog, brighter warm lamps, blue-hour sky, far city
wn = sc.world.node_tree
vol = wn.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = 0.010
vol.inputs['Anisotropy'].default_value = 0.6; vol.inputs['Color'].default_value = (0.62, 0.68, 0.8, 1)
wout = next(n for n in wn.nodes if n.type == 'OUTPUT_WORLD'); wn.links.new(vol.outputs[0], wout.inputs['Volume'])
for n in wn.nodes:
    if n.type == 'BACKGROUND':
        n.inputs['Strength'].default_value = 0.13
lamp_n = 0
for ob in bpy.data.objects:
    if ob.type == 'LIGHT' and not ob.hide_render and not ob.name.startswith(('HEADBEAM', 'TAILLAMP')) and ob.data.type in ('POINT', 'SPOT', 'AREA'):
        ob.data.energy *= 1.8; ob.data.color = (1.0, 0.74, 0.45); lamp_n += 1
m_glow = bpy.data.materials.get('M_lamp_glow')
if m_glow:
    m_glow.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value *= 1.6
exec(open(POZ + '/scripts/build_far_city.py', encoding='utf-8').read()); far = far_city()
fm = bpy.data.materials['M_far_city']; fnt = fm.node_tree                      # distance haze on the skyline (beyond the froxel fog range)
cdn = fnt.nodes.new('ShaderNodeCameraData'); hz = fnt.nodes.new('ShaderNodeMath'); hz.operation = 'MULTIPLY'; hz.inputs[1].default_value = -0.0016
fnt.links.new(cdn.outputs['View Distance'], hz.inputs[0]); ex = fnt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; fnt.links.new(hz.outputs[0], ex.inputs[0])
inv = fnt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; fnt.links.new(ex.outputs[0], inv.inputs[1])
em_f = fnt.nodes.new('ShaderNodeEmission'); em_f.inputs['Color'].default_value = (0.05, 0.065, 0.1, 1); em_f.inputs['Strength'].default_value = 1.0
mixf = fnt.nodes.new('ShaderNodeMixShader'); fout = next(n for n in fnt.nodes if n.type == 'OUTPUT_MATERIAL'); bsdf = next(n for n in fnt.nodes if n.type == 'BSDF_PRINCIPLED')
fnt.links.new(inv.outputs[0], mixf.inputs[0]); fnt.links.new(bsdf.outputs[0], mixf.inputs[1]); fnt.links.new(em_f.outputs[0], mixf.inputs[2]); fnt.links.new(mixf.outputs[0], fout.inputs['Surface'])
print('V3 lamps boosted', lamp_n, flush=True)

# ------------------------------------------------------------------ puddles on the line + wheel spray / splashes
pm = bpy.data.materials.new('M_puddle'); pm.use_nodes = True; pb = pm.node_tree.nodes['Principled BSDF']
pb.inputs['Base Color'].default_value = (0.008, 0.01, 0.013, 1); pb.inputs['Roughness'].default_value = 0.015; pb.inputs['Specular IOR Level'].default_value = 0.7
PUD = []
prng = np.random.default_rng(5)
for sd in (58.0, 200.0, 300.0, 398.0, 505.0):
    i = int(np.searchsorted(M.S, sd)); px_, py_, hd = float(M.X[i]), float(M.Y[i]), float(M.HEAD[i])
    off = prng.uniform(-0.6, 0.6); cxp, cyp = px_ - math.sin(hd) * off, py_ + math.cos(hd) * off
    a_, b_ = prng.uniform(2.2, 3.2), prng.uniform(1.3, 1.9)
    bmp = bmesh.new(); vs = []
    for k in range(28):
        t = 2 * math.pi * k / 28; r = 1 + 0.12 * math.sin(3 * t + sd) + 0.08 * math.sin(5 * t)
        lx, ly = a_ * r * math.cos(t), b_ * r * math.sin(t)
        vs.append(bmp.verts.new((cxp + lx * math.cos(hd) - ly * math.sin(hd), cyp + lx * math.sin(hd) + ly * math.cos(hd), 0.007)))
    bmp.faces.new(vs); mep = bpy.data.meshes.new(f'PUDDLE_{int(sd)}'); bmp.to_mesh(mep); bmp.free(); mep.materials.append(pm)
    po = bpy.data.objects.new(mep.name, mep); sc.collection.objects.link(po); PUD.append((cxp, cyp, hd, a_, b_))
drop = bpy.data.meshes.new('DROP'); bmd = bmesh.new(); bmesh.ops.create_icosphere(bmd, subdivisions=1, radius=1.0); bmd.to_mesh(drop); bmd.free()
drop_ob = bpy.data.objects.new('WATER_DROP', drop); sc.collection.objects.link(drop_ob); drop_ob.location = (0, 0, -70)
dm = bpy.data.materials.new('M_drop'); dm.use_nodes = True; db = dm.node_tree.nodes['Principled BSDF']
db.inputs['Base Color'].default_value = (0.75, 0.8, 0.86, 1); db.inputs['Roughness'].default_value = 0.05; db.inputs['Alpha'].default_value = 0.55
db.inputs['Emission Color'].default_value = (1.0, 0.85, 0.7, 1); db.inputs['Emission Strength'].default_value = 0.12
try:
    dm.surface_render_method = 'BLENDED'
except (AttributeError, TypeError):
    pass
drop.materials.append(dm)


def windows(flags):
    out, on = [], None
    for f, fl in flags:
        if fl and on is None:
            on = f
        if not fl and on is not None:
            if f - on > 2:
                out.append((on, f))
            on = None
    if on is not None:
        out.append((on, flags[-1][0]))
    return out


spray_n = splash_n = 0
for key in ('FL', 'FR', 'RL', 'RR'):
    hub = rig[key]['hub']
    bpy.ops.mesh.primitive_plane_add(size=0.3, location=(0, 0, 0)); e = bpy.context.object; e.name = f'SPRAY_EMIT_{key}'
    e.parent = car; e.location = (hub.x - 0.38, hub.y, 0.06); e.show_instancer_for_render = False
    side = 1 if hub.y > 0 else -1

    def add_ps(fa, fb, count, vel, life, size, tag, e=e):
        mod = e.modifiers.new(tag, 'PARTICLE_SYSTEM'); ps = mod.particle_system.settings
        ps.count = int(count); ps.frame_start, ps.frame_end = fa, fb; ps.lifetime = life; ps.lifetime_random = 0.4
        ps.emit_from = 'FACE'; ps.normal_factor = 0.0; ps.object_factor = 0.55; ps.factor_random = 1.4
        ps.object_align_factor = vel; ps.effector_weights.gravity = 1.0; ps.damping = 0.02
        ps.render_type = 'OBJECT'; ps.instance_object = drop_ob; ps.particle_size = size; ps.size_random = 0.7

    for fa, fb in windows([(o['f'], o['v'] > 4.0) for o in samples]):
        add_ps(fa, fb, (fb - fa) * (3 if key[0] == 'R' else 1.5), (-2.2, 0.6 * side, 1.3), 18, 0.006, f'spray_{fa}'); spray_n += 1
    pos = [(o['f'], (o['front'] if key[0] == 'F' else o['rear'])[0 if key[1] == 'L' else 1], o['v']) for o in samples]
    for (cxp, cyp, hd, a_, b_) in PUD:
        flags = []
        for f, (wx, wy), vv in pos:
            dx_, dy_ = wx - cxp, wy - cyp; lx = dx_ * math.cos(hd) + dy_ * math.sin(hd); ly = -dx_ * math.sin(hd) + dy_ * math.cos(hd)
            flags.append((f, (lx / a_) ** 2 + (ly / b_) ** 2 < 1.0 and vv > 2.0))
        for fa, fb in windows(flags):
            add_ps(fa, fb + 1, 260, (-3.5, 2.6 * side, 3.4), 30, 0.011, f'splash_{fa}'); splash_n += 1
print('V3 puddles', len(PUD), 'spray systems', spray_n, 'splash bursts', splash_n, flush=True)

# ------------------------------------------------------------------ shots (one camera each; car-frame ranges)
SB = {o['f']: o for o in samples}
def at_s(dist):
    return next(o['f'] for o in samples if o['s'] >= dist)
c = M.EV['corners']; d0, d1 = M.EV['donut']
F = dict(c0a=at_s(c[0][0]), c0b=at_s(c[0][1]), c1a=at_s(c[1][0]), c1b=at_s(c[1][1]), c2a=at_s(c[2][0]), c2b=at_s(c[2][1]),
         c3a=at_s(c[3][0]), c3b=at_s(c[3][1]), d0=at_s(d0), d1=at_s(d1), s30=at_s(30), s110=at_s(110), s270=at_s(270), s330=at_s(330), end=END)
print('EVENTS', F, flush=True)


def carpos(f, dz=0.55):
    o = SB[max(1, min(END, f))]; return np.array([o['x'], o['y'], dz])


def rel(f, fwd, side, up, use='yaw'):
    o = SB[max(1, min(END, f))]; h = o[use]
    return np.array([o['x'] + fwd * math.cos(h) - side * math.sin(h), o['y'] + fwd * math.sin(h) + side * math.cos(h), up])


def smooth(arr, k):
    if k <= 1:
        return arr
    pad = np.pad(arr, ((k, k), (0, 0)), mode='edge'); ker = np.ones(2 * k + 1) / (2 * k + 1)
    return np.stack([np.convolve(pad[:, j], ker, mode='valid') for j in range(arr.shape[1])], 1)


SHOTS = []
rng = np.random.default_rng(7)


def shot(name, fa, fb, pos_fn, tgt_fn, lens=35, smooth_k=6, fstop=2.8, shake=0.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.05; cd.clip_end = 3000
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.aperture_ratio = 1.6; cd.dof.aperture_blades = 0
    cd.sensor_fit = 'HORIZONTAL'
    cam = bpy.data.objects.new(name, cd); sc.collection.objects.link(cam)
    frames = list(range(fa - 3, fb + 4))
    P = smooth(np.array([pos_fn(f) for f in frames], float), smooth_k); T = smooth(np.array([tgt_fn(f) for f in frames], float), smooth_k)
    if shake:
        n = smooth(rng.normal(0, 1, (len(frames), 3)), 4) * shake; P = P + n
    prev = None
    for f, p, t in zip(frames, P, T):
        q = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y')
        e = q.to_euler('XYZ', prev) if prev else q.to_euler(); prev = e
        cam.location = p; cam.rotation_euler = e
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cd.dof.focus_distance = float(np.linalg.norm(t - p)); cd.keyframe_insert('dof.focus_distance', frame=f)
    SHOTS.append(dict(name=name, camera=name, f0=fa, f1=fb))
    return cam


start = carpos(1); h0 = SB[1]['yaw']; fwd0 = np.array([math.cos(h0), math.sin(h0), 0]); left0 = np.array([-math.sin(h0), math.cos(h0), 0])
nep = np.array([-58.0, -28.0, 0.0]); rat = np.array([29.5, 47.0, 0.0])
shot('S01_establish', 1, 90, lambda f: np.array([-95.0, -120.0, 42.0]) + np.array([0.12, 0.16, -0.05]) * f, lambda f: rat + np.array([0, 0, 25 - 0.05 * f]), 30, 8, 8.0)
shot('S03_headlights', 1, 80, lambda f: rel(f, 3.35, 0.95, 0.58), lambda f: rel(f, 2.0, 0.6, 0.66), 45, 4, 2.0)
shot('S05_launch_wheel', HOLD - 15, HOLD + 55, lambda f: start + fwd0 * -2.6 + left0 * 2.0 + np.array([0, 0, 0.35]), lambda f: rel(f, -1.25, 0.85, 0.36), 32, 3, 2.0, 0.006)
shot('S06_street_track', F['s30'], F['s110'], lambda f: rel(f + 8, 6.0, 1.6, 0.45, 'vhead'), lambda f: rel(f, 0.3, 0, 0.6, 'vhead'), 28, 5, 2.4, 0.01)
cam8 = nep + np.array([16.0, 9.0, 0.7])
shot('S08_neptune_drift', F['c0a'] - 40, F['c0b'] + 45, lambda f: cam8, lambda f: carpos(f, 0.7), 40, 4, 4.0)
shot('S09_arch_close', F['c0b'] - 15, F['c0b'] + 45, lambda f: rel(f, 2.7, 1.7, 0.45), lambda f: rel(f, 1.25, 0.85, 0.38), 24, 1, 1.8, 0.004)
shot('S10_nw_track', F['c1a'] - 45, F['c1b'] + 50, lambda f: rel(f, -3.0, 7.5, 1.1, 'vhead'), lambda f: carpos(f, 0.6), 35, 8, 3.2, 0.012)
cam11 = np.array([52.0, 78.0, 0.3]); tower = np.array([30.2, 47.0, 30.0])   # low on the ground NE of the island, the tower above the car
shot('S11_ratusz_low', F['s270'], F['s330'], lambda f: cam11, lambda f: carpos(f, 1.0) * 0.55 + tower * 0.45, 12, 6, 5.6)
ne = carpos(F['c2a'])
shot('S12_topdown', F['c2a'] - 30, F['c2b'] + 55, lambda f: np.array([56.0, 52.0, 78.0]), lambda f: carpos(f, 0) * 0.6 + np.array([58.0, 60.0, 0.0]) * 0.4, 50, 10, 16.0)
shot('S14_se_chase', F['c3a'] - 40, F['c3b'] + 70, lambda f: rel(f, -7.5, 2.6, 1.4, 'vhead'), lambda f: rel(f, 3.0, 0, 0.7, 'vhead'), 32, 8, 3.2, 0.012)
shot('S15_donut_orbit', F['d0'] + 15, F['d0'] + 195, lambda f: nep + np.array([19 * math.cos(0.6 + 0.0045 * f), 19 * math.sin(0.6 + 0.0045 * f), 0.8]),
     lambda f: carpos(f, 0.7) * 0.7 + nep * 0.3 + np.array([0, 0, 0.2]), 45, 3, 4.0)
shot('S16_donut_top', F['d0'] + 200, F['d0'] + 265, lambda f: nep + np.array([0.01, 0.01, 26 + 0.05 * (f - F['d0'])]), lambda f: nep, 26, 2, 11.0)
stop = carpos(END, 0); hs = SB[END]['yaw']; sf = np.array([math.cos(hs), math.sin(hs), 0]); sl_ = np.array([-math.sin(hs), math.cos(hs), 0])
shot('S18_hero', END - 230, END, lambda f: stop + sf * (6.6 - 0.006 * (f - END + 230)) - sl_ * (3.9 - 0.004 * (f - END + 230)) + np.array([0, 0, 0.6]),
     lambda f: stop + sf * 0.6 + np.array([0, 0, 0.55]), 40, 4, 2.6)
sc.camera = bpy.data.objects['S01_establish']
json.dump(dict(events=F, shots=SHOTS, fps=30, hold=HOLD, end=END), open(W + '/notes_shots.json', 'w'), indent=1)

# ------------------------------------------------------------------ render settings
sc.render.engine = 'BLENDER_EEVEE'
ee = sc.eevee; ee.taa_render_samples = 64; ee.use_raytracing = True
for attr, val in [('ray_tracing_method', 'SCREEN'), ('volumetric_end', 320.0), ('volumetric_tile_size', '4'), ('volumetric_samples', 64),
                  ('use_volumetric_shadows', True), ('use_shadows', True), ('shadow_ray_count', 2), ('shadow_step_count', 8),
                  ('motion_blur_steps', 1), ('fast_gi_method', 'GLOBAL_ILLUMINATION')]:
    try:
        setattr(ee, attr, val)
    except (AttributeError, TypeError):
        pass
try:
    ee.ray_tracing_options.resolution_scale = '1'; ee.ray_tracing_options.screen_trace_quality = 0.75
except AttributeError:
    pass
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 804, 100
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
sc.view_settings.exposure = 0.5
sc.render.image_settings.file_format = 'PNG'; sc.render.use_persistent_data = True
os.makedirs(W + '/blend', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=W + '/blend/poz_film3.blend')
for m in [m for o in bpy.data.objects for m in o.modifiers if m.type == 'PARTICLE_SYSTEM']:   # smoke + spray: disk cache so shots render out of order
    pc = m.particle_system.point_cache; pc.use_disk_cache = True; pc.frame_start = 1; pc.frame_end = END
bpy.ops.ptcache.bake_all(bake=True)
bpy.ops.wm.save_as_mainfile(filepath=W + '/blend/poz_film3.blend')
print('BUILT poz_film', 'end', END, 'shots', len(SHOTS), flush=True)
