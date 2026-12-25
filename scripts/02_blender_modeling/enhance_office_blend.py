import bpy, bmesh, json, math, os
from mathutils import Vector

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
PBR_DIR = os.path.join(ROOT, "blender", "bigspace", "textures", "pbr")
BLEND_IN = os.path.join(OUT, "office_unified_space.blend")
BLEND_BACKUP = os.path.join(OUT, "office_unified_space_raw_3dgs.blend")

with open(os.path.join(OUT, "transforms.json")) as f:
    TRANSFORMS = json.load(f)

bpy.ops.wm.open_mainfile(filepath=BLEND_IN)
# Save a backup of the pure-3DGS version first
if not os.path.exists(BLEND_BACKUP):
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_BACKUP, compress=True)

scene = bpy.context.scene

# Remove previous enhanced collections if re-running
for cname in ("05_Architectural_Shell_PBR", "06_Lighting_and_Fixtures"):
    if cname in bpy.data.collections:
        col = bpy.data.collections[cname]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col)

col_arch = bpy.data.collections.new("05_Architectural_Shell_PBR")
col_lgt = bpy.data.collections.new("06_Lighting_and_Fixtures")
scene.collection.children.link(col_arch)
scene.collection.children.link(col_lgt)

# ==============================================================================
# 1. PBR Materials using local Poly Haven CC0 textures
# ==============================================================================
def load_img(fname, colorspace='sRGB'):
    p = os.path.join(PBR_DIR, fname)
    if not os.path.exists(p):
        return None
    img = bpy.data.images.load(p, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img

def make_pbr_mat(name, diff_file=None, rough_file=None, norm_file=None,
                 base_color=(0.8, 0.8, 0.8, 1.0), roughness=0.5, metallic=0.0,
                 uv_scale=(1.0, 1.0, 1.0), bump_strength=0.35):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if diff_file or rough_file or norm_file:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = uv_scale
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        if diff_file:
            img = load_img(diff_file, 'sRGB')
            if img:
                t = nt.nodes.new("ShaderNodeTexImage")
                t.image = img
                t.projection = 'BOX'
                t.projection_blend = 0.2
                nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
                nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if rough_file:
            img = load_img(rough_file, 'Non-Color')
            if img:
                t = nt.nodes.new("ShaderNodeTexImage")
                t.image = img
                t.projection = 'BOX'
                t.projection_blend = 0.2
                nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
                nt.links.new(t.outputs["Color"], bsdf.inputs["Roughness"])
        if norm_file:
            img = load_img(norm_file, 'Non-Color')
            if img:
                t = nt.nodes.new("ShaderNodeTexImage")
                t.image = img
                t.projection = 'BOX'
                t.projection_blend = 0.2
                nrm = nt.nodes.new("ShaderNodeNormalMap")
                nrm.inputs["Strength"].default_value = bump_strength
                nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
                nt.links.new(t.outputs["Color"], nrm.inputs["Color"])
                nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def make_emission_mat(name, color=(1.0, 0.96, 0.90, 1.0), strength=4.0):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat

def make_glass_mat(name):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.94, 0.95, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.48
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.90
    bsdf.inputs["Alpha"].default_value = 0.20
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

mat_floor = make_pbr_mat(
    "Mat_OakFloor_PBR",
    diff_file="floor_light_diffuse_2k.jpg",
    rough_file="oak_wood_planks_Rough_2k.jpg",
    norm_file="oak_wood_planks_nor_gl_2k.jpg",
    uv_scale=(0.35, 0.35, 0.35),
    bump_strength=0.25,
)
mat_wall = make_pbr_mat(
    "Mat_PlasterWall_PBR",
    diff_file="painted_plaster_wall_Diffuse_1k.jpg",
    rough_file="painted_plaster_wall_Rough_1k.jpg",
    norm_file="painted_plaster_wall_nor_gl_1k.jpg",
    base_color=(0.90, 0.89, 0.86, 1.0),
    uv_scale=(0.45, 0.45, 0.45),
    bump_strength=0.15,
)
mat_ceil = make_pbr_mat("Mat_Ceiling_White", base_color=(0.92, 0.92, 0.90, 1.0), roughness=0.82)
mat_baseboard = make_pbr_mat("Mat_Baseboard_Grey", base_color=(0.24, 0.25, 0.27, 1.0), roughness=0.55)
mat_dark_door = make_pbr_mat(
    "Mat_DarkDoor_Wood",
    diff_file="oak_dark_diffuse_1k.jpg",
    rough_file="oak_veneer_01_Rough_1k.jpg",
    norm_file="oak_veneer_01_nor_gl_1k.jpg",
    base_color=(0.18, 0.11, 0.08, 1.0),
    uv_scale=(0.6, 0.6, 0.6),
    bump_strength=0.25,
)
mat_bronze_frame = make_pbr_mat("Mat_BlackBronze_Frame", base_color=(0.07, 0.06, 0.055, 1.0), roughness=0.30, metallic=0.82)
mat_alu_window = make_pbr_mat("Mat_Alu_WindowFrame", base_color=(0.55, 0.56, 0.58, 1.0), roughness=0.35, metallic=0.75)
mat_radiator = make_pbr_mat("Mat_CastIron_Radiator", base_color=(0.45, 0.46, 0.48, 1.0), roughness=0.45, metallic=0.65)
mat_glass = make_glass_mat("Mat_Arch_Glass")
mat_led = make_emission_mat("Mat_LED_Linear", color=(1.0, 0.97, 0.92, 1.0), strength=6.5)
mat_daylight = make_emission_mat("Mat_Window_DaylightBackdrop", color=(1.0, 0.93, 0.84, 1.0), strength=1.45)

# World HDRI (subtle daylight reflections for glass/floor while keeping 3DGS colors true)
hdr_path = os.path.join(PBR_DIR, "suburban_garden_2k.hdr")
if os.path.exists(hdr_path) and scene.world:
    nt = scene.world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.35
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdr_path, check_existing=True)
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

# ==============================================================================
# 2. Helper to create clean architectural boxes in col_arch / col_lgt
# ==============================================================================
def add_box(name, xmin, xmax, ymin, ymax, zmin, zmax, mat, col=col_arch):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    cx, cy, cz = (xmin + xmax) * 0.5, (ymin + ymax) * 0.5, (zmin + zmax) * 0.5
    sx, sy, sz = xmax - xmin, ymax - ymin, zmax - zmin
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj

# ==============================================================================
# 3. Architectural Shell (slightly offset 3cm outward so it seals holes without z-fighting)
# ==============================================================================
# Continuous Oak Floor (Z = -0.025 -> -0.085)
add_box("Arch_Floor_Oak", -0.10, 7.30, -0.10, 17.90, -0.085, -0.025, mat_floor)

# Continuous Ceiling Slab (Z = 3.62 -> 3.74)
add_box("Arch_Ceiling_Slab", -0.10, 7.30, -0.10, 17.90, 3.62, 3.74, mat_ceil)
# Slightly dropped Corridor ceiling (matching video)
add_box("Arch_Corridor_CeilingDrop", -0.04, 2.48, 8.38, 12.02, 3.38, 3.62, mat_ceil)

# Structural Ceiling Beams (West-to-East across Room A and Room B)
for i, y_beam in enumerate([2.80, 5.60, 8.40, 12.00, 14.90]):
    add_box(f"Arch_Beam_{i+1}", -0.04, 7.24, y_beam - 0.18, y_beam + 0.18, 3.25, 3.62, mat_ceil)

# Perimeter Walls (offset outward 3-4cm)
add_box("Arch_Wall_West",  -0.16, -0.04, -0.10, 17.90, -0.03, 3.65, mat_wall)
add_box("Arch_Wall_South", -0.10,  7.30, -0.16, -0.04, -0.03, 3.65, mat_wall)
add_box("Arch_Wall_North", -0.10,  7.30, 17.84, 17.96, -0.03, 3.65, mat_wall)

# Dividing Walls (South & North of Glass Meeting Room, leaving Corridor X=0..2.45 open)
add_box("Arch_Wall_RoomA_NorthScreen",  2.45, 7.24,  8.34,  8.46, -0.03, 3.62, mat_wall)
add_box("Arch_Header_RoomA_Archway",   -0.04, 2.48,  8.34,  8.46,  2.72, 3.62, mat_wall)
add_box("Arch_Wall_RoomB_SouthMural",   2.45, 7.24, 11.94, 12.06, -0.03, 3.62, mat_wall)
add_box("Arch_Header_Corridor_North",  -0.04, 2.48, 11.94, 12.06,  2.88, 3.62, mat_wall)

# Baseboards along West, South, North walls
add_box("Arch_Baseboard_West",  -0.04, -0.015, 0.0, 17.80, -0.025, 0.10, mat_baseboard)
add_box("Arch_Baseboard_South",  0.0,   7.20, -0.04, -0.015, -0.025, 0.10, mat_baseboard)
add_box("Arch_Baseboard_North",  0.0,   7.20, 17.815, 17.84, -0.025, 0.10, mat_baseboard)

# East Continuous Window Wall (X = 7.22) + Mullions + Knee Wall + Radiators + Warm Daylight Backdrop
add_box("Arch_East_KneeWall",      7.20, 7.36, -0.05, 17.85, -0.03, 0.88, mat_wall)
add_box("Arch_East_WindowHeader",  7.20, 7.36, -0.05, 17.85,  3.15, 3.65, mat_wall)
add_box("Arch_East_WindowSill",    7.16, 7.38, -0.05, 17.85,  0.86, 0.91, mat_ceil)
# Vertical aluminum mullions every ~1.2m
for i in range(16):
    ym = 0.0 + i * (17.80 / 15.0)
    add_box(f"Arch_East_Mullion_{i:02d}", 7.22, 7.30, ym - 0.03, ym + 0.03, 0.90, 3.16, mat_alu_window)
# Horizontal transoms
add_box("Arch_East_Transom_Low",  7.22, 7.30, 0.0, 17.80, 1.55, 1.60, mat_alu_window)
add_box("Arch_East_Transom_High", 7.22, 7.30, 0.0, 17.80, 2.55, 2.60, mat_alu_window)
# Exterior safety railing + Warm daylight emission backdrop (eliminates black window void!)
add_box("Arch_East_Railing_Top",  7.38, 7.42, 0.0, 17.80, 1.18, 1.22, mat_alu_window)
add_box("Arch_East_DaylightPlane", 8.60, 8.65, -0.50, 18.30, 0.50, 3.80, mat_daylight)
# Cast-iron radiators under East windows
for idx, (y0, y1) in enumerate([(1.2, 2.4), (5.8, 7.0), (13.0, 14.0)]):
    add_box(f"Arch_Radiator_{idx+1}", 7.05, 7.18, y0, y1, 0.08, 0.72, mat_radiator)

# Glass Meeting Room Partition & Double Doors (X = 2.45, Y: 8.40..12.00)
add_box("Arch_GlassRoom_TopRail",    2.42, 2.49,  8.40, 12.00, 2.38, 2.46, mat_bronze_frame)
add_box("Arch_GlassRoom_BotRail",    2.42, 2.49,  8.40,  9.55, -0.02, 0.06, mat_bronze_frame)
add_box("Arch_GlassRoom_BotRail2",   2.42, 2.49, 10.85, 12.00, -0.02, 0.06, mat_bronze_frame)
add_box("Arch_GlassRoom_HeaderWall", 2.41, 2.50,  8.40, 12.00, 2.46, 3.55, mat_wall)
for idx, y_post in enumerate([8.43, 9.55, 10.20, 10.85, 11.97]):
    add_box(f"Arch_GlassRoom_Post_{idx+1}", 2.42, 2.49, y_post - 0.03, y_post + 0.03, -0.02, 2.42, mat_bronze_frame)
# Glass door handles
add_box("Arch_GlassDoor_Handle_S", 2.38, 2.52, 10.12, 10.15, 0.90, 1.50, mat_bronze_frame)
add_box("Arch_GlassDoor_Handle_N", 2.38, 2.52, 10.25, 10.28, 0.90, 1.50, mat_bronze_frame)
# Real Glass Panes
add_box("Arch_GlassRoom_Pane_S",  2.45, 2.465,  8.46,  9.52, 0.06, 2.38, mat_glass)
add_box("Arch_GlassRoom_Door_S",  2.45, 2.465,  9.58, 10.17, 0.02, 2.38, mat_glass)
add_box("Arch_GlassRoom_Door_N",  2.45, 2.465, 10.23, 10.82, 0.02, 2.38, mat_glass)
add_box("Arch_GlassRoom_Pane_N",  2.45, 2.465, 10.88, 11.94, 0.06, 2.38, mat_glass)

# Real Dark Brown Doors (Room A West Door & Room B Main Entrance Door)
add_box("Arch_Door_RoomA_West",    -0.05, 0.01,  7.18,  8.04, -0.02, 2.25, mat_dark_door)
add_box("Arch_Door_RoomB_Main",    -0.05, 0.01, 15.85, 17.15, -0.02, 2.35, mat_dark_door)
add_box("Arch_Door_RoomB_Transom", -0.05, 0.02, 15.85, 17.15,  2.35, 2.65, mat_bronze_frame)

# ==============================================================================
# 4. Ceiling Linear LED Fixtures & Soft Interior Area Lights
# ==============================================================================
LED_POSITIONS = [
    # Room A (2 rows)
    (2.1, 2.2, 3.05, 1.4, 0.07), (2.1, 5.2, 3.05, 1.4, 0.07),
    (5.2, 2.2, 3.05, 1.4, 0.07), (5.2, 5.2, 3.05, 1.4, 0.07),
    # Corridor
    (1.22, 9.4, 2.95, 1.2, 0.07), (1.22, 11.4, 2.95, 1.2, 0.07),
    # Room B
    (2.4, 14.8, 3.05, 1.4, 0.07), (5.2, 14.8, 3.05, 1.4, 0.07),
]
for idx, (lx, ly, lz, length, width) in enumerate(LED_POSITIONS):
    add_box(f"Fixture_LED_Housing_{idx+1}", lx - width/2, lx + width/2, ly - length/2, ly + length/2, lz + 0.02, lz + 0.06, mat_bronze_frame, col_lgt)
    add_box(f"Fixture_LED_Glow_{idx+1}",    lx - width/2, lx + width/2, ly - length/2, ly + length/2, lz, lz + 0.02, mat_led, col_lgt)

# Soft Area Lights for realistic PBR shading on the floor, walls & glass doors
AREA_LIGHTS = [
    ("Light_RoomA_South", (3.6, 2.5, 3.15), 220, 4.0, 3.0, (1.0, 0.96, 0.91)),
    ("Light_RoomA_North", (3.6, 6.2, 3.15), 220, 4.0, 3.0, (1.0, 0.96, 0.91)),
    ("Light_Corridor",    (1.2, 10.2, 3.00), 110, 1.8, 3.0, (1.0, 0.93, 0.85)),
    ("Light_MeetingRoom", (4.8, 10.2, 3.15), 140, 2.6, 2.2, (1.0, 0.97, 0.93)),
    ("Light_RoomB_Main",  (3.6, 15.0, 3.15), 260, 4.5, 3.8, (1.0, 0.95, 0.88)),
]
for name, loc, energy, sx, sy, col_rgb in AREA_LIGHTS:
    ld = bpy.data.lights.new(name, type='AREA')
    ld.energy = energy
    ld.shape = 'RECTANGLE'
    ld.size = sx
    ld.size_y = sy
    ld.color = col_rgb
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    col_lgt.objects.link(lo)

# ==============================================================================
# 5. Non-Destructive Geometry Nodes Modifier for Live 3DGS Box-Clip & Opacity Filter
# ==============================================================================
GN_NAME = "GN_3DGS_BoxClip_Filter"
if GN_NAME in bpy.data.node_groups:
    bpy.data.node_groups.remove(bpy.data.node_groups[GN_NAME])

ng = bpy.data.node_groups.new(GN_NAME, 'GeometryNodeTree')
iface = ng.interface
iface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
iface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')

def add_float_sock(name, default):
    s = iface.new_socket(name, in_out='INPUT', socket_type='NodeSocketFloat')
    s.default_value = default
    return s

add_float_sock("X Min", -1.0)
add_float_sock("X Max", 8.0)
add_float_sock("Y Min", -1.0)
add_float_sock("Y Max", 19.0)
add_float_sock("Z Min", -0.1)
add_float_sock("Z Max", 3.85)
add_float_sock("Min Opacity Logit", -2.5)

nodes = ng.nodes
links = ng.links
n_in = nodes.new("NodeGroupInput"); n_in.location = (-800, 0)
n_out = nodes.new("NodeGroupOutput"); n_out.location = (600, 0)

n_pos = nodes.new("GeometryNodeInputPosition"); n_pos.location = (-800, -250)
n_sep = nodes.new("ShaderNodeSeparateXYZ"); n_sep.location = (-600, -250)
links.new(n_pos.outputs["Position"], n_sep.inputs["Vector"])

def cmp_lt(val_sock, thr_sock, x, y):
    n = nodes.new("FunctionNodeCompare")
    n.data_type = 'FLOAT'; n.operation = 'LESS_THAN'
    n.location = (x, y)
    links.new(val_sock, n.inputs["A"])
    links.new(thr_sock, n.inputs["B"])
    return n.outputs["Result"]

def cmp_gt(val_sock, thr_sock, x, y):
    n = nodes.new("FunctionNodeCompare")
    n.data_type = 'FLOAT'; n.operation = 'GREATER_THAN'
    n.location = (x, y)
    links.new(val_sock, n.inputs["A"])
    links.new(thr_sock, n.inputs["B"])
    return n.outputs["Result"]

def bool_or(a, b, x, y):
    n = nodes.new("FunctionNodeBooleanMath")
    n.operation = 'OR'
    n.location = (x, y)
    links.new(a, n.inputs[0])
    links.new(b, n.inputs[1])
    return n.outputs["Boolean"]

out_x = bool_or(cmp_lt(n_sep.outputs["X"], n_in.outputs["X Min"], -350, -100),
                cmp_gt(n_sep.outputs["X"], n_in.outputs["X Max"], -350, -220), -120, -160)
out_y = bool_or(cmp_lt(n_sep.outputs["Y"], n_in.outputs["Y Min"], -350, -360),
                cmp_gt(n_sep.outputs["Y"], n_in.outputs["Y Max"], -350, -480), -120, -420)
out_z = bool_or(cmp_lt(n_sep.outputs["Z"], n_in.outputs["Z Min"], -350, -620),
                cmp_gt(n_sep.outputs["Z"], n_in.outputs["Z Max"], -350, -740), -120, -680)
out_box = bool_or(bool_or(out_x, out_y, 80, -260), out_z, 220, -420)

n_del = nodes.new("GeometryNodeDeleteGeometry"); n_del.location = (380, 0)
n_del.domain = 'POINT'
links.new(n_in.outputs["Geometry"], n_del.inputs["Geometry"])
links.new(out_box, n_del.inputs["Selection"])
links.new(n_del.outputs["Geometry"], n_out.inputs["Geometry"])

# Attach modifier to all 6 SHARP 3DGS PointCloud objects with their exact clip bounds
NAME_TO_KEY = {
    "01_RoomB_Main_Mural_IMG11": "IMG11_roomB_E",
    "02_RoomB_West_TV_Door_IMG14": "IMG14_roomB_W",
    "03_Corridor_IMG01": "IMG01_corridor",
    "04_Glass_MeetingRoom_IMG02": "IMG02_meeting",
    "05_RoomA_WhiteDesks_Bookshelf_IMG03": "IMG03_roomA_S",
    "06_RoomA_NorthScreen_Doorway_IMG08": "IMG08_roomA_N",
}
for obj_name, key in NAME_TO_KEY.items():
    obj = bpy.data.objects.get(obj_name)
    if not obj:
        continue
    for m in list(obj.modifiers):
        if m.name == "Live_BoxClip":
            obj.modifiers.remove(m)
    ng_view = ng.copy()
    ng_view.name = f"GN_BoxClip_{key}"
    xmin, xmax, ymin, ymax, zmin, zmax = TRANSFORMS[key]["clip_world"]
    vals = {
        "X Min": float(xmin), "X Max": float(xmax),
        "Y Min": float(ymin), "Y Max": float(ymax),
        "Z Min": float(zmin), "Z Max": float(zmax),
    }
    for s in ng_view.interface.items_tree:
        if s.in_out == 'INPUT' and s.name in vals:
            s.default_value = vals[s.name]
    mod = obj.modifiers.new("Live_BoxClip", 'NODES')
    mod.node_group = ng_view
    print(f"Attached Live_BoxClip Geometry Nodes ({ng_view.name}) to {obj_name}", flush=True)

# Pack PBR images so the .blend is 100% self-contained
try:
    bpy.ops.file.pack_all()
except Exception as e:
    print("Pack note:", e)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_IN, compress=True)
print(f"Saved enhanced hybrid Blender scene: {BLEND_IN} ({os.path.getsize(BLEND_IN)/1048576:.1f} MiB)", flush=True)
