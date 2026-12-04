"""Porsche Yaris Kaza v3 - drive rig baker (also stored inside the .blend as text 'v3_rig.py').

EDITABLE INPUTS (Action Editor / Graph Editor)
  '<car> • Kontrol • ...' on the root empty ('01 • 911 GT3 • Sürüş', '02 • 992 GT3 R • Sürüş'), custom properties:
      distance [m along 'PATH • Test pisti'], side_offset [m, left +], drift [deg, + = nose right of travel],
      steering [deg road wheel, left +], brake_pressure, throttle, rear_burnout (rear wheel over-spin ratio),
      fl_drag (0..1 front-left wheel dragging), fl_push_in [m, front-left hub pushed into the arch by the rail], body_roll / body_pitch [deg, + right side down / + nose down],
      body_height [m], wheel_damage (0..1 front-left suspension damage), free_motion (0 = spline, 1 = free body)
  'GT3 • Kaza • serbest hareket' on the empty 'GT3 • Kaza • serbest gövde': world X, Y and yaw of the silver GT3
      while free_motion = 1 (slide, impact, coming to rest).
DERIVED (rewritten by rebake): chassis, four hubs (suspension height on the visible track mesh, Ackermann steering),
  four wheel spins (rolling distance / radius; calipers stay on the hubs), body roll / pitch / heave, camera nodes,
  brake light and brake disc material colours.

After editing the inputs run in Blender's Python console or Text Editor:
    import bpy; exec(bpy.data.texts['v3_rig.py'].as_string()); rebake_all()
"""
import bpy, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

D = bpy.data.objects
CARS = {
    'GT3': dict(root='01 • 911 GT3 • Sürüş', sfx='', tail='GT3_Tail', disc=None, free='GT3 • Kaza • serbest gövde'),
    'GT3R': dict(root='02 • 992 GT3 R • Sürüş', sfx='.001', tail='GT3R_Tail', disc='GT3R_Disc', free=None),
}
WHEELS = ('FL', 'FR', 'RL', 'RR'); TR = dict(FL='ön sol', FR='ön sağ', RL='arka sol', RR='arka sağ')
PATH_OBJ = 'PATH • Test pisti'
GROUND_OBJS = ('Asfalt, start çizgisi ve kerbler', 'Pist uzatması • düzlükler (v3)')
CONTROL_PROPS = ('distance', 'side_offset', 'drift', 'steering', 'brake_pressure', 'throttle', 'rear_burnout', 'fl_drag', 'fl_push_in', 'body_roll', 'body_pitch', 'body_height',
                 'wheel_damage', 'free_motion', 'speed_kmh', 'lateral_g', 'longitudinal_g')


# ------------------------------------------------------------------ animation helpers (Blender 5.x layered actions)
def new_action(name, idblock, id_type='OBJECT'):
    old = bpy.data.actions.get(name)
    if old is not None: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name); slot = act.slots.new(id_type=id_type, name=idblock.name)
    strip = act.layers.new('Katman').strips.new(type='KEYFRAME'); cb = strip.channelbag(slot, ensure=True)
    if idblock.animation_data is None: idblock.animation_data_create()
    idblock.animation_data.action = act; idblock.animation_data.action_slot = slot
    return act, cb


def set_keys(cb, path, index, frames, values, interp='LINEAR', vector_at=()):
    fc = cb.fcurves.new(path, index=index); n = len(frames); fc.keyframe_points.add(n)
    co = np.empty(2 * n); co[0::2] = frames; co[1::2] = values; fc.keyframe_points.foreach_set('co', co)
    for kp in fc.keyframe_points:
        kp.interpolation = interp
        if kp.co[0] in vector_at: kp.handle_left_type = kp.handle_right_type = 'VECTOR'
    fc.update(); return fc


def channelbag(idblock):
    ad = idblock.animation_data
    if ad is None or ad.action is None: return None
    for layer in ad.action.layers:
        for strip in layer.strips:
            cb = strip.channelbag(ad.action_slot)
            if cb is not None: return cb
    return None


def fcurve_map(idblock):
    cb = channelbag(idblock)
    return {} if cb is None else {(f.data_path, f.array_index): f for f in cb.fcurves}


# ------------------------------------------------------------------ track
class Track:
    """Centre line sampled every 0.25 m of arc length. distance 0 = start of the curve object (incl. the v3 back extension)."""
    def __init__(self):
        sp = D[PATH_OBJ].data.splines[0]; bp = sp.bezier_points; dense = []
        for i in range(len(bp) - 1):
            a, b = bp[i], bp[i + 1]
            for k in range(400):
                t = k / 400.0; u = 1 - t
                p = u ** 3 * a.co + 3 * u * u * t * a.handle_right + 3 * u * t * t * b.handle_left + t ** 3 * b.co; dense.append((p.x, p.y))
        dense.append((bp[-1].co.x, bp[-1].co.y)); dn = np.array(dense)
        cum = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(dn[:, 0]), np.diff(dn[:, 1])))])
        self.S = np.arange(0.0, cum[-1], 0.25); self.X = np.interp(self.S, cum, dn[:, 0]); self.Y = np.interp(self.S, cum, dn[:, 1])
        th = np.unwrap(np.arctan2(np.gradient(self.Y), np.gradient(self.X)))
        self.TH = np.convolve(np.pad(th, 8, mode='edge'), np.ones(17) / 17, mode='valid')          # 4 m running mean, same as the planner
        self.length = float(cum[-1])

    def pos(self, d, off):
        x = np.interp(d, self.S, self.X); y = np.interp(d, self.S, self.Y); th = np.interp(d, self.S, self.TH)
        return float(x - math.sin(th) * off), float(y + math.cos(th) * off)

    def heading(self, d): return float(np.interp(d, self.S, self.TH))

    def project(self, x, y):
        i = int(np.argmin((self.X - x) ** 2 + (self.Y - y) ** 2)); th = self.TH[i]; dx, dy = x - self.X[i], y - self.Y[i]
        return float(self.S[i] + dx * math.cos(th) + dy * math.sin(th)), float(-dx * math.sin(th) + dy * math.cos(th))


def ground_bvh():
    verts, polys = [], []
    dg = bpy.context.evaluated_depsgraph_get()
    for name in GROUND_OBJS:
        ob = D.get(name)
        if ob is None: continue
        me = ob.evaluated_get(dg).to_mesh(); mw = ob.matrix_world; base = len(verts)
        verts += [mw @ v.co for v in me.vertices]; polys += [[base + i for i in p.vertices] for p in me.polygons]
        ob.evaluated_get(dg).to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def ground_z(bvh, x, y, default=-0.14):
    hit = bvh.ray_cast(Vector((x, y, 5.0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else default


def scene_plans():
    return json.loads(bpy.context.scene['v3_plans'])          # [[first, last], ...] scene frames of the four plans


# ------------------------------------------------------------------ the baker
def rebake(key, track=None, bvh=None):
    c = CARS[key]; sfx = c['sfx']; root = D[c['root']]; sc = bpy.context.scene; fps = sc.render.fps
    track = track or Track(); bvh = bvh or ground_bvh()
    ctl = {k[0][2:-2]: f for k, f in fcurve_map(root).items()}
    free = fcurve_map(D[c['free']]) if c['free'] else {}
    hubs = {w: D['CCR_Hub_%s%s' % (w, sfx)] for w in WHEELS}; rest = {w: tuple(hubs[w]['rest']) for w in WHEELS}; rad = {w: hubs[w]['radius'] for w in WHEELS}
    L = rest['FL'][0] - rest['RL'][0]; tw_f = rest['FL'][1]; tw_r = rest['RL'][1]

    def val(name, f, default=0.0):
        return ctl[name].evaluate(f) if name in ctl else default

    def is_free(f): return key == 'GT3' and val('free_motion', math.floor(f + 0.5)) > 0.5

    def xy(f, spline=False):
        if is_free(f) and not spline: return free[('location', 0)].evaluate(f), free[('location', 1)].evaluate(f)
        return track.pos(val('distance', f), val('side_offset', f))

    rows = []
    for a, b in scene_plans():
        prev_yaw = None; spin = {w: 0.0 for w in WHEELS}; heat = 0.0; plan_rows = []
        for f in range(a, b + 1):
            x, y = xy(f)
            if is_free(f): yaw = free[('rotation_euler', 2)].evaluate(f)
            else:
                f0, f1 = max(a, f - 0.5), min(b, f + 0.5)                     # distance / side_offset stay keyed (projected) through the free frames: continuous at the hand-off
                (x0, y0), (x1, y1) = xy(f0, True), xy(f1, True)
                yaw = math.atan2(y1 - y0, x1 - x0) - math.radians(val('drift', f))
            if prev_yaw is not None:
                while yaw - prev_yaw > math.pi: yaw -= 2 * math.pi
                while yaw - prev_yaw < -math.pi: yaw += 2 * math.pi
            prev_yaw = yaw; plan_rows.append([f, x, y, yaw])
        n = len(plan_rows)
        for i, (f, x, y, yaw) in enumerate(plan_rows):
            j0, j1 = (i - 1, i) if i > 0 else (0, 1)                          # backward difference, forward on the first frame of a plan
            dx, dy = plan_rows[j1][1] - plan_rows[j0][1], plan_rows[j1][2] - plan_rows[j0][2]
            u = (dx * math.cos(yaw) + dy * math.sin(yaw)) * fps; r = (plan_rows[j1][3] - plan_rows[j0][3]) * fps
            cy, sy = math.cos(yaw), math.sin(yaw); dmg = val('wheel_damage', f); steer = math.radians(val('steering', f))
            # Ackermann: inner wheel turns more
            if abs(steer) > 1e-4:
                R = L / math.tan(steer); st = {'FL': math.atan(L / (R - tw_f)), 'FR': math.atan(L / (R + tw_f))}
            else: st = {'FL': steer, 'FR': steer}
            hub = {}; gz = {}
            for w in WHEELS:
                rx, ry = rest[w][0], rest[w][1]
                if w == 'FL': rx -= 0.075 * dmg; ry -= val('fl_push_in', f)        # pushed back by the impact and into the arch by the rail
                wx = x + cy * rx - sy * ry; wy = y + sy * rx + cy * ry; gz[w] = ground_z(bvh, wx, wy); hub[w] = (wx, wy)
            zf = 0.5 * (gz['FL'] + gz['FR']); zr = 0.5 * (gz['RL'] + gz['RR']); zl = 0.5 * (gz['FL'] + gz['RL']); zrt = 0.5 * (gz['FR'] + gz['RR'])
            pitch_g = -math.atan2(zf - zr, L); roll_g = math.atan2(zl - zrt, tw_f + tw_r); zc = 0.25 * sum(gz.values())
            row = dict(f=f, chassis=(x, y, zc, roll_g, pitch_g, yaw), hub={}, spin={})
            for w in WHEELS:
                speed = u - r * rest[w][1]
                if w in ('RL', 'RR'): speed *= 1.0 + val('rear_burnout', f)
                if w == 'FL': speed *= 1.0 - val('fl_drag', f)
                if i > 0: spin[w] += speed / rad[w] / fps
                toe = st.get(w, 0.0) - (math.radians(9.0) * dmg if w == 'FL' else 0.0); camber = math.radians(5.5) * dmg if w == 'FL' else 0.0
                row['hub'][w] = (hub[w][0], hub[w][1], gz[w] + rad[w] - (0.02 * dmg if w == 'FL' else 0.0), roll_g + camber, pitch_g, yaw + toe); row['spin'][w] = spin[w]
            row['body'] = (val('body_height', f), math.radians(val('body_roll', f)), math.radians(val('body_pitch', f)))
            br = val('brake_pressure', f); heat = heat * 0.965 + br * 0.055
            row['tail'] = 0.125 + 0.69 * min(br * 1.8, 1.0) ** 0.8; row['disc'] = min(0.19 + 0.5 * heat, 0.62)
            rows.append(row)
    frames = [r['f'] for r in rows]; pre = 'GT3R' if key == 'GT3R' else 'GT3'

    def bake(obj, name, cols, loc=(0, 1, 2), rot=(3, 4, 5)):
        obj.rotation_mode = 'XYZ'; act, cb = new_action(name, obj)
        for i, ci in enumerate(loc):
            if ci is not None: set_keys(cb, 'location', i, frames, [c_[ci] for c_ in cols])
        for i, ci in enumerate(rot):
            if ci is not None: set_keys(cb, 'rotation_euler', i, frames, [c_[ci] for c_ in cols])

    bake(D['CCR_Chassis' + sfx], '%s • bake • şasi (konum, yön, zemin eğimi)' % pre, [r['chassis'] for r in rows])
    for w in WHEELS:
        bake(hubs[w], '%s • bake • poyra %s (süspansiyon + direksiyon)' % (pre, TR[w]), [r['hub'][w] for r in rows])
        sp = D['CCR_Spin_%s%s' % (w, sfx)]; sp.rotation_mode = 'XYZ'; sp.location = (0, 0, 0); sp.rotation_euler = (0, 0, 0)
        act, cb = new_action('%s • bake • teker dönüşü %s' % (pre, TR[w]), sp); set_keys(cb, 'rotation_euler', 1, frames, [r['spin'][w] for r in rows])
    bm = D['CCR_BodyMotion' + sfx]; bm.rotation_mode = 'XYZ'; bm.location = (0, 0, 0); bm.rotation_euler = (0, 0, 0)
    act, cb = new_action('%s • bake • gövde (yatış, dalış, sekme)' % pre, bm)
    set_keys(cb, 'location', 2, frames, [r['body'][0] for r in rows]); set_keys(cb, 'rotation_euler', 0, frames, [r['body'][1] for r in rows]); set_keys(cb, 'rotation_euler', 1, frames, [r['body'][2] for r in rows])
    bake(D['CCR_camera_follow' + sfx], '%s • bake • kamera takip düğümü (konum + yön)' % pre, [r['chassis'] for r in rows], rot=(None, None, 5))
    bake(D['CCR_camera_stable' + sfx], '%s • bake • kamera sabit düğümü (yalnız konum)' % pre, [r['chassis'] for r in rows], rot=(None, None, None))
    for o in (D['CCR_camera_follow' + sfx], D['CCR_camera_stable' + sfx]): o.rotation_euler[0] = o.rotation_euler[1] = 0.0
    D['CCR_camera_stable' + sfx].rotation_euler[2] = 0.0
    mat = bpy.data.materials[c['tail']]; act, cb = new_action('%s • fren lambası (fren basıncından)' % pre, mat, 'MATERIAL')
    for i in range(3): set_keys(cb, 'diffuse_color', i, frames, [r['tail'] for r in rows])
    if c['disc']:
        mat = bpy.data.materials[c['disc']]; act, cb = new_action('%s • fren diski ısısı' % pre, mat, 'MATERIAL')
        for i in range(3): set_keys(cb, 'diffuse_color', i, frames, [r['disc'] for r in rows])
    root['last_bake'] = '%d:%d @ %d fps (v3_rig)' % (frames[0], frames[-1], fps)
    return rows


def rebake_all():
    track = Track(); bvh = ground_bvh(); out = {k: rebake(k, track, bvh) for k in CARS}
    bpy.context.scene.frame_set(bpy.context.scene.frame_current); return out
