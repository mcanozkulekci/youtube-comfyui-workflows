"""Blender: measured checks on the built scene (read-only except frame changes). Writes logs/verify_scene.json.
  - guardrail: for every frame of plans 3 and 4, the signed distance of every evaluated GT3 mesh vertex (body, glass,
    wheels, calipers; shape keys and masks applied) to the track-side rail face. > 0 = clear, < 0 = inside the rail.
    First frame whose clearance is <= 2 cm = first rendered contact frame. First frame with a crush key on = damage start.
  - the same for the GT3 R and for the detached parts.
  - wheels: lowest wheel vertex against the ground under it (sinking / floating) on sampled frames.
  - hand-off: baked chassis step, speed and yaw around the first free frame.
usage (Blender): exec(compile(open(<this file>, encoding='utf-8').read(), '03d', 'exec'))"""
import bpy, json, math, os
import numpy as np

ROOT = r"<PROJECT>"
PLAN = json.load(open(os.path.join(ROOT, 'scripts', 'drive_plan.json'))); TRJ = json.load(open(os.path.join(ROOT, 'scripts', 'track.json')))
D = bpy.data.objects; sc = bpy.context.scene; RIG = {}; exec(bpy.data.texts['v3_rig.py'].as_string(), RIG)
EXT_B = PLAN['track']['extension_back']; track = RIG['Track'](); bvh = RIG['ground_bvh']()
_rs = np.array([r[0] for r in TRJ['rail']]) + EXT_B; _rd = np.array([8.55 if (r[1] is None or r[1] < 8.2) else r[1] for r in TRJ['rail']])
plans = [(p['scene_start'], p['scene_end']) for p in PLAN['plans']]; P3 = plans[2]


def to_path(xy, d_guess):
    i0 = int(d_guess / 0.25); a, b = max(i0 - 80, 0), min(i0 + 80, len(track.S)); X, Y, TH, S = track.X[a:b], track.Y[a:b], track.TH[a:b], track.S[a:b]
    od = np.empty(len(xy)); oo = np.empty(len(xy))
    for k in range(0, len(xy), 20000):
        q = xy[k:k + 20000]; j = np.argmin((q[:, :1] - X[None]) ** 2 + (q[:, 1:2] - Y[None]) ** 2, axis=1); dx = q[:, 0] - X[j]; dy = q[:, 1] - Y[j]
        od[k:k + 20000] = S[j] + dx * np.cos(TH[j]) + dy * np.sin(TH[j]); oo[k:k + 20000] = -dx * np.sin(TH[j]) + dy * np.cos(TH[j])
    return od, oo


def world_verts(ob, dg):
    ev = ob.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices)
    if n == 0: ev.to_mesh_clear(); return np.zeros((0, 3))
    a = np.empty(n * 3); me.vertices.foreach_get('co', a); ev.to_mesh_clear(); M = np.array(ob.matrix_world)
    return a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


groups = dict(GT3=[o for o in bpy.data.collections['Araç • GT3'].objects if o.type == 'MESH' and 'gölgesi' not in o.name],
              GT3R=[o for o in bpy.data.collections['Araç • GT3R'].objects if o.type == 'MESH' and 'gölgesi' not in o.name],
              parcalar=[o for o in D if o.name.startswith('Parça • ')])
keep = sc.frame_current; rep = dict(rail={}, per_object={})
rows = {k: [] for k in groups}; per_obj = {}
FRAMES = globals().get('FRAMES') or list(range(P3[0], sc.frame_end + 1))
for f in FRAMES:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for k, obs in groups.items():
        best = (9.0, None, None)
        for ob in obs:
            if ob.hide_render: continue
            W = world_verts(ob, dg)
            if not len(W): continue
            W = W[W[:, 2] < 1.0]                                      # the rail is 0.9 m high
            if not len(W): continue
            d_c, _ = track.project(float(W[:, 0].mean()), float(W[:, 1].mean())); dd, oo = to_path(W[:, :2], d_c)
            gap = np.interp(dd, _rs, _rd, left=8.55, right=8.55) - oo; i = int(np.argmin(gap))
            if gap[i] < best[0]: best = (float(gap[i]), ob.name, [round(float(v), 3) for v in W[i]])
            if gap[i] < per_obj.get(ob.name, (9.0, 0))[0]: per_obj[ob.name] = (round(float(gap[i]), 4), f)
        rows[k].append((f, round(best[0], 4), best[1], best[2]))
for k, r in rows.items():
    worst = min(r, key=lambda t: t[1]); touch = next((t for t in r if t[1] <= 0.02), None)
    rep['rail'][k] = dict(min_clearance_m=worst[1], at_scene_frame=worst[0], object=worst[2], point=worst[3], first_frame_within_2cm=None if touch is None else touch[0],
                          frames_inside_rail=[t[0] for t in r if t[1] < -0.002])
rep['per_object'] = {k: dict(min_clearance_m=v[0], frame=v[1]) for k, v in per_obj.items() if v[0] < 0.5}; rep['frames_checked'] = [FRAMES[0], FRAMES[-1], len(FRAMES)]
g = rows['GT3']; FC = rep['rail']['GT3']['first_frame_within_2cm']
rep['contact'] = dict(scene_frame=FC, plan=3, plan_frame=None if FC is None else FC - P3[0] + 1, clearance_per_frame={t[0]: t[1] for t in g if FC and FC - 4 <= t[0] <= FC + 12},
                      contact_point_world=next((t[3] for t in g if t[0] == FC), None))
kb = D['CCR_GT3_Body'].data.shape_keys; dmg = None
if kb:
    for f in range(P3[0] + 30, P3[0] + 60):
        sc.frame_set(f)
        if any(k.value > 0 for k in kb.key_blocks if k.name.startswith('Hasar')): dmg = f; break
rep['damage_start'] = dict(scene_frame=dmg, plan_frame=None if dmg is None else dmg - P3[0] + 1, crush_keys=[k.name for k in kb.key_blocks if k.name.startswith('Hasar')] if kb else [])
pieces = {}
for o in groups['parcalar']:
    fm = RIG['fcurve_map'](o); f0 = int(fm[('hide_render', 0)].keyframe_points[-1].co[0]); pieces[o.name] = dict(visible_from_scene_frame=f0, plan_frame=f0 - P3[0] + 1)
rep['pieces'] = pieces
# wheels against the ground
wheel = {}
for key, sfx, nm in (('GT3', '', 'CCR_GT3_Wheel_'), ('GT3R', '.001', 'CCR_GT3R_Wheel_')):
    lo, hi = 9.0, -9.0
    for f in (globals().get('WHEEL_FRAMES') or (list(range(1, sc.frame_end + 1, 6)) + [sc.frame_end])):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for w in ('FL', 'FR', 'RL', 'RR'):
            W = world_verts(D[nm + w], dg); i = int(np.argmin(W[:, 2])); dz = float(W[i, 2]) - RIG['ground_z'](bvh, float(W[i, 0]), float(W[i, 1]))
            if dz < lo: lo = dz; wlo = (f, w)
            if dz > hi: hi = dz; whi = (f, w)
    wheel[key] = dict(lowest_vertex_minus_ground_m=[round(lo, 3), round(hi, 3)], at=[wlo, whi])
rep['wheels'] = wheel
# hand-off from the baked chassis
fm = RIG['fcurve_map'](D['CCR_Chassis']); ctl = {k[0][2:-2]: v for k, v in RIG['fcurve_map'](D['01 • 911 GT3 • Sürüş']).items()}; hand = []
for a, b in plans:
    for f in range(a + 1, b + 1):
        if ctl['free_motion'].evaluate(f) > 0.5 and ctl['free_motion'].evaluate(f - 1) < 0.5:
            def st(i): return math.hypot(fm[('location', 0)].evaluate(i) - fm[('location', 0)].evaluate(i - 1), fm[('location', 1)].evaluate(i) - fm[('location', 1)].evaluate(i - 1))
            hand.append(dict(first_free_scene_frame=f, plan_frame=f - a + 1, step_m=[round(st(i), 4) for i in range(f - 2, f + 3)], speed_kmh=[round(st(i) * 24 * 3.6, 2) for i in range(f - 2, f + 3)],
                             yaw_deg=[round(math.degrees(fm[('rotation_euler', 2)].evaluate(i)), 3) for i in range(f - 3, f + 3)]))
rep['handoff'] = hand
sc.frame_set(keep); json.dump(rep, open(os.path.join(ROOT, 'logs', 'verify_scene.json'), 'w'), indent=1, ensure_ascii=False)
result = rep
