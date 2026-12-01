"""Assemble the Porsche 911 from the UE-export FBX parts into a drivable rig.
CAR (root empty, origin on the ground at the car's centre, +X forward)
  BODY (all body meshes + glass, joined per material for speed)
  WHEEL_<FL|FR|RL|RR>_STEER (empty at the hub; Z rotation = steering, fronts only)
      WHEEL_<..>_SPIN (empty; Y rotation = rolling) -> wheel meshes
  CALIPER_<..> (parented to the STEER empty, so it steers but does not spin)
Left-side wheels/calipers are mirrored copies of the right-side FBX parts (only right-side wheels were exported).
Usage (inside another build script):  import car_rig; car = car_rig.build(paint=(r,g,b))"""
import bpy, os, math
from mathutils import Vector, Matrix

SRC = r'<HOME>\Desktop\02_Blender_3D\doublejumpcars\PorscheUnrealEngine'


def _import(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, name))
    return [o for o in bpy.data.objects if o not in before]


def _apply(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def _join(objs, name):
    meshes = [o for o in objs if o.type == 'MESH']
    for o in objs:
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    return ob


def _bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    return mn, mx


def car_paint(color):
    m = bpy.data.materials.new('M_carpaint'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Metallic'].default_value = 0.0   # solid Guards Red under clearcoat
    b.inputs['Roughness'].default_value = 0.42; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.03
    return m


def build(paint=(0.30, 0.004, 0.004)):
    sc = bpy.context.scene
    paint_mat = car_paint(paint)
    # -------------------------------------------------- body + glass
    glass_objs = _import('Glass.fbx')
    window = bpy.data.materials.new('window')                     # Glass.fbx = cabin windows -> tinted film (interior hidden)
    for o in glass_objs:
        if o.type == 'MESH':
            for i, m in enumerate(o.data.materials):
                if m and m.name.split('.')[0] in ('glass', 'd_glass'):
                    o.data.materials[i] = window
    body = _import('911_Body.fbx') + glass_objs
    _apply([o for o in body if o.type == 'MESH'])
    for o in body:
        if o.type == 'MESH':
            for i, m in enumerate(o.data.materials):
                if m and m.name.split('.')[0] in ('body',):
                    o.data.materials[i] = paint_mat
    body_ob = _join(body, 'BODY')
    car = bpy.data.objects.new('CAR', None); sc.collection.objects.link(car)
    body_ob.parent = car
    # -------------------------------------------------- wheels (right side imported, left side mirrored)
    hubs = {}
    for part, key in [('Front_Wheel.fbx', 'FR'), ('Rear_Wheel.fbx', 'RR')]:
        objs = _import(part); _apply([o for o in objs if o.type == 'MESH'])
        w = _join(objs, 'WHEEL_' + key)
        for i, m in enumerate(w.data.materials):
            if m and m.name.split('.')[0] == 'body':
                w.data.materials[i] = paint_mat
        mn, mx = _bbox([w]); hub = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2))
        hubs[key] = (hub, (mx.z - mn.z) / 2, w)
    for key, cal in [('FR', 'FR_Caliper.fbx'), ('RR', 'RR_Caliper.fbx'), ('FL', 'FL_Caliper.fbx'), ('RL', 'RL_Caliper.fbx')]:
        objs = _import(cal); _apply([o for o in objs if o.type == 'MESH'])
        hubs.setdefault('CAL_' + key, _join(objs, 'CALIPER_' + key))
    for key, src in [('FL', 'FR'), ('RL', 'RR')]:              # mirror the untouched right wheels to the left side (y -> -y)
        hub, radius, w = hubs[src]
        m = w.copy(); m.data = w.data.copy(); sc.collection.objects.link(m); m.name = 'WHEEL_' + key
        m.matrix_world = Matrix.Scale(-1, 4, (0, 1, 0)) @ m.matrix_world
        bpy.ops.object.select_all(action='DESELECT'); m.select_set(True); bpy.context.view_layer.objects.active = m
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        hubs[key] = (Vector((hub.x, -hub.y, hub.z)), radius, m)
    rig = {}
    for key in ('FR', 'RR', 'FL', 'RL'):
        hub, radius, wmesh = hubs[key]
        steer = bpy.data.objects.new(f'WHEEL_{key}_STEER', None); sc.collection.objects.link(steer)
        steer.location = hub; steer.parent = car; steer.empty_display_size = 0.3
        spin = bpy.data.objects.new(f'WHEEL_{key}_SPIN', None); sc.collection.objects.link(spin)
        spin.parent = steer; spin.location = (0, 0, 0)
        # wheel mesh: move origin to hub, parent to SPIN
        wmesh.data.transform(Matrix.Translation(-hub)); wmesh.location = (0, 0, 0); wmesh.parent = spin
        cal = hubs['CAL_' + key]
        cal.data.transform(Matrix.Translation(-hub)); cal.location = (0, 0, 0); cal.parent = steer
        rig[key] = dict(steer=steer, spin=spin, radius=radius, hub=hub)
    # ground the car: wheels' lowest point -> z=0
    zmin = min(r['hub'].z - r['radius'] for r in rig.values())
    for ch in car.children:
        ch.location.z -= zmin
    for r in rig.values():
        r['hub'] = r['hub'] - Vector((0, 0, zmin))
    setup_materials([o for o in bpy.data.objects if o.type == 'MESH' and (o is body_ob or o.name.startswith(('WHEEL_', 'CALIPER_')))])
    plate_uv(body_ob)
    car_lights(body_ob)
    return car, body_ob, rig


# ------------------------------------------------------------------ materials (the FBX lost its textures; rebuilt by material name)
TEX = r'<HOME>\Desktop\02_Blender_3D\doublejumpcars\BitmemisModel\PorscheBitmemis\textures'
SPEC = {   # base name -> (base colour, metallic, roughness, extra)
    'black': ((0.012, 0.012, 0.013), 0.0, 0.3, {}), 'black_matt': ((0.02, 0.02, 0.021), 0.0, 0.65, {}),
    'black_shiny': ((0.006, 0.006, 0.007), 0.0, 0.08, {'coat': 1.0}), 'chrome': ((0.95, 0.95, 0.95), 1.0, 0.04, {}),
    'chrome_d': ((0.32, 0.32, 0.33), 1.0, 0.15, {}), 'silver': ((0.07, 0.07, 0.075), 1.0, 0.3, {}),
    'silver_d': ((0.16, 0.16, 0.17), 1.0, 0.28, {}), 'white': ((0.035, 0.035, 0.038), 0.0, 0.4, {}),   # 'white' covers the lower front lip -> GT3 black
    'gold': ((0.9, 0.62, 0.25), 1.0, 0.25, {}), 'red': ((0.55, 0.01, 0.01), 0.0, 0.3, {'coat': 1.0}),
    'd_red': ((0.12, 0.0, 0.0), 0.0, 0.2, {}),
    # glass as thin alpha-blended covers (EEVEE refraction turned the headlight lenses black)
    'd_glass': ((0.01, 0.011, 0.012), 0.0, 0.02, {'alpha': 0.88}), 'glass': ((0.9, 0.9, 0.92), 0.0, 0.02, {'alpha': 0.12}),
    'lights_glass': ((0.9, 0.9, 0.92), 0.0, 0.02, {'alpha': 0.1}), 'r_glass': ((0.6, 0.01, 0.01), 0.0, 0.05, {'alpha': 0.45}),
    'lights': ((0.8, 0.8, 0.82), 1.0, 0.12, {'emit_key': 'HEAD'}), 'r_lights': ((0.5, 0.0, 0.0), 0.0, 0.3, {'emit_key': 'TAIL'}),
    'grid': ((0.02, 0.02, 0.02), 0.6, 0.4, {'alpha_img': 'mesh_alpha.png'}),
    'tire_mat5': ((0.03, 0.03, 0.03), 0.0, 0.85, {'img': 'Tire_05_DM.jpg'}),
    'brakes2': ((0.28, 0.28, 0.29), 1.0, 0.35, {'bump_img': 'Brakes_02_BM.jpg'}),
    'logo': ((0.8, 0.8, 0.8), 0.0, 0.18, {'img': 'logo.jpg', 'coat': 1.0}),   # official crest texture (steering wheel hub, bonnet)
    'window': ((0.004, 0.0045, 0.005), 0.0, 0.03, {'coat': 1.0}),            # limo-tint film: opaque, glossy, no interior
    'plate': ((0.8, 0.8, 0.8), 0.0, 0.35, {'img': '<HOME>/Desktop/02_Blender_3D/porsche_911_ad/assets_dl/plate.png', 'coat': 0.4}),   # TR plate XX XXX 000
    'interior_red': ((0.35, 0.01, 0.01), 0.0, 0.5, {}), 'interior_blue': ((0.02, 0.05, 0.25), 0.0, 0.5, {}),
    'interior_silver': ((0.5, 0.5, 0.5), 1.0, 0.3, {}), 'interior_glossy': ((0.02, 0.02, 0.02), 0.0, 0.1, {}),
}
LIGHT_CTRL = {}


def _light_value(key):
    """Shared emission strength for headlights/taillights, animated through a custom property on the scene."""
    sc = bpy.context.scene
    if key not in LIGHT_CTRL:
        sc[key + '_ON'] = 0.0
        LIGHT_CTRL[key] = key + '_ON'
    return LIGHT_CTRL[key]


def make_material(base, old):
    col, met, rough, ex = SPEC.get(base, ((0.02, 0.02, 0.02), 0.0, 0.5, {}) if base.startswith('interior') else ((0.5, 0.5, 0.5), 0.0, 0.4, {}))
    m = bpy.data.materials.new('C_' + base); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = rough
    if ex.get('coat'):
        b.inputs['Coat Weight'].default_value = ex['coat']
    if ex.get('alpha') is not None:
        b.inputs['Alpha'].default_value = ex['alpha']; b.inputs['Coat Weight'].default_value = 1.0
        try:
            m.surface_render_method = 'BLENDED'
        except (AttributeError, TypeError):
            pass
    if ex.get('transmission'):
        b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.5
    for k in ('img', 'alpha_img', 'bump_img'):
        if ex.get(k):
            tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(ex[k] if os.path.isabs(ex[k]) else os.path.join(TEX, ex[k]), check_existing=True)
            if k == 'img':
                nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
            elif k == 'alpha_img':
                tex.image.colorspace_settings.name = 'Non-Color'; nt.links.new(tex.outputs['Color'], b.inputs['Alpha'])
            else:
                tex.image.colorspace_settings.name = 'Non-Color'; bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.3
                nt.links.new(tex.outputs['Color'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    if ex.get('emit_key'):
        key = ex['emit_key']; prop = _light_value(key)
        b.inputs['Emission Color'].default_value = (1, 0.97, 0.92, 1) if key == 'HEAD' else (1, 0.02, 0.01, 1)
        d = b.inputs['Emission Strength'].driver_add('default_value').driver
        v = d.variables.new(); v.name = 'x'; v.targets[0].id_type = 'SCENE'; v.targets[0].id = bpy.context.scene; v.targets[0].data_path = f'["{prop}"]'
        d.expression = 'x'
    return m


def setup_materials(objs):
    cache = {}
    for o in objs:
        if o.type != 'MESH':
            continue
        for i, m in enumerate(o.data.materials):
            if not m or m.name in ('M_carpaint',):
                continue
            base = m.name.split('.')[0]
            if base == 'body':
                continue
            if base not in cache:
                cache[base] = make_material(base, m)
            o.data.materials[i] = cache[base]
    return cache


def plate_uv(ob):
    """the FBX plate faces carry no usable UVs: project front (+X) and rear (-X) plates onto their YZ rectangle"""
    me = ob.data
    idx = [i for i, m in enumerate(me.materials) if m and m.name == 'C_plate']
    if not idx:
        return 0
    layer = me.uv_layers.active or (me.uv_layers[0] if len(me.uv_layers) else me.uv_layers.new(name='UVMap'))
    layer.active = True; layer.active_render = True
    uv = layer.data
    groups = {1: [], -1: []}
    for p in me.polygons:
        if p.material_index in idx:
            groups[1 if (me.vertices[p.vertices[0]].co.x > 0) else -1].append(p)
    for side, polys in groups.items():
        if not polys:
            continue
        ys = [me.vertices[v].co.y for p in polys for v in p.vertices]; zs = [me.vertices[v].co.z for p in polys for v in p.vertices]
        y0, y1, z0, z1 = min(ys), max(ys), min(zs), max(zs)
        for p in polys:
            for li, vi in zip(p.loop_indices, p.vertices):
                co = me.vertices[vi].co
                u = (co.y - y0) / (y1 - y0 + 1e-9)
                uv[li].uv = (u if side > 0 else 1 - u, (co.z - z0) / (z1 - z0 + 1e-9))
    return sum(len(v) for v in groups.values())


def _drive(socket_owner, path, expr, prop):
    d = socket_owner.driver_add(path).driver; v = d.variables.new(); v.name = 'x'
    v.targets[0].id_type = 'SCENE'; v.targets[0].id = bpy.context.scene; v.targets[0].data_path = f'["{prop}"]'; d.expression = expr


def car_lights(body):
    """Headlight reflectors -> emissive (driven by HEAD_ON), plus real lamps: two spots (beams) and two red tail lamps."""
    sc = bpy.context.scene
    for k in ('HEAD_ON', 'TAIL_ON'):
        if k not in sc:
            sc[k] = 0.0
    m = bpy.data.materials.new('C_head_emit'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.9, 0.92, 0.95, 1); b.inputs['Metallic'].default_value = 0.6; b.inputs['Roughness'].default_value = 0.15
    b.inputs['Emission Color'].default_value = (0.92, 0.95, 1.0, 1)
    _drive(b.inputs['Emission Strength'], 'default_value', 'x * 0.25', 'HEAD_ON')
    me = body.data; me.materials.append(m); mi = len(me.materials) - 1
    n = 0
    clear = bpy.data.materials.get('C_glass')                        # headlight covers came in Glass.fbx: undo the window tint there
    if clear:
        if clear.name not in [x.name for x in me.materials if x]:
            me.materials.append(clear)
        ci = [i for i, x in enumerate(me.materials) if x and x.name == 'C_glass'][0]
        for p in me.polygons:
            c = p.center; mat = me.materials[p.material_index]
            if mat and mat.name in ('window', 'C_window') and c.x > 1.40 and c.z < 0.86:   # setup_materials renames it C_window
                p.material_index = ci
    for p in me.polygons:
        c = p.center; mat = me.materials[p.material_index]
        inside = 1.30 < c.x < 1.70 and 0.40 < abs(c.y) < 0.86 and 0.56 < c.z < 0.79   # everything inside the headlight cover
        if mat and inside and mat.name not in ('C_glass', 'C_lights_glass', 'window', 'C_window', 'M_carpaint', 'C_d_glass', 'C_head_emit'):
            p.material_index = mi; n += 1
        # LED modules / projector lenses further forward in the unit (black bezels stay black for contrast)
        elif mat and mat.name in ('C_chrome', 'C_white', 'C_lights_glass') and 1.30 < c.x < 1.95 and 0.38 < abs(c.y) < 0.88 and 0.56 < c.z < 0.82:
            p.material_index = mi; n += 1
    lamps = []
    for side in (1, -1):
        ld = bpy.data.lights.new(f'HEADBEAM_{side}', 'SPOT'); ld.spot_size = math.radians(58); ld.spot_blend = 0.45
        ld.color = (1.0, 0.95, 0.88); ld.shadow_soft_size = 0.06; _drive(ld, 'energy', 'x * 24', 'HEAD_ON'); ld.volume_factor = 0.45
        ob = bpy.data.objects.new(ld.name, ld); bpy.context.scene.collection.objects.link(ob); ob.parent = body
        ob.location = (1.98, 0.62 * side, 0.67); ob.rotation_euler = (0, math.radians(-86), 0)      # -Z -> +X, aimed 4 deg down
        lamps.append(ob)
        lt = bpy.data.lights.new(f'TAILLAMP_{side}', 'POINT'); lt.color = (1.0, 0.04, 0.02); lt.shadow_soft_size = 0.08
        _drive(lt, 'energy', 'x * 4', 'TAIL_ON'); lt.volume_factor = 1.5
        ot = bpy.data.objects.new(lt.name, lt); bpy.context.scene.collection.objects.link(ot); ot.parent = body
        ot.location = (-2.22, 0.55 * side, 0.78); lamps.append(ot)
    return n, lamps
