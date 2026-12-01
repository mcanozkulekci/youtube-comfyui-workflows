"""Path-following drift model v2 for the 911 in Poznań (30 fps). Fixes the 'walks like a person' look of v1:
- front-axle pivot: the FRONT axle follows the path and the rear swings out (v1 kept the car centre on the path,
  so a slide looked like a sideways crab walk)
- smooth curvature: the filleted polyline is smoothed along arc length (~clothoid entries/exits, no curvature steps)
- friction-limited speed: v <= sqrt(mu g / |k|) with mu 0.72 (sliding on wet cobbles), forward/backward passes with
  0.45 g traction and 0.75 g braking limits; straights capped by keyed targets
- slip angle from a critically damped 2nd-order response (no pendulum swing back on exit), onset led by 0.25 s
  (the driver initiates rotation before the turn), fixed drift angles per corner type
- body roll/pitch from lateral/longitudinal acceleration through a well-damped spring (zeta 0.7)
- front wheels point along the front-axle velocity (counter-steer = -beta), rate limited; rear wheels over-spin with slip
simulate() -> per-frame dicts; bake(car, body, rig, samples)."""
import math
import numpy as np

FPS = 30
G = 9.81
MU = 0.72
A_ACC, A_BRK = 0.45 * G, 0.75 * G
WHEELBASE = 2.44
AF = 1.24                                    # car centre -> front axle
NEPTUNE = np.array([-58.0, -28.0])
DONUT_R = 9.0
DONUT_LAPS = 1.5
EXIT_LEN = 16.0
POLY = [(-195.0, -34.0, 0, 0), (-150.0, -37.5, 60, 0), (-104.0, -42.5, 60, 0), (-51.0, -42.0, 15.0, 1),
        (-50.5, 15.0, 80, 0), (-46.0, 67.5, 14.0, 1), (60.0, 68.0, 14.0, 1), (58.0, 20.0, 60, 0),
        (53.5, -40.5, 15.0, 1), (-24.0, -40.5, 22.0, 0), (-50.0, -28.0 - DONUT_R, 18.0, 0), (-58.0, -28.0 - DONUT_R, 0, 0)]
DS = 0.05


def _raw_path():
    pts = [np.array(p[:2]) for p in POLY]; out = []; cur = pts[0]
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]; d1 = (b - a) / np.linalg.norm(b - a)
        if i < len(pts) - 1 and POLY[i][2] > 0:
            c = pts[i + 1]; d2 = (c - b) / np.linalg.norm(c - b)
            turn = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1 @ d2); R = POLY[i][2]; t = R * math.tan(abs(turn) / 2)
            p_in, p_out = b - d1 * t, b + d2 * t
        else:
            turn = 0.0; p_in = p_out = b
        n = max(1, int(np.linalg.norm(p_in - cur) / DS))
        for j in range(n):
            out.append((*(cur + (p_in - cur) * j / n), 0))
        if turn:
            R = POLY[i][2]; sg = 1 if turn > 0 else -1; ctr = p_in + np.array([-d1[1], d1[0]]) * sg * R
            n = max(1, int(abs(turn) * R / DS)); a0 = math.atan2(p_in[1] - ctr[1], p_in[0] - ctr[0])
            for j in range(n):
                ang = a0 + sg * abs(turn) * j / n; out.append((ctr[0] + R * math.cos(ang), ctr[1] + R * math.sin(ang), POLY[i][3]))
        cur = p_out
    n = int(DONUT_LAPS * 2 * math.pi * DONUT_R / DS)
    for j in range(n):
        ang = -math.pi / 2 - 2 * math.pi * DONUT_LAPS * j / n
        out.append((NEPTUNE[0] + DONUT_R * math.cos(ang), NEPTUNE[1] + DONUT_R * math.sin(ang), 2))
    hx = math.pi - 2 * math.pi * DONUT_LAPS; q0 = np.array(out[-1][:2]); d = np.array([math.cos(hx), math.sin(hx)])
    for j in range(int(EXIT_LEN / DS)):
        q = q0 + d * j * DS; out.append((q[0], q[1], 0))
    return np.array(out)


def _smooth(a, win):
    k = np.ones(win) / win; pad = win // 2
    return np.convolve(np.pad(a, (pad, pad), mode='edge'), k, mode='valid')[:len(a)]


raw = _raw_path()
X = _smooth(raw[:, 0], int(7.0 / DS)); Y = _smooth(raw[:, 1], int(7.0 / DS)); TYPE = raw[:, 2].astype(int)
X = _smooth(X, int(4.0 / DS)); Y = _smooth(Y, int(4.0 / DS))
dx, dy = np.gradient(X), np.gradient(Y); HEAD = np.unwrap(np.arctan2(dy, dx))
S = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]; TOTAL = float(S[-1])
K = _smooth(np.gradient(HEAD) / np.maximum(np.gradient(S), 1e-6), int(2.0 / DS))
TYPE_S = _smooth((TYPE == 1).astype(float), int(6.0 / DS))          # drift-zone weight (ramps in/out)
DONUT_S = _smooth((TYPE == 2).astype(float), int(6.0 / DS))

# speed: targets per zone, then friction and accel/brake limits
vt = np.full(len(S), 22.0)
vt[S < 6] = 6.0
vt = np.minimum(vt, np.sqrt(MU * G / np.maximum(np.abs(K), 1e-4)))
vt[S > TOTAL - 0.3] = 0.0
v = vt.copy(); v[0] = 0.0
for i in range(1, len(v)):                                           # traction-limited acceleration
    v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * A_ACC * (S[i] - S[i - 1])))
for i in range(len(v) - 2, -1, -1):                                  # braking-limited deceleration
    v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * A_BRK * (S[i + 1] - S[i])))
V = v


def landmarks():
    ev = {'corners': []}; on = False
    for i in range(len(S)):
        if TYPE[i] == 1 and not on:
            on = True; st = S[i]
        if TYPE[i] != 1 and on:
            on = False; ev['corners'].append((float(st), float(S[i])))
    di = np.nonzero(TYPE == 2)[0]; ev['donut'] = (float(S[di[0]]), float(S[di[-1]])); ev['end'] = TOTAL
    return ev


EV = landmarks()


def simulate(f0=1):
    dt = 1.0 / FPS; sub = 10; h = dt / sub
    s = 0.0; beta = 0.0; bdot = 0.0; roll = pitch = rdot = pdot = 0.0; steer = 0.0; vprev = 0.0
    wb, zb = 3.6, 1.0                                                # slip: critically damped
    ws, zs = 2 * math.pi * 1.5, 0.7                                  # body: well damped
    rng = np.random.default_rng(911); bump = np.zeros(4); out = []; f = f0
    lead = 0.25
    while True:
        for _ in range(sub):
            i = min(len(S) - 1, int(np.searchsorted(S, s))); vv = max(float(V[i]), 0.25 if s < TOTAL - 0.01 else 0.0)
            j = min(len(S) - 1, int(np.searchsorted(S, s + vv * lead)))  # look-ahead: rotation starts before the turn
            bt = math.copysign(math.radians(34), K[j]) * TYPE_S[j] * min(1.0, vv / 7.0) - math.radians(55) * DONUT_S[j]
            bdd = wb * wb * (bt - beta) - 2 * zb * wb * bdot; bdot += bdd * h
            lim = 0.22 * vv + 0.02                                     # the body can only rotate while the car moves
            bdot = max(-lim, min(lim, bdot)); beta += bdot * h
            ay = vv * vv * K[i]; ax = (vv - vprev) / h; vprev = vv
            rt = -max(-1.0, min(1.0, ay / G)) * math.radians(2.0); pt = -max(-1.0, min(1.0, ax / G)) * math.radians(1.5)
            rdd = ws * ws * (rt - roll) - 2 * zs * ws * rdot; rdot += rdd * h; roll += rdot * h
            pdd = ws * ws * (pt - pitch) - 2 * zs * ws * pdot; pdot += pdd * h; pitch += pdot * h
            s = min(TOTAL, s + vv * h)
        i = min(len(S) - 1, int(np.searchsorted(S, s))); vv = float(V[i])
        yaw = HEAD[i] + beta
        cx, cy = X[i] - AF * math.cos(yaw), Y[i] - AF * math.sin(yaw)    # front axle on the path, rear swings out
        st_rate = math.radians(260) / FPS
        steer += max(-st_rate, min(st_rate, max(-0.6, min(0.6, -beta + math.atan(WHEELBASE * K[i] * 0.5))) - steer))
        bump = 0.6 * bump + 0.4 * rng.normal(0, 1, 4) * min(1.0, vv / 6.0)
        out.append(dict(f=f, s=s, x=cx, y=cy, vhead=float(HEAD[i]), k=float(K[i]), drift=int(TYPE[i]), v=vv, beta=beta, yaw=yaw,
                        roll=roll + math.radians(0.03) * bump[0], pitch=pitch + math.radians(0.02) * bump[1], heave=0.002 * bump[2],
                        steer=steer, wheel_bump=bump.copy()))
        f += 1
        if s >= TOTAL - 0.01:
            for _ in range(int(2.5 * FPS)):
                o = dict(out[-1]); o['f'] = f; o['v'] = 0.0; out.append(o); f += 1
            break
    return out


def bake(car, body, rig, samples):
    rot_f = rot_r = 0.0
    for o in samples:
        f = o['f']
        car.location = (o['x'], o['y'], 0.0); car.rotation_euler = (0.0, 0.0, o['yaw'])
        car.keyframe_insert('location', frame=f); car.keyframe_insert('rotation_euler', frame=f)
        body.rotation_euler = (o['roll'], o['pitch'], 0.0); body.location.z = o['heave']
        body.keyframe_insert('rotation_euler', frame=f); body.keyframe_insert('location', index=2, frame=f)
        for key in ('FL', 'FR'):
            st = rig[key]['steer']; st.rotation_euler = (0, 0, o['steer']); st.keyframe_insert('rotation_euler', frame=f)
        launch = 1.6 * max(0.0, 1 - o['s'] / 20.0) if 0.3 < o['v'] else 0.0
        over = 1.0 + 1.6 * min(1.0, abs(o['beta']) / 0.6) + launch
        rot_f += o['v'] / FPS / rig['FL']['radius']; rot_r += o['v'] * over / FPS / rig['RL']['radius']
        for j, (key, r) in enumerate((('FL', rot_f), ('FR', rot_f), ('RL', rot_r), ('RR', rot_r))):
            sp = rig[key]['spin']; sp.rotation_euler = (0, r, 0); sp.keyframe_insert('rotation_euler', frame=f)
            hub = rig[key]['steer']; hub.location.z = rig[key]['hub'].z + 0.005 * o['wheel_bump'][j] * min(1.0, o['v'] / 6)
            hub.keyframe_insert('location', index=2, frame=f)
        c, s_ = math.cos(o['yaw']), math.sin(o['yaw'])
        o['rear'] = [(o['x'] + c * rig[k]['hub'].x - s_ * rig[k]['hub'].y, o['y'] + s_ * rig[k]['hub'].x + c * rig[k]['hub'].y) for k in ('RL', 'RR')]
        o['front'] = [(o['x'] + c * rig[k]['hub'].x - s_ * rig[k]['hub'].y, o['y'] + s_ * rig[k]['hub'].x + c * rig[k]['hub'].y) for k in ('FL', 'FR')]
        o['smoke'] = min(1.0, abs(o['beta']) / 0.45) * min(1.0, o['v'] / 4.0) + (0.8 if (o['s'] < 15 and o['v'] > 0.5) else 0.0)
    for ob in [car, body] + [rig[k]['steer'] for k in rig] + [rig[k]['spin'] for k in rig]:
        ad = ob.animation_data
        if ad and ad.action:
            for layer in getattr(ad.action, 'layers', []):
                for strip in layer.strips:
                    for cb in strip.channelbags:
                        for fc in cb.fcurves:
                            for kp in fc.keyframe_points:
                                kp.interpolation = 'LINEAR'
    return samples
