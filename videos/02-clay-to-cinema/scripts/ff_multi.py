# Reference script. Needs a FaceFusion 3.x checkout (FACEFUSION_DIR, FACEFUSION_PYTHON) and sheet/<name>.png identity renders.
"""Face lock on the corridor LTX output: approved v15 InSwapper settings (inswapper_128, weight 0.5, pixel boost 256, box+occlusion mask, blur 0.3, no enhancer),
one FaceFusion pass per visible character, face selected by reference (reference frame + face position in large-small order), identity source = that
character's own Blender scan render (sheet/<name>.png). Passes chain: output of pass k is the target of pass k+1.
Usage: ff_multi.py <target.mp4> <out.mp4> name:ref_frame:position [name:ref_frame:position ...]
"""
import subprocess, sys, os, time, json, shutil
from pathlib import Path
R = Path(__file__).resolve().parent.parent
FACE = Path(os.environ.get("FACEFUSION_DIR", "facefusion")); PY = os.environ.get("FACEFUSION_PYTHON", "python")
target, out = Path(sys.argv[1]), Path(sys.argv[2]); passes = [a.split(':') for a in sys.argv[3:]]
work = out.parent / (out.stem + '_ffwork'); work.mkdir(parents=True, exist_ok=True)
env = dict(os.environ); env["PYTHONIOENCODING"] = "utf-8"; env["PYTHONUTF8"] = "1"
env["PATH"] = os.environ.get("FFMPEG_BIN", "") + os.pathsep + env["PATH"]
rec = []; cur = target; t_all = time.time()
for k, (name, ref_frame, pos) in enumerate(passes):
    src = R / 'sheet' / f'{name}.png'; o = work / f'pass{k + 1}_{name}.mp4'
    cmd = [PY, "-X", "utf8", str(FACE / "facefusion.py"), "headless-run", "--jobs-path", str(work / "jobs"), "--temp-path", str(work / "temp"),
           "-s", str(src), "-t", str(cur), "-o", str(o), "--processors", "face_swapper", "--face-swapper-model", "inswapper_128",
           "--face-swapper-pixel-boost", "256x256", "--face-swapper-weight", "0.5",
           "--face-selector-mode", "reference", "--face-selector-order", "large-small", "--reference-frame-number", ref_frame, "--reference-face-position", pos,
           "--reference-face-distance", "0.6",
           "--face-detector-model", "yolo_face", "--face-landmarker-model", "2dfan4", "--face-occluder-model", "xseg_1", "--face-parser-model", "bisenet_resnet_34",
           "--face-mask-types", "box", "occlusion", "--face-mask-blur", "0.3", "--face-mask-padding", "0", "0", "0", "0",
           "--execution-providers", "cuda", "--execution-thread-count", "2", "--video-memory-strategy", "moderate",
           "--output-video-fps", "24", "--output-video-quality", "95", "--output-video-encoder", "libx264", "--temp-frame-format", "png"]
    t0 = time.time()
    with (work / f'pass{k + 1}_{name}.log').open("w", encoding="utf-8") as log:
        r = subprocess.run(cmd, cwd=FACE, env=env, stdout=log, stderr=subprocess.STDOUT)
    ok = r.returncode == 0 and o.exists()
    rec.append(dict(name=name, source=src.name, reference_frame=int(ref_frame), position=int(pos), exit=r.returncode, seconds=round(time.time() - t0, 1)))
    print('PASS', name, 'exit', r.returncode, round(time.time() - t0, 1), 's', flush=True)
    if ok:
        cur = o
shutil.copy2(cur, out)
json.dump(dict(recipe='v15 InSwapper (inswapper_128, weight 0.5, pixel boost 256x256, box+occlusion, blur 0.3, no enhancer), selector reference distance 0.6',
               target=str(target), out=str(out), passes=rec, seconds=round(time.time() - t_all, 1)), open(out.with_suffix('.faces.json'), 'w'), indent=1)
print('FACES OK', out)
