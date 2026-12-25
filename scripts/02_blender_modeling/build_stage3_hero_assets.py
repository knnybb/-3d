import bpy, bmesh, math, os, random
from mathutils import Vector, Euler

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
TEX_DIR = os.path.join(ROOT, "blender", "bigspace", "textures")
PBR_DIR = os.path.join(TEX_DIR, "pbr")
RENDERS_DIR = os.path.join(OUT, "renders")
BLEND_PATH = os.path.join(OUT, "office_unified_space.blend")
GLB_PATH = os.path.join(OUT, "office_pbr_twin.glb")
os.makedirs(RENDERS_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

# Clean old Stage 3 collection if re-running
if "07_Hero_Furniture_and_Decals" in bpy.data.collections:
    col_old = bpy.data.collections["07_Hero_Furniture_and_Decals"]
    for obj in list(col_old.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(col_old)

col_furn = bpy.data.collections.new("07_Hero_Furniture_and_Decals")
scene.collection.children.link(col_furn)
col_arch = bpy.data.collections.get("05_Architectural_Shell_PBR") or col_furn
col_lgt = bpy.data.collections.get("06_Lighting_and_Fixtures") or col_furn

# ==============================================================================
# 1. Additional Studio PBR & Decal Materials
# ==============================================================================
def load_img(path, colorspace='sRGB'):
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img

def make_mat(name, base_color=(0.8, 0.8, 0.8, 1.0), roughness=0.5, metallic=0.0,
             diff_path=None, rough_path=None, norm_path=None, uv_scale=(1.0, 1.0, 1.0),
             bump_str=0.25, emission=None, emission_str=0.0):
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
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_str
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if diff_path or rough_path or norm_path:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = uv_scale
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        if diff_path:
            img = load_img(diff_path, 'sRGB')
            if img:
                t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
                t.projection = 'BOX'; t.projection_blend = 0.2
                nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
                nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if rough_path:
            img = load_img(rough_path, 'Non-Color')
            if img:
                t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
                t.projection = 'BOX'; t.projection_blend = 0.2
                nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
                nt.links.new(t.outputs["Color"], bsdf.inputs["Roughness"])
        if norm_path:
            img = load_img(norm_path, 'Non-Color')
            if img:
                t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
                t.projection = 'BOX'; t.projection_blend = 0.2
                nrm = nt.nodes.new("ShaderNodeNormalMap"); nrm.inputs["Strength"].default_value = bump_str
                nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
                nt.links.new(t.outputs["Color"], nrm.inputs["Color"])
                nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def make_decal_mat(name, img_path, use_alpha=True, emission_str=0.0):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.65
    img = load_img(img_path, 'sRGB')
    if img:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
        t.extension = 'CLIP'
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if use_alpha:
            nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
        if emission_str > 0 and "Emission Color" in bsdf.inputs:
            nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emission_str
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

mat_oak = make_mat(
    "Mat_Oak_Furniture",
    diff_path=os.path.join(PBR_DIR, "oak_veneer_01_Diffuse_1k.jpg"),
    rough_path=os.path.join(PBR_DIR, "oak_veneer_01_Rough_1k.jpg"),
    norm_path=os.path.join(PBR_DIR, "oak_veneer_01_nor_gl_1k.jpg"),
    uv_scale=(0.8, 0.8, 0.8), bump_str=0.2,
)
mat_white_desk = make_mat("Mat_White_Desk", base_color=(0.93, 0.93, 0.92, 1.0), roughness=0.35)
mat_green_div  = make_mat("Mat_OliveGreen_Divider", base_color=(0.48, 0.56, 0.16, 1.0), roughness=0.82)
mat_black_mtl  = make_mat("Mat_Black_Metal", base_color=(0.06, 0.06, 0.065, 1.0), roughness=0.32, metallic=0.85)
mat_screen     = make_mat("Mat_Screen_Glossy", base_color=(0.02, 0.02, 0.025, 1.0), roughness=0.08, metallic=0.1)
mat_silver     = make_mat("Mat_Apple_Silver", base_color=(0.76, 0.78, 0.80, 1.0), roughness=0.22, metallic=0.92)
mat_mesh_chair = make_mat("Mat_Chair_BlackMesh", base_color=(0.08, 0.08, 0.085, 1.0), roughness=0.78)
mat_cream_ac   = make_mat("Mat_Cream_AC", base_color=(0.86, 0.83, 0.76, 1.0), roughness=0.38)
mat_white_ac   = make_mat("Mat_White_AC", base_color=(0.93, 0.93, 0.94, 1.0), roughness=0.32)
mat_plant      = make_mat("Mat_Plant_Green", base_color=(0.14, 0.34, 0.11, 1.0), roughness=0.65)
mat_cardboard  = make_mat("Mat_Cardboard", base_color=(0.58, 0.44, 0.28, 1.0), roughness=0.85)
mat_cream_sofa = make_mat("Mat_Cream_Armchair", base_color=(0.88, 0.83, 0.72, 1.0), roughness=0.75)
mat_gold_frame = make_mat("Mat_Award_Gold", base_color=(0.85, 0.68, 0.22, 1.0), roughness=0.30, metallic=0.75)
mat_fan_white  = make_mat("Mat_Fan_White", base_color=(0.92, 0.92, 0.92, 1.0), roughness=0.35)

# Book colors
BOOK_MATS = [
    make_mat("Mat_Book_Navy",  base_color=(0.10, 0.18, 0.38, 1.0), roughness=0.7),
    make_mat("Mat_Book_Red",   base_color=(0.55, 0.12, 0.12, 1.0), roughness=0.7),
    make_mat("Mat_Book_White", base_color=(0.88, 0.87, 0.83, 1.0), roughness=0.75),
    make_mat("Mat_Book_Teal",  base_color=(0.12, 0.38, 0.38, 1.0), roughness=0.7),
    make_mat("Mat_Book_Ochre", base_color=(0.72, 0.52, 0.16, 1.0), roughness=0.7),
]

# Real photo decals
mat_redwall = make_decal_mat("Mat_Decal_RedWall", os.path.join(TEX_DIR, "redwall_decal_alpha.png"), use_alpha=True)
mat_bluelogo = make_decal_mat("Mat_Decal_BlueLogo", os.path.join(TEX_DIR, "bluelogo_decal_alpha.png"), use_alpha=True)
mat_poster = make_decal_mat("Mat_Decal_MeetingPoster", os.path.join(TEX_DIR, "meeting_poster.jpg"), use_alpha=False)
mat_window_photo = make_decal_mat("Mat_Window_RealView", os.path.join(TEX_DIR, "window_view.jpg"), use_alpha=False, emission_str=1.6)

# Upgrade the East Window Daylight Plane with real autumn window_view.jpg photo!
old_day = bpy.data.objects.get("Arch_East_DaylightPlane")
if old_day:
    bpy.data.objects.remove(old_day, do_unlink=True)

# ==============================================================================
# 2. Geometry Builders
# ==============================================================================
def add_box(name, xmin, xmax, ymin, ymax, zmin, zmax, mat, col=col_furn):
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
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj

def add_cyl(name, loc, radius, depth, mat, col=col_furn, segs=16, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(mesh); bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot)
    col.objects.link(obj)
    return obj

def add_uv_plane(name, corners, mat, col=col_furn):
    # corners: [bottom-left, bottom-right, top-right, top-left] in world coords
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(c)) for c in corners]
    face = bm.faces.new(vs)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh); bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj

# Real photo window backdrop outside East windows (facing -X into the office)
add_uv_plane(
    "Arch_East_WindowBackdrop_Photo",
    [(8.40, 18.2, 0.50), (8.40, -0.4, 0.50), (8.40, -0.4, 3.80), (8.40, 18.2, 3.80)],
    mat_window_photo, col_arch
)

# ==============================================================================
# 3. Real Photo Wall Decals (Mural, Blue Logo, Meeting Room Posters)
# ==============================================================================
# Room B South Wall: "未来·不止所想" (faces +Y into Room B)
add_uv_plane(
    "Decal_RoomB_RedBlueMural",
    [(7.05, 12.08, 0.45), (2.52, 12.08, 0.45), (2.52, 12.08, 3.15), (7.05, 12.08, 3.15)],
    mat_redwall, col_furn
)
# Room A South Wall: Blue Round Logo (faces +Y into Room A)
add_uv_plane(
    "Decal_RoomA_BlueRoundLogo",
    [(4.45, 0.01, 1.55), (2.75, 0.01, 1.55), (2.75, 0.01, 2.95), (4.45, 0.01, 2.95)],
    mat_bluelogo, col_furn
)
# Glass Meeting Room South Wall: "融通技术 致知笃行" posters (faces +Y into Meeting Room)
add_uv_plane(
    "Decal_MeetingRoom_Posters",
    [(6.25, 8.48, 1.15), (3.00, 8.48, 1.15), (3.00, 8.48, 2.75), (6.25, 8.48, 2.75)],
    mat_poster, col_furn
)

# ==============================================================================
# 4. Composite Furniture Helpers (Monitors, iMacs, Chairs, Desks, Fans, AC)
# ==============================================================================
def add_monitor(prefix, cx, cy, z_desk, yaw_deg=0.0, is_imac=False, w=0.58, h=0.35):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, z_desk))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)

    body_mat = mat_silver if is_imac else mat_black_mtl
    # Base + Stand
    b = add_box(f"{prefix}_Base", -0.10, 0.10, -0.08, 0.08, 0.0, 0.015, body_mat)
    st = add_box(f"{prefix}_Stand", -0.03, 0.03, -0.02, 0.02, 0.015, 0.14, body_mat)
    # Screen panel (facing +Y local)
    pnl = add_box(f"{prefix}_Panel", -w/2, w/2, -0.015, 0.015, 0.11, 0.11 + h, body_mat)
    scr = add_box(f"{prefix}_Screen", -w/2 + 0.012, w/2 - 0.012, 0.014, 0.018, 0.125, 0.10 + h, mat_screen)
    # Keyboard
    kb = add_box(f"{prefix}_KB", -0.18, 0.18, 0.14, 0.27, 0.0, 0.018, mat_silver if is_imac else mat_black_mtl)
    for o in (b, st, pnl, scr, kb):
        o.parent = parent

def add_chair(prefix, cx, cy, yaw_deg=0.0):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, 0.0))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    # 5-star base + gas lift + seat + curved backrest (facing +Y local)
    base = add_cyl(f"{prefix}_Base", (0, 0, 0.06), 0.28, 0.04, mat_black_mtl, segs=10)
    lift = add_cyl(f"{prefix}_Lift", (0, 0, 0.25), 0.028, 0.36, mat_black_mtl, segs=10)
    seat = add_box(f"{prefix}_Seat", -0.24, 0.24, -0.23, 0.23, 0.43, 0.49, mat_mesh_chair)
    back = add_box(f"{prefix}_Back", -0.22, 0.22, -0.24, -0.19, 0.50, 0.96, mat_mesh_chair)
    armL = add_box(f"{prefix}_ArmL", -0.26, -0.22, -0.18, 0.15, 0.62, 0.66, mat_black_mtl)
    armR = add_box(f"{prefix}_ArmR",  0.22,  0.26, -0.18, 0.15, 0.62, 0.66, mat_black_mtl)
    for o in (base, lift, seat, back, armL, armR):
        o.parent = parent

def add_ceiling_fan(prefix, cx, cy, z=3.20):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, z))
    col_lgt.objects.link(parent)
    rod = add_cyl(f"{prefix}_Rod", (0, 0, 0.20), 0.015, 0.42, mat_fan_white, col_lgt, segs=10)
    hub = add_cyl(f"{prefix}_Hub", (0, 0, 0.0), 0.10, 0.07, mat_fan_white, col_lgt, segs=16)
    rod.parent = parent; hub.parent = parent
    for k in range(3):
        ang = math.radians(k * 120)
        bx, by = math.cos(ang) * 0.34, math.sin(ang) * 0.34
        bl = add_box(f"{prefix}_Blade_{k}", -0.26, 0.26, -0.055, 0.055, -0.006, 0.006, mat_fan_white, col_lgt)
        bl.location = Vector((bx, by, 0.0))
        bl.rotation_euler = Euler((0, 0, ang))
        bl.parent = parent

def add_standing_ac(prefix, cx, cy, yaw_deg, mat_body, with_plant=False):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, 0.0))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    body = add_box(f"{prefix}_Body", -0.24, 0.24, -0.18, 0.18, 0.0, 1.78, mat_body)
    vent = add_box(f"{prefix}_Vent", -0.19, 0.19, 0.175, 0.19, 1.32, 1.66, mat_black_mtl)
    body.parent = parent; vent.parent = parent
    if with_plant:
        pot = add_cyl(f"{prefix}_Pot", (0, 0, 1.88), 0.13, 0.20, mat_cardboard, segs=12)
        fol = add_cyl(f"{prefix}_Plant", (0, 0, 2.08), 0.24, 0.26, mat_plant, segs=10)
        pot.parent = parent; fol.parent = parent

# ==============================================================================
# 5. ROOM A FURNITURE (Y: 0.0 .. 8.40)
# ==============================================================================
# 5A. 11-Bay Floor-to-Ceiling Wooden Bookshelf along West Wall (X: 0..0.40, Y: 0.45..7.05)
add_box("RoomA_Bookshelf_Back", 0.00, 0.03, 0.45, 7.05, 0.0, 2.55, mat_oak)
add_box("RoomA_Bookshelf_LowerCab", 0.03, 0.40, 0.45, 7.05, 0.0, 0.80, mat_oak)
for zh in [0.80, 1.38, 1.96, 2.53]:
    add_box(f"RoomA_Bookshelf_Shelf_{zh:.2f}", 0.03, 0.38, 0.45, 7.05, zh, zh + 0.025, mat_oak)
for i in range(12):
    yy = 0.45 + i * (6.60 / 11.0)
    add_box(f"RoomA_Bookshelf_Div_{i:02d}", 0.03, 0.38, yy - 0.012, yy + 0.012, 0.80, 2.55, mat_oak)
# Populate shelves with colorful book stacks
rng = random.Random(42)
for bay in range(11):
    y0 = 0.48 + bay * (6.60 / 11.0)
    for row_z in [0.83, 1.41, 1.99]:
        if rng.random() < 0.85:
            bw = rng.uniform(0.28, 0.48)
            bh = rng.uniform(0.22, 0.32)
            add_box(f"RoomA_Books_{bay}_{row_z:.1f}", 0.08, 0.30, y0 + 0.03, y0 + 0.03 + bw, row_z, row_z + bh, rng.choice(BOOK_MATS))

# 5B. Cream Armchair in SW corner
add_box("RoomA_Armchair_Seat", 0.55, 1.30, 0.35, 1.10, 0.0, 0.44, mat_cream_sofa)
add_box("RoomA_Armchair_Back", 0.55, 1.30, 0.25, 0.45, 0.44, 0.98, mat_cream_sofa)

# 5C. Room A Row 1 — Center-West Double-Sided White Desk Island + Olive-Green Dividers
add_box("RoomA_DeskIsland1_Top", 1.75, 3.05, 1.30, 6.70, 0.72, 0.755, mat_white_desk)
add_box("RoomA_DeskIsland1_Div", 2.38, 2.42, 1.35, 6.65, 0.755, 1.12, mat_green_div)
for ly in [1.35, 3.10, 4.85, 6.65]:
    add_box(f"RoomA_Desk1_Leg_{ly:.1f}", 1.78, 3.02, ly - 0.02, ly + 0.02, 0.0, 0.72, mat_white_desk)
for idx, my in enumerate([1.95, 3.30, 4.65, 6.00]):
    # West side facing East (-90 deg yaw)
    add_monitor(f"RoomA_Mon1W_{idx}", 2.20, my, 0.755, yaw_deg=90.0, is_imac=(idx == 0))
    add_chair(f"RoomA_Chair1W_{idx}", 1.32, my, yaw_deg=-90.0)
    # East side facing West (+90 deg yaw)
    add_monitor(f"RoomA_Mon1E_{idx}", 2.60, my, 0.755, yaw_deg=-90.0)
    add_chair(f"RoomA_Chair1E_{idx}", 3.48, my, yaw_deg=90.0)

# 5D. Room A Row 2 — East Window-Side White Desks + Olive-Green Dividers
add_box("RoomA_DeskIsland2_Top", 4.95, 6.25, 1.50, 6.50, 0.72, 0.755, mat_white_desk)
add_box("RoomA_DeskIsland2_Div", 5.58, 5.62, 1.55, 6.45, 0.755, 1.12, mat_green_div)
for ly in [1.55, 3.20, 4.85, 6.45]:
    add_box(f"RoomA_Desk2_Leg_{ly:.1f}", 4.98, 6.22, ly - 0.02, ly + 0.02, 0.0, 0.72, mat_white_desk)
for idx, my in enumerate([2.20, 3.80, 5.40]):
    add_monitor(f"RoomA_Mon2W_{idx}", 5.40, my, 0.755, yaw_deg=90.0)
    add_chair(f"RoomA_Chair2W_{idx}", 4.52, my, yaw_deg=-90.0)

# 5E. Room A North Wall: Large Black Screen + Console Table + Awards + White Cabinet
add_box("RoomA_LargeScreen", 3.15, 6.65, 8.26, 8.34, 1.35, 2.78, mat_screen)
add_box("RoomA_ConsoleTable_Top", 3.00, 6.80, 7.68, 8.32, 0.76, 0.80, mat_oak)
add_box("RoomA_ConsoleTable_Cab", 4.65, 5.25, 7.72, 8.28, 0.0, 0.76, mat_oak)
add_box("RoomA_WhiteFilingCab", 2.48, 2.98, 7.72, 8.28, 0.0, 0.76, mat_white_desk)
for k, ax in enumerate([3.4, 3.9, 4.4, 5.0, 5.6, 6.2]):
    add_box(f"RoomA_Award_{k}", ax - 0.16, ax + 0.16, 8.10, 8.15, 0.80, 1.06, mat_gold_frame if k == 2 else mat_silver)

# ==============================================================================
# 6. CORRIDOR & GLASS MEETING ROOM (Y: 8.40 .. 12.00)
# ==============================================================================
# Corridor High Counter + Bar Stools + Router/Printer
add_box("Corridor_HighCounter_Top", 0.02, 0.58, 8.85, 11.15, 0.98, 1.02, mat_white_desk)
for ly in [8.90, 10.00, 11.10]:
    add_box(f"Corridor_CounterLeg_{ly:.1f}", 0.04, 0.56, ly - 0.02, ly + 0.02, 0.0, 0.98, mat_black_mtl)
for sy in [9.30, 10.00, 10.65]:
    add_box(f"Corridor_StoolSeat_{sy:.1f}", 0.25, 0.62, sy - 0.17, sy + 0.17, 0.66, 0.70, mat_white_desk)
    add_box(f"Corridor_StoolLeg_{sy:.1f}", 0.28, 0.58, sy - 0.14, sy + 0.14, 0.0, 0.66, mat_black_mtl)
add_box("Corridor_RouterServer", 0.06, 0.48, 9.05, 9.65, 1.02, 1.55, mat_black_mtl)
add_box("Corridor_Printer", 0.08, 0.52, 10.20, 10.75, 1.02, 1.32, mat_black_mtl)

# Glass Meeting Room Table + Monitor + 5 Chairs + Server Cabinet + Cardboard Box + AC
add_box("Meeting_Table_Top", 3.65, 5.95, 9.65, 10.75, 0.72, 0.76, mat_white_desk)
for lx in [3.70, 5.90]:
    for ly in [9.70, 10.70]:
        add_box(f"Meeting_Leg_{lx}_{ly}", lx - 0.03, lx + 0.03, ly - 0.03, ly + 0.03, 0.0, 0.72, mat_black_mtl)
add_monitor("Meeting_MainMonitor", 4.15, 10.20, 0.76, yaw_deg=90.0, w=0.68, h=0.40)
add_chair("Meeting_Chair_W", 3.25, 10.20, yaw_deg=-90.0)
add_chair("Meeting_Chair_S1", 4.55, 9.22, yaw_deg=0.0)
add_chair("Meeting_Chair_S2", 5.35, 9.22, yaw_deg=0.0)
add_chair("Meeting_Chair_N1", 4.55, 11.18, yaw_deg=180.0)
add_chair("Meeting_Chair_N2", 5.35, 11.18, yaw_deg=180.0)
add_box("Meeting_ServerCabinet", 2.95, 4.15, 8.50, 9.05, 0.0, 1.08, mat_black_mtl)
add_box("Meeting_CardboardBox", 3.15, 3.92, 8.58, 9.00, 1.08, 1.44, mat_cardboard)
add_standing_ac("Meeting_WhiteAC", 6.65, 11.55, yaw_deg=180.0, mat_body=mat_white_ac)

# ==============================================================================
# 7. ROOM B FURNITURE (Y: 12.00 .. 17.80)
# ==============================================================================
# West Wall Large TV + Oak Shelf + Cream AC with Plant
add_box("RoomB_WestTV", 0.02, 0.09, 13.30, 15.15, 1.38, 2.42, mat_screen)
add_box("RoomB_WestTV_Shelf", 0.02, 0.14, 13.30, 15.15, 1.33, 1.38, mat_oak)
add_standing_ac("RoomB_CreamAC_Plant", 0.28, 12.32, yaw_deg=-90.0, mat_body=mat_cream_ac, with_plant=True)
add_standing_ac("RoomB_WhiteAC_Window", 6.72, 12.35, yaw_deg=0.0, mat_body=mat_white_ac)

# North Wall 3 Small Wall-Mounted Monitors
for idx, mx in enumerate([2.25, 3.85, 5.45]):
    add_box(f"RoomB_NorthWallTV_{idx+1}", mx - 0.38, mx + 0.38, 17.72, 17.79, 1.42, 1.88, mat_screen)

# Small iMac Desk by Blue Wave Corner
add_box("RoomB_BlueWaveDesk_Top", 2.65, 3.85, 12.20, 12.88, 0.72, 0.76, mat_oak)
add_box("RoomB_BlueWaveDesk_Ped", 2.68, 3.10, 12.24, 12.84, 0.0, 0.72, mat_oak)
add_monitor("RoomB_BlueWave_iMac", 3.30, 12.55, 0.76, yaw_deg=0.0, is_imac=True)
add_chair("RoomB_BlueWave_Chair", 3.30, 13.30, yaw_deg=180.0)

# Wood Desk Cluster B1 (North-Center, 2x2 oak island)
add_box("RoomB_DeskB1_Top", 2.30, 5.10, 15.40, 16.95, 0.72, 0.76, mat_oak)
add_box("RoomB_DeskB1_Ped1", 2.35, 2.78, 15.45, 16.90, 0.0, 0.72, mat_oak)
add_box("RoomB_DeskB1_Ped2", 3.55, 3.98, 15.45, 16.90, 0.0, 0.72, mat_oak)
for idx, mx in enumerate([3.05, 4.45]):
    add_monitor(f"RoomB_B1_MonS_{idx}", mx, 16.05, 0.76, yaw_deg=180.0)
    add_chair(f"RoomB_B1_ChairS_{idx}", mx, 15.02, yaw_deg=0.0)
    add_monitor(f"RoomB_B1_MonN_{idx}", mx, 16.35, 0.76, yaw_deg=0.0, is_imac=(idx == 1))
    add_chair(f"RoomB_B1_ChairN_{idx}", mx, 17.30, yaw_deg=180.0)

# Wood Desk Cluster B2 (South-Center in front of Mural, 2x2 oak island)
add_box("RoomB_DeskB2_Top", 4.15, 6.20, 13.05, 14.45, 0.72, 0.76, mat_oak)
add_box("RoomB_DeskB2_Ped", 4.20, 4.65, 13.10, 14.40, 0.0, 0.72, mat_oak)
for idx, mx in enumerate([4.95, 5.75]):
    add_monitor(f"RoomB_B2_MonN_{idx}", mx, 13.85, 0.76, yaw_deg=0.0, is_imac=(idx == 0))
    add_chair(f"RoomB_B2_ChairN_{idx}", mx, 14.80, yaw_deg=180.0)
    add_monitor(f"RoomB_B2_MonS_{idx}", mx, 13.60, 0.76, yaw_deg=180.0)
    add_chair(f"RoomB_B2_ChairS_{idx}", mx, 12.68, yaw_deg=0.0)

# ==============================================================================
# 8. Ceiling Fans & Room B Black Cylindrical Pendant Lights
# ==============================================================================
for idx, (fx, fy) in enumerate([(2.2, 3.6), (5.2, 3.6), (3.5, 13.8), (5.8, 13.8)]):
    add_ceiling_fan(f"Fixture_CeilingFan_{idx+1}", fx, fy, z=3.20)

# 4 Black Cylindrical Pendants along Room B beam (matching Photo 4 & 6)
for idx, py in enumerate([13.2, 14.4, 15.6, 16.8]):
    add_cyl(f"Fixture_PendantCord_{idx+1}", (4.7, py, 3.05), 0.005, 1.10, mat_black_mtl, col_lgt, segs=8)
    add_cyl(f"Fixture_PendantLamp_{idx+1}", (4.7, py, 2.38), 0.025, 0.30, mat_black_mtl, col_lgt, segs=12)

# ==============================================================================
# 9. Pack Textures, Save Unified Hybrid .blend, Export Pure-Mesh PBR GLB & Render Cycles CPU Previews!
# ==============================================================================
try:
    bpy.ops.file.pack_all()
except Exception as e:
    print("Pack note:", e)

# Save full hybrid scene (EEVEE default for instant 3DGS + PBR viewing in Blender GUI)
scene.render.engine = 'BLENDER_EEVEE'
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
print(f"Saved Stage 3 studio hybrid scene: {BLEND_PATH} ({os.path.getsize(BLEND_PATH)/1048576:.1f} MiB)", flush=True)

# Export Pure-Mesh PBR Digital Twin GLB (hide 3DGS pointclouds & wireframes during export)
col_gs = bpy.data.collections.get("01_Office_3DGS_Splats")
col_guides = bpy.data.collections.get("04_Architectural_Floorplan_Guides")
if col_gs:
    for o in col_gs.objects:
        o.hide_viewport = True; o.hide_render = True
if col_guides:
    for o in col_guides.objects:
        o.hide_viewport = True; o.hide_render = True

try:
    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format='GLB',
        use_visible=True,
        export_materials='EXPORT',
        export_image_format='JPEG',
    )
    print(f"Exported Pure-Mesh PBR Digital Twin GLB: {GLB_PATH} ({os.path.getsize(GLB_PATH)/1048576:.1f} MiB)", flush=True)
except Exception as e:
    print("GLB export warn:", e)

# Render 4 fast Cycles CPU verification renders of the Pure-Mesh PBR Digital Twin!
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.render.resolution_x = 960
scene.render.resolution_y = 600

PREVIEW_CAMS = [
    ("01_pbr_roomB.png",    "Hero_RoomB_Cam"),
    ("02_pbr_corridor.png", "Hero_Corridor_Cam"),
    ("03_pbr_meeting.png",  "Hero_MeetingRoom_Cam"),
    ("04_pbr_roomA.png",    "Hero_RoomA_Cam"),
]
for fname, cname in PREVIEW_CAMS:
    cam = bpy.data.objects.get(cname)
    if cam:
        scene.camera = cam
        scene.render.filepath = os.path.join(RENDERS_DIR, fname)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered Cycles CPU preview: {fname}", flush=True)

# Restore 3DGS visibility & EEVEE engine & WalkthroughCam before final save!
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
print("STAGE 3 COMPLETE!", flush=True)
