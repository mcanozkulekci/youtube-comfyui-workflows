"""Blender (GUI session, through the bridge): stage A of the v3 build.
  1. checkpoint copy of the .blend
  2. straight track extensions before the start and after the end (route curve + mesh with asphalt, kerbs, gravel, guardrail)
  3. control actions on the two car roots + the free-motion empty of the silver GT3, from scripts/drive_plan.json
  4. v3_rig.rebake_all(): chassis, hubs, wheel spin, body, camera nodes, brake lights
  5. report: baked chassis against the planner, continuity at the hand-off
Idempotent: can be run again after 02_plan_drive.py changed.
usage (Blender): exec(compile(open(<this file>, encoding='utf-8').read(), '03a', 'exec'))"""
import bpy, bmesh, json, math, os
import numpy as np
from mathutils import Vector

ROOT = r"<PROJECT>"
PLAN = json.load(open(os.path.join(ROOT, 'scripts', 'drive_plan.json')))
D = bpy.data.objects; sc = bpy.context.scene
EXT_B, EXT_F = PLAN['track']['extension_back'], PLAN['track']['extension']
EXT_NAME = 'Pist uzatması • düzlükler (v3)'

# ---- 1. checkpoint (copy, the active file path does not change)
os.makedirs(os.path.join(ROOT, 'checkpoints'), exist_ok=True)
cp = os.path.join(ROOT, 'checkpoints', 'v3_before_stage_A.blend')
if not os.path.exists(cp): bpy.ops.wm.save_as_mainfile(filepath=cp, copy=True)

# ---- 2a. route curve: one straight bezier point before and after (only once)
cu = D['PATH • Test pisti']; sp = cu.data.splines[0]
if not cu.get('v3_extended'):
    pts = [(p.co.copy(), p.handle_left.copy(), p.handle_right.copy()) for p in sp.bezier_points]
    x0, y0 = pts[0][0].x, pts[0][0].y; x1, y1 = pts[-1][0].x, pts[-1][0].y
    first = (Vector((x0 - EXT_B, y0, 0)), Vector((x0 - EXT_B - EXT_B / 3, y0, 0)), Vector((x0 - EXT_B * 2 / 3, y0, 0)))
    last = (Vector((x1 + EXT_F, y1, 0)), Vector((x1 + EXT_F * 2 / 3, y1, 0)), Vector((x1 + EXT_F + EXT_F / 3, y1, 0)))
    pts[0] = (pts[0][0], Vector((x0 - EXT_B / 3, y0, 0)), pts[0][2]); pts[-1] = (pts[-1][0], pts[-1][1], Vector((x1 + EXT_F / 3, y1, 0)))
    allp = [first] + pts + [last]; sp.bezier_points.add(2)
    for p, (co, hl, hr) in zip(sp.bezier_points, allp):
        p.handle_left_type = p.handle_right_type = 'FREE'; p.co = co; p.handle_left = hl; p.handle_right = hr
    cu['v3_extended'] = True; cu['v3_distance_of_original_start'] = EXT_B
sc['v3_ext_back'] = EXT_B

# ---- 2b. extension mesh (same cross-section as the original track ends: 11.1 m asphalt, kerbs, gravel, left guardrail)
if D.get(EXT_NAME) is None:
    src = D['Asfalt, start çizgisi ve kerbler']; dg = bpy.context.evaluated_depsgraph_get()
    def z_at(x, y):
        hit, loc, *_ = src.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)), depsgraph=dg)
        return loc.z if hit else 0.0
    bp = sp.bezier_points; ys, ye = bp[1].co.y, bp[-2].co.y; xs, xe = bp[1].co.x, bp[-2].co.x
    me = bpy.data.meshes.new(EXT_NAME); ob = bpy.data.objects.new(EXT_NAME, me); bpy.data.collections['03 • Pist ve kerbler'].objects.link(ob)
    names = ['Asfalt', 'Boya • açık', 'Kerb • grafit', 'Pist kenarı kırmataş', 'Çelik']
    for n in names: me.materials.append(bpy.data.materials[n])
    bm = bmesh.new()
    def quad(xa, xb, ya, yb, z, mi):
        f = bm.faces.new([bm.verts.new((xa, ya, z)), bm.verts.new((xb, ya, z)), bm.verts.new((xb, yb, z)), bm.verts.new((xa, yb, z))]); f.material_index = mi
    def box(xa, xb, ya, yb, za, zb, mi):
        v = [bm.verts.new((x, y, z)) for z in (za, zb) for (x, y) in ((xa, ya), (xb, ya), (xb, yb), (xa, yb))]
        for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            f = bm.faces.new([v[i] for i in idx]); f.material_index = mi
    for xa, xb, yc, zr in ((xs - EXT_B, xs, ys, z_at(xs + 0.5, ys)), (xe, xe + EXT_F, ye, z_at(xe - 0.5, ye))):
        za = zr; zg = za - 0.06
        x = xa
        while x < xb - 1e-6:                                         # 4 m asphalt tiles, kerb blocks 2 m alternating light / graphite
            xn = min(x + 4.0, xb); quad(x, xn, yc - 5.55, yc + 5.55, za, 0)
            for side in (1, -1):
                quad(x, xn, yc + side * 5.25, yc + side * 5.40, za + 0.003, 1)      # edge line
            x = xn
        x = xa; k = 0
        while x < xb - 1e-6:
            xn = min(x + 2.0, xb)
            for side in (1, -1): quad(x, xn, yc + side * 5.55, yc + side * 6.25, za + 0.035, 1 if k % 2 == 0 else 2)
            x = xn; k += 1
        quad(xa, xb, yc + 6.25, yc + 9.85, zg, 3); quad(xa, xb, yc - 9.2, yc - 6.25, zg, 3)
        for z0_, z1_ in ((0.40, 0.56), (0.69, 0.85)): box(xa, xb, yc + 8.55, yc + 8.65, zg + z0_ + 0.06, zg + z1_ + 0.06, 4)   # two rail beams, track-side face at +8.55
        x = xa + 1.5
        while x < xb:
            box(x - 0.085, x + 0.085, yc + 8.62, yc + 8.83, zg, zg + 0.93, 4); x += 3.05                                      # posts
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()

# ---- 3. controls
import importlib
src_rig = open(os.path.join(ROOT, 'scripts', 'v3_rig.py'), encoding='utf-8').read()
txt = bpy.data.texts.get('v3_rig.py') or bpy.data.texts.new('v3_rig.py'); txt.clear(); txt.write(src_rig)
RIG = {}; exec(compile(src_rig, 'v3_rig.py', 'exec'), RIG)
plans = [(p['scene_start'], p['scene_end']) for p in PLAN['plans']]; sc['v3_plans'] = json.dumps(plans)
sc.frame_start, sc.frame_end = 1, plans[-1][1]; sc.render.fps = PLAN['fps']; sc.render.fps_base = 1.0
frames = [fr['scene'] for fr in PLAN['frames']]; NF = len(frames)
bounds = set(a for a, b in plans) | set(b for a, b in plans)
report = {}
for key, car in PLAN['cars'].items():
    c = RIG['CARS'][key]; root = D[c['root']]
    root.location = (0, 0, 0); root.rotation_euler = (0, 0, 0)                  # v2 had a small baked tilt on the root; v3 keeps the root at identity
    A = {k: np.array(v) for k, v in car.items() if k != 'line'}
    free = A['free'] > 0.5; crush = A['crush']; dmg = crush / max(crush.max(), 1e-9) if crush.max() > 0 else crush * 0
    wl = A['v'] * 0 + 1
    burn = np.where((A['wfl'] > 1.0) & (A['crush'] <= 0), A['wrl'] / np.maximum(A['wfl'], 1e-6) - 1.0, 0.0); burn = np.clip(burn, 0, 0.5)
    vals = dict(distance=A['s'] + EXT_B, side_offset=A['off'], drift=np.zeros(NF), steering=np.degrees(A['steer']), brake_pressure=A['brake'], throttle=A['throttle'],
                rear_burnout=burn, fl_drag=np.where(crush > 0, 0.75, 0.0), fl_push_in=np.zeros(NF), body_roll=A['roll'] - 0.9 * dmg, body_pitch=A['pitch'] + 0.45 * dmg, body_height=A['heave'] - 0.012 * dmg,
                wheel_damage=dmg, free_motion=free.astype(float), speed_kmh=A['v'] * 3.6, lateral_g=A['ay'] / 9.81, longitudinal_g=A['ax'] / 9.81)
    for k, v in vals.items():
        root[k] = float(v[0])
        try: root.id_properties_ui(k).update(description='v3 drive control (see text v3_rig.py)')
        except Exception: pass
    pre = 'GT3R' if key == 'GT3R' else 'GT3'
    act, cb = RIG['new_action']('%s • Kontrol • mesafe, şerit, fren, gaz, direksiyon' % pre, root)
    # sparse, hand-editable bezier keys for the two spline inputs: every 4th frame of each plan, plan ends, hand-off frames
    sparse = set()
    for a, b in plans:
        sparse.update(range(a, b + 1, 4)); sparse.add(b)
    hand = set()
    for i in range(1, NF):
        if free[i] != free[i - 1] and (frames[i] - 1) not in [b for a, b in plans]: hand.update((frames[i - 1], frames[i]))
    sparse |= hand; sparse = sorted(sparse); idx = [f - 1 for f in sparse]
    RIG['set_keys'](cb, '["distance"]', 0, sparse, vals['distance'][idx], 'BEZIER', vector_at=bounds | hand)
    RIG['set_keys'](cb, '["side_offset"]', 0, sparse, vals['side_offset'][idx], 'BEZIER', vector_at=bounds | hand)
    for k in ('drift', 'steering', 'brake_pressure', 'throttle', 'rear_burnout', 'fl_drag', 'fl_push_in', 'body_roll', 'body_pitch', 'body_height', 'wheel_damage', 'speed_kmh', 'lateral_g', 'longitudinal_g'):
        RIG['set_keys'](cb, '["%s"]' % k, 0, frames, vals[k], 'LINEAR')
    RIG['set_keys'](cb, '["free_motion"]', 0, frames, vals['free_motion'], 'CONSTANT')
    if c['free']:
        fo = D.get(c['free'])
        if fo is None:
            fo = bpy.data.objects.new(c['free'], None); fo.empty_display_type = 'ARROWS'; fo.empty_display_size = 1.4; bpy.data.collections['Araç • GT3'].objects.link(fo)
        fo.rotation_mode = 'XYZ'; ff = [f for f, fr in zip(frames, free) if fr]; fi = [f - 1 for f in ff]
        act, cb = RIG['new_action']('GT3 • Kaza • serbest hareket', fo)
        yaw = A['yaw'][fi].copy()
        RIG['set_keys'](cb, 'location', 0, ff, A['x'][fi]); RIG['set_keys'](cb, 'location', 1, ff, A['y'][fi]); RIG['set_keys'](cb, 'rotation_euler', 2, ff, yaw)
        fo['aciklama'] = 'free_motion = 1 karelerinde gumus GT3 govdesinin dunya X, Y ve yonu (kayma, carpma, durma). Duzenledikten sonra v3_rig.rebake_all()'
    report[key] = dict(sparse_keys=len(sparse), handoff_frames=sorted(hand), free_frames=int(free.sum()))

# ---- 4. bake
for o in (D['GT3 • temas gölgesi'], D['GT3R • temas gölgesi']):
    o.animation_data_clear(); o.location = (0, 0, 0.012); o.rotation_euler = (0, 0, 0)
rows = RIG['rebake_all']()
# old v2 actions are replaced; remove the unused ones (the source package keeps the v2 animation)
for a in list(bpy.data.actions):
    if a.users == 0 and ('•' in a.name or a.name.endswith('Action')) and 'bake' not in a.name and 'Kontrol' not in a.name and 'Kaza' not in a.name and 'fren' not in a.name: bpy.data.actions.remove(a)

# ---- 5. report
for key, car in PLAN['cars'].items():
    r = rows[key]; bx = np.array([q['chassis'][0] for q in r]); by = np.array([q['chassis'][1] for q in r]); byaw = np.array([q['chassis'][5] for q in r])
    px, py, pyaw = np.array(car['x']), np.array(car['y']), np.array(car['yaw'])
    dyaw = np.degrees((byaw - pyaw + np.pi) % (2 * np.pi) - np.pi)
    report[key].update(max_pos_diff_vs_planner_m=round(float(np.hypot(bx - px, by - py).max()), 4), frame_of_max=int(frames[int(np.argmax(np.hypot(bx - px, by - py)))]), max_yaw_diff_deg=round(float(np.abs(dyaw).max()), 3), frame_yaw=int(frames[int(np.argmax(np.abs(dyaw)))]))
r = rows['GT3']; h = [f for f in report['GT3']['handoff_frames']]
def step(i): return math.hypot(r[i]['chassis'][0] - r[i - 1]['chassis'][0], r[i]['chassis'][1] - r[i - 1]['chassis'][1])
cont = []
for hf in h[1::2]:                                  # first free frame of each hand-off seen in the edit
    i = hf - 1
    cont.append(dict(first_free_scene_frame=hf, step_m=[round(step(j), 4) for j in range(i - 2, i + 3)], speed_kmh=[round(step(j) * 24 * 3.6, 2) for j in range(i - 2, i + 3)],
                     yaw_deg=[round(math.degrees(r[j]['chassis'][5]), 3) for j in range(i - 3, i + 3)], yaw_step_deg=[round(math.degrees(r[j]['chassis'][5] - r[j - 1]['chassis'][5]), 3) for j in range(i - 2, i + 3)]))
report['handoff_continuity_baked'] = cont
report['path_length'] = round(RIG['Track']().length, 2); report['plans'] = plans
json.dump(report, open(os.path.join(ROOT, 'logs', 'stage_A_report.json'), 'w'), indent=1)
result = report
