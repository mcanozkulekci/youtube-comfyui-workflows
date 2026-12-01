# Reference script from the Render Saga AI Lab showreel. Run it from a folder with frames_v2/ (Cycles PNGs); set FFMPEG_BIN if ffmpeg is not on PATH.
# Grade lock: per-frame Lab mean/std transfer from the matching Cycles frame (frames_v2) onto the LTX output, temporally smoothed stats, blend strength 0.85.
# Fixes the LTX red->pink drift and brightened haze without touching structure. Usage: color_match.py <ltx.mp4> <out.mp4>
import os, sys, subprocess, json
from pathlib import Path
import numpy as np, cv2
R = Path(__file__).resolve().parent.parent
FF = Path(os.environ.get('FFMPEG_BIN', ''))
src, out = Path(sys.argv[1]), Path(sys.argv[2])
STRENGTH, SMOOTH = 0.85, 5
cap = cv2.VideoCapture(str(src)); frames = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    frames.append(f)
n = len(frames); h, w = frames[0].shape[:2]


def stats(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32).reshape(-1, 3)
    return lab.mean(0), lab.std(0) + 1e-3


ref = [stats(cv2.resize(cv2.imread(str(R / 'frames_v2' / f'f_{i + 1:04d}.png')), (w, h), interpolation=cv2.INTER_AREA)) for i in range(n)]
cur = [stats(f) for f in frames]


def smooth(arr):
    arr = np.array(arr); k = np.ones(SMOOTH) / SMOOTH
    pad = np.pad(arr, ((SMOOTH // 2, SMOOTH // 2), (0, 0)), mode='edge')
    return np.stack([np.convolve(pad[:, c], k, 'valid') for c in range(arr.shape[1])], 1)


rm, rs = smooth([r[0] for r in ref]), smooth([r[1] for r in ref]); cm, cs = smooth([c[0] for c in cur]), smooth([c[1] for c in cur])
p = subprocess.Popen([str(FF / 'ffmpeg.exe'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', '24', '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)], stdin=subprocess.PIPE)
log = []
for i, f in enumerate(frames):
    lab = cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(np.float32)
    g = (lab - cm[i]) / cs[i] * rs[i] + rm[i]
    g = lab + (g - lab) * STRENGTH
    o = cv2.cvtColor(np.clip(g, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    p.stdin.write(o.tobytes())
    if i % 30 == 0:
        log.append(dict(frame=i + 1, ltx_mean=[round(x, 1) for x in cm[i]], cycles_mean=[round(x, 1) for x in rm[i]]))
p.stdin.close(); p.wait()
(out.with_suffix('.grade.json')).write_text(json.dumps(dict(src=str(src), strength=STRENGTH, smooth=SMOOTH, frames=n, samples=log), indent=1))
print('GRADE OK', n, out)
