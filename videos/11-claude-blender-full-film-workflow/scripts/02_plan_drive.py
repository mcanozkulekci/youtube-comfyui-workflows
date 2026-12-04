"""Offline drive planner for Porsche Yaris Kaza v3 (no Blender needed).
Reads scripts/track.json (01_export_track.py), writes scripts/drive_plan.json and review/plan_*.png.

Master timeline (continuous time, 24 fps samples, 480 Hz integration) for both cars:
  spline phase : distance along 'PATH • Test pisti' + lateral offset (left = +); speed from a brake / throttle schedule.
  slide phase  : silver GT3 only, from the hand-off. Course rate, speed and slip angle are smooth designed functions of
                 time that START FROM THE SPLINE VALUES (position, course, speed, yaw rate, acceleration) -> continuous.
  impact phase : from the first guardrail contact: planar rigid body, axle tyre forces, plastic front-corner crush,
                 stiff contact for the rest of the left side, rail friction, braking to rest.
The four plans are windows of the master timeline: plan 1/2 and 2/3 overlap in time (same action, new camera),
plan 3 -> 4 is continuous in time so damage, debris and positions match.
usage: python 02_plan_drive.py [--plot]"""
import json, math, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parent.parent
TR = json.loads((ROOT / 'scripts' / 'track.json').read_text())
FPS = 24; SUB = 20; DT = 1.0 / (FPS * SUB); G = 9.81
PLAN_LEN = [57, 65, 81, 57]
PLAN_NAME = ['01_duzluk_gecis', '02_fren_takip', '03_kaza', '04_kaza_sonrasi']
CONTACT_PLAN_FRAME = 44          # first rail contact is seen on this frame of plan 3 (1-based)
EXT = 80.0                       # straight track extension added in Blender after the original end (x 180 -> 260)
EXT_BACK = 80.0                  # and before the original start (x -156 -> -76); distances below are measured from the ORIGINAL start (negative on the back extension)
P1_CAM_S = 6.0                   # plan 1 trackside camera station; the silver GT3 passes it on plan frame P1_PASS_FRAME
P1_PASS_FRAME = 14

# ------------------------------------------------------------------ track helpers
P = np.array(TR['path']); L0 = float(P[-1, 0])
_e = np.arange(0.25, EXT + 0.01, 0.25)
_b = np.arange(-EXT_BACK, -0.01, 0.25)
PS = np.concatenate([_b, P[:, 0], L0 + _e]); PX = np.concatenate([P[0, 1] + _b, P[:, 1], P[-1, 1] + _e]); PY = np.concatenate([np.full(len(_b), P[0, 2]), P[:, 2], np.full(len(_e), P[-1, 2])])
TH = np.unwrap(np.arctan2(np.gradient(PY), np.gradient(PX))); TH[len(_b) + len(P):] = 0.0; TH[:len(_b)] = 0.0
TH = np.convolve(np.pad(TH, 8, mode='edge'), np.ones(17) / 17, mode='valid')          # 4 m running mean: the centre line heading is smooth
_rs = np.array([-EXT_BACK] + [r[0] for r in TR['rail']] + [L0 + EXT]); _rd = np.array([8.55] + [8.55 if (r[1] is None or r[1] < 8.2) else r[1] for r in TR['rail']] + [8.55])
HALF_ASPHALT, KERB_OUT = 5.55, 6.25


def path_xy(s): return np.interp(s, PS, PX), np.interp(s, PS, PY)
def path_th(s): return np.interp(s, PS, TH)
def rail_off(s): return float(np.interp(s, _rs, _rd))


def to_world(s, off):
    x, y = path_xy(s); th = path_th(s)
    return x - np.sin(th) * off, y + np.cos(th) * off


def project(x, y, s_guess=None):
    if s_guess is None: i = int(np.argmin((PX - x) ** 2 + (PY - y) ** 2))
    else:
        i0 = int(np.clip((s_guess - PS[0]) / TR['step'], 0, len(PS) - 1)); a, b = max(i0 - 60, 0), min(i0 + 60, len(PS))
        i = a + int(np.argmin((PX[a:b] - x) ** 2 + (PY[a:b] - y) ** 2))
    th = TH[i]; dx, dy = x - PX[i], y - PY[i]
    return float(PS[i] + dx * math.cos(th) + dy * math.sin(th)), float(-dx * math.sin(th) + dy * math.cos(th))


def smooth(a, sigma):
    """Gaussian smoothing with linear extrapolation at both ends (no end flattening)."""
    n = int(4 * sigma); k = np.arange(1, n + 1)
    pad = np.concatenate([a[0] - (a[1] - a[0]) * k[::-1], a, a[-1] + (a[-1] - a[-2]) * k])
    return gaussian_filter1d(pad, sigma, mode='nearest')[n:-n]


def curve(pts, first=None):
    return PchipInterpolator([p[0] for p in pts], [first if p[1] is None else p[1] for p in pts], extrapolate=True)


# ------------------------------------------------------------------ racing lines (lateral offset vs distance, left = +)
# The centre line already needs 1.4 g at the apex (R 61 m at 105 km/h), so a line can only redistribute curvature:
# each line is built from its second derivative d2(offset)/ds2 [1/m] per section (bounded, smoothed), not from free points.
LINE_DEF = {
    # silver road GT3: left at the fast left kink (s 60), shallow out-in-out through the right-hander, apex s ~114 at -1.2 m
    'GT3': dict(off0=0.30, slope0=0.0, sections=[(6, 0.0), (30, 0.0030), (60, -0.0024), (88, -0.0034), (140, 0.0043), (175, -0.0032), (340, 0.0)]),
    # graphite GT3 R: right of the GT3 all the way (shows its nose on the inside), tighter apex with the right wheels on the kerb, stays inside on the exit
    'GT3R': dict(off0=-1.47, slope0=0.0, sections=[(55, 0.0), (88, -0.00315), (140, 0.0043), (175, -0.0032), (215, 0.0), (245, 0.0014), (275, -0.0014), (340, 0.0)]),
}


def make_line(d):
    ss = np.arange(0.0, PS[-1] + 0.25, 0.25); dd = np.zeros(len(ss)); a0 = 0.0          # built from the original start; constant offset on the back extension
    for end, c2 in d['sections']:
        dd[(ss >= a0) & (ss < end)] = c2; a0 = end
    dd = gaussian_filter1d(dd, 12, mode='nearest')                   # 3 m blend between sections
    slope = d['slope0'] + np.cumsum(dd) * 0.25; off = d['off0'] + np.cumsum(slope) * 0.25
    return ss, off


_LN = {k: make_line(v) for k, v in LINE_DEF.items()}
LINE = {k: (lambda q, k=k: np.interp(q, _LN[k][0], _LN[k][1] - LINE_DEF[k]['slope0'] * 0)) for k in _LN}
LINE_PTS = {k: ([float(q) for q in _LN[k][0][::32]], [round(float(q), 3) for q in _LN[k][1][::32]]) for k in _LN}     # every 8 m, for the control keys

CAR = {
    'GT3': dict(mass=1480.0, izz=2250.0, lf=1.36, lr=1.10, tw=0.78, s0=-23.6, v0=40.5, a_acc=1.5, s_brake=68.0, a_brake=13.2, v_rel=32.4, a_trail=2.6, s_apex=111.5, s_power=115.5, a_exit=3.2,
                us_grad=1.3,      # understeer gradient, deg of road-wheel angle per g
                # body (sprung mass) response: natural frequency [Hz], damping ratio, deg per g / m at 45 m/s
                pitch=dict(f=1.55, z=0.30, brake=1.35, accel=1.05), roll=dict(f=1.75, z=0.33, gain=2.6), heave=dict(f=1.6, z=0.30, aero=0.004, dive=0.010)),
    'GT3R': dict(mass=1300.0, izz=1900.0, lf=1.42, lr=1.10, tw=0.84, s0=-35.1, v0=41.4, a_acc=1.3, s_brake=77.0, a_brake=19.5, v_rel=32.6, a_trail=3.0, s_apex=110.0, s_power=114.0, a_exit=4.5,
                 us_grad=0.6,
                 pitch=dict(f=3.4, z=0.62, brake=0.55, accel=0.30), roll=dict(f=3.6, z=0.65, gain=0.85), heave=dict(f=3.3, z=0.6, aero=0.016, dive=0.003)),
}
HANDOFF_S = 118.5                # silver GT3 leaves the spline here (power oversteer at the corner exit)
GT3R_AFTER = dict(v_lift=28.4, t_hold=1.55, a_again=3.4)   # GT3 R lifts past the incident, then drives away

# designed slide between the hand-off and the first rail contact (time in s after the hand-off)
SLIDE = dict(
    course_rate=[(0.00, None), (0.24, -0.08), (0.50, 0.02), (0.66, 0.24), (0.84, 0.42), (1.02, 0.36), (1.20, 0.12), (1.40, 0.04), (2.0, 0.0)],   # rad/s, first = spline yaw rate
    accel=[(0.00, None), (0.10, 2.6), (0.27, 2.2), (0.36, -4.2), (0.80, -4.6), (0.98, -7.5), (2.0, -7.5)],                                           # m/s2 along the course, first = spline value
    beta=[(-0.20, 0.0), (0.00, 0.0), (0.13, 2.5), (0.30, 11.0), (0.46, 17.5), (0.61, 12.0), (0.77, 0.0), (0.90, -5.5), (1.02, -7.5), (1.20, -7.0), (2.0, -6.0)],   # deg, + = nose right of the velocity
    steer_gain=1.2, steer_delay=0.13, steer_ss=-2.6, panic_t=0.98, panic_deg=-15.0, spin_until=0.30, spin_ratio=0.22,
)
CRASH = dict(
    react=0.12, steer_rate=math.radians(95), steer_max=math.radians(30),
    crush_force=98e3, crush_max=0.34, k_rigid=2.6e6, c_rigid=7.0e4, mu_rail=0.42,
    brake_after=0.675, drag_fl=0.35,
    post_yaw=math.radians(-1.0), post_k=0.4, post_kr=0.25,
)
MU = dict(asphalt=1.30, kerb=1.05, gravel=0.62)
HULL = np.array(TR['cars']['GT3']['hull'])            # car frame, +X front, +Y left
HULLR = np.array(TR['cars']['GT3R']['hull'])


def surface(off):
    a = abs(off)
    return 'asphalt' if a <= HALF_ASPHALT else 'kerb' if a <= KERB_OUT else 'gravel'


# ------------------------------------------------------------------ spline phase
def spline_run(key, t_end, lead=None):
    c = CAR[key]; n = int(round(t_end / DT)) + 1
    s = np.zeros(n); v = np.zeros(n); a = np.zeros(n); br = np.zeros(n); thr = np.zeros(n)
    s[0], v[0] = c['s0'], c['v0']; acc = c['a_acc']; phase = 'straight'
    for i in range(1, n):
        t = i * DT; si, vi = s[i - 1], v[i - 1]
        if phase == 'straight' and si >= c['s_brake']: phase = 'brake'
        if phase == 'brake' and vi <= c['v_rel']: phase = 'trail'
        if phase == 'trail' and si >= c['s_apex']: phase = 'hold'
        if phase == 'hold' and si >= c['s_power']: phase = 'power'
        a_cmd = dict(straight=c['a_acc'], brake=-c['a_brake'], trail=-c['a_trail'], hold=0.15, power=c['a_exit'])[phase]
        if key == 'GT3R' and lead is not None:
            j = min(i, len(lead['s']) - 1); gap = lead['s'][j] - si; lat = abs(LINE['GT3'](lead['s'][j]) - LINE['GT3R'](si)); t_h = lead['t_handoff']
            if t >= t_h + 0.30:
                a_cmd = float(np.clip((GT3R_AFTER['v_lift'] - vi) * 2.5, -3.0, 2.0)) if t < t_h + 0.30 + GT3R_AFTER['t_hold'] else GT3R_AFTER['a_again']
            elif phase in ('trail', 'hold', 'power') and gap < 5.6:
                a_cmd = min(a_cmd, (gap - 5.6) * 6.0 + (lead['v'][j] - vi) * 3.0)
        tau = 0.055 if a_cmd < acc else 0.11          # brakes bite faster than they release
        acc += (a_cmd - acc) * min(DT / tau, 1.0)
        v[i] = max(vi + acc * DT, 0.0); s[i] = si + v[i] * DT; a[i] = acc
        br[i] = float(np.clip(-acc / c['a_brake'], 0, 1)) if acc < -0.6 else 0.0
        thr[i] = float(np.clip(0.55 + acc / 6.0, 0, 1)) if acc > -0.6 else 0.0
    a[0] = a[1]; br[0] = br[1]; thr[0] = thr[1]
    return dict(s=s, v=v, a=a, brake=br, throttle=thr)


def spline_state(key, run):
    """World pose and body-frame signals of a spline run."""
    s = run['s']; off = LINE[key](s); x, y = to_world(s, off)
    x = smooth(x, 10); y = smooth(y, 10)      # path samples are 0.25 m apart: remove the facet noise (21 ms)
    vx = np.gradient(x, DT); vy = np.gradient(y, DT); yaw = smooth(np.unwrap(np.arctan2(vy, vx)), 14); r = smooth(np.gradient(yaw, DT), 14); v = np.hypot(vx, vy)
    ax = smooth(np.gradient(v, DT), 10); ay = v * r
    c = CAR[key]; L = c['lf'] + c['lr']
    steer = np.arctan(L * r / np.maximum(v, 1.0)) + np.radians(c['us_grad']) * ay / G
    tw = c['tw']
    return dict(x=x, y=y, yaw=yaw, r=r, v=v, ax=ax, ay=ay, steer=steer, s=s, off=off, brake=run['brake'], throttle=run['throttle'],
                wfl=v - r * tw, wfr=v + r * tw, wrl=v - r * tw, wrr=v + r * tw)


# ------------------------------------------------------------------ designed slide (hand-off -> first contact)
def slide_run(st0, par=SLIDE):
    fr = curve(par['course_rate'], st0['r']); fa = curve(par['accel'], st0['ax']); fb = curve(par['beta'])
    probe = HULL[(HULL[:, 0] > 0.3) & (HULL[:, 1] > 0.2)]
    keys = ('x', 'y', 'yaw', 'r', 'v', 'ax', 'ay', 'steer', 's', 'off', 'brake', 'throttle', 'wfl', 'wfr', 'wrl', 'wrr', 'gap', 'beta')
    out = {k: [] for k in keys}
    X, Y, chi, v, s_g = st0['x'], st0['y'], st0['yaw'], st0['v'], st0['s']; t = 0.0; i = 0; yaw_prev = chi; steer0 = 0.0
    while t < 2.0:
        beta = math.radians(float(fb(t))); yaw = chi - beta; rr = (yaw - yaw_prev) / DT if i else st0['r']
        s_g, off = project(X, Y, s_g); cy, sy = math.cos(yaw), math.sin(yaw); gap = 9.0; hit = None
        if off > 3.5:
            for hx, hy in probe:
                px = X + cy * hx - sy * hy; py = Y + sy * hx + cy * hy; sp, op = project(px, py, s_g); d = rail_off(sp) - op
                if d < gap: gap = d; hit = (hx, hy, px, py, sp)
        bd = math.radians(float(fb(max(t - par['steer_delay'], 0.0))))
        steer = math.radians(par['steer_ss']) * max(1 - t / 0.25, 0) + par['steer_gain'] * bd
        if i == 0: steer0 = steer
        steer = steer + (st0['steer'] - steer0) * max(1 - t / 0.2, 0)            # start exactly at the spline steering angle
        if t > par['panic_t']: steer = steer + (math.radians(par['panic_deg']) - steer) * min((t - par['panic_t']) / 0.16, 1.0)
        w_c = float(fr(t)); a_c = float(fa(t))
        axw = a_c * math.cos(chi) - v * w_c * math.sin(chi); ayw = a_c * math.sin(chi) + v * w_c * math.cos(chi)
        u = v * math.cos(beta); spin = 1.0 + (par['spin_ratio'] * min(t / 0.1, 1.0) if t < par['spin_until'] else 0.0)
        vals = dict(x=X, y=Y, yaw=yaw, r=rr, v=v, ax=axw * cy + ayw * sy, ay=-axw * sy + ayw * cy, steer=steer, s=s_g, off=off,
                    brake=(min((t - par['panic_t']) / 0.15, 1.0) * 0.8 if t > par['panic_t'] else 0.0), throttle=(1.0 if t < par['spin_until'] else 0.0),
                    wfl=u - rr * 0.78, wfr=u + rr * 0.78, wrl=(u - rr * 0.78) * spin, wrr=(u + rr * 0.78) * spin, gap=gap, beta=math.degrees(beta))
        for k in keys: out[k].append(vals[k])
        if gap <= 0.0:
            th = float(path_th(hit[4]))
            ev = dict(type='first_contact', t=t, hull=[float(hit[0]), float(hit[1])], world=[float(hit[2]), float(hit[3])], s=float(hit[4]), speed=v,
                      yaw_to_rail=math.degrees(yaw - th), course_to_rail=math.degrees(chi - th), vn=v * math.sin(chi - th), steer_deg=math.degrees(steer))
            return {k: np.array(q) for k, q in out.items()}, ev, dict(x=X, y=Y, yaw=yaw, vx=v * math.cos(chi), vy=v * math.sin(chi), r=rr, s=s_g, steer=steer)
        chi += w_c * DT; v = max(v + a_c * DT, 1.0); X += v * math.cos(chi) * DT; Y += v * math.sin(chi) * DT; yaw_prev = yaw; t += DT; i += 1
    raise RuntimeError('slide never reached the rail: max off %.2f min gap %.2f' % (max(out['off']), min(out['gap'])))


# ------------------------------------------------------------------ impact phase (first contact -> rest)
def impact_run(st, t_end, par=CRASH):
    c = CAR['GT3']; m, I, lf, lr, tw = c['mass'], c['izz'], c['lf'], c['lr'], c['tw']
    n = int(round(t_end / DT)) + 1
    keys = ('x', 'y', 'yaw', 'r', 'v', 'ax', 'ay', 'steer', 's', 'off', 'brake', 'throttle', 'wfl', 'wfr', 'wrl', 'wrr', 'gap', 'beta', 'crush', 'fn')
    out = {k: np.zeros(n) for k in keys}
    X, Y, yaw, vx, vy, r, s_g, steer = st['x'], st['y'], st['yaw'], st['vx'], st['vy'], st['r'], st['s'], st['steer']
    hist = []; crush = np.zeros(len(HULL)); events = []; front_zone = (HULL[:, 0] > 1.25) & (HULL[:, 1] > 0.25); ax_prev = 0.0; t_rest = None
    for i in range(n):
        t = i * DT; cy, sy = math.cos(yaw), math.sin(yaw)
        u = vx * cy + vy * sy; w = -vx * sy + vy * cy; beta = math.atan2(w, max(abs(u), 0.5))
        s_g, off = project(X, Y, s_g)
        hist.append((t, beta, r)); td = t - par['react']; bd, rd = hist[0][1], hist[0][2]
        for h in reversed(hist):
            if h[0] <= td: bd, rd = h[1], h[2]; break
        brake = par['brake_after'] * min(t / 0.30, 1.0)
        yaw_rel = (yaw - float(path_th(s_g)) + math.pi) % (2 * math.pi) - math.pi
        target = float(np.clip(par['post_k'] * (par['post_yaw'] - yaw_rel) - par['post_kr'] * rd + 0.6 * bd, -par['steer_max'], par['steer_max']))
        steer += float(np.clip(target - steer, -par['steer_rate'] * DT, par['steer_rate'] * DT))
        Fx = Fy = Mz = 0.0
        Nf = m * G * lr / (lf + lr) - m * ax_prev * 0.46 / (lf + lr); Nf = float(np.clip(Nf, 0.2 * m * G, 0.85 * m * G)); Nr = m * G - Nf
        for axle, (xa, N, delta) in (('f', (lf, Nf, steer)), ('r', (-lr, Nr, 0.0))):
            ua, wa = u, w + r * xa; mus = []
            for side in (tw, -tw):
                _, o = project(X + cy * xa - sy * side, Y + sy * xa + cy * side, s_g); mus.append(MU[surface(o)])
            mu = 0.5 * (mus[0] + mus[1]); cd, sd = math.cos(delta), math.sin(delta)
            ut = ua * cd + wa * sd; wt = -ua * sd + wa * cd; alpha = math.atan2(wt, max(abs(ut), 1.0))
            fxd = -(brake * (1.0 if axle == 'f' else 0.45) + (par['drag_fl'] * 0.5 if axle == 'f' else 0.0)) * mu * N * math.tanh(ut / 0.4)
            fxd = float(np.clip(fxd, -mu * N, mu * N)); lat_cap = math.sqrt(max((mu * N) ** 2 - fxd ** 2, 0.0))
            fyt = -lat_cap * math.sin(1.45 * math.atan((9.5 if mu > 0.9 else 5.0) * alpha)) * min(math.hypot(ut, wt) / 0.6, 1.0)
            fxb = fxd * cd - fyt * sd; fyb = fxd * sd + fyt * cd
            Fx += fxb; Fy += fyb; Mz += xa * fyb
        Fx -= 0.42 * u * abs(u); fn_tot = 0.0; gap_min = 9.0
        for k in range(len(HULL)):
            hx, hy = HULL[k]
            if hy < -0.2: continue
            px = X + cy * hx - sy * hy; py = Y + sy * hx + cy * hy; sp, op = project(px, py, s_g); face = rail_off(sp)
            pen = op - face - crush[k]; gap_min = min(gap_min, face - op + crush[k])
            if pen <= 0: continue
            th = float(path_th(sp)); nx, ny, tx, ty = -math.sin(th), math.cos(th), math.cos(th), math.sin(th)
            vpx = vx - r * (py - Y); vpy = vy + r * (px - X); vn = vpx * nx + vpy * ny; vt = vpx * tx + vpy * ty
            if front_zone[k] and crush[k] < par['crush_max'] and vn > 0.05:
                fn = par['crush_force'] / 6.0; crush[k] += pen               # plastic: the point gives way at a plateau force
            else:
                fn = max(par['k_rigid'] * pen + par['c_rigid'] * vn, 0.0)
                if hx < -1.0 and vn > 0.3 and not any(e['type'] == 'rear_slap' for e in events):
                    events.append(dict(type='rear_slap', t=t, world=[float(px), float(py)], s=sp, vn=float(vn), hull=[float(hx), float(hy)]))
            ft = -par['mu_rail'] * fn * math.tanh(vt / 0.5)
            fxw = -fn * nx + ft * tx; fyw = -fn * ny + ft * ty; fbx = fxw * cy + fyw * sy; fby = -fxw * sy + fyw * cy
            Fx += fbx; Fy += fby; Mz += hx * fby - hy * fbx; fn_tot += fn
        ax = Fx / m; ay = Fy / m; ax_prev = float(np.clip(ax, -15, 15))
        u += (ax + r * w) * DT; w += (ay - r * u) * DT; r += Mz / I * DT
        if math.hypot(u, w) < 0.22 and abs(r) < 0.10 and t > 0.4:
            u = w = r = 0.0
            if t_rest is None: t_rest = t; events.append(dict(type='rest', t=t, s=s_g, off=off, yaw_rel=math.degrees(yaw_rel)))
        vx = u * cy - w * sy; vy = u * sy + w * cy; X += vx * DT; Y += vy * DT; yaw += r * DT
        vals = dict(x=X, y=Y, yaw=yaw, r=r, v=math.hypot(vx, vy), ax=ax, ay=ay, steer=steer, s=s_g, off=off, brake=brake if t_rest is None else 1.0, throttle=0.0,
                    wfl=(u - r * tw) * 0.25, wfr=u + r * tw, wrl=u - r * tw, wrr=u + r * tw, gap=gap_min, beta=-math.degrees(beta), crush=crush.max(), fn=fn_tot)
        for k in keys: out[k][i] = vals[k]
    out['events'] = events; out['crush_pts'] = [(float(HULL[k, 0]), float(HULL[k, 1]), float(crush[k])) for k in range(len(HULL)) if crush[k] > 0]
    return out


# ------------------------------------------------------------------ body (sprung mass) response
def second_order(target, f, z):
    w = 2 * math.pi * f; x = target[0]; v = 0.0; out = np.zeros(len(target))
    for i, tg in enumerate(target):
        v += (w * w * (tg - x) - 2 * z * w * v) * DT; x += v * DT; out[i] = x
    return out


def body_response(key, st, kerb=None):
    c = CAR[key]; axg = np.clip(st['ax'] / G, -2.2, 1.5); ayg = np.clip(st['ay'] / G, -1.6, 1.6)
    p = c['pitch']; pt = np.where(axg < 0, -axg * p['brake'], -axg * p['accel'])            # + = nose down
    rl = c['roll']; rt = ayg * rl['gain']                                                      # + = right side down (left turn)
    h = c['heave']; ht = -h['aero'] * (st['v'] / 45.0) ** 2 - h['dive'] * np.clip(-axg, 0, 2)  # m, - = lower
    if kerb is not None:
        rt = rt + kerb['roll']; ht = ht + kerb['heave']
    return dict(pitch=second_order(pt, p['f'], p['z']), roll=second_order(rt, rl['f'], rl['z']), heave=second_order(ht, h['f'], h['z']))


def kerb_input(key, st):
    """Right wheels on the right kerb: the wheels ride up (Blender ray cast does that), the body gets a small kick + chatter."""
    c = CAR[key]; on = ((-st['off'] + c['tw'] + 0.16) > HALF_ASPHALT).astype(float)
    t = np.arange(len(on)) * DT
    amp = 0.9 if key == 'GT3R' else 0.5
    return dict(roll=-on * (0.45 + 0.22 * np.sin(2 * math.pi * 17.0 * t)) * amp, heave=on * (0.006 + 0.003 * np.sin(2 * math.pi * 17.0 * t)) * amp, on=on)


# ------------------------------------------------------------------ assemble
def build():
    g = spline_run('GT3', 7.0); ih = int(np.argmax(g['s'] >= HANDOFF_S)); t_h = ih * DT; g['t_handoff'] = t_h
    gs = spline_state('GT3', g)
    st0 = {k: float(gs[k][ih]) for k in ('x', 'y', 'yaw', 'r', 'v', 'ax', 'steer', 's')}
    sl, ev, st = slide_run(st0)
    # plan windows from the contact time
    m_h = ih / SUB; m_c = math.ceil((t_h + ev['t']) * FPS - 1e-9)        # first master frame at/after the contact
    M3 = m_c - (CONTACT_PLAN_FRAME - 1); M4 = M3 + PLAN_LEN[2]; M2 = int(math.floor(m_h)) + 3 - (PLAN_LEN[1] - 1)
    M1 = int(round(np.argmax(g['s'] >= P1_CAM_S) / SUB)) - (P1_PASS_FRAME - 1)
    assert M1 >= 0 and M2 >= M1 and M3 > M2, (M1, M2, M3, M4)
    m_end = M4 + PLAN_LEN[3] - 1; T_END = m_end / FPS + 0.05
    im = impact_run(st, T_END - t_h - ev['t'])
    r = spline_run('GT3R', T_END, lead=g); rs = spline_state('GT3R', r)
    n = len(rs['x'])
    keys = ('x', 'y', 'yaw', 'r', 'v', 'ax', 'ay', 'steer', 's', 'off', 'brake', 'throttle', 'wfl', 'wfr', 'wrl', 'wrr')
    G3 = {}
    for k in keys:
        a = np.concatenate([gs[k][:ih], sl[k][:-1], im[k]]); G3[k] = a[:n] if len(a) >= n else np.concatenate([a, np.full(n - len(a), a[-1])])
    nz = ih + len(sl['x']) - 1
    def pad(a): return a[:n] if len(a) >= n else np.concatenate([a, np.full(n - len(a), a[-1])])
    G3['crush'] = pad(np.concatenate([np.zeros(nz), im['crush']])); G3['gap'] = pad(np.concatenate([np.full(ih, 9.0), sl['gap'][:-1], im['gap']]))
    G3['beta'] = pad(np.concatenate([np.zeros(ih), sl['beta'][:-1], im['beta']]))
    G3['free'] = (np.arange(n) >= ih).astype(float)
    events = [dict(type='handoff', t=t_h)] + [dict(ev, t=t_h + ev['t'])] + [dict(e, t=t_h + ev['t'] + e['t']) for e in im['events']]
    kg = kerb_input('GT3', G3); kr = kerb_input('GT3R', rs)
    G3.update(body_response('GT3', G3, kg)); rs.update(body_response('GT3R', rs, kr)); rs['free'] = np.zeros(n); rs['crush'] = np.zeros(n)
    G3['kerb'] = kg['on']; rs['kerb'] = kr['on']
    return dict(GT3=G3, GT3R=rs, events=events, ih=ih, windows=[M1, M2, M3, M4], crush_pts=im['crush_pts'], n=n)


def export(B):
    plans = []; f0 = 1; frames = []
    for i, (M, L) in enumerate(zip(B['windows'], PLAN_LEN)):
        plans.append(dict(name=PLAN_NAME[i], index=i + 1, scene_start=f0, scene_end=f0 + L - 1, frames=L, master_start=M, master_t0=M / FPS))
        frames += [(f0 + k, M + k, i + 1) for k in range(L)]; f0 += L
    out = dict(fps=FPS, plans=plans, track=dict(extension=EXT, extension_back=EXT_BACK, p1_cam_s=P1_CAM_S, original_length=L0, half_asphalt=HALF_ASPHALT, kerb_out=KERB_OUT), cars={})
    sig = ('x', 'y', 'yaw', 'r', 'v', 'ax', 'ay', 'steer', 's', 'off', 'brake', 'throttle', 'wfl', 'wfr', 'wrl', 'wrr', 'pitch', 'roll', 'heave', 'free', 'crush', 'kerb')
    for key in ('GT3', 'GT3R'):
        c = B[key]; out['cars'][key] = {k: [round(float(c[k][m * SUB]), 5) for (_, m, _) in frames] for k in sig}
        out['cars'][key]['line'] = LINE_PTS[key]
    out['frames'] = [dict(scene=f, master=m, plan=p) for f, m, p in frames]

    def seen(t):
        m = t * FPS
        return [dict(scene=f, plan=p, plan_frame=f - plans[p - 1]['scene_start'] + 1) for f, mm, p in frames if mm >= m - 1e-6 and mm - 1 < m - 1e-6]
    out['events'] = [dict(e, master_frame=round(e['t'] * FPS, 3), seen=seen(e['t'])) for e in B['events']]
    out['crush_pts'] = B['crush_pts']
    g = B['GT3']; ih = B['ih']; sp = lambda i: math.hypot(g['x'][i] - g['x'][i - 1], g['y'][i] - g['y'][i - 1]) / DT
    out['handoff_continuity'] = dict(sample_hz=FPS * SUB, speed_before=round(sp(ih), 4), speed_after=round(sp(ih + 1), 4),
                                     yaw_before_deg=round(math.degrees(g['yaw'][ih - 1]), 4), yaw_at_deg=round(math.degrees(g['yaw'][ih]), 4), yaw_after_deg=round(math.degrees(g['yaw'][ih + 1]), 4),
                                     yawrate_before=round(float(g['r'][ih - 1]), 4), yawrate_after=round(float(g['r'][ih + 1]), 4))
    (ROOT / 'scripts' / 'drive_plan.json').write_text(json.dumps(out))
    return out


def clearance(B):
    a, b = B['GT3'], B['GT3R']; d = np.hypot(a['x'] - b['x'], a['y'] - b['y']); i = int(np.argmin(d))
    dyaw = a['yaw'][i]; dx, dy = b['x'][i] - a['x'][i], b['y'][i] - a['y'][i]
    return dict(min_centre_m=round(float(d[i]), 2), t=round(i * DT, 2), along=round(float(dx * math.cos(dyaw) + dy * math.sin(dyaw)), 2), across=round(float(-dx * math.sin(dyaw) + dy * math.cos(dyaw)), 2))


if __name__ == '__main__':
    B = build(); O = export(B); g, r = B['GT3'], B['GT3R']
    print('windows (master frame)', B['windows'], 'plans', [(p['name'], p['scene_start'], p['scene_end']) for p in O['plans']])
    for e in O['events']:
        print({k: (round(v, 3) if isinstance(v, float) else [round(q, 2) for q in v] if (isinstance(v, list) and v and isinstance(v[0], float)) else v) for k, v in e.items()})
    print('handoff', O['handoff_continuity']); print('clearance', clearance(B))
    print('max crush %.3f | GT3 end: v %.2f s %.1f off %.2f yaw_rel %.1f | GT3R end s %.1f v %.0f km/h' % (g['crush'].max(), g['v'][-1], g['s'][-1], g['off'][-1], math.degrees(g['yaw'][-1] - path_th(g['s'][-1])), r['s'][-1], r['v'][-1] * 3.6))
    ih = B['ih']
    print('GT3  peak: brake pitch %.2f roll %.2f..%.2f lat g %.2f | GT3R pitch %.2f roll %.2f..%.2f lat g %.2f' % (g['pitch'][:ih].max(), g['roll'][:ih].min(), g['roll'][:ih].max(), np.abs(g['ay'][:ih]).max() / G, r['pitch'].max(), r['roll'].min(), r['roll'].max(), np.abs(r['ay']).max() / G))
    print(' T     s     off  yawrel beta steer  km/h  gap  yawrate  crush')
    for i in range(ih, len(g['x']), SUB * 3):
        print('%.2f %6.1f %5.2f %6.1f %5.1f %5.1f %6.1f %5.2f %5.0f %5.2f' % (i * DT, g['s'][i], g['off'][i], math.degrees(g['yaw'][i] - path_th(g['s'][i])), g['beta'][i], math.degrees(g['steer'][i]), g['v'][i] * 3.6, g['gap'][i], math.degrees(g['r'][i]), g['crush'][i]))
    if '--plot' in sys.argv:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(24, 9)); ss = np.arange(95, 215, 0.5)
        for off, col in ((HALF_ASPHALT, 'k'), (-HALF_ASPHALT, 'k'), (KERB_OUT, 'gray'), (-KERB_OUT, 'gray')):
            xy = np.array([to_world(q, off) for q in ss]); ax.plot(xy[:, 0], xy[:, 1], color=col, lw=1)
        xy = np.array([to_world(q, rail_off(q)) for q in ss]); ax.plot(xy[:, 0], xy[:, 1], 'r', lw=2)
        M3 = B['windows'][2]
        for hull, c, col in ((np.vstack([HULL, HULL[:1]]), g, 'tab:blue'), (np.vstack([HULLR, HULLR[:1]]), r, 'dimgray')):
            for m in range(M3, M3 + PLAN_LEN[2] + PLAN_LEN[3], 3):
                i = min(m * SUB, len(c['x']) - 1); cs, sn = math.cos(c['yaw'][i]), math.sin(c['yaw'][i])
                ax.plot(c['x'][i] + cs * hull[:, 0] - sn * hull[:, 1], c['y'][i] + sn * hull[:, 0] + cs * hull[:, 1], color=col, lw=0.8)
                ax.text(c['x'][i], c['y'][i], '%d' % (m - M3 + 1), fontsize=5, color=col, ha='center')
        ax.set_aspect('equal'); ax.grid(alpha=.3); ax.set_xlim(25, 135); ax.set_ylim(-12, 20)
        ax.set_title('plan 3+4 (numbers = frame counted from plan 3 start), blue = silver GT3, grey = GT3 R, red = guardrail face')
        fig.savefig(ROOT / 'review' / 'plan_crash_top.png', dpi=105, bbox_inches='tight'); plt.close(fig)
        fig, axs = plt.subplots(4, 1, figsize=(16, 11), sharex=True); t = np.arange(B['n']) * DT
        for c, lab, col in ((g, 'GT3', 'tab:blue'), (r, 'GT3 R', 'k')):
            axs[0].plot(t, c['v'] * 3.6, col, label=lab + ' km/h'); axs[1].plot(t, c['pitch'], col, label=lab + ' pitch deg (+ nose down)')
            axs[2].plot(t, c['roll'], col, label=lab + ' roll deg (+ right down)'); axs[3].plot(t, c['brake'], col, label=lab + ' brake'); axs[3].plot(t, np.degrees(c['steer']) / 30, col, ls=':', label=lab + ' steer/30deg')
        for a in axs:
            a.legend(loc='upper right', fontsize=7); a.grid(alpha=.3)
            for M in B['windows']: a.axvline(M / FPS, color='g', lw=0.6)
        fig.savefig(ROOT / 'review' / 'plan_signals.png', dpi=90, bbox_inches='tight')
