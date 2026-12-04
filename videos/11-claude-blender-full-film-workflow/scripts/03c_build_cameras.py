"""Blender stage C: the four plan cameras, timeline markers and clay render settings (run after 03a, 03b).
  01 low trackside pan on the straight (right side, kerb in the foreground, guardrail posts behind the cars)
  02 low chase camera fixed to the GT3 R follow node (braking zone)
  03 exterior front three-quarter crash camera on the left kerb, 39.5 m beyond the impact point, one unbroken take, slow zoom out
  04 high rear three-quarter camera behind the rail: damaged GT3 slowing along the rail, GT3 R driving away
All cameras: no depth of field. Scene: Workbench, 1280x720, 24 fps, 8 AA samples, neutral studio light, H.264.
usage (Blender): exec(compile(open(<this file>, encoding='utf-8').read(), '03c', 'exec'))"""
import bpy, json, math, os
import numpy as np
from mathutils import Vector

ROOT = r"<PROJECT>"
PLAN = json.load(open(os.path.join(ROOT, 'scripts', 'drive_plan.json')))
D = bpy.data.objects; sc = bpy.context.scene; RIG = {}; exec(bpy.data.texts['v3_rig.py'].as_string(), RIG)
EXT_B = PLAN['track']['extension_back']; track = RIG['Track'](); bvh = RIG['ground_bvh']()
plans = [(p['scene_start'], p['scene_end']) for p in PLAN['plans']]
fa = RIG['fcurve_map'](D['CCR_Chassis']); fb = RIG['fcurve_map'](D['CCR_Chassis.001'])


def car(fm, f): return Vector((fm[('location', 0)].evaluate(f), fm[('location', 1)].evaluate(f), fm[('location', 2)].evaluate(f)))
def yaw(fm, f): return fm[('rotation_euler', 2)].evaluate(f)
def route(v): return track.project(v.x, v.y)
def at(d, off, z): x, y = track.pos(d, off); return Vector((x, y, RIG['ground_z'](bvh, x, y) + z))
def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def keyed(pts, f): return float(np.interp(f, [p[0] for p in pts], [p[1] for p in pts]))


def smooth(vs, sigma):
    a = np.array([list(v) for v in vs]); n = len(a); out = np.empty_like(a); k = np.arange(n)
    for i in range(n):
        w = np.exp(-0.5 * ((k - i) / sigma) ** 2); out[i] = (a * w[:, None]).sum(0) / w.sum()
    return [Vector(o) for o in out]


OLD = {'01': '01 • Start düzlüğü', '02': '03 • GT3 R takip kamerası', '03': '02 • Viraja giriş', '04': '04 • Viraj çıkışı ve geçiş'}
NEW = {'01': '01 • Pist kenarı alçak pan (düzlük)', '02': '02 • GT3 R alçak takip (fren bölgesi)', '03': '03 • Dış ön-çapraz kaza kamerası', '04': '04 • Kaza sonrası yüksek arka çapraz'}
cams = {}
for k in OLD:
    o = D.get(NEW[k]) or D.get(OLD[k]); o.name = '__tmp_' + k; cams[k] = o
for k, o in cams.items():
    o.name = NEW[k]; o.data.name = NEW[k]; o.animation_data_clear(); o.data.animation_data_clear(); o.rotation_mode = 'QUATERNION'
    o.data.dof.use_dof = False; o.data.clip_start = 0.05; o.data.clip_end = 1500; o.data.sensor_width = 36; o.data.sensor_fit = 'HORIZONTAL'; o.data.type = 'PERSP'
    for c in list(o.constraints): o.constraints.remove(c)


def bake_look(cam, frames, pos, targets, name):
    qs = [(t - pos).to_track_quat('-Z', 'Y') for t in targets]
    for i in range(1, len(qs)):
        if qs[i].dot(qs[i - 1]) < 0: qs[i].negate()
    cam.parent = None; cam.location = pos; act, cb = RIG['new_action'](name, cam)
    for i in range(4): RIG['set_keys'](cb, 'rotation_quaternion', i, frames, [q[i] for q in qs])
    cam.rotation_quaternion = qs[0]


info = {}
# ---------------------------------------------------------------- 01 low trackside pan
a, b = plans[0]; fr = list(range(a, b + 1)); c1 = cams['01']; c1.data.lens = 40
pos = at(PLAN['track']['p1_cam_s'] + EXT_B, -6.9, 0.30)
lead = [(a, 12.5), (a + 8, 5.0), (a + 13, 1.2), (a + 19, -3.0), (a + 27, -5.2), (b, -4.6)]      # metres ahead (+) of the silver GT3 the camera aims at
tg = []
for f in fr:
    p = car(fa, f); y = yaw(fa, f); l = keyed(lead, f); tg.append(Vector((p.x + math.cos(y) * l, p.y + math.sin(y) * l, p.z + 0.55)))
tg = smooth(tg, 1.0); bake_look(c1, fr, pos, tg, '01 • kamera • pan (GT3 takibi)')
# broadcast style: wide for the pass, then zooming in on the two cars as they run down to the braking zone
zoom = [(a, 40.0), (a + 17, 40.0), (a + 30, 62.0), (b, 100.0)]
ln1 = [keyed(zoom, f) for f in fr]; ln1 = [float(v) for v in np.convolve(np.pad(ln1, 3, mode='edge'), np.ones(7) / 7, mode='valid')]
act, cb = RIG['new_action']('01 • kamera • zoom (odak uzaklığı)', c1.data, 'CAMERA'); RIG['set_keys'](cb, 'lens', 0, fr, ln1)
info['01'] = dict(pos=[round(v, 2) for v in pos], lens=[40, round(ln1[-1], 1)], height_above_ground=0.30, pass_distance_m=round(min((car(fa, f) - pos).length for f in fr), 2))

# ---------------------------------------------------------------- 02 low chase camera on the GT3 R
c2 = cams['02']; c2.data.lens = 30; node = D['CCR_camera_follow.001']; c2.parent = node; c2.matrix_parent_inverse.identity()
lp = Vector((-6.3, 1.5, 0.62)); lt = Vector((14.0, 2.3, 0.85))
c2.location = lp; c2.rotation_quaternion = (lt - lp).to_track_quat('-Z', 'Y')
info['02'] = dict(parent=node.name, local_pos=list(lp), local_target=list(lt), lens=30)

# ---------------------------------------------------------------- 03 exterior front three-quarter crash camera
a, b = plans[2]; fr = list(range(a, b + 1)); c3 = cams['03']
ev = [e for e in PLAN['events'] if e['type'] == 'first_contact'][0]; FC = ev['seen'][0]['scene']
pos = at(ev['s'] + EXT_B + 39.5, 5.3, 2.4)        # on the left kerb: the chord to the impact point stays on the track side of the curving rail
tg = []
for f in fr:
    w = 0.25 * (1 - ease((f - (a + 18)) / 14.0)); pa, pb = car(fa, f), car(fb, f); t = pa * (1 - w) + pb * w; t.z = 0.6; tg.append(t)
tg = smooth(tg, 1.6)
width = [(a, 23.0), (FC - 12, 16.0), (FC, 12.5), (FC + 10, 11.0), (b, 9.0)]        # metres of scene across the frame at the car
ln = [float(np.clip(36.0 * (t - pos).length / keyed(width, f), 45, 135)) for f, t in zip(fr, tg)]
ln = [float(v) for v in np.convolve(np.pad(ln, 3, mode='edge'), np.ones(7) / 7, mode='valid')]
bake_look(c3, fr, pos, tg, '03 • kamera • pan (GT3 takibi)')
act, cb = RIG['new_action']('03 • kamera • zoom (odak uzaklığı)', c3.data, 'CAMERA'); RIG['set_keys'](cb, 'lens', 0, fr, ln); c3.data.lens = ln[0]
info['03'] = dict(pos=[round(v, 2) for v in pos], lens=[round(ln[0], 1), round(ln[FC - a], 1), round(ln[-1], 1)], dist=[round((car(fa, a) - pos).length, 1), round((car(fa, FC) - pos).length, 1), round((car(fa, b) - pos).length, 1)])

# ---------------------------------------------------------------- 04 high rear three-quarter, behind the rail
a, b = plans[3]; fr = list(range(a, b + 1)); c4 = cams['04']; c4.data.lens = 35
d0, o0 = route(car(fa, a)); d1, o1 = route(car(fa, b))
# tracking camera half a metre behind the rail: it travels with the slowing car and closes in a little, looking over the rail
cp, tg = [], []
for f in fr:
    t = ease((f - a) / float(b - a)); dg, og = route(car(fa, f))
    cp.append(at(dg - 9.2 + 0.9 * t, 9.05, 3.0 - 0.3 * t)); x, y = track.pos(dg + 2.6 + 3.6 * t, og - 0.9 - 0.7 * t); tg.append(Vector((x, y, 0.55 + 0.35 * t)))
cp = smooth(cp, 2.5); tg = smooth(tg, 2.5)
qs = [(t_ - p_).to_track_quat('-Z', 'Y') for t_, p_ in zip(tg, cp)]
for i in range(1, len(qs)):
    if qs[i].dot(qs[i - 1]) < 0: qs[i].negate()
c4.parent = None; act, cb = RIG['new_action']('04 • kamera • ray arkası takip (konum + pan)', c4)
for i in range(3): RIG['set_keys'](cb, 'location', i, fr, [p_[i] for p_ in cp])
for i in range(4): RIG['set_keys'](cb, 'rotation_quaternion', i, fr, [q[i] for q in qs])
c4.location = cp[0]; c4.rotation_quaternion = qs[0]
info['04'] = dict(pos_start=[round(v, 2) for v in cp[0]], pos_end=[round(v, 2) for v in cp[-1]], lens=35, gt3_route=[round(d0 - EXT_B, 1), round(d1 - EXT_B, 1)])

# ---------------------------------------------------------------- markers, render settings
for m in list(sc.timeline_markers): sc.timeline_markers.remove(m)
for k, (a, b) in zip(('01', '02', '03', '04'), plans):
    m = sc.timeline_markers.new(NEW[k], frame=a); m.camera = cams[k]
sc.camera = cams['01']; sc.frame_start, sc.frame_end = 1, plans[-1][1]
r = sc.render; r.engine = 'BLENDER_WORKBENCH'; r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100; r.fps = 24; r.fps_base = 1.0
r.use_motion_blur = False; r.film_transparent = False
sh = sc.display.shading; sh.light = 'STUDIO'; sh.studio_light = 'Default'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = False; sh.show_object_outline = False
sh.show_specular_highlight = False; sh.use_dof = False; sc.display.render_aa = '8'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
bpy.data.materials['Çelik'].diffuse_color = (0.50, 0.50, 0.50, 1)            # guardrail clearly lighter than the asphalt (0.133) and the gravel (0.29)
for mat in bpy.data.materials:                                              # every material stays a neutral grey
    c = mat.diffuse_color; g = (c[0] + c[1] + c[2]) / 3
    if mat.animation_data is None: mat.diffuse_color = (g, g, g, 1)
sc.name = '911 • Yarış Kaza v3'
sc['v3_events'] = json.dumps(dict(first_contact_scene_frame=FC, handoff=[e['seen'] for e in PLAN['events'] if e['type'] == 'handoff'][0], rear_slap=[e['seen'] for e in PLAN['events'] if e['type'] == 'rear_slap'], rest=[e['seen'] for e in PLAN['events'] if e['type'] == 'rest']))
json.dump(info, open(os.path.join(ROOT, 'logs', 'stage_C_report.json'), 'w'), indent=1)
result = info
