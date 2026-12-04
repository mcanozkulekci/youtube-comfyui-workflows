"""Blender (GUI, via bridge): export the track geometry the offline drive planner needs.
Reads only. Writes scripts/track.json:
  path   : centre line 'PATH • Test pisti' sampled every ~0.25 m  -> s, x, y
  rail   : left guardrail (steel) track-side face, as left offset from the path per s (vertical ray scan)
  posts  : guardrail post centres (x, y) on the left side
  edges  : asphalt half width (paint line) measured per s on both sides
  hull   : top-view convex outline of each car body (car frame: +X front, +Y left), wheel rest positions, radii
usage (Blender): exec(open(<this file>).read())"""
import bpy, bmesh, json, math, os
from mathutils import Vector
from mathutils.geometry import convex_hull_2d

ROOT = r"<PROJECT>"
D = bpy.data.objects; sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()

# ---- path: dense bezier evaluation, then arc-length resample
cu = D['PATH • Test pisti']; sp = cu.data.splines[0]; bp = sp.bezier_points
dense = []
for i in range(len(bp) - 1):
    a, b = bp[i], bp[i + 1]
    for k in range(400):
        t = k / 400.0; u = 1 - t
        p = u ** 3 * a.co + 3 * u * u * t * a.handle_right + 3 * u * t * t * b.handle_left + t ** 3 * b.co
        dense.append((p.x, p.y))
dense.append((bp[-1].co.x, bp[-1].co.y))
cum = [0.0]
for i in range(1, len(dense)):
    cum.append(cum[-1] + math.dist(dense[i], dense[i - 1]))
L = cum[-1]; STEP = 0.25; path = []; j = 0
n = int(L / STEP)
for i in range(n + 1):
    s = i * STEP
    while j < len(cum) - 2 and cum[j + 1] < s: j += 1
    f = (s - cum[j]) / max(cum[j + 1] - cum[j], 1e-9)
    path.append((round(s, 3), round(dense[j][0] + f * (dense[j + 1][0] - dense[j][0]), 4), round(dense[j][1] + f * (dense[j + 1][1] - dense[j][1]), 4)))

pit = D['Pit garajları, tribünler, bariyerler ve köprü']; pm = [m.material.name for m in pit.material_slots]
asp = D['Asfalt, start çizgisi ve kerbler']; am = [m.material.name for m in asp.material_slots]
cars = [o for o in D if o.users_collection and o.users_collection[0].name.startswith('Araç')]
hidden = [(o, o.hide_viewport) for o in cars]
for o in cars: o.hide_viewport = True          # keep the cars out of the ray casts
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()


def down(x, y, z=1.3):
    hit, loc, nor, idx, ob, _ = sc.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)))
    if not hit: return None
    names = pm if ob.name == pit.name else am if ob.name == asp.name else None
    return (ob.name, names[ob.data.polygons[idx].material_index] if names else '-', loc.z)


rail, edges = [], []
for i in range(0, len(path), 4):                      # every 1 m
    s, x, y = path[i]
    x2, y2 = path[min(i + 1, len(path) - 1)][1:]; x1, y1 = path[max(i - 1, 0)][1:]
    th = math.atan2(y2 - y1, x2 - x1); nx, ny = -math.sin(th), math.cos(th)
    face = None; d = 6.8
    while d < 10.6:                                   # first steel hit coming from the track = track-side face
        h = down(x + nx * d, y + ny * d)
        if h and h[1] == 'Çelik' and h[2] < 1.25: face = d; break
        d += 0.01
    rail.append((s, round(face, 3) if face else None))
    lr = []
    for sgn in (1, -1):                               # asphalt edge: last 'Asfalt'/'Boya' hit before gravel
        d = 3.0; last = None
        while d < 7.5:
            h = down(x + sgn * nx * d, y + sgn * ny * d, 3.0)
            if h and h[0] == asp.name and h[1] in ('Asfalt', 'Boya • açık'): last = d
            elif h and h[0] == asp.name: break
            d += 0.05
        lr.append(round(last, 2) if last else None)
    edges.append((s, lr[0], lr[1]))

# guardrail posts: steel islands that are tall and thin
me = pit.data; bm = bmesh.new(); bm.from_mesh(me); ci = pm.index('Çelik'); seen = set(); posts = []
for f in bm.faces:
    if f.material_index != ci or f.index in seen: continue
    stack = [f]; seen.add(f.index); vs = set()
    while stack:
        g = stack.pop(); vs.update(g.verts)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); stack.append(h)
    xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
    if max(xs) - min(xs) < 0.4 and max(ys) - min(ys) < 0.4 and 0.5 < max(zs) - min(zs) < 1.3 and max(zs) < 1.3:
        posts.append((round((min(xs) + max(xs)) / 2, 3), round((min(ys) + max(ys)) / 2, 3), round(max(zs), 3)))
bm.free()

# car outlines (top-view convex hull without mirrors: only vertices below the belt line), wheels
carinfo = {}
for key, body, hubs in (('GT3', 'CCR_GT3_Body', ['CCR_Hub_FL', 'CCR_Hub_FR', 'CCR_Hub_RL', 'CCR_Hub_RR']),
                        ('GT3R', 'CCR_GT3R_Body', ['CCR_Hub_FL.001', 'CCR_Hub_FR.001', 'CCR_Hub_RL.001', 'CCR_Hub_RR.001'])):
    me = D[body].data; off = D[body].location
    pts = [(v.co.x + off.x, v.co.y + off.y) for v in me.vertices if v.co.z < 0.85]
    hull = [(round(pts[i][0], 3), round(pts[i][1], 3)) for i in convex_hull_2d(pts)]
    zs = [v.co.z for v in me.vertices]
    carinfo[key] = dict(hull=hull, zmin=round(min(zs), 3), zmax=round(max(zs), 3),
                        rest={h.split('_')[-1].split('.')[0]: [round(c, 4) for c in D[h]['rest']] for h in hubs},
                        radius={h.split('_')[-1].split('.')[0]: round(D[h]['radius'], 4) for h in hubs})
for o, h in hidden: o.hide_viewport = h
json.dump(dict(length=L, step=STEP, path=path, rail=rail, edges=edges, posts=sorted(posts), cars=carinfo), open(os.path.join(ROOT, 'scripts', 'track.json'), 'w'))
result = dict(length=round(L, 2), npath=len(path), rail_missing=sum(1 for r in rail if r[1] is None), rail_minmax=[min(r[1] for r in rail if r[1]), max(r[1] for r in rail if r[1])],
              posts=len(posts), edge_sample=edges[::40], hullpts={k: len(v['hull']) for k, v in carinfo.items()}, rest=carinfo['GT3']['rest'], zrange={k: (v['zmin'], v['zmax']) for k, v in carinfo.items()})
