import bpy, math, os, time
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(name, rgb, metal=0.0, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in rgb], 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    return m

steel = mat('baja', (190, 195, 210), 0.9, 0.3)
navy = mat('navy', (36, 44, 88))
gold = mat('emas', (222, 180, 90), 0.9, 0.3)
stone = mat('batu', (170, 156, 150))
grass = mat('rumput', (112, 160, 88))
red = mat('benang', (200, 30, 46))
dark = mat('gelap', (22, 18, 28))

def empty(loc):
    e = bpy.data.objects.new('sendi', None)
    e.location = loc
    scene.collection.objects.link(e)
    return e

def box(loc, size, m, bevel=0.05, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mod = o.modifiers.new('bevel', 'BEVEL')
    mod.width = bevel
    mod.segments = 4
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o

box((0, 0, -0.1), (30, 30, 0.2), grass, 0.01)
for side in (-1, 1):
    for i in range(7):
        box((side * 2.3, 1.6, 0.28 + i * 0.55), (0.9, 0.7, 0.52), stone, 0.1)
for i in range(11):
    box((-2.5 + i * 0.5, 1.6, 4.1), (0.48, 0.65, 0.55), stone, 0.1)

# ksatria menghadap -Y (ke arah kamera)
for s in (-1, 1):
    box((s * 0.21, 0, 0.4), (0.38, 0.4, 0.8), steel)
    box((s * 0.21, -0.02, 0.62), (0.4, 0.43, 0.08), gold, 0.02)
box((0, 0, 1.2), (0.82, 0.44, 0.8), navy)
box((0, -0.23, 1.3), (0.5, 0.05, 0.45), steel, 0.02)
box((0, 0, 0.88), (0.86, 0.48, 0.12), gold, 0.02)
box((0, 0.27, 1.0), (0.95, 0.06, 1.2), navy, 0.02)

arms = []
for s in (-1, 1):
    sh = empty((s * 0.62, 0, 1.55))
    box((0, 0, -0.37), (0.38, 0.4, 0.78), steel, 0.06, sh)
    box((0, 0, 0.02), (0.48, 0.5, 0.22), steel, 0.09, sh)
    arms.append(sh)

head = empty((0, 0, 1.95))
box((0, 0, 0), (0.64, 0.6, 0.62), steel, 0.14, head)
for i in range(5):
    box((-0.16 + i * 0.08, -0.305, -0.08), (0.04, 0.02, 0.26), dark, 0.005, head)
box((0, 0.02, 0.36), (0.1, 0.5, 0.18), navy, 0.04, head)

bpy.ops.mesh.primitive_torus_add(major_radius=0.11, minor_radius=0.025, location=(0.62, -0.75, 1.1), rotation=(math.pi / 2, 0, 0))
ring = bpy.context.object
ring.data.materials.append(red)

world = bpy.data.worlds.new('langit')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.35, 0.5, 0.85, 1)
bg.inputs['Strength'].default_value = 0.7
sun = bpy.data.objects.new('matahari', bpy.data.lights.new('matahari', 'SUN'))
sun.data.energy = 3.5
sun.data.color = (1.0, 0.85, 0.7)
sun.rotation_euler = (math.radians(48), 0, math.radians(-35))
scene.collection.objects.link(sun)

cam = bpy.data.objects.new('kamera', bpy.data.cameras.new('kamera'))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens = 60
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 1.2

def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)

FPS, N = 24, 120
for f in range(1, N + 1):
    u = (f - 1) / (N - 1)
    k = ease(u)
    ang = math.radians(-32 + 44 * k)
    dist = 8.5 - 2.6 * k
    target = Vector((0, 0, 1.35))
    cam.location = (math.sin(ang) * dist, -math.cos(ang) * dist, 2.4 - 0.6 * k)
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.focus_distance = (target - cam.location).length
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_euler', frame=f)
    cam.data.dof.keyframe_insert('focus_distance', frame=f)
    lift = ease((u - 0.35) / 0.35)
    arms[1].rotation_euler = (-1.35 * lift, 0, 0)
    arms[1].keyframe_insert('rotation_euler', frame=f)
    head.rotation_euler = (0.22 * lift, 0, -0.25 * lift)
    head.keyframe_insert('rotation_euler', frame=f)
    ring.location = (0.62, -0.75, 1.1 + 0.25 * lift + 0.03 * math.sin(f / 6))
    ring.keyframe_insert('location', frame=f)

r = scene.render
r.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.cycles.use_denoising = False
r.resolution_x = 540
r.resolution_y = 960
r.use_persistent_data = True
r.image_settings.file_format = 'PNG'
os.makedirs('out', exist_ok=True)
start = time.time()
for f in range(1, N + 1):
    scene.frame_set(f)
    r.filepath = os.path.abspath('out/%04d.png' % f)
    bpy.ops.render.render(write_still=True)
    print('FRAME %d/%d, rata-rata %.1f detik' % (f, N, (time.time() - start) / f), flush=True)
