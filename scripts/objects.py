"""3D objects, rendered by Blender: objects.py <object or file.py> <frames> <hit second> <outdir> <samples> <percent> [only frame]
RGBA pictures, 1080x1200, 30 a second. Finished pictures are kept, so an interrupted render continues."""
import math
import os
import random
import sys
import time
import bpy
import numpy as np
from mathutils import Quaternion, Vector

a = sys.argv[sys.argv.index('--') + 1:]
S, COUNT, HIT_AT, OUT = a[0], int(a[1]), float(a[2]), a[3]
SPP, PCT = int(a[4]), int(a[5])
ONLY = int(a[6]) if len(a) > 6 else None
os.makedirs(OUT, exist_ok=True)
random.seed(4)
pi, sin, cos = math.pi, math.sin, math.cos
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
sc.cycles.device = 'CPU'
GPU = None
for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):      # the first graphics card that works, else the processor
    try:
        pr.compute_device_type = kind
        pr.get_devices()
    except Exception:
        continue
    if any(d.type == kind for d in pr.devices):
        for d in pr.devices:
            d.use = d.type == kind
        sc.cycles.device, GPU = 'GPU', kind
        break
print('rendering on', GPU or 'the processor')
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPTIX' if GPU == 'OPTIX' else 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 8
sc.render.use_persistent_data = True
sc.render.film_transparent = True
sc.cycles.film_transparent_glass = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1200
sc.render.resolution_percentage = PCT
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.look = 'AgX - High Contrast'
sc.view_settings.exposure = -.62

c01 = lambda x: max(0., min(1., x))
sm = lambda t, a, b: (lambda k: k * k * (3 - 2 * k))(c01((t - a) / (b - a)))


def back(t, a, d=.45, s=1.6):
    k = c01((t - a) / d) - 1
    return 1 + (s + 1) * k ** 3 + s * k ** 2


def mat(color, metal=0., rough=.5, bump=0., scale=30., **kw):
    m = bpy.data.materials.new('m')
    m.use_nodes = True
    nt = m.node_tree
    b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    for k, v in kw.items():
        b.inputs[k.replace('_', ' ')].default_value = v
    if bump:
        n, u = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeBump')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 6
        u.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs[0], u.inputs['Height'])
        nt.links.new(u.outputs[0], b.inputs['Normal'])
    return m


COPPER = mat((.80, .31, .085), 1, .24)
IRON = mat((.10, .095, .085), .95, .34, .12, 14)
CREAM = mat((.80, .66, .43), 0, .55, .08, 40)
OLIVE = mat((.13, .15, .035), 0, .6)


def smooth(o, m, bevel=0., seg=5):
    o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments = bevel, seg
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def ball(loc, r, m, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    return smooth(bpy.context.object, m)


def cyl(loc, r, h, m, bevel=.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=96)
    return smooth(bpy.context.object, m, bevel)


def box(loc, size, m, bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return smooth(o, m, bevel)


def tube(pts, r, m, cyclic=False, res=10):
    c = bpy.data.curves.new('t', 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = '3D', r, res, True
    s = c.splines.new('POLY')
    s.points.add(len(pts) - 1)
    s.points.foreach_set('co', np.c_[np.array(pts, float), np.ones(len(pts))].ravel())
    s.use_cyclic_u, s.use_smooth = cyclic, True
    c.materials.append(m)
    o = bpy.data.objects.new('t', c)
    sc.collection.objects.link(o)
    return o


def mesh(verts, faces, m):
    d = bpy.data.meshes.new('g')
    d.from_pydata(verts, [], faces)
    o = bpy.data.objects.new('g', d)
    sc.collection.objects.link(o)
    return smooth(o, m)


def lathe(profile, m, n=96):
    v = [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for r, z in profile for i in range(n)]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]
    return mesh(v, f, m)


def empty(loc=(0, 0, 0), kids=()):
    e = bpy.data.objects.new('e', None)
    sc.collection.objects.link(e)
    e.location = loc
    for k in kids:
        k.parent = e
    return e


def light(loc, size, power, color=(1, .93, .82), at=(0, 0, 1.4)):
    d = bpy.data.lights.new('l', 'AREA')
    d.energy, d.size, d.color = power, size, color
    o = bpy.data.objects.new('l', d)
    o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    return o


def camera(loc, at, lens=70):
    d = bpy.data.cameras.new('c')
    d.lens = lens
    o = bpy.data.objects.new('c', d)
    sc.collection.objects.link(o)
    sc.camera = o

    def look(l, p):
        o.location = l
        o.rotation_euler = (Vector(p) - Vector(l)).to_track_quat('-Z', 'Y').to_euler()
    look(loc, at)
    return look


def catcher(wall=False):
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 1.3, 0) if wall else (0, 0, 0), rotation=(pi / 2, 0, 0) if wall else (0, 0, 0))
    bpy.context.object.is_shadow_catcher = True


def world(v):
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND').inputs[0].default_value = (v, v * .95, v * .85, 1)


if S == 'chain':
    world(.5)
    light((-3, -5, 6), 3, 520)
    light((4, -4, 2), 2, 160, (1, .75, .45))
    look = camera((0, -11, 1.2), (0, 0, 1.0), 62)
    catcher(True)
    R, H, T_ = .36, .34, .125
    pitch = 2 * (R + H) - 2 * T_

    def half(sgn):
        arc = [(sgn * (H + R * cos(q)), 0, R * sin(q)) for q in np.linspace(-pi / 2, pi / 2, 28)]
        return [(-.002 * sgn, 0, -R)] + arc + [(-.002 * sgn, 0, R)]
    clean = [(x, 0, z) for x, _, z in half(1)[1:-1]] + [(x, 0, z) for x, _, z in half(-1)[1:-1]][::-1]
    whole = tube(clean, T_, IRON, True)
    sides, caps = {}, []
    for sg in (-1, 1):
        kids = [tube([(x - sg * 5.6, y, z) for x, y, z in half(sg)], T_, IRON)]
        for y_ in (-R, R):
            kids.append(cyl((-sg * 5.6 + sg * .004, 0, y_), T_ * .985, .008, COPPER, 0, (0, pi / 2, 0)))
            caps.append(kids[-1])
        for i in range(1, 6):
            o = tube(clean, T_, IRON, True)
            o.location = (sg * (i * pitch - 5.6), 0, 0)
            o.rotation_euler = (pi / 2 * (i % 2) + .12, 0, 0)
            kids.append(o)
        sides[sg] = empty((sg * 5.6, 0, 1.2), kids)
    bits = [(ball((0, 0, 1.2), random.uniform(.025, .07), random.choice([IRON, COPPER]), 12), Vector((random.uniform(-3.6, 3.6), random.uniform(-4, -.5), random.uniform(-.6, 5)))) for _ in range(26)]

    def pose(T):
        q = T - 4.42
        strain = sm(T, 3.6, 4.4)
        for o in caps:
            o.hide_render = q < 0
        for e in sides.values():
            e.children[0].hide_render = q < 0
        whole.hide_render = q >= 0
        whole.location = (0, 0, 1.2 + .035 * strain * sin(T * 95))
        for sg, e in sides.items():
            if q < 0:
                e.location = (sg * (5.6 + .02 * strain), 0, 1.2 + .035 * strain * sin(T * 95) * (sg * .5 + 1))
                e.rotation_euler = (0, 0, 0)
            else:
                w = 1 - math.exp(-3.4 * q) * cos(8.5 * q)
                e.location = (sg * (5.6 + .9 * (1 - math.exp(-7 * q))), 0, 1.2)
                e.rotation_euler = (0, -sg * .34 * w, sg * .10 * sin(9 * q) * math.exp(-3 * q))
        for o, v in bits:
            o.hide_render = q < 0
            if q >= 0:
                o.location = Vector((0, -.1, 1.2)) + v * q + Vector((0, 0, -4.9 * q * q))
        look((.5 - .5 * sm(T, 3.4, 5.2), -11 + 1.1 * sm(T, 3.4, 4.5), 1.2), (0, 0, 1.0))

elif S == 'stairs':
    world(.35)
    light((-4, -5, 7), 3, 750)
    light((5, -2, 3), 2, 260, (1, .72, .4))
    light((0, 5, 5), 4, 300, (1, .8, .5))
    look = camera((-5.2, -10, 5.4), (0, 0, 1.35), 62)
    catcher()
    N = 6
    W = .74
    steps = []
    for i in range(N):
        h = .42 * (i + 1)
        x = 1.85 - i * W
        steps.append(empty((x, 0, 0), [box((0, 0, h / 2), (W, 1.9, h), CREAM, .03), box((0, -.0, h + .03), (W + .03, 1.96, .07), COPPER, .02)]))
    glow = mat((1, .8, .45), 0, .4, Emission_Color=(1, .52, .12, 1), Emission_Strength=3.2)
    orb = ball((0, 0, 0), .2, glow)
    pl = bpy.data.lights.new('p', 'POINT')
    pl.energy, pl.color, pl.shadow_soft_size = 70, (1, .7, .35), .2
    po = bpy.data.objects.new('p', pl)
    sc.collection.objects.link(po)
    hop = [5.62 + .2 * i for i in range(N)]

    def pose(T):
        for i, e in enumerate(steps):
            e.scale = (1, 1, max(.001, back(T, 4.98 + .11 * i, .5, 1.2)))
        k = sum(T >= h for h in hop) - 1
        top = lambda j: Vector((1.85 - j * W, -.35, .42 * (j + 1) + .27))
        A, B = (Vector((3.1, -.35, .2)), top(0)) if k < 0 else (top(k), top(min(k + 1, N - 1)))
        u = c01((T - (hop[k] if k >= 0 else hop[0] - .3)) / (.2 if k >= 0 else .3))
        p = A.lerp(B, u) + Vector((0, 0, .34 * 4 * u * (1 - u) * (B - A).length))
        f = sm(T, hop[-1] + .05, hop[-1] + .8)
        p.z += .55 * f + .05 * f * sin(T * 3)
        orb.location = po.location = p
        orb.hide_render = T < 5.3
        pl.energy = (0 if T < 5.3 else 70) + 150 * f
        orb.scale = (1 + .25 * f,) * 3
        g = sm(T, 4.8, 7.8)
        look((-5.2 + 1.6 * g, -10 + .5 * g, 5.4 - .7 * g), (0, 0, 1.45))

elif S == 'beads':
    world(.55)
    light((-4, -6, 5), 3, 620)
    light((4, -5, 0), 2, 260, (1, .75, .45))
    look = camera((0, -14, 0), (0, 0, 0), 78)
    wood = mat((.15, .045, .012), 0, .2, .05, 9, Coat_Weight=.8)
    N, R = 33, 2.25
    ring = [ball((0, 0, 0), .185 if i % 11 else .235, wood if i % 11 else COPPER) for i in range(N)]
    cord = tube([(R * cos(q), 0, R * sin(q)) for q in np.linspace(0, 2 * pi, 180, endpoint=False)], .025, COPPER, True, 4)

    def pose(T):
        for i, o in enumerate(ring):
            q = pi / 2 - 2 * pi * i / N - .16 * (T - 7.5)
            o.location = (R * cos(q), 0, R * sin(q))
            s = max(.001, back(T, 7.72 + .026 * i, .4, 1.8))
            o.scale = (s, s, s)
        cord.scale = (1, 1, 1)
        cord.hide_render = T < 8.5

elif S == 'flag':
    world(.22)
    light((-6, -3, 5), 2, 1000)
    light((5, -3, 1), 2, 300, (1, .75, .45))
    look = camera((0, -13, 1.6), (0, 0, 1.9), 66)
    cloth = mat((.78, .60, .34), 0, .8, .06, 160)
    X0, W, Hh, nx, nz = 1.75, 3.3, 1.85, 120, 60
    cyl((X0 + .05, 0, 0), .06, 9.2, COPPER, .01)
    ball((X0 + .05, 0, 4.62), .15, COPPER)
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz))
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)]
    fl = mesh([(0, 0, 0)] * (nx * nz), faces, cloth)
    fl.modifiers.new('s', 'SOLIDIFY').thickness = .012
    hem = mat((.62, .22, .05), .2, .6)
    fl.data.materials.append(hem)
    for k, p in enumerate(fl.data.polygons):
        j = k // (nx - 1)
        i = k % (nx - 1)
        p.material_index = int(j < 3 or j > nz - 5 or i > nx - 5)

    def pose(T):
        up = sm(T, 12.75, 14.9)
        fly = .35 + .65 * sm(T, 13.6, 15.0)
        z0 = -1.6 + 4.15 * up
        t = T * 5.4
        ph = 7.2 * u - t + 1.1 * v
        y = u ** .8 * (.46 * np.sin(ph) + .16 * np.sin(2.1 * ph + 1 + 2 * v))
        x = X0 - W * u * (.90 + .04 * np.cos(ph)) * (.55 + .45 * fly)
        z = z0 + Hh * v - (1 - fly) * 1.5 * u ** 1.4 + u * .13 * np.sin(ph * .8 + .6)
        fl.data.vertices.foreach_set('co', np.stack([x, y, z], -1).ravel())
        fl.data.update()

elif S == 'rope':
    world(.6)
    light((-3, -6, 6), 3, 560)
    light((4, -5, 1), 2, 180, (1, .8, .55))
    look = camera((0, -11, 1.2), (0, 0, 1.2), 62)
    catcher(True)
    cols = [mat((.12, .145, .025), 0, .8, .35, 60), mat((.74, .54, .27), 0, .8, .35, 60), mat((.50, .17, .035), 0, .8, .35, 60)]
    K, M, L = 14, 190, 7.4
    X = np.linspace(-L / 2, L / 2, M)
    fib = [[tube([(x, 0, 0) for x in X], .062, cols[s], False, 3) for _ in range(K)] for s in range(3)]

    def pose(T):
        row, near, one = sm(T, 18.95, 19.4), sm(T, 19.5, 19.85), sm(T, 19.92, 20.5)
        pull = back(T, 20.35, .3, 2.5) if T > 20.35 else 0
        for s in range(3):
            o = s - 1
            wob = (1 - row) * (.26 * np.sin(1.1 * X + 2.1 * s + 1.2 * T) + .12 * np.sin(2.3 * X - 1.7 * T + s))
            gap = 1.12 - .38 * row - .31 * near
            en = (1 - back(T, 17.15 + .12 * s, .7, .9)) * 8 * (1 if s % 2 else -1)
            zc, yc = o * gap + wob, np.zeros(M)
            tw = one * X * 2.35 + s * 2 * pi / 3
            rr = .235 - .02 * pull
            zc = zc * (1 - one) + one * rr * np.sin(tw)
            yc = one * rr * np.cos(tw)
            for k in range(K):
                q = 2 * pi * k / K + X * 3.4 + s
                r = .15 if k else 0
                P = np.stack([X + en, yc + r * np.cos(q), 1.2 + zc + r * np.sin(q), np.ones(M)], -1)
                c = fib[s][k].data
                c.splines[0].points.foreach_set('co', P.ravel())
                c.update_tag()
        g = sm(T, 19.9, 21.2)
        look((0, -11 + 1.6 * g, 1.2), (0, 0, 1.2))

elif S == 'tree':
    world(.45)
    light((-4, -5, 7), 3, 800)
    light((5, -3, 3), 2, 300, (1, .78, .45))
    light((0, 5, 5), 3, 320, (1, .85, .55))
    look = camera((0, -13, 3.2), (0, 0, 2.05), 66)
    catcher()
    lathe([(0, .02), (.62, .02), (.68, .06), (.88, .95), (.98, 1.0), (.98, 1.13), (.86, 1.13), (.82, .98), (0, .98)], COPPER)
    soil = ball((0, 0, .93), .82, mat((.045, .028, .015), 0, .95, 1., 12))
    soil.scale = (1, 1, .17)
    bark = mat((.23, .17, .10), 0, .85, .5, 25)
    leafm = [mat(c, 0, .45) for c in ((.16, .22, .06), (.22, .28, .10), (.30, .34, .17))]
    olivem = mat((.12, .15, .02), 0, .2, Coat_Weight=.6)
    bez = lambda p, n=40: [tuple(sum(np.array(q) * w for q, w in zip(p, ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)))) for t in np.linspace(0, 1, n)]
    br = [([(0, 0, 1.0), (.12, 0, 1.7), (-.16, .05, 2.4), (.05, 0, 3.75)], .07, 21.15, 1.25)]
    for z, dx, dy, up, t0 in ((1.75, 1.05, -.25, .75, 21.65), (1.95, -1.1, .1, .85, 21.75), (2.35, .95, .3, .9, 21.95), (2.6, -.95, -.3, .85, 22.05), (2.95, .62, -.15, .8, 22.2), (3.1, -.6, .2, .75, 22.25)):
        br.append(([(0, 0, z), (dx * .4, dy * .4, z + .1), (dx * .8, dy, z + up * .5), (dx, dy, z + up)], .034, t0, .75))
    stems, leaves, fruit = [], [], []
    nl = 14
    lv = [(w * sx * .5, 0.05 * abs(sx) * w * 4, y) for y, w in ((k / nl, .30 * sin(pi * (k / nl) ** .85) ** .9 + .004) for k in range(nl + 1)) for sx in (-1, 0, 1)]
    lf = [(3 * k + j, 3 * k + j + 1, 3 * k + j + 4, 3 * k + j + 3) for k in range(nl) for j in range(2)]
    for p, r, t0, d in br:
        pts = bez(p)
        o = tube(pts, r, bark, False, 5)
        for k, q in enumerate(o.data.splines[0].points):
            q.radius = 1.15 - .75 * k / len(pts)
        stems.append((o, t0, d))
        for k in range(12 if r > .05 else 5, 40, 3 if r > .05 else 3):
            for sg in (-1, 1):
                P, Q = Vector(pts[k]), Vector(pts[min(k + 1, 39)])
                tan = (Q - P) if k < 39 else (P - Vector(pts[k - 1]))
                tan.normalize()
                side = tan.cross(Vector((0, -1, 0))).normalized() * sg
                dr = (tan * random.uniform(.5, .9) + side + Vector((0, random.uniform(-.55, .35), 0))).normalized()
                e = mesh(lv, lf, random.choice(leafm))
                e.modifiers.new('s', 'SUBSURF').render_levels = 1
                e.location = P
                e.rotation_euler = (dr.to_track_quat('Z', 'X') @ Quaternion((0, 0, 1), random.uniform(-.75, .75))).to_euler()
                leaves.append((e, t0 + d * k / 40, random.uniform(.40, .60), random.random() * 6))
                if r < .05 and k in (17, 26) and sg == 1:
                    f = ball(P + Vector((0, -.1, -.14)), .1, olivem, 24)
                    fruit.append((f, 22.75 + .05 * len(fruit)))

    def pose(T):
        for o, t0, d in stems:
            o.data.bevel_factor_end = max(.001, sm(T, t0, t0 + d))
            o.hide_render = T < t0
        for e, t0, s, ph in leaves:
            k = max(.001, s * back(T, t0, .5, 1.4))
            e.scale = (k, k, k * (1 + .02 * sin(T * 2 + ph)))
        for f, t0 in fruit:
            k = max(.001, back(T, t0, .35, 2.2))
            f.scale = (k, k, k * 1.28)
        g = sm(T, 20.9, 24.1)
        look((-1.8 + 2.4 * g, -13 + .5 * g, 3.3 - .3 * g), (0, 0, 2.1))

elif S == 'candle':
    world(.10)
    light((-4, -5, 6), 3, 210)
    light((4, 3, 4), 2, 260, (1, .72, .4))
    look = camera((0, -12, 2.6), (0, 0, 1.75), 66)
    catcher()
    lathe([(0, .03), (1.15, .03), (1.3, .14), (1.36, .14), (1.36, .19), (1.25, .2), (1.1, .1), (0, .1)], COPPER)
    wax = mat((.84, .66, .42), 0, .42, .05, 5)
    lathe([(0, .1), (.44, .1), (.44, 1.52), (.42, 1.6), (.36, 1.6), (.27, 1.53), (0, 1.5)], wax)
    dripm = mat((.86, .70, .46), 0, .42)
    for q, h in ((-1.9, .55), (-1.2, .9), (-.5, .35), (-2.5, .4)):
        drip = ball((.44 * cos(q), .44 * sin(q), 1.55 - h / 2), .07, dripm, 24)
        drip.scale = (1, .8, h * 7)
    tube([(0, 0, 1.48), (.01, 0, 1.62), (.03, 0, 1.74)], .018, mat((.02, .015, .01), 0, .9))
    fm = mat((0, 0, 0), 0, 1, Emission_Strength=0.)
    nt = fm.node_tree
    b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
    tc, sp, rp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    nt.links.new(sp.outputs['Z'], rp.inputs[0])
    nt.links.new(rp.outputs[0], b.inputs['Emission Color'])
    e_ = rp.color_ramp.elements
    e_[0].position, e_[0].color = .0, (.9, .32, .04, 1)
    e_[1].position, e_[1].color = 1., (1, .42, .06, 1)
    m_ = e_.new(.38)
    m_.color = (1, .80, .42, 1)
    b.inputs['Emission Strength'].default_value = 3.4
    fz = np.linspace(0, 1, 26)
    fr = .165 * np.sin(pi * fz ** .62) ** 1.05
    fr[0] = .03
    fr[-1] = .001
    flame = lathe(list(zip(fr, fz)), fm, 32)
    base = np.array([v.co[:] for v in flame.data.vertices])
    pl = bpy.data.lights.new('p', 'POINT')
    pl.color, pl.shadow_soft_size = (1, .62, .27), .16
    po = bpy.data.objects.new('p', pl)
    sc.collection.objects.link(po)
    flame.visible_shadow = False
    glass = mat((1, .99, .96), 0, .0, Transmission_Weight=1., IOR=1.12)
    R = 1.0
    prof = [(R, 0), (R, 1.75)] + [(R * cos(q), 1.75 + R * .95 * sin(q)) for q in np.linspace(.08, pi / 2 - .02, 24)]
    dome = lathe(prof, glass)
    dome.modifiers.new('s', 'SOLIDIFY').thickness = .035
    dome.visible_shadow = False
    cover = empty((0, 0, 0), [dome, ball((0, 0, 2.86), .13, COPPER), cyl((0, 0, 2.73), .06, .12, COPPER, .01)])
    rim = bpy.data.objects.new('r', bpy.data.curves.new('r', 'CURVE'))
    ringo = tube([(R * cos(q), R * sin(q), .02) for q in np.linspace(0, 2 * pi, 120, endpoint=False)], .035, COPPER, True, 6)
    ringo.parent = cover

    def pose(T):
        d = sm(T, 25.95, 26.62)
        cover.location.z = .2 + 4.6 * (1 - d) ** 1.3
        cover.hide_render = T < 25.7
        for k in cover.children:
            k.hide_render = T < 25.7
        w = (1 - sm(T, 26.3, 26.8)) * sm(T, 23.7, 24.3)
        lean = w * (.42 + .22 * sin(T * 11) + .13 * sin(T * 23 + 1)) + .02 * sin(T * 4)
        h = .62 + .10 * (1 - w) - w * .10 * (1 + sin(T * 17)) + .015 * sin(T * 9)
        z = base[:, 2]
        co = base.copy()
        co[:, 0] = base[:, 0] * (1 + .1 * w * np.sin(9 * z + T * 20)) + lean * z ** 1.6 + .03 + w * .06 * z * np.sin(8 * z - T * 24)
        co[:, 2] = 1.64 + h * z * (1 - .3 * abs(lean) * z)
        flame.data.vertices.foreach_set('co', co.ravel())
        flame.data.update()
        po.location = (.05 + lean * .5, 0, 2.05)
        pl.energy = 95 * (1 - .45 * w - .12 * w * sin(T * 19)) + 30 * sm(T, 26.5, 27.2)
        g = sm(T, 23.6, 27.5)
        look((0, -12 + 1.0 * g, 2.6), (0, 0, 1.75))

elif S.endswith('.py'):
    exec(compile(open(S, encoding='utf-8').read(), S, 'exec'), globals())
else:
    raise SystemExit('unknown object ' + S)

# every object has its own clock: where it starts, and when its main action happens
if not S.endswith('.py'):
    START, HIT = {'chain': (3.5, 4.42), 'stairs': (4.92, 5.92), 'beads': (7.6, 8.6), 'flag': (12.6, 14.8), 'rope': (17.1, 20.4), 'tree': (20.9, 22.9), 'candle': (23.7, 26.6)}[S]
t0, n = time.time(), 0
for f in range(COUNT) if ONLY is None else [ONLY]:
    p = os.path.join(OUT, f'{f:04d}.png')
    if ONLY is None and os.path.exists(p):
        continue
    t = f / 30
    pose(HIT + t - HIT_AT if t >= HIT_AT or HIT_AT <= 0 else START + (HIT - START) * t / HIT_AT)
    sc.render.filepath = p + '.tmp.png'
    bpy.ops.render.render(write_still=True)
    for k in range(40):
        try:
            os.replace(p + '.tmp.png', p)
            break
        except PermissionError:   # the antivirus is still reading it
            time.sleep(.1)
    else:
        raise SystemExit('could not save ' + p)
    n += 1
print(f'DONE {n} pictures, {(time.time() - t0) / max(n, 1):.2f} s each')
