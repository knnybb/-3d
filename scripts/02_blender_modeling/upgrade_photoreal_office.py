import os, math, random
import bpy, bmesh
from mathutils import Vector, Euler, Matrix

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
TEX_DIR = os.path.join(ROOT, "blender", "bigspace", "textures")
PBR_DIR = os.path.join(TEX_DIR, "pbr")
GEN_TEX = os.path.join(OUT, "textures_hd")
RENDERS_DIR = os.path.join(OUT, "renders")
BLEND_PATH = os.path.join(OUT, "office_unified_space.blend")
GLB_PATH = os.path.join(OUT, "office_pbr_twin.glb")
os.makedirs(GEN_TEX, exist_ok=True)

# ------------------------------------------------------------------------------
# Step 0: Generate crisp procedural UI / Screen / Doormat textures via PIL
# ------------------------------------------------------------------------------
try:
    from PIL import Image, ImageDraw
    # 1. Dark IDE Code Screen (VS Code / Cursor style)
    im = Image.new("RGB", (640, 360), (24, 26, 32))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 110, 360], fill=(30, 33, 40))       # sidebar
    d.rectangle([0, 0, 640, 24], fill=(36, 39, 46))        # titlebar
    d.rectangle([110, 260, 640, 360], fill=(18, 20, 25))   # terminal
    rng = random.Random(10)
    colors = [(130, 170, 255), (195, 232, 141), (247, 140, 108), (199, 146, 234), (210, 215, 225)]
    for y in range(36, 250, 11):
        x = 128 + rng.choice([0, 16, 32, 48])
        for _ in range(rng.randint(2, 6)):
            w = rng.randint(18, 70)
            if x + w > 620: break
            d.rectangle([x, y, x + w, y + 5], fill=rng.choice(colors))
            x += w + 8
    for y in range(272, 350, 10):
        d.rectangle([124, y, 124 + rng.randint(80, 340), y + 4], fill=(130, 160, 140))
    im.save(os.path.join(GEN_TEX, "screen_ide.png"))

    # 2. Bright Browser / Document Screen
    im2 = Image.new("RGB", (640, 360), (242, 244, 248))
    d2 = ImageDraw.Draw(im2)
    d2.rectangle([0, 0, 640, 34], fill=(225, 228, 235))
    d2.rectangle([20, 50, 170, 340], fill=(255, 255, 255))
    d2.rectangle([190, 50, 620, 340], fill=(255, 255, 255))
    d2.rectangle([210, 70, 580, 150], fill=(55, 115, 215))
    for y in range(170, 325, 14):
        d2.rectangle([210, y, 210 + rng.randint(180, 370), y + 6], fill=(185, 192, 205))
    im2.save(os.path.join(GEN_TEX, "screen_doc.png"))

    # 3. Geometric Door Mat (matching IMG_8006.JPG grey/cream/charcoal blocks)
    mat_im = Image.new("RGB", (256, 512), (185, 180, 172))
    dm = ImageDraw.Draw(mat_im)
    dm.rectangle([0, 0, 255, 511], outline=(55, 55, 58), width=12)
    blocks = [
        (16, 16, 120, 110, (72, 70, 68)), (120, 16, 240, 90, (212, 206, 196)),
        (16, 110, 95, 230, (140, 136, 130)), (95, 90, 240, 200, (92, 90, 88)),
        (16, 230, 150, 340, (215, 210, 200)), (150, 200, 240, 360, (65, 63, 62)),
        (16, 340, 110, 495, (105, 102, 98)), (110, 360, 240, 495, (175, 170, 162)),
    ]
    for x0, y0, x1, y1, col in blocks:
        dm.rectangle([x0, y0, x1, y1], fill=col)
    mat_im.save(os.path.join(GEN_TEX, "doormat_geo.png"))
except Exception as e:
    print("PIL note:", e)

# ------------------------------------------------------------------------------
# Step 1: Open Scene & Upgrade Global Materials & Photo-Measured Lighting
# ------------------------------------------------------------------------------
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene
col_furn = bpy.data.collections.get("07_Hero_Furniture_and_Decals")
col_lgt  = bpy.data.collections.get("06_Lighting_and_Fixtures") or col_furn
col_gs   = bpy.data.collections.get("01_Office_3DGS_Splats")
col_guides = bpy.data.collections.get("04_Architectural_Floorplan_Guides")

def load_img(path, colorspace='sRGB'):
    if not os.path.exists(path): return None
    img = bpy.data.images.load(path, check_existing=True)
    try: img.colorspace_settings.name = colorspace
    except Exception: pass
    return img

# 1A. Fix muddy grey walls -> Clean bright warm-white painted drywall (matches real photos!)
for mat in bpy.data.materials:
    if any(k in mat.name for k in ("Wall", "Ceiling", "Plaster")) and "Decal" not in mat.name:
        if mat.node_tree:
            bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf:
                # Disconnect muddy dark plaster diffuse if present; use crisp warm off-white paint!
                for lk in list(bsdf.inputs["Base Color"].links):
                    mat.node_tree.links.remove(lk)
                bsdf.inputs["Base Color"].default_value = (0.87, 0.855, 0.83, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.72
                # Keep very subtle normal micro-texture
                for n in mat.node_tree.nodes:
                    if n.type == 'NORMAL_MAP':
                        n.inputs["Strength"].default_value = 0.08

# 1B. Fix matte wood floor -> Warm honey-oak satin finish with soft Fresnel window sheen!
for mat in bpy.data.materials:
    if "Floor" in mat.name and mat.node_tree:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            bsdf.inputs["Roughness"].default_value = 0.28
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.25
                bsdf.inputs["Coat Roughness"].default_value = 0.18
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.55

# 1C. Add Warm 3000K Ceiling Wall-Wash Spotlights (exact golden arcs on Mural & North TV wall!)
for obj in list(bpy.data.objects):
    if obj.name.startswith("PhotoSpot_") or obj.name.startswith("EastSkyFill_"):
        bpy.data.objects.remove(obj, do_unlink=True)

def add_spot(name, loc, target, energy=110.0, color=(1.0, 0.76, 0.46), spot_deg=62.0, blend=0.55):
    ld = bpy.data.lights.new(name=name, type='SPOT')
    ld.energy = energy
    ld.color = color
    ld.spot_size = math.radians(spot_deg)
    ld.spot_blend = blend
    ld.shadow_soft_size = 0.12
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    direction = (Vector(target) - Vector(loc)).normalized()
    lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    col_lgt.objects.link(lo)

# 4 warm spotlights washing Room B South Mural ("未来·不止所想")
for i, sx in enumerate([3.3, 4.35, 5.4, 6.45]):
    add_spot(f"PhotoSpot_Mural_{i}", (sx, 12.65, 3.45), (sx, 12.05, 1.65), energy=95.0, color=(1.0, 0.74, 0.42), spot_deg=58.0)

# 4 warm spotlights washing Room B North 3-TV wall
for i, sx in enumerate([2.5, 3.85, 5.15, 6.3]):
    add_spot(f"PhotoSpot_NorthWall_{i}", (sx, 17.20, 3.45), (sx, 17.80, 1.75), energy=90.0, color=(1.0, 0.74, 0.44), spot_deg=60.0)

# Cool-sky soft daylight fill from East windows (gives realistic cool shadow fill vs warm interior spots!)
for i, wy in enumerate([4.0, 10.2, 15.0]):
    ld = bpy.data.lights.new(name=f"EastSkyFill_{i}", type='AREA')
    ld.shape = 'RECTANGLE'
    ld.size = 4.6 if i != 1 else 2.8
    ld.size_y = 2.2
    ld.energy = 260.0 if i != 1 else 140.0
    ld.color = (0.84, 0.91, 1.0)
    lo = bpy.data.objects.new(f"EastSkyFill_{i}", ld)
    lo.location = Vector((7.08, wy, 2.05))
    lo.rotation_euler = Euler((0, math.radians(90), 0))
    col_lgt.objects.link(lo)

# ------------------------------------------------------------------------------
# Step 2: Photoreal Materials for Hero Props & Clutter
# ------------------------------------------------------------------------------
def make_pbr(name, col, rough=0.45, metal=0.0, coat=0.0, emit_img=None, emit_str=0.0, tex_img=None):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if tex_img:
        img = load_img(tex_img, 'sRGB')
        if img:
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if emit_img:
        img = load_img(emit_img, 'sRGB')
        if img:
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
            if "Emission Color" in bsdf.inputs:
                nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = emit_str
    return m

mat_oak       = bpy.data.materials.get("Mat_Oak_Furniture")
mat_blk_steel = make_pbr("PR_BlackSteel", (0.045, 0.045, 0.05, 1.0), rough=0.28, metal=0.88)
mat_chrome    = make_pbr("PR_Chrome", (0.82, 0.83, 0.85, 1.0), rough=0.14, metal=0.96)
mat_al_silver = make_pbr("PR_AppleSilver", (0.78, 0.80, 0.82, 1.0), rough=0.22, metal=0.92)
mat_chair_blk = make_pbr("PR_ChairMeshBlk", (0.05, 0.05, 0.055, 1.0), rough=0.82)
mat_chair_grn = make_pbr("PR_ChairMeshGrn", (0.38, 0.50, 0.14, 1.0), rough=0.78)
mat_deskmat   = make_pbr("PR_DeskMat", (0.09, 0.095, 0.105, 1.0), rough=0.88)
mat_paper     = make_pbr("PR_PaperWhite", (0.92, 0.91, 0.88, 1.0), rough=0.78)
mat_mug_w     = make_pbr("PR_MugWhite", (0.93, 0.93, 0.91, 1.0), rough=0.16, coat=0.5)
mat_mug_teal  = make_pbr("PR_MugTeal", (0.14, 0.54, 0.60, 1.0), rough=0.18, coat=0.5)
mat_orange    = make_pbr("PR_AccentOrange", (0.82, 0.34, 0.10, 1.0), rough=0.55)
mat_blue_book = make_pbr("PR_FolderBlue", (0.14, 0.30, 0.56, 1.0), rough=0.65)
mat_dark_pan  = make_pbr("PR_DarkBrownPanel", (0.10, 0.07, 0.05, 1.0), rough=0.52)
mat_plant_lf  = make_pbr("PR_PothosLeaf", (0.11, 0.30, 0.08, 1.0), rough=0.38, coat=0.25)
mat_pot_clay  = make_pbr("PR_PlantPot", (0.68, 0.58, 0.46, 1.0), rough=0.65)
mat_scr_off   = make_pbr("PR_ScreenOff", (0.015, 0.016, 0.02, 1.0), rough=0.06, coat=0.6)
mat_scr_ide   = make_pbr("PR_ScreenIDE", (0.02, 0.02, 0.02, 1.0), rough=0.10, emit_img=os.path.join(GEN_TEX, "screen_ide.png"), emit_str=0.85)
mat_scr_doc   = make_pbr("PR_ScreenDoc", (0.02, 0.02, 0.02, 1.0), rough=0.10, emit_img=os.path.join(GEN_TEX, "screen_doc.png"), emit_str=0.70)
mat_doormat   = make_pbr("PR_DoorMatGeo", (0.5, 0.5, 0.5, 1.0), rough=0.92, tex_img=os.path.join(GEN_TEX, "doormat_geo.png"))

# ------------------------------------------------------------------------------
# Step 3: Remove Blocky Room B Furniture & Cream AC Plant -> Replace with High-Detail Beveled Assets
# ------------------------------------------------------------------------------
REMOVE_PREFIXES = (
    "RoomB_Desk_", "RoomB_BlueWave", "RoomB_DoorMat", "RoomB_CreamAC_Plant_Plant",
    "RoomB_CreamAC_Plant_Pot", "RoomB_Clutter_", "RoomB_Pothos_"
)
for obj in list(bpy.data.objects):
    if obj.name.startswith(REMOVE_PREFIXES):
        bpy.data.objects.remove(obj, do_unlink=True)

def add_bevel_box(name, xmin, xmax, ymin, ymax, zmin, zmax, mat, bevel_w=0.008, segs=2, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    cx, cy, cz = (xmin + xmax) * 0.5, (ymin + ymax) * 0.5, (zmin + zmax) * 0.5
    sx, sy, sz = max(0.002, xmax - xmin), max(0.002, ymax - ymin), max(0.002, zmax - zmin)
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz
    if bevel_w > 0:
        bw = min(bevel_w, min(sx, sy, sz) * 0.35)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bw, segments=segs, affect='EDGES', clamp_overlap=True)
    bm.to_mesh(mesh); bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if mat: mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col_furn.objects.link(obj)
    return obj

def add_cyl(name, loc, r1, r2, depth, mat, segs=20, rot=(0, 0, 0), smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    bm.to_mesh(mesh); bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if mat: mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot)
    col_furn.objects.link(obj)
    return obj

def add_uv_quad(name, corners, mat):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(c)) for c in corners]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    for lp, c in zip(f.loops, [(0,0), (1,0), (1,1), (0,1)]):
        lp[uv].uv = c
    bm.to_mesh(mesh); bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col_furn.objects.link(obj)
    return obj

def add_ergo_chair(prefix, cx, cy, yaw_deg=0.0, green_back=False):
    """Realistic 5-star caster ergonomic mesh office chair with curved lumbar backrest."""
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, 0.0))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)

    parts = []
    # 5-star spider base + 5 casters
    hub = add_cyl(f"{prefix}_Hub", (0, 0, 0.095), 0.036, 0.032, 0.055, mat_blk_steel, segs=16)
    parts.append(hub)
    for k in range(5):
        ang = math.radians(k * 72 + 18)
        ca, sa = math.cos(ang), math.sin(ang)
        leg = add_bevel_box(f"{prefix}_Spoke{k}", -0.016, 0.016, 0.0, 0.28, -0.012, 0.012, mat_blk_steel, bevel_w=0.004, segs=1)
        leg.location = Vector((0, 0, 0.085))
        leg.rotation_euler = Euler((math.radians(5), 0, ang))
        wh = add_cyl(f"{prefix}_Wheel{k}", (ca * 0.27, sa * 0.27, 0.026), 0.025, 0.025, 0.032, mat_blk_steel, segs=12, rot=(0, math.radians(90), ang))
        parts.extend([leg, wh])

    # Chrome gas lift + tilt mechanism
    lift = add_cyl(f"{prefix}_Lift", (0, 0, 0.27), 0.024, 0.022, 0.34, mat_chrome, segs=16)
    mech = add_bevel_box(f"{prefix}_Mech", -0.09, 0.09, -0.10, 0.08, 0.39, 0.44, mat_blk_steel, bevel_w=0.008, segs=1)
    # Contoured beveled seat cushion
    seat = add_bevel_box(f"{prefix}_Seat", -0.24, 0.24, -0.22, 0.23, 0.435, 0.50, mat_chair_blk, bevel_w=0.025, segs=3)
    # Curved lumbar spine + outer black frame + ergonomic mesh backrest
    spine = add_bevel_box(f"{prefix}_Spine", -0.04, 0.04, -0.25, -0.18, 0.43, 0.62, mat_blk_steel, bevel_w=0.01, segs=2)
    bmat = mat_chair_grn if green_back else mat_chair_blk
    back_frame = add_bevel_box(f"{prefix}_BackFrm", -0.23, 0.23, -0.255, -0.225, 0.52, 0.98, mat_blk_steel, bevel_w=0.012, segs=2)
    back_frame.rotation_euler = Euler((math.radians(-7), 0, 0))
    back_mesh = add_bevel_box(f"{prefix}_BackMsh", -0.205, 0.205, -0.245, -0.215, 0.545, 0.955, bmat, bevel_w=0.008, segs=2)
    back_mesh.rotation_euler = Euler((math.radians(-7), 0, 0))
    # T-shaped armrests
    for side, sx in (("L", -0.255), ("R", 0.255)):
        post = add_bevel_box(f"{prefix}_ArmP{side}", sx - 0.014, sx + 0.014, -0.03, 0.02, 0.46, 0.64, mat_blk_steel, bevel_w=0.005, segs=1)
        pad  = add_bevel_box(f"{prefix}_ArmPad{side}", sx - 0.032, sx + 0.032, -0.13, 0.14, 0.635, 0.665, mat_chair_blk, bevel_w=0.012, segs=2)
        parts.extend([post, pad])
    parts.extend([lift, mech, seat, spine, back_frame, back_mesh])
    for o in parts:
        o.parent = parent

def add_hero_monitor(prefix, cx, cy, z_desk, yaw_deg=0.0, is_imac=False, screen_mode="ide", w=0.60, h=0.35):
    """Beveled thin-bezel monitor or silver iMac with glowing UI screen + desk mat + keyboard + mouse."""
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, z_desk))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)

    body_mat = mat_al_silver if is_imac else mat_blk_steel
    scr_mat = mat_scr_ide if screen_mode == "ide" else (mat_scr_doc if screen_mode == "doc" else mat_scr_off)

    parts = []
    # Base + Stand
    if is_imac:
        base = add_bevel_box(f"{prefix}_Base", -0.095, 0.095, -0.085, 0.085, 0.0, 0.008, mat_al_silver, bevel_w=0.003, segs=2)
        stand = add_bevel_box(f"{prefix}_Stand", -0.065, 0.065, -0.045, -0.025, 0.008, 0.17, mat_al_silver, bevel_w=0.003, segs=2)
        stand.rotation_euler = Euler((math.radians(10), 0, 0))
        chin = add_bevel_box(f"{prefix}_Chin", -w/2, w/2, -0.012, 0.012, 0.11, 0.17, mat_al_silver, bevel_w=0.004, segs=2)
        parts.extend([base, stand, chin])
    else:
        base = add_cyl(f"{prefix}_Base", (0, -0.01, 0.007), 0.115, 0.11, 0.014, mat_blk_steel, segs=24)
        stand = add_bevel_box(f"{prefix}_Stand", -0.024, 0.024, -0.04, -0.01, 0.012, 0.24, mat_blk_steel, bevel_w=0.005, segs=2)
        parts.extend([base, stand])

    # Slim beveled monitor housing
    z0 = 0.165 if is_imac else 0.125
    pnl = add_bevel_box(f"{prefix}_Panel", -w/2, w/2, -0.016, 0.010, z0, z0 + h, body_mat, bevel_w=0.005, segs=2)
    # Glowing UV screen quad facing +Y local
    scr = add_uv_quad(
        f"{prefix}_Screen",
        [(-w/2 + 0.012, 0.012, z0 + 0.012), (w/2 - 0.012, 0.012, z0 + 0.012),
         (w/2 - 0.012, 0.012, z0 + h - 0.012), (-w/2 + 0.012, 0.012, z0 + h - 0.012)],
        scr_mat
    )
    # Desk mat + Mechanical keyboard + Mouse
    dmat = add_bevel_box(f"{prefix}_Mat", -0.34, 0.34, 0.06, 0.36, 0.0, 0.004, mat_deskmat, bevel_w=0.002, segs=1)
    kb = add_bevel_box(f"{prefix}_KB", -0.175, 0.175, 0.13, 0.255, 0.004, 0.022, mat_al_silver if is_imac else mat_blk_steel, bevel_w=0.004, segs=2)
    keys = add_bevel_box(f"{prefix}_Keys", -0.165, 0.165, 0.14, 0.245, 0.022, 0.028, mat_paper if is_imac else mat_chair_blk, bevel_w=0.002, segs=1)
    mouse = add_bevel_box(f"{prefix}_Mouse", 0.22, 0.28, 0.16, 0.25, 0.004, 0.032, mat_paper if is_imac else mat_blk_steel, bevel_w=0.012, segs=3)
    parts.extend([pnl, scr, dmat, kb, keys, mouse])
    for o in parts:
        o.parent = parent

def add_laptop(prefix, cx, cy, z_desk, yaw_deg=0.0):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, z_desk))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    base = add_bevel_box(f"{prefix}_Base", -0.16, 0.16, -0.11, 0.11, 0.0, 0.012, mat_al_silver, bevel_w=0.004, segs=2)
    lid = add_bevel_box(f"{prefix}_Lid", -0.16, 0.16, -0.115, -0.105, 0.012, 0.22, mat_al_silver, bevel_w=0.003, segs=2)
    lid.rotation_euler = Euler((math.radians(-16), 0, 0))
    scr = add_uv_quad(
        f"{prefix}_Scr",
        [(-0.15, -0.103, 0.025), (0.15, -0.103, 0.025), (0.15, -0.103, 0.21), (-0.15, -0.103, 0.21)],
        mat_scr_doc
    )
    scr.rotation_euler = Euler((math.radians(-16), 0, 0))
    for o in (base, lid, scr): o.parent = parent

def add_desk_clutter(prefix, cx, cy, z_desk, seed=1):
    """Realistic lived-in desk props: mug, notebook stack, power strip, tissue box."""
    r = random.Random(seed)
    # Coffee mug / tumbler
    add_cyl(f"RoomB_Clutter_{prefix}_Mug", (cx + r.uniform(-0.22, 0.22), cy + r.uniform(-0.12, 0.12), z_desk + 0.055),
            0.036, 0.040, 0.11, r.choice([mat_mug_w, mat_mug_teal]), segs=18)
    # Notebook stack (2 slightly rotated books)
    for k in range(2):
        bk = add_bevel_box(f"RoomB_Clutter_{prefix}_Bk{k}", -0.10, 0.10, -0.14, 0.14, 0.0, 0.018,
                           mat_paper if k == 1 else mat_blue_book, bevel_w=0.003, segs=1)
        bk.location = Vector((cx + 0.30, cy - 0.08, z_desk + k * 0.019))
        bk.rotation_euler = Euler((0, 0, math.radians(r.uniform(-12, 12))))
    # White power strip along desk center
    add_bevel_box(f"RoomB_Clutter_{prefix}_Pwr", cx - 0.11, cx + 0.11, cy - 0.03, cy + 0.03, z_desk, z_desk + 0.028, mat_paper, bevel_w=0.005, segs=2)

def add_u_leg_ew(name, xmin, xmax, y_pos, z_top=0.72, t=0.044):
    add_bevel_box(f"{name}_L", xmin, xmin + t, y_pos - t/2, y_pos + t/2, 0.0, z_top, mat_blk_steel, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_R", xmax - t, xmax, y_pos - t/2, y_pos + t/2, 0.0, z_top, mat_blk_steel, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_Bot", xmin, xmax, y_pos - t/2, y_pos + t/2, 0.0, t, mat_blk_steel, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_Top", xmin, xmax, y_pos - t/2, y_pos + t/2, z_top - t, z_top, mat_blk_steel, bevel_w=0.004, segs=1)

def add_u_leg_ns(name, x_pos, ymin, ymax, z_top=0.72, t=0.044):
    add_bevel_box(f"{name}_S", x_pos - t/2, x_pos + t/2, ymin, ymin + t, 0.0, z_top, mat_blk_steel, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_N", x_pos - t/2, x_pos + t/2, ymax - t, ymax, 0.0, z_top, mat_blk_steel, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_Bot", x_pos - t/2, x_pos + t/2, ymin, ymax, 0.0, t, mat_blk_steel, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_Top", x_pos - t/2, x_pos + t/2, ymin, ymax, z_top - t, z_top, mat_blk_steel, bevel_w=0.004, segs=1)

def add_oak_pedestal_3drawer(name, xmin, xmax, ymin, ymax):
    """Beveled oak 3-drawer cabinet with distinct drawer fronts & dark recessed reveals."""
    add_bevel_box(f"{name}_Case", xmin, xmax, ymin, ymax, 0.04, 0.68, mat_oak, bevel_w=0.006, segs=2)
    add_bevel_box(f"{name}_Plinth", xmin + 0.02, xmax - 0.02, ymin + 0.02, ymax - 0.02, 0.0, 0.04, mat_blk_steel, bevel_w=0.003, segs=1)
    # 3 visible drawer fronts along Y-face
    for d in range(3):
        z0 = 0.07 + d * 0.20
        add_bevel_box(f"{name}_Drw{d}", xmin + 0.015, xmax - 0.015, ymin - 0.012, ymin + 0.004, z0, z0 + 0.18, mat_oak, bevel_w=0.005, segs=2)

def build_hero_ns_island(prefix, x0, x1, y0, y1, seat_ys, imac_slots=(), green_chairs=(), seed_base=1):
    xmid = 0.5 * (x0 + x1)
    ymid = 0.5 * (y0 + y1)
    # Beveled oak tabletops with seam & circular cable grommets
    add_bevel_box(f"{prefix}_TopW", x0, xmid - 0.004, y0, y1, 0.72, 0.76, mat_oak, bevel_w=0.006, segs=2)
    add_bevel_box(f"{prefix}_TopE", xmid + 0.004, x1, y0, y1, 0.72, 0.76, mat_oak, bevel_w=0.006, segs=2)
    for gy in seat_ys:
        add_cyl(f"{prefix}_GromW_{gy:.1f}", (xmid - 0.08, gy, 0.761), 0.028, 0.028, 0.004, mat_blk_steel, segs=16)
        add_cyl(f"{prefix}_GromE_{gy:.1f}", (xmid + 0.08, gy, 0.761), 0.028, 0.028, 0.004, mat_blk_steel, segs=16)

    # Black steel U-frame legs + dark end modesty panel + oak 3-drawer pedestals + under-desk PC tower
    add_u_leg_ew(f"{prefix}_LegS", x0 + 0.03, x1 - 0.03, y0 + 0.04)
    add_u_leg_ew(f"{prefix}_LegM", x0 + 0.03, x1 - 0.03, ymid)
    add_u_leg_ew(f"{prefix}_LegN", x0 + 0.03, x1 - 0.03, y1 - 0.04)
    add_bevel_box(f"{prefix}_EndPanelS", x0 + 0.07, x1 - 0.07, y0 + 0.06, y0 + 0.09, 0.14, 0.68, mat_dark_pan, bevel_w=0.005, segs=1)
    add_oak_pedestal_3drawer(f"{prefix}_PedSW", x0 + 0.05, x0 + 0.46, y0 + 0.12, y0 + 0.56)
    add_oak_pedestal_3drawer(f"{prefix}_PedME", x1 - 0.46, x1 - 0.05, ymid + 0.06, ymid + 0.50)
    add_bevel_box(f"{prefix}_PCTower", xmid - 0.12, xmid + 0.10, y0 + 0.70, y0 + 1.12, 0.0, 0.44, mat_blk_steel, bevel_w=0.008, segs=2)

    for idx, sy in enumerate(seat_ys):
        mode_w = "ide" if (idx + seed_base) % 2 == 0 else "doc"
        mode_e = "doc" if (idx + seed_base) % 2 == 0 else "ide"
        add_hero_monitor(f"{prefix}_MonW_{idx}", xmid - 0.22, sy, 0.76, yaw_deg=90.0, is_imac=((idx, 'W') in imac_slots), screen_mode=mode_w)
        add_ergo_chair(f"{prefix}_ChairW_{idx}", x0 - 0.36, sy + (0.04 if idx == 0 else -0.05), yaw_deg=-90.0 + (8 if idx == 0 else -6), green_back=((idx, 'W') in green_chairs))
        add_hero_monitor(f"{prefix}_MonE_{idx}", xmid + 0.22, sy, 0.76, yaw_deg=-90.0, is_imac=((idx, 'E') in imac_slots), screen_mode=mode_e)
        add_ergo_chair(f"{prefix}_ChairE_{idx}", x1 + 0.36, sy + (-0.04 if idx == 0 else 0.05), yaw_deg=90.0 + (-7 if idx == 0 else 9), green_back=((idx, 'E') in green_chairs))
        add_desk_clutter(f"{prefix}_S{idx}", xmid, sy - 0.38, 0.76, seed=seed_base * 10 + idx)

    # Add 1 open laptop per island for lived-in coding vibe
    add_laptop(f"{prefix}_Laptop", xmid - 0.44, seat_ys[0] + 0.24, 0.76, yaw_deg=75.0)

# Rebuild the 3 Room B North-South Hero Islands
build_hero_ns_island("RoomB_Desk_NW", 2.05, 3.45, 15.10, 17.72, [15.75, 17.00], imac_slots={(0, 'W')}, green_chairs=(), seed_base=1)
build_hero_ns_island("RoomB_Desk_NE", 4.95, 6.35, 15.60, 17.72, [16.18, 17.15], imac_slots=(), green_chairs=(), seed_base=2)
build_hero_ns_island("RoomB_Desk_SE", 5.05, 6.45, 12.25, 14.95, [12.95, 14.25], imac_slots={(1, 'W')}, green_chairs={(0, 'E'), (1, 'W')}, seed_base=3)

# Blue-Wave Corner Single iMac Desk (with realistic chair tucked on south/side + clutter)
add_bevel_box("RoomB_BlueWave_Top", 2.65, 3.95, 12.22, 12.90, 0.72, 0.76, mat_oak, bevel_w=0.006, segs=2)
add_oak_pedestal_3drawer("RoomB_BlueWave_PedW", 2.68, 3.12, 12.26, 12.86)
add_u_leg_ns("RoomB_BlueWave_LegE", 3.91, 12.25, 12.87)
add_bevel_box("RoomB_BlueWave_Modesty", 3.12, 3.88, 12.82, 12.86, 0.25, 0.70, mat_dark_pan, bevel_w=0.004, segs=1)
add_hero_monitor("RoomB_BlueWave_iMac", 3.55, 12.58, 0.76, yaw_deg=180.0, is_imac=True, screen_mode="doc")
add_ergo_chair("RoomB_BlueWave_Chair", 3.50, 13.28, yaw_deg=168.0)

# Realistic Geometric Door Mat (UV-mapped with generated doormat_geo.png!)
add_uv_quad("RoomB_DoorMat", [(0.14, 15.65, 0.006), (0.88, 15.65, 0.006), (0.88, 17.25, 0.006), (0.14, 17.25, 0.006)], mat_doormat)

# Realistic Multi-Leaf Pothos Plant on top of Cream AC (replacing green cylinder!)
ac_x, ac_y, ac_z = 0.28, 12.32, 1.78
add_cyl("RoomB_Pothos_Pot", (ac_x, ac_y, ac_z + 0.09), 0.095, 0.125, 0.18, mat_pot_clay, segs=20)
rng_p = random.Random(77)
for k in range(28):
    ang = rng_p.uniform(0, math.tau)
    dist = rng_p.uniform(0.04, 0.26)
    dz = rng_p.uniform(0.14, 0.34) - dist * 0.45  # drooping trailing vines!
    lx = ac_x + math.cos(ang) * dist
    ly = ac_y + math.sin(ang) * dist
    lf = add_bevel_box(f"RoomB_Pothos_Leaf_{k}", -0.045, 0.045, -0.028, 0.028, -0.003, 0.003, mat_plant_lf, bevel_w=0.002, segs=1)
    lf.location = Vector((lx, ly, ac_z + dz))
    lf.rotation_euler = Euler((rng_p.uniform(-0.6, 0.6), rng_p.uniform(-0.5, 0.5), ang))

# Pack all generated textures!
try:
    bpy.ops.file.pack_all()
except Exception:
    pass

# Re-export Pure-Mesh PBR Digital Twin GLB
if col_gs:
    for o in col_gs.objects: o.hide_viewport = True; o.hide_render = True
if col_guides:
    for o in col_guides.objects: o.hide_viewport = True; o.hide_render = True

bpy.ops.export_scene.gltf(
    filepath=GLB_PATH, export_format='GLB', use_visible=True,
    export_materials='EXPORT', export_image_format='JPEG',
)
print(f"Exported Photoreal PBR GLB: {GLB_PATH} ({os.path.getsize(GLB_PATH)/1048576:.1f} MiB)", flush=True)

# Render 2 higher-sample (48 spp) Cycles CPU renders for Phone-Grade Post-Processing!
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.render.resolution_x = 1280
scene.render.resolution_y = 800
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = 0.25

cam_hero = bpy.data.objects.get("Hero_RoomB_Cam")
if cam_hero:
    scene.camera = cam_hero
    scene.render.filepath = os.path.join(RENDERS_DIR, "01_pbr_roomB_raw.png")
    bpy.ops.render.render(write_still=True)

def look_at_quat(loc, target):
    fwd = (Vector(target) - Vector(loc)).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()
    return Matrix(((right.x, up.x, -fwd.x), (right.y, up.y, -fwd.y), (right.z, up.z, -fwd.z))).to_quaternion()

cam_tmp_d = bpy.data.cameras.new("Temp_EastCam2")
cam_tmp_d.lens = 15.5
cam_tmp = bpy.data.objects.new("Temp_EastCam2", cam_tmp_d)
cam_tmp.rotation_mode = 'QUATERNION'
cam_tmp.location = Vector((6.75, 15.25, 1.55))
cam_tmp.rotation_quaternion = look_at_quat(cam_tmp.location, Vector((1.20, 15.10, 1.25)))
scene.collection.objects.link(cam_tmp)
scene.camera = cam_tmp
scene.render.filepath = os.path.join(RENDERS_DIR, "05_pbr_roomB_from_east_raw.png")
bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(cam_tmp, do_unlink=True)
bpy.data.cameras.remove(cam_tmp_d)

# Restore EEVEE + 3DGS Splats visibility + Save .blend
if col_gs:
    for o in col_gs.objects: o.hide_viewport = False; o.hide_render = False
if col_guides:
    for o in col_guides.objects: o.hide_viewport = False; o.hide_render = True
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
walk_cam = bpy.data.objects.get("WalkthroughCam")
if walk_cam: scene.camera = walk_cam
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
print("PHOTOREAL UPGRADE COMPLETE!", flush=True)
