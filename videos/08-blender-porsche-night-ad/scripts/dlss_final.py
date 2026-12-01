"""DLSS 5 Cinematic 2x on the final 1080p edit (1920x1080 letterboxed, 30 fps, with audio) -> 3840x2160 on ComfyUI.
Upscale, not native 4K. Saves api/history/ReShade log next to the output and verifies size, frames, fps, audio,
full decode and the runtime's neural-rendering check.
  python dlss_final.py out/Porsche911_Poznan_final_1080p.mp4 -> out/Porsche911_Poznan_final_4k_dlss.mp4"""
import json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

W = Path(r'<HOME>\Desktop\02_Blender_3D\porsche_911_ad')
src = (W / sys.argv[1]).resolve(); out = W / 'out' / 'Porsche911_Poznan_final_4k_dlss.mp4'
raw = W / 'out' / 'dlss_raw'; raw.mkdir(exist_ok=True)
api = lambda p, body=None: json.loads(urllib.request.urlopen(urllib.request.Request(
    'http://127.0.0.1:8188/' + p, json.dumps(body).encode() if body else None, {'Content-Type': 'application/json'})).read())


def probe(p):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries',
                                   'stream=codec_type,width,height,r_frame_rate,nb_read_frames:format=duration', '-of', 'json', str(p)],
                                  capture_output=True, text=True).stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    return dict(width=v['width'], height=v['height'], fps=v['r_frame_rate'], frames=int(v['nb_read_frames']),
                audio=any(s['codec_type'] == 'audio' for s in j['streams']), duration=float(j['format']['duration']))


s = probe(src); print('SOURCE', s, flush=True)
settings = dict(upscaling_mode='2x (Performance)', nr_preset='Default', nr_style='Cinematic', nr_intensity=0.6, local_tone_strength=1.0,
                local_structure_strength=1.0, skin_structure_strength=1.0, automatic_mask=True, dlss_model_preset='M', motion='auto',
                scene_change_threshold=0.24, warmup_frames=0, runtime_dir='')
g = {'1': {'class_type': 'DLSS5Settings', 'inputs': settings},
     '2': {'class_type': 'DLSS5EnhanceVideoFile', 'inputs': dict(video_path=str(src), settings=['1', 0], codec='H.264', container='MP4', quality='Max',
                                                                 filename_prefix='p911_final', output_directory=str(raw), max_frames=0,
                                                                 copy_audio=True, verify_neural_rendering=True)}}
(out.with_suffix('.api.json')).write_text(json.dumps(g, indent=1))
urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8188/free', json.dumps({'unload_models': True, 'free_memory': True}).encode(),
                                              {'Content-Type': 'application/json'})).read()   # empty body, not JSON
t0 = time.time(); job = api('prompt', {'prompt': g, 'client_id': 'p911-dlss'}); print('JOB', job['prompt_id'], flush=True)
while True:
    h = api('history/' + job['prompt_id'])
    if job['prompt_id'] in h:
        break
    time.sleep(10)
h = h[job['prompt_id']]; (out.with_suffix('.history.json')).write_text(json.dumps(h, indent=1))
print('DLSS status', h['status']['status_str'], 'time', round(time.time() - t0), 's', flush=True)
assert h['status']['status_str'] == 'success', h['status']
res = max(raw.glob('p911_final_*.mp4'), key=lambda x: x.stat().st_mtime); shutil.copy2(res, out)
log = Path(r'<HOME>\Desktop\ComfyUI\custom_nodes\ComfyUI-DLSS5-Enhancer\runtime\ReShade.log')
if log.exists():
    shutil.copy2(log, out.with_suffix('.ReShade.log'))
o = probe(out); print('OUTPUT', o, flush=True)
dec = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(out), '-f', 'null', '-'], capture_output=True, text=True).stderr.strip()
ok = (o['width'], o['height']) == (3840, 2160) and o['frames'] == s['frames'] and o['fps'] == s['fps'] and o['audio'] and not dec
rec = dict(source=s, output=o, decode_errors=dec[:500], settings=settings, prompt_id=job['prompt_id'], seconds=round(time.time() - t0),
           method='Final EEVEE 1920x804 render letterboxed to 1920x1080, edited, then DLSS 5 node 2x (Performance) Cinematic 0.6, preset M -> 3840x2160. Upscaled, not native 4K.',
           verified=ok)
(out.with_suffix('.verified.json')).write_text(json.dumps(rec, indent=1)); print('VERIFIED', ok, flush=True)
