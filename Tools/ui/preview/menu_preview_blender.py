# Usage: python Tools/ui/preview/menu_preview_blender.py -- out.png   (Blender as Python module 'bpy')
# Approximate Blender replica of MiniSubwayHomeMenu.BuildWorld (Unity x,y,z -> Blender x,z,y) to check framing.
import bpy, math, sys, random
from mathutils import Vector, Euler
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.open_mainfile(filepath=REPO + "/Art/Characters/Heroine/Heroine.blend")
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
arm.animation_data.action = bpy.data.actions["Run"]
sc.frame_set(5)
for o in list(sc.objects):
    if o.type not in ("ARMATURE", "MESH"):
        bpy.data.objects.remove(o)
mats = {}
def mat(c, rough=0.8):
    key = (c, rough)
    if key in mats: return mats[key]
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (c[0]**2.2, c[1]**2.2, c[2]**2.2, 1)
    b.inputs["Roughness"].default_value = rough
    mats[key] = m
    return m
def U(p): return (p[0], p[2], p[1])
def cube(pos, scale, c, rot_z_unity=0, rough=0.8):
    bpy.ops.mesh.primitive_cube_add(size=1, location=U(pos))
    o = bpy.context.object
    o.scale = U(scale)
    o.rotation_euler = (0, -math.radians(rot_z_unity), 0)
    o.data.materials.append(mat(c, rough))
    return o
def sphere(pos, scale, c):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=U(pos), segments=16, ring_count=8)
    o = bpy.context.object; o.scale = U(scale); o.data.materials.append(mat(c))
lanes = [-2.4, 0, 2.4, 4.9]
cube((1.2, -0.2, 40), (10.6, 0.4, 110), (0.62, 0.45, 0.33))
cube((-20, -0.25, 40), (28, 0.4, 110), (0.55, 0.6, 0.58))
cube((22, -0.25, 40), (28, 0.4, 110), (0.55, 0.6, 0.58))
for x in lanes:
    for s in (-1, 1):
        cube((x + s*0.55, 0.1, 40), (0.1, 0.14, 110), (0.74, 0.77, 0.82), rough=0.4)
cube((-6.6, 0.35, 40), (5, 0.7, 110), (0.88, 0.8, 0.66))
cube((-4.15, 0.71, 40), (0.3, 0.04, 110), (1, 0.82, 0.2))
cube((-5.9, 4.55, 40), (4.6, 0.18, 110), (0.84, 0.47, 0.22), rot_z_unity=-9)
cube((-3.75, 4.15, 40), (0.16, 0.3, 110), (0.24, 0.29, 0.37))
rng = random.Random(4)
facades = [(0.96,0.88,0.72),(0.88,0.56,0.42),(0.62,0.76,0.92),(0.95,0.75,0.5),(0.8,0.84,0.9)]
for side in (-1, 1):
    z = 12
    while z < 95:
        w = 5 + rng.random()*4; h = 6 + rng.random()*12
        x = -12.5 - rng.random()*3 if side < 0 else 11.5 + rng.random()*3
        cube((x, h/2, z + w/2), (4, h, w), rng.choice(facades))
        if rng.random() < 0.6:
            tx = x - side*3.4
            sphere((tx, 2.6, z), (2.4, 2.2, 2.4), (0.36, 0.68, 0.3))
        z += w + 0.6 + rng.random()*2
tx = 4.9
for car in range(4):
    cz = 10 + car*13.5
    cube((tx, 1.85, cz+6), (2.7, 2.9, 12.6), (0.2, 0.42, 0.86), rough=0.5)
    cube((tx, 0.95, cz+6), (2.74, 0.45, 12.6), (1, 0.55, 0.12), rough=0.5)
    for k in range(5):
        cube((tx-1.36, 2.25, cz+1.5+k*2.3), (0.04, 1.0, 1.5), (0.55, 0.78, 0.95), rough=0.2)
cube((tx, 1.85, 9.9), (2.6, 2.8, 0.3), (1, 0.55, 0.12))
z = -8
while z < 100:
    for x in lanes:
        cube((x, 0.02, z), (1.75, 0.12, 0.3), (0.6, 0.35, 0.18))
    z += 0.75
z = -6
while z < 100:
    cube((-4.6, 2.4, z), (0.32, 3.6, 0.32), (0.24, 0.29, 0.37))
    cube((-4.2, 4.05, z), (1.0, 0.14, 0.16), (0.24, 0.29, 0.37))
    z += 6
z = 7.5
while z < 100:
    bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=0.05, location=U((1.45, 1.0, z)), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(mat((1, 0.79, 0.16), 0.3))
    z += 3
# clock
bpy.ops.mesh.primitive_cylinder_add(radius=0.62, depth=0.05, location=U((-3.3, 3.25, 13.5)), rotation=(math.radians(90), 0, 0))
bpy.context.object.data.materials.append(mat((0.98, 0.96, 0.92)))
# hero: Unity yaw 168 & scale 1.6 at (0,0,2.2). Blender model faces -Y = towards the camera already.
arm.location = U((0, 0, 2.2)); arm.scale = (1.6, 1.6, 1.6); arm.rotation_euler = (0, 0, math.radians(-12))
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.sensor_fit = "VERTICAL"; cam.data.angle = math.radians(50); cam.data.clip_end = 140
cam.location = U((0.2, 1.95, -3.45))
cam.rotation_euler = Euler((math.radians(90 - 1.5), 0, 0))
sc.collection.objects.link(cam); sc.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 3.5
sun.rotation_euler = Euler((math.radians(42), 0, math.radians(-35+180)))
sc.collection.objects.link(sun)
w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.45, 0.65, 0.95, 1); bg.inputs["Strength"].default_value = 1.0
sc.render.engine = "CYCLES"
if sc.render.engine == "CYCLES":
    sc.cycles.samples = 12; sc.cycles.device = "CPU"; sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("rendered", sc.render.engine)
