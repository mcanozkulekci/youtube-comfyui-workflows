"""Blender stage B: impact damage of the silver GT3 (run after 03a).
  1. incremental crush shape keys on body + glass: for every rendered frame from the first contact on, the part of the
     mesh that would be behind the guardrail face is pushed back onto it (plus a dragged-in zone around it). One key
     per frame that needs more crush, switched on at that frame -> no rendered frame has the body inside the rail.
  2. detached parts: bumper corner, splitter end, wheel-arch lip, headlight lens shards. Their faces leave the body
     (Mask modifier keyed on at the contact frame) and fly as separate rigid objects with ballistic motion, bounce,
     slide and rest. World-space keys, so plan 4 continues exactly from plan 3.
  3. guardrail gives a little at the hit (shape key on the trackside mesh).
Idempotent. Writes logs/stage_B_report.json.
usage (Blender): exec(compile(open(<this file>, encoding='utf-8').read(), '03b', 'exec'))"""
import bpy, bmesh, json, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion

ROOT = r"<PROJECT>"
PLAN = json.load(open(os.path.join(ROOT, 'scripts', 'drive_plan.json'))); TRJ = json.load(open(os.path.join(ROOT, 'scripts', 'track.json')))
D = bpy.data.objects; sc = bpy.context.scene; RIG = {}; exec(bpy.data.texts['v3_rig.py'].as_string(), RIG)
EXT_B = PLAN['track']['extension_back']; track = RIG['Track'](); bvh = RIG['ground_bvh']()
FC = [e for e in PLAN['events'] if e['type'] == 'first_contact'][0]['seen'][0]['scene']          # first rendered frame in contact
LAST = sc.frame_end; MARGIN = 0.015
_rs = np.array([r[0] for r in TRJ['rail']]) + EXT_B; _rd = np.array([8.55 if (r[1] is None or r[1] < 8.2) else r[1] for r in TRJ['rail']])
body, glass = D['CCR_GT3_Body'], D['CCR_GT3_Glass']
PREFIX = 'Hasar • '


def rail_off(d): return np.interp(d, _rs, _rd, left=8.55, right=8.55)


def to_path(xy, d_guess):
    """(n,2) world points -> distance along the route curve and left offset (vectorised, window around d_guess)."""
    i0 = int(d_guess / 0.25); a, b = max(i0 - 60, 0), min(i0 + 60, len(track.S))
    X, Y, TH, S = track.X[a:b], track.Y[a:b], track.TH[a:b], track.S[a:b]
    out_d = np.empty(len(xy)); out_o = np.empty(len(xy))
    for k in range(0, len(xy), 20000):
        q = xy[k:k + 20000]; j = np.argmin((q[:, :1] - X[None]) ** 2 + (q[:, 1:2] - Y[None]) ** 2, axis=1)
        dx = q[:, 0] - X[j]; dy = q[:, 1] - Y[j]; out_d[k:k + 20000] = S[j] + dx * np.cos(TH[j]) + dy * np.sin(TH[j]); out_o[k:k + 20000] = -dx * np.sin(TH[j]) + dy * np.cos(TH[j])
    return out_d, out_o


def get_co(me):
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def clear_damage(ob):
    if ob.data.shape_keys:
        for kb in list(ob.data.shape_keys.key_blocks):
            if kb.name.startswith(PREFIX): ob.shape_key_remove(kb)
    for m in list(ob.modifiers):
        if m.name.startswith(PREFIX): ob.modifiers.remove(m)
    for vg in list(ob.vertex_groups):
        if vg.name.startswith(PREFIX): ob.vertex_groups.remove(vg)


for ob in (body, glass):
    clear_damage(ob)
    if ob.data.shape_keys is None: ob.shape_key_add(name='Basis', from_mix=False)
for o in [o for o in D if o.name.startswith('Parça • ')]:
    me = o.data; D.remove(o); bpy.data.meshes.remove(me)

# ------------------------------------------------------------------ 1. incremental crush keys
base = {ob.name: get_co(ob.data) for ob in (body, glass)}; cur = {k: v.copy() for k, v in base.items()}
keys = []           # (frame, {object name: displaced coords relative to basis})
report = dict(first_contact_scene_frame=FC, crush_keys=[])
chassis = D['CCR_Chassis']
for f in range(FC - 1, LAST + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    d_c, _ = track.project(chassis.matrix_world.translation.x, chassis.matrix_world.translation.y)
    need = False; planes = {}
    for ob in (body, glass):
        M = np.array(ob.matrix_world); V = cur[ob.name]; left = V[:, 1] > 0.15
        W = V[left] @ M[:3, :3].T + M[:3, 3]; dd, oo = to_path(W[:, :2], d_c); pen = oo - rail_off(dd)
        k = int(np.argmax(pen)); planes[ob.name] = (float(pen[k]), float(dd[k]), M)
    worst = max(planes.values(), key=lambda t: t[0])
    if worst[0] <= -MARGIN + 0.002: continue
    # tangent plane of the rail face at the deepest point
    d_star = worst[1]; th = track.heading(d_star); pw = np.array(track.pos(d_star, float(rail_off(d_star)))); n_w = np.array([-math.sin(th), math.cos(th), 0.0])
    rec = dict(frame=f, plan_frame=f - PLAN['plans'][2]['scene_start'] + 1 if f <= PLAN['plans'][2]['scene_end'] else None, penetration_before_m=round(worst[0], 4)); moved = {}
    for ob in (body, glass):
        M = planes[ob.name][2]; R = M[:3, :3]; n_b = R.T @ n_w; p_b = R.T @ (np.array([pw[0], pw[1], 0.0]) - M[:3, 3]); c = float(n_b @ p_b)
        V = cur[ob.name]; d = V @ n_b - c + MARGIN
        depth = float(max(d.max(), 0.0)); F = 0.42
        cut = d > 0; V[cut] -= d[cut, None] * n_b[None]
        if depth > 0.01:                                                    # the panel around the cut is dragged in with it
            zone = (~cut) & (d > -F); w = ((d[zone] + F) / F) ** 2.6
            V[zone] -= (0.55 * depth * w)[:, None] * n_b[None]
        moved[ob.name] = int(cut.sum())
    rec['verts_cut'] = moved; keys.append((f, {k: v.copy() for k, v in cur.items()})); report['crush_keys'].append(rec)

# crumple detail on the final shape: inward-only wrinkles and a lifted bonnet / wing edge, scaled by the local crush
final = keys[-1][1] if keys else cur
for name in final:
    disp = np.linalg.norm(final[name] - base[name], axis=1); V = base[name]
    if disp.max() <= 0: continue
    w = np.clip(disp / max(disp.max(), 1e-6), 0, 1); front = V[:, 0] > 0.3
    wr = np.abs(np.sin(31 * V[:, 1] + 17 * V[:, 2]) * np.sin(23 * V[:, 0] + 11 * V[:, 2]))
    final[name][:, 1] -= np.where(front, 0.030 * w * wr, 0.008 * w * wr)
    final[name][:, 0] -= np.where(front, 0.018 * w * wr, 0.0)
    final[name][:, 2] += np.where(front & (V[:, 2] > 0.58), 0.045 * w * np.exp(-((V[:, 2] - 0.74) / 0.14) ** 2), 0.0)

# write the keys: key i holds the shape reached at its frame; value 0 -> 1 at that frame, the previous one back to 0
frames_all = list(range(1, LAST + 1))
for ob in (body, glass):
    kbs = []
    for i, (f, shapes) in enumerate(keys):
        kb = ob.shape_key_add(name='%sezilme kare %03d' % (PREFIX, f), from_mix=False); kb.data.foreach_set('co', shapes[ob.name].ravel()); kb.slider_max = 1.0; kbs.append((f, kb))
    if not kbs: continue
    act, cb = RIG['new_action']('GT3 • Hasar • ezilme şekil anahtarları (%s)' % ('gövde' if ob is body else 'cam'), ob.data.shape_keys, 'KEY')
    for i, (f, kb) in enumerate(kbs):
        f_next = kbs[i + 1][0] if i + 1 < len(kbs) else None
        fr = [1, f - 1, f] + ([f_next - 1, f_next] if f_next else []); va = [0, 0, 1] + ([1, 0] if f_next else [])
        if f_next == f + 1: fr = [1, f - 1, f, f_next]; va = [0, 0, 1, 0]
        RIG['set_keys'](cb, 'key_blocks["%s"].value' % kb.name, 0, fr, va, 'CONSTANT')
    ob.data.update()

# ------------------------------------------------------------------ 1b. front-left wheel: the suspension folds in as far as the rail demands
root = D['01 • 911 GT3 • Sürüş']; ctl = {k[0][2:-2]: f_ for k, f_ in RIG['fcurve_map'](root).items()}
fcp = ctl['fl_push_in']
for kp in fcp.keyframe_points: kp.co[1] = 0.0
fcp.update(); RIG['rebake']('GT3', track, bvh)
need = 0.0; push = {}
for f in range(FC - 1, LAST + 1):
    sc.frame_set(f); bpy.context.view_layer.update(); worst = -9.0; ny = 1.0
    for nm in ('CCR_GT3_Wheel_FL', 'CCR_GT3_Caliper_FL'):
        ob = D[nm]; M = np.array(ob.matrix_world); W = get_co(ob.data) @ M[:3, :3].T + M[:3, 3]; W = W[W[:, 2] < 1.0]
        d_c, _ = track.project(float(W[:, 0].mean()), float(W[:, 1].mean())); dd, oo = to_path(W[:, :2], d_c); pen = oo - rail_off(dd); k = int(np.argmax(pen))
        if pen[k] > worst:
            worst = float(pen[k]); th = track.heading(float(dd[k])); cyaw = chassis.matrix_world.to_euler().z; ny = max(math.cos(cyaw - th), 0.5)
    if worst > -MARGIN: need = max(need, (worst + MARGIN + 0.005) / ny)
    push[f] = need
for kp in fcp.keyframe_points: kp.co[1] = push.get(int(kp.co[0]), 0.0 if kp.co[0] < FC else need)
fcp.update(); RIG['rebake']('GT3', track, bvh); report['wheel_fl_push_in_m'] = {str(f): round(v, 3) for f, v in push.items() if f <= FC + 12}

# ------------------------------------------------------------------ 2. detached parts
PIECES = [   # name, source, box in car coordinates (x0, x1, y0, y1, z0, z1), frames after contact, speed factor, eject away from rail / up [m/s], ground friction
    ('Parça • ön tampon sol köşe', body, (1.74, 2.32, 0.50, 1.02, 0.26, 0.56), 0, 0.97, 2.4, 3.2, 0.62),
    ('Parça • splitter sol uç', body, (1.55, 2.32, 0.42, 1.02, 0.04, 0.26), 0, 0.93, 0.7, 0.9, 0.66),
    ('Parça • sol far camı 1', glass, (1.45, 1.80, 0.55, 0.80, 0.52, 0.82), 0, 1.00, 3.4, 4.2, 0.78),
    ('Parça • sol far camı 2', glass, (1.45, 1.80, 0.80, 1.00, 0.52, 0.82), 0, 0.96, 1.5, 4.6, 0.74),
    # the wheel-arch lip hangs on and drops beside the rail once the car has come off it
    ('Parça • sol çamurluk davlumbaz parçası', body, (1.30, 1.74, 0.84, 1.03, 0.30, 0.74), 13, 0.92, -3.4, 0.3, 0.62),
]
random.seed(911); sc.frame_set(FC); bpy.context.view_layer.update()
col = bpy.data.collections.get('Kaza • kopan parçalar') or bpy.data.collections.new('Kaza • kopan parçalar')
if col.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(col)
# car velocity just before the hit (from the baked chassis)
fcm = RIG['fcurve_map'](chassis)
def car_vel(f): return (fcm[('location', 0)].evaluate(f) - fcm[('location', 0)].evaluate(f - 1)) * 24, (fcm[('location', 1)].evaluate(f) - fcm[('location', 1)].evaluate(f - 1)) * 24
d_hit, _ = track.project(chassis.matrix_world.translation.x, chassis.matrix_world.translation.y); th_r = track.heading(d_hit); n_w = Vector((-math.sin(th_r), math.cos(th_r), 0)); t_w = Vector((math.cos(th_r), math.sin(th_r), 0))
report['pieces'] = []; masks = []
for name, src, box, late, kf, ej_n, ej_up, mu in PIECES:
    me = src.data; V = base[src.name]; FD = FC + late
    sc.frame_set(FD); bpy.context.view_layer.update(); vx, vy = car_vel(FD - 1 if late == 0 else FD)
    inside = (V[:, 0] >= box[0]) & (V[:, 0] <= box[1]) & (V[:, 1] >= box[2]) & (V[:, 1] <= box[3]) & (V[:, 2] >= box[4]) & (V[:, 2] <= box[5])
    polys = [p for p in me.polygons if all(inside[i] for i in p.vertices)]
    if len(polys) < 6: report['pieces'].append(dict(name=name, skipped=len(polys))); continue
    used = sorted({i for p in polys for i in p.vertices}); remap = {v: k for k, v in enumerate(used)}; cen = V[used].mean(axis=0)
    pm = bpy.data.meshes.new(name); pm.from_pydata([tuple(V[i] - cen) for i in used], [], [tuple(remap[i] for i in p.vertices) for p in polys])
    for s in src.material_slots: pm.materials.append(s.material)
    for k, p in enumerate(polys): pm.polygons[k].material_index = p.material_index
    pm.update(); po = bpy.data.objects.new(name, pm); col.objects.link(po); po.rotation_mode = 'QUATERNION'
    sol = po.modifiers.new('kalınlık', 'SOLIDIFY'); sol.thickness = 0.006; sol.offset = 0
    vg = src.vertex_groups.new(name=PREFIX + name[8:]); vg.add(used, 1.0, 'REPLACE')
    m = src.modifiers.new(PREFIX + 'boşluk • ' + name[8:], 'MASK'); m.vertex_group = vg.name; m.invert_vertex_group = True; masks.append((src, m.name, FD))
    # ---- flight: starts on the car at the contact frame, then free
    M0 = src.matrix_world @ Matrix.Translation(Vector(cen)); pos = M0.translation.copy(); q = M0.to_quaternion()
    ext = np.ptp(V[used] - cen, axis=0); reach = float(np.sort(ext)[-1]) / 2 + 0.04          # half the longest side: the part never pokes through the rail while it tumbles
    dd, oo = to_path(np.array([[pos.x, pos.y]]), d_hit); over = float(oo[0]) - (float(rail_off(dd[0])) - reach)
    if over > 0:                                                    # it starts where the crushed corner is: on the track side of the rail face
        th2 = track.heading(float(dd[0])); pos -= Vector((-math.sin(th2), math.cos(th2), 0)) * over
    cv = Vector((vx, vy, 0))                                          # a part that comes off keeps the car's speed along the rail; across it, it rebounds from the rail
    vel = t_w * cv.dot(t_w) * kf - n_w * ej_n * random.uniform(0.85, 1.15) + Vector((0, 0, ej_up * random.uniform(0.85, 1.15)))
    thin = int(np.argmin(ext)); half = max(float(ext[thin]) / 2, 0.012) + 0.004
    omega = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.6, 0.6))).normalized() * random.uniform(7, 16)
    fr, loc, rot = [], [], []; sub = 10; dt = 1.0 / (24 * sub); resting = False; axis_thin = Vector([1.0 if i == thin else 0.0 for i in range(3)])
    for f in range(FD, LAST + 1):
        fr.append(f); loc.append(pos.copy()); rot.append(q.copy())
        for _ in range(sub):
            if resting: break
            vel.z -= 9.81 * dt; pos += vel * dt
            gz = RIG['ground_z'](bvh, pos.x, pos.y) + half
            dd, oo = to_path(np.array([[pos.x, pos.y]]), d_hit); face = float(rail_off(dd[0])) - reach
            if oo[0] > face:                                              # keep it on the track side of the rail
                th2 = track.heading(float(dd[0])); n2 = Vector((-math.sin(th2), math.cos(th2), 0)); pos -= n2 * (oo[0] - face); vn = vel.dot(n2)
                if vn > 0: vel -= n2 * vn * 1.3
            if pos.z <= gz:
                pos.z = gz
                if vel.z < -0.6: vel.z = -vel.z * 0.28; vel.x *= 0.82; vel.y *= 0.82; omega *= 0.6
                else:
                    vel.z = 0.0; sp = math.hypot(vel.x, vel.y)
                    if sp > 0.25: k = max(sp - mu * 9.81 * dt, 0.0) / sp; vel.x *= k; vel.y *= k
                    else: vel = Vector((0, 0, 0)); omega = Vector((0, 0, 0)); resting = True
                    omega *= max(1 - 6.0 * dt, 0.0)
                    up = q @ axis_thin; flat = up.rotation_difference(Vector((0, 0, 1 if up.z >= 0 else -1))); q = Quaternion().slerp(flat, min(8.0 * dt, 1.0)) @ q      # settles flat
            if omega.length > 1e-4: q = Quaternion(omega.normalized(), omega.length * dt) @ q
            q.normalize()
    for k in range(1, len(rot)):
        if rot[k].dot(rot[k - 1]) < 0: rot[k].negate()
    act, cb = RIG['new_action']('%s • uçuş ve duruş' % name, po)
    for i in range(3): RIG['set_keys'](cb, 'location', i, fr, [p[i] for p in loc])
    for i in range(4): RIG['set_keys'](cb, 'rotation_quaternion', i, fr, [r[i] for r in rot])
    for path in ('hide_viewport', 'hide_render'): RIG['set_keys'](cb, path, 0, [1, FD - 1, FD], [1, 1, 0], 'CONSTANT')
    d_end, o_end = to_path(np.array([[loc[-1].x, loc[-1].y]]), d_hit)
    clear = 9.0                                                       # distance of the piece centre to the car's box, after the first 3 frames
    for k, f in enumerate(fr):
        if f < FD + 5: continue
        cx, cy, cyaw = (fcm[('location', 0)].evaluate(f), fcm[('location', 1)].evaluate(f), fcm[('rotation_euler', 2)].evaluate(f)); dx, dy = loc[k].x - cx, loc[k].y - cy
        lx = dx * math.cos(cyaw) + dy * math.sin(cyaw); ly = -dx * math.sin(cyaw) + dy * math.cos(cyaw); clear = min(clear, math.hypot(max(abs(lx) - 2.35, 0), max(abs(ly) - 1.0, 0)))
    report['pieces'].append(dict(name=name, faces=len(polys), verts=len(used), start=[round(c_, 2) for c_ in loc[0]], rest=[round(c_, 2) for c_ in loc[-1]], rest_route_m=round(float(d_end[0] - EXT_B), 1), rest_offset=round(float(o_end[0]), 2),
                                 travel_m=round((loc[-1] - loc[0]).length, 1), resting=resting, detach_frame=FD, min_clearance_to_car_m=round(clear, 2)))
for src in (body, glass):
    mine = [(n, fd) for (o, n, fd) in masks if o is src]
    if not mine: continue
    act, cb = RIG['new_action']('GT3 • Hasar • parçaların kopma anı (%s)' % ('gövde' if src is body else 'cam'), src)
    for n, fd in mine:
        for path in ('show_viewport', 'show_render'): RIG['set_keys'](cb, 'modifiers["%s"].%s' % (n, path), 0, [1, fd - 1, fd], [0, 0, 1], 'CONSTANT')

# ------------------------------------------------------------------ 3. guardrail gives at the hit
pit = D['Pit garajları, tribünler, bariyerler ve köprü']; pmats = [s.material.name for s in pit.material_slots]; ci = pmats.index('Çelik')
if pit.data.shape_keys: pit.shape_key_clear()
if not pit.get('v3_board_relocated'):
    # The distance board at route 162 m stands on the gravel exactly where the car slides along the rail (and right behind the
    # impact in the plan 3 frame). Its two mesh islands (post + panel) go behind the rail, 53 m further down the route.
    # The trackside mesh is first restored from the source .blend, then only whole connected islands are moved.
    SRC = r"<SOURCE_PACK>\blender\Porsche_911_DoubleJump_v2.blend"
    old = pit.data; name = old.name
    with bpy.data.libraries.load(SRC, link=False) as (src_d, dst_d): dst_d.meshes = [m for m in src_d.meshes if m == name]
    fresh = dst_d.meshes[0]; old.name = name + ' (eski)'; fresh.name = name; pit.data = fresh
    if old.users == 0: bpy.data.meshes.remove(old)
    for i_m, m_ in enumerate(fresh.materials):                     # the append brings copies of the materials (.001): use the scene's own
        base_n = m_.name[:-4] if (len(m_.name) > 4 and m_.name[-4] == '.' and m_.name[-3:].isdigit()) else m_.name
        if base_n != m_.name and base_n in bpy.data.materials: fresh.materials[i_m] = bpy.data.materials[base_n]
    for m_ in list(bpy.data.materials):
        if m_.users == 0 and len(m_.name) > 4 and m_.name[-4] == '.' and m_.name[-3:].isdigit(): bpy.data.materials.remove(m_)
    bm = bmesh.new(); bm.from_mesh(pit.data); bm.verts.ensure_lookup_table(); seen = set(); moved = 0
    x0, y0 = track.pos(162.0 + EXT_B, 7.23); x1, y1 = track.pos(215.0 + EXT_B, 9.58)
    for v0 in bm.verts:
        if v0.index in seen: continue
        stack = [v0]; seen.add(v0.index); isl = [v0]
        while stack:
            u = stack.pop()
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in seen: seen.add(w.index); stack.append(w); isl.append(w)
        xs = [v.co.x for v in isl]; ys = [v.co.y for v in isl]; zs = [v.co.z for v in isl]
        if len(isl) > 16 or max(zs) > 2.0 or max(xs) - min(xs) > 2.0: continue
        dc, oc = track.project((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        if abs(dc - (162.0 + EXT_B)) < 1.2 and 6.2 < oc < 8.2:
            for v in isl: v.co.x += x1 - x0; v.co.y += y1 - y0
            moved += len(isl)
    bm.to_mesh(pit.data); bm.free(); pit.data.update(); pit['v3_board_relocated'] = moved
    for k in ('v3_board_moved', 'v3_board_moved2'):
        if k in pit: del pit[k]
    bvh = RIG['ground_bvh']()
pit.shape_key_add(name='Basis', from_mix=False)
PV = get_co(pit.data); steel = np.zeros(len(PV), bool)
for p in pit.data.polygons:
    if p.material_index == ci: steel[list(p.vertices)] = True
dd, oo = to_path(PV[:, :2], d_hit); hit_d = [e for e in PLAN['events'] if e['type'] == 'first_contact'][0]['s'] + EXT_B
near = steel & (np.abs(dd - hit_d) < 5.0) & (oo > 8.3) & (oo < 9.1) & (PV[:, 2] < 1.3)
kb = pit.shape_key_add(name=PREFIX + 'bariyer darbe esnemesi', from_mix=False); NV = PV.copy()
push = 0.10 * np.exp(-((dd[near] - hit_d - 0.6) / 2.4) ** 2) * np.clip(PV[near, 2] / 0.8, 0.25, 1.0)        # the top of the post moves most
NV[near, 0] += push * n_w.x; NV[near, 1] += push * n_w.y; kb.data.foreach_set('co', NV.ravel())
act, cb = RIG['new_action']('Bariyer • darbe esnemesi', pit.data.shape_keys, 'KEY'); RIG['set_keys'](cb, 'key_blocks["%s"].value' % kb.name, 0, [1, FC - 1, FC, FC + 1, FC + 4], [0, 0, 0.85, 1.0, 0.8], 'LINEAR')
report['rail_dent'] = dict(verts=int(near.sum()), max_push_m=round(float(push.max()) if near.any() else 0.0, 3))
sc.frame_set(FC); json.dump(report, open(os.path.join(ROOT, 'logs', 'stage_B_report.json'), 'w'), indent=1)
result = report
