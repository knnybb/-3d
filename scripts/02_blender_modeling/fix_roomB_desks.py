import os, math
import bpy, bmesh
from mathutils import Vector, Euler, Matrix

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
BLEND_PATH = os.path.join(OUT, "office_unified_space.blend")
GLB_PATH = os.path.join(OUT, "office_pbr_twin.glb")
RENDERS_DIR = os.path.join(OUT, "renders")

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

col_furn = bpy.data.collections.get("07_Hero_Furniture_and_Decals")
col_gs = bpy.data.collections.get("01_Office_3DGS_Splats")
col_guides = bpy.data.collections.get("04_Architectural_Floorplan_Guides")

# Materials (reuse existing PBR materials from Stage 3)
mat_oak        = bpy.data.materials.get("Mat_Oak_Furniture")
mat_black_mtl  = bpy.data.materials.get("Mat_Black_Metal")
mat_screen     = bpy.data.materials.get("Mat_Screen_Glossy")
mat_silver     = bpy.data.materials.get("Mat_Apple_Silver")
mat_mesh_chair = bpy.data.materials.get("Mat_Chair_BlackMesh")
mat_green_div  = bpy.data.materials.get("Mat_OliveGreen_Divider")

def make_simple_mat(name, rgba, rough=0.6, metal=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
    return m

mat_dark_panel = make_simple_mat("Mat_DarkBrown_Panel", (0.12, 0.08, 0.06, 1.0), rough=0.55)
mat_doormat    = make_simple_mat("Mat_DoorMat_Grey", (0.34, 0.33, 0.31, 1.0), rough=0.92)

# 1. Remove old inaccurate Room B desk/chair/monitor objects
REMOVE_PREFIXES = (
    "RoomB_DeskB1", "RoomB_DeskB2", "RoomB_B1_", "RoomB_B2_",
    "RoomB_BlueWave", "RoomB_Desk_NW", "RoomB_Desk_NE", "RoomB_Desk_SE",
    "RoomB_NW_", "RoomB_NE_", "RoomB_SE_", "RoomB_DoorMat", "RoomB_NorthWallTV_"
)
removed = 0
for obj in list(bpy.data.objects):
    if obj.name.startswith(REMOVE_PREFIXES):
        bpy.data.objects.remove(obj, do_unlink=True)
        removed += 1
print(f"Removed {removed} old Room B desk/monitor/chair objects", flush=True)

# Helpers
def add_box(name, xmin, xmax, ymin, ymax, zmin, zmax, mat):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    cx, cy, cz = (xmin + xmax) * 0.5, (ymin + ymax) * 0.5, (zmin + zmax) * 0.5
    sx, sy, sz = xmax - xmin, ymax - ymin, zmax - zmin
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz
    bm.to_mesh(mesh); bm.free()
    if mat: mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col_furn.objects.link(obj)
    return obj

def add_cyl(name, loc, radius, depth, mat, segs=12):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(mesh); bm.free()
    if mat: mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    col_furn.objects.link(obj)
    return obj

def add_monitor(prefix, cx, cy, z_desk, yaw_deg=0.0, is_imac=False, w=0.58, h=0.35):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, z_desk))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    body_mat = mat_silver if is_imac else mat_black_mtl
    b = add_box(f"{prefix}_Base", -0.10, 0.10, -0.08, 0.08, 0.0, 0.015, body_mat)
    st = add_box(f"{prefix}_Stand", -0.03, 0.03, -0.02, 0.02, 0.015, 0.14, body_mat)
    pnl = add_box(f"{prefix}_Panel", -w/2, w/2, -0.015, 0.015, 0.11, 0.11 + h, body_mat)
    scr = add_box(f"{prefix}_Screen", -w/2 + 0.012, w/2 - 0.012, 0.014, 0.018, 0.125, 0.10 + h, mat_screen)
    kb = add_box(f"{prefix}_KB", -0.18, 0.18, 0.14, 0.27, 0.0, 0.018, mat_silver if is_imac else mat_black_mtl)
    for o in (b, st, pnl, scr, kb):
        o.parent = parent

def add_chair(prefix, cx, cy, yaw_deg=0.0, green_back=False):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, 0.0))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    base = add_cyl(f"{prefix}_Base", (0, 0, 0.06), 0.27, 0.04, mat_black_mtl, segs=10)
    lift = add_cyl(f"{prefix}_Lift", (0, 0, 0.25), 0.028, 0.36, mat_black_mtl, segs=10)
    seat = add_box(f"{prefix}_Seat", -0.24, 0.24, -0.23, 0.23, 0.43, 0.49, mat_mesh_chair)
    back = add_box(f"{prefix}_Back", -0.22, 0.22, -0.24, -0.19, 0.50, 0.96, mat_green_div if green_back else mat_mesh_chair)
    armL = add_box(f"{prefix}_ArmL", -0.26, -0.22, -0.18, 0.15, 0.62, 0.66, mat_black_mtl)
    armR = add_box(f"{prefix}_ArmR",  0.22,  0.26, -0.18, 0.15, 0.62, 0.66, mat_black_mtl)
    for o in (base, lift, seat, back, armL, armR):
        o.parent = parent

def add_u_frame_leg_ew(name, xmin, xmax, y_pos, z_top=0.72, t=0.045):
    """Black steel rectangular U-frame leg spanning X (for North-South desks)."""
    add_box(f"{name}_L", xmin, xmin + t, y_pos - t/2, y_pos + t/2, 0.0, z_top, mat_black_mtl)
    add_box(f"{name}_R", xmax - t, xmax, y_pos - t/2, y_pos + t/2, 0.0, z_top, mat_black_mtl)
    add_box(f"{name}_Bot", xmin, xmax, y_pos - t/2, y_pos + t/2, 0.0, t, mat_black_mtl)
    add_box(f"{name}_Top", xmin, xmax, y_pos - t/2, y_pos + t/2, z_top - t, z_top, mat_black_mtl)

def add_u_frame_leg_ns(name, x_pos, ymin, ymax, z_top=0.72, t=0.045):
    """Black steel rectangular U-frame leg spanning Y (for East-West desks)."""
    add_box(f"{name}_S", x_pos - t/2, x_pos + t/2, ymin, ymin + t, 0.0, z_top, mat_black_mtl)
    add_box(f"{name}_N", x_pos - t/2, x_pos + t/2, ymax - t, ymax, 0.0, z_top, mat_black_mtl)
    add_box(f"{name}_Bot", x_pos - t/2, x_pos + t/2, ymin, ymax, 0.0, t, mat_black_mtl)
    add_box(f"{name}_Top", x_pos - t/2, x_pos + t/2, ymin, ymax, z_top - t, z_top, mat_black_mtl)

def add_oak_pedestal(name, xmin, xmax, ymin, ymax):
    """Oak 3-drawer pedestal cabinet under desk."""
    add_box(f"{name}_Body", xmin, xmax, ymin, ymax, 0.04, 0.68, mat_oak)
    add_box(f"{name}_Base", xmin + 0.02, xmax - 0.02, ymin + 0.02, ymax - 0.02, 0.0, 0.04, mat_black_mtl)

def build_ns_double_island(prefix, x0, x1, y0, y1, seat_ys, imac_slots=(), green_chairs=()):
    """Build a photo-accurate North-South double-sided oak desk island with black steel U-legs & oak pedestals."""
    xmid = 0.5 * (x0 + x1)
    ymid = 0.5 * (y0 + y1)
    # Two joined oak tabletops (West half & East half with subtle seam)
    add_box(f"{prefix}_TopW", x0, xmid - 0.004, y0, y1, 0.72, 0.76, mat_oak)
    add_box(f"{prefix}_TopE", xmid + 0.004, x1, y0, y1, 0.72, 0.76, mat_oak)
    # Black steel U-frame legs at South end, Middle, and North end
    add_u_frame_leg_ew(f"{prefix}_LegS", x0 + 0.03, x1 - 0.03, y0 + 0.04)
    add_u_frame_leg_ew(f"{prefix}_LegM", x0 + 0.03, x1 - 0.03, ymid)
    add_u_frame_leg_ew(f"{prefix}_LegN", x0 + 0.03, x1 - 0.03, y1 - 0.04)
    # Dark brown modesty/end panels (matching IMG_7998)
    add_box(f"{prefix}_EndPanelS", x0 + 0.08, x1 - 0.08, y0 + 0.06, y0 + 0.09, 0.14, 0.68, mat_dark_panel)
    # Oak 3-drawer pedestals tucked neatly at ends/middle
    add_oak_pedestal(f"{prefix}_PedSW", x0 + 0.05, x0 + 0.48, y0 + 0.12, y0 + 0.56)
    add_oak_pedestal(f"{prefix}_PedME", x1 - 0.48, x1 - 0.05, ymid + 0.06, ymid + 0.50)

    # Monitors & Chairs facing East (sitting on West side) and facing West (sitting on East side)
    for idx, sy in enumerate(seat_ys):
        # West side person faces East (+X -> monitor faces -X -> yaw=+90, chair faces +X -> yaw=-90)
        add_monitor(f"{prefix}_MonW_{idx}", xmid - 0.22, sy, 0.76, yaw_deg=90.0, is_imac=((idx, 'W') in imac_slots))
        add_chair(f"{prefix}_ChairW_{idx}", x0 - 0.36, sy, yaw_deg=-90.0, green_back=((idx, 'W') in green_chairs))
        # East side person faces West (-X -> monitor faces +X -> yaw=-90, chair faces -X -> yaw=+90)
        add_monitor(f"{prefix}_MonE_{idx}", xmid + 0.22, sy, 0.76, yaw_deg=-90.0, is_imac=((idx, 'E') in imac_slots))
        add_chair(f"{prefix}_ChairE_{idx}", x1 + 0.36, sy, yaw_deg=90.0, green_back=((idx, 'E') in green_chairs))

# 2. Build the 3 TRUE North-South Double-Sided Oak Desk Islands in Room B!
# (A) North-West Island (against North Wall under TV #1, X: 2.05..3.45, Y: 15.10..17.72)
build_ns_double_island(
    "RoomB_Desk_NW",
    x0=2.05, x1=3.45, y0=15.10, y1=17.72,
    seat_ys=[15.75, 17.00],
    imac_slots={(0, 'W')},
    green_chairs=(),
)

# (B) North-East Island (against North Wall under TV #3, X: 4.95..6.35, Y: 15.60..17.72)
build_ns_double_island(
    "RoomB_Desk_NE",
    x0=4.95, x1=6.35, y0=15.60, y1=17.72,
    seat_ys=[16.18, 17.15],
    imac_slots=(),
    green_chairs=(),
)

# (C) South-East Island (perpendicular to "未来·不止所想" mural, parallel to East Window, X: 5.05..6.45, Y: 12.25..14.95)
build_ns_double_island(
    "RoomB_Desk_SE",
    x0=5.05, x1=6.45, y0=12.25, y1=14.95,
    seat_ys=[12.95, 14.25],
    imac_slots={(1, 'W')},
    green_chairs={(0, 'E'), (1, 'W')},
)

# (D) South-West Blue-Wave Corner Single iMac Desk (East-West, X: 2.65..3.95, Y: 12.22..12.90)
add_box("RoomB_BlueWave_Top", 2.65, 3.95, 12.22, 12.90, 0.72, 0.76, mat_oak)
add_oak_pedestal("RoomB_BlueWave_PedW", 2.68, 3.12, 12.26, 12.86)
add_u_frame_leg_ns("RoomB_BlueWave_LegE", 3.91, 12.25, 12.87)
add_box("RoomB_BlueWave_Modesty", 3.12, 3.88, 12.82, 12.86, 0.25, 0.70, mat_dark_panel)
add_monitor("RoomB_BlueWave_iMac", 3.55, 12.58, 0.76, yaw_deg=180.0, is_imac=True)
add_chair("RoomB_BlueWave_Chair", 3.55, 13.30, yaw_deg=180.0)

# (E) West Entrance Geometric Floor Mat (matching IMG_8006)
add_box("RoomB_DoorMat", 0.14, 0.88, 15.65, 17.25, 0.002, 0.012, mat_doormat)

# (F) North Wall 3 Small Wall-Mounted TVs (aligned over NW desk, middle aisle, NE desk)
for idx, mx in enumerate([2.75, 4.20, 5.65]):
    add_box(f"RoomB_NorthWallTV_{idx+1}", mx - 0.42, mx + 0.42, 17.71, 17.78, 1.48, 1.98, mat_screen)

print("Rebuilt Room B with 3 North-South double-sided oak islands + SW BlueWave desk + doormat!", flush=True)

# 3. Export updated Pure-Mesh PBR Digital Twin GLB
if col_gs:
    for o in col_gs.objects:
        o.hide_viewport = True; o.hide_render = True
if col_guides:
    for o in col_guides.objects:
        o.hide_viewport = True; o.hide_render = True

bpy.ops.export_scene.gltf(
    filepath=GLB_PATH,
    export_format='GLB',
    use_visible=True,
    export_materials='EXPORT',
    export_image_format='JPEG',
)
print(f"Re-exported PBR Digital Twin GLB: {GLB_PATH} ({os.path.getsize(GLB_PATH)/1048576:.1f} MiB)", flush=True)

# 4. Render 2 fast Cycles CPU verification renders of Room B (Hero + East-looking-West matching IMG_7998!)
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.render.resolution_x = 960
scene.render.resolution_y = 600

# View 1: Hero_RoomB_Cam (NW looking SE)
cam_hero = bpy.data.objects.get("Hero_RoomB_Cam")
if cam_hero:
    scene.camera = cam_hero
    scene.render.filepath = os.path.join(RENDERS_DIR, "01_pbr_roomB.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered updated 01_pbr_roomB.png", flush=True)

# View 2: East-window looking West (matching IMG_7998.JPG!)
def look_at_quat(loc, target):
    fwd = (Vector(target) - Vector(loc)).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()
    return Matrix(((right.x, up.x, -fwd.x), (right.y, up.y, -fwd.y), (right.z, up.z, -fwd.z))).to_quaternion()

cam_tmp_data = bpy.data.cameras.new("Temp_EastCam")
cam_tmp_data.lens = 15.5
cam_tmp = bpy.data.objects.new("Temp_EastCam", cam_tmp_data)
cam_tmp.rotation_mode = 'QUATERNION'
cam_tmp.location = Vector((6.75, 15.25, 1.55))
cam_tmp.rotation_quaternion = look_at_quat(cam_tmp.location, Vector((1.20, 15.10, 1.25)))
scene.collection.objects.link(cam_tmp)
scene.camera = cam_tmp
scene.render.filepath = os.path.join(RENDERS_DIR, "05_pbr_roomB_from_east.png")
bpy.ops.render.render(write_still=True)
print("Rendered 05_pbr_roomB_from_east.png", flush=True)
bpy.data.objects.remove(cam_tmp, do_unlink=True)
bpy.data.cameras.remove(cam_tmp_data)

# 5. Restore 3DGS visibility, EEVEE engine & WalkthroughCam, and save compressed .blend
if col_gs:
    for o in col_gs.objects:
        o.hide_viewport = False; o.hide_render = False
if col_guides:
    for o in col_guides.objects:
        o.hide_viewport = False; o.hide_render = True
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
walk_cam = bpy.data.objects.get("WalkthroughCam")
if walk_cam:
    scene.camera = walk_cam
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
print(f"ROOM B FIX COMPLETE & SAVED: {BLEND_PATH} ({os.path.getsize(BLEND_PATH)/1048576:.1f} MiB)", flush=True)
