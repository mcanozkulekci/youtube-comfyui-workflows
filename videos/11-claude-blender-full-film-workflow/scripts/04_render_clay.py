"""Blender: clay motion guide of one plan. Workbench, 1280x720, 24 fps, 8 AA samples, no motion blur, no depth of field,
H.264 (visually lossless CRF, GOP 12, no audio) + the plan's real first frame as PNG.
Set PLAN_INDEX (1..4) in the namespace before exec; writes clay/<name>.mp4, ilk_kareler/<name>.png, logs/render_<n>.json.
usage (Blender): ns = {'PLAN_INDEX': 3}; exec(compile(open(<this file>, encoding='utf-8').read(), '04', 'exec'), ns)"""
import bpy, json, os, time

ROOT = r"<PROJECT>"
PLAN = json.load(open(os.path.join(ROOT, 'scripts', 'drive_plan.json')))
i = int(globals().get('PLAN_INDEX', 3)); p = PLAN['plans'][i - 1]; sc = bpy.context.scene; r = sc.render
assert r.engine == 'BLENDER_WORKBENCH' and (r.resolution_x, r.resolution_y, r.resolution_percentage) == (1280, 720, 100) and r.fps == 24 and sc.display.render_aa == '8'
assert not r.use_motion_blur and not any(o.data.dof.use_dof for o in bpy.data.objects if o.type == 'CAMERA')
cam = [m.camera for m in sc.timeline_markers if m.frame == p['scene_start']][0]
mp4 = os.path.join(ROOT, 'clay', '%s.mp4' % p['name']); png = os.path.join(ROOT, 'ilk_kareler', '%s.png' % p['name'])
for f in (mp4, png):
    if os.path.exists(f): os.remove(f)
keep = (sc.frame_start, sc.frame_end, sc.frame_current, r.filepath)
t0 = time.time()
# first frame as PNG (same camera, same settings)
sc.frame_set(p['scene_start']); r.image_settings.media_type = 'IMAGE'; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.compression = 15
r.filepath = png; bpy.ops.render.render(write_still=True)
# movie
r.image_settings.media_type = 'VIDEO'; r.image_settings.file_format = 'FFMPEG'; ff = r.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'PERC_LOSSLESS'; ff.ffmpeg_preset = 'GOOD'
ff.gopsize = 12; ff.audio_codec = 'NONE'; r.use_file_extension = True
sc.frame_start, sc.frame_end = p['scene_start'], p['scene_end']; r.filepath = mp4
bpy.ops.render.render(animation=True)
made = [f for f in os.listdir(os.path.dirname(mp4)) if f.startswith(p['name']) and f.endswith('.mp4')]
if not os.path.exists(mp4) and made: os.replace(os.path.join(os.path.dirname(mp4), made[0]), mp4)
sc.frame_start, sc.frame_end = keep[0], keep[1]; r.filepath = keep[3]; sc.frame_set(keep[2])
rec = dict(plan=i, name=p['name'], camera=cam.name, scene_frames=[p['scene_start'], p['scene_end']], frames=p['frames'], mp4=mp4, png=png, seconds=round(time.time() - t0, 1), blender=bpy.app.version_string,
           settings=dict(engine=r.engine, size=[r.resolution_x, r.resolution_y], fps=r.fps, aa=sc.display.render_aa, studio_light=sc.display.shading.studio_light, motion_blur=r.use_motion_blur, dof=False, codec='H264', crf='PERC_LOSSLESS', gop=12))
json.dump(rec, open(os.path.join(ROOT, 'logs', 'render_%d.json' % i), 'w'), indent=1, ensure_ascii=False)
result = rec
