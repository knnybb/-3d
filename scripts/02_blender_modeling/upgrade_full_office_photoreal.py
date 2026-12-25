import os, math, random
import bpy, bmesh
from mathutils import Vector, Euler, Matrix

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
GEN_TEX = os.path.join(OUT, "textures_hd")
RENDERS_DIR = os.path.join(OUT, "renders")
BLEND_PATH = os.path.join(OUT, "office_unified_space.blend")
GLB_PATH = os.path.join(OUT, "office_pbr_twin.glb")

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene
col_furn = bpy.data.collections.get("07_Hero_Furniture_and_Decals")
col_lgt  = bpy.data.collections.get("06_Lighting_and_Fixtures") or col_furn
col_gs   = bpy.data.collections.get("01_Office_3DGS_Splats")
col_guides = bpy.data.collections.get("04_Architectural_Floorplan_Guides")

def load_img(path, colorspace='sRGB'):
    if not os.path.exists(path):
        print("WARN missing texture:", path)
        return None
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img

def make_pbr(name, col, rough=0.45, metal=0.0, coat=0.0, trans=0.0, ior=1.45,
             emit_img=None, emit_str=0.0, emit_col=None, tex_img=None):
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
    if trans > 0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = trans
        bsdf.inputs["IOR"].default_value = ior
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
    elif emit_col is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emit_col
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m

# ------------------------------------------------------------------------------
# 1. Core & New Photoreal Materials (using newly generated HD PNGs!)
# ------------------------------------------------------------------------------
mat_oak       = bpy.data.materials.get("Mat_Oak_Furniture")
mat_white_dsk = make_pbr("PR_WhiteDesk", (0.93, 0.93, 0.915, 1.0), rough=0.30, coat=0.15)
mat_white_leg = make_pbr("PR_WhiteSteel", (0.91, 0.91, 0.90, 1.0), rough=0.28, metal=0.15)
mat_blk_steel = make_pbr("PR_BlackSteel", (0.045, 0.045, 0.05, 1.0), rough=0.28, metal=0.88)
mat_chrome    = make_pbr("PR_Chrome", (0.84, 0.85, 0.87, 1.0), rough=0.12, metal=0.96)
mat_al_silver = make_pbr("PR_AppleSilver", (0.78, 0.80, 0.82, 1.0), rough=0.22, metal=0.92)
mat_radiator  = make_pbr("PR_CastIronRad", (0.58, 0.59, 0.60, 1.0), rough=0.38, metal=0.65)
mat_chair_blk = make_pbr("PR_ChairMeshBlk", (0.048, 0.048, 0.052, 1.0), rough=0.82)
mat_chair_grn = make_pbr("PR_ChairMeshGrn", (0.42, 0.52, 0.14, 1.0), rough=0.76)
mat_green_div = make_pbr("PR_OliveDivider", (0.46, 0.54, 0.15, 1.0), rough=0.84)
mat_deskmat   = make_pbr("PR_DeskMat", (0.08, 0.085, 0.095, 1.0), rough=0.88)
mat_paper     = make_pbr("PR_PaperWhite", (0.92, 0.91, 0.88, 1.0), rough=0.78)
mat_mug_w     = make_pbr("PR_MugWhite", (0.94, 0.94, 0.92, 1.0), rough=0.16, coat=0.5)
mat_mug_teal  = make_pbr("PR_MugTeal", (0.14, 0.54, 0.60, 1.0), rough=0.18, coat=0.5)
mat_mug_blk   = make_pbr("PR_TumblerBlk", (0.05, 0.05, 0.055, 1.0), rough=0.25, metal=0.4)
mat_pink_kb   = make_pbr("PR_PinkKeycaps", (0.86, 0.54, 0.58, 1.0), rough=0.55)
mat_orange_bn = make_pbr("PR_OrangeBin", (0.86, 0.44, 0.06, 1.0), rough=0.42)
mat_grey_bin  = make_pbr("PR_GreyBin", (0.58, 0.59, 0.60, 1.0), rough=0.50)
mat_dark_pan  = make_pbr("PR_DarkBrownPanel", (0.10, 0.07, 0.05, 1.0), rough=0.52)
mat_cream_ac  = make_pbr("PR_CreamAC", (0.88, 0.85, 0.78, 1.0), rough=0.30, coat=0.2)
mat_white_ac  = make_pbr("PR_WhiteAC", (0.93, 0.93, 0.92, 1.0), rough=0.28, coat=0.25)
mat_cream_sf  = make_pbr("PR_CreamLeather", (0.89, 0.84, 0.73, 1.0), rough=0.52, coat=0.12)
mat_pillow    = make_pbr("PR_BeigePillow", (0.82, 0.77, 0.68, 1.0), rough=0.85)
mat_curtain   = make_pbr("PR_CurtainFabric", (0.64, 0.59, 0.52, 1.0), rough=0.88)
mat_glass_clr = make_pbr("PR_ClearGlass", (0.94, 0.97, 0.99, 1.0), rough=0.04, trans=0.88, ior=1.50)
mat_water_jug = make_pbr("PR_BlueWaterJug", (0.52, 0.74, 0.92, 1.0), rough=0.10, trans=0.72, ior=1.35)
mat_red_cap   = make_pbr("PR_RedPlastic", (0.78, 0.12, 0.10, 1.0), rough=0.35)
mat_blue_box  = make_pbr("PR_PaperBoxNavy", (0.14, 0.18, 0.30, 1.0), rough=0.62)
mat_filament  = make_pbr("PR_FilamentBronze", (0.56, 0.40, 0.22, 1.0), rough=0.35, metal=0.2)
mat_led_grn   = make_pbr("PR_LEDGreen", (0.1, 0.9, 0.25, 1.0), rough=0.2, emit_col=(0.15, 1.0, 0.3, 1.0), emit_str=4.0)
mat_led_blu   = make_pbr("PR_LEDBlue", (0.15, 0.5, 1.0, 1.0), rough=0.2, emit_col=(0.2, 0.6, 1.0, 1.0), emit_str=3.5)
mat_eth_blu   = make_pbr("PR_EthBlue", (0.12, 0.36, 0.78, 1.0), rough=0.45)
mat_eth_yel   = make_pbr("PR_EthYellow", (0.86, 0.72, 0.12, 1.0), rough=0.45)
mat_scr_off   = make_pbr("PR_ScreenOff", (0.015, 0.016, 0.02, 1.0), rough=0.06, coat=0.65)
mat_scr_ide   = make_pbr("PR_ScreenIDE", (0.02, 0.02, 0.02, 1.0), rough=0.09, emit_img=os.path.join(GEN_TEX, "screen_ide.png"), emit_str=0.85)
mat_scr_doc   = make_pbr("PR_ScreenDoc", (0.02, 0.02, 0.02, 1.0), rough=0.09, emit_img=os.path.join(GEN_TEX, "screen_doc.png"), emit_str=0.72)
mat_scr_3d    = make_pbr("PR_Screen3D",  (0.02, 0.02, 0.02, 1.0), rough=0.09, emit_img=os.path.join(GEN_TEX, "screen_3d.png"),  emit_str=0.85)
mat_doormat   = make_pbr("PR_DoorMatGeo", (0.5, 0.5, 0.5, 1.0), rough=0.92, tex_img=os.path.join(GEN_TEX, "doormat_geo.png"))
mat_aw_gold   = make_pbr("PR_AwardGoldPlaque", (0.8, 0.6, 0.2, 1.0), rough=0.25, metal=0.35, tex_img=os.path.join(GEN_TEX, "award_gold_plaque.png"))
mat_aw_silv   = make_pbr("PR_AwardCertSilver", (0.9, 0.9, 0.9, 1.0), rough=0.32, coat=0.3, tex_img=os.path.join(GEN_TEX, "award_cert_silver.png"))
mat_cardboard = make_pbr("PR_CardboardTex", (0.65, 0.49, 0.32, 1.0), rough=0.82, tex_img=os.path.join(GEN_TEX, "cardboard_box.png"))
mat_card_raw  = make_pbr("PR_CardboardPlain", (0.62, 0.46, 0.29, 1.0), rough=0.86)

BOOK_MATS = [
    make_pbr("PR_BkNavy",   (0.11, 0.19, 0.40, 1.0), rough=0.68),
    make_pbr("PR_BkRed",    (0.58, 0.13, 0.12, 1.0), rough=0.68),
    make_pbr("PR_BkWhite",  (0.90, 0.89, 0.85, 1.0), rough=0.74),
    make_pbr("PR_BkTeal",   (0.12, 0.40, 0.42, 1.0), rough=0.68),
    make_pbr("PR_BkOchre",  (0.76, 0.54, 0.16, 1.0), rough=0.68),
    make_pbr("PR_BkChar",   (0.14, 0.14, 0.16, 1.0), rough=0.72),
    make_pbr("PR_BkSage",   (0.32, 0.46, 0.34, 1.0), rough=0.72),
    make_pbr("PR_BkSky",    (0.28, 0.52, 0.76, 1.0), rough=0.68),
]

# Re-assign newly loaded textured materials to existing Room B screens & doormat!
for obj in bpy.data.objects:
    if obj.name == "RoomB_DoorMat" and obj.data:
        obj.data.materials.clear(); obj.data.materials.append(mat_doormat)
    elif obj.name.startswith("RoomB_Desk_") and obj.name.endswith("_Screen") and obj.data:
        idx_hash = sum(ord(c) for c in obj.name) % 3
        obj.data.materials.clear()
        obj.data.materials.append([mat_scr_ide, mat_scr_doc, mat_scr_3d][idx_hash])

# ------------------------------------------------------------------------------
# 2. Geometry & Asset Builders
# ------------------------------------------------------------------------------
def add_bevel_box(name, xmin, xmax, ymin, ymax, zmin, zmax, mat, bevel_w=0.008, segs=2, smooth=True, col=col_furn):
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
    col.objects.link(obj)
    return obj

def add_cyl(name, loc, r1, r2, depth, mat, segs=20, rot=(0, 0, 0), smooth=True, col=col_furn):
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
    col.objects.link(obj)
    return obj

def add_uv_quad(name, corners, mat, uvs=None, col=col_furn):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(c)) for c in corners]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    uv_coords = uvs if uvs else [(0,0), (1,0), (1,1), (0,1)]
    for lp, c in zip(f.loops, uv_coords):
        lp[uv].uv = c
    bm.to_mesh(mesh); bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj

def add_ergo_chair(prefix, cx, cy, yaw_deg=0.0, green_back=False):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, 0.0))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    parts = [add_cyl(f"{prefix}_Hub", (0, 0, 0.095), 0.036, 0.032, 0.055, mat_blk_steel, segs=16)]
    for k in range(5):
        ang = math.radians(k * 72 + 18)
        ca, sa = math.cos(ang), math.sin(ang)
        leg = add_bevel_box(f"{prefix}_Spk{k}", -0.015, 0.015, 0.0, 0.27, -0.011, 0.011, mat_blk_steel, bevel_w=0.004, segs=1)
        leg.location = Vector((0, 0, 0.085)); leg.rotation_euler = Euler((math.radians(5), 0, ang))
        wh = add_cyl(f"{prefix}_Whl{k}", (ca * 0.26, sa * 0.26, 0.025), 0.024, 0.024, 0.030, mat_blk_steel, segs=10, rot=(0, math.radians(90), ang))
        parts.extend([leg, wh])
    lift = add_cyl(f"{prefix}_Lift", (0, 0, 0.27), 0.023, 0.021, 0.34, mat_chrome, segs=14)
    mech = add_bevel_box(f"{prefix}_Mech", -0.085, 0.085, -0.095, 0.075, 0.39, 0.44, mat_blk_steel, bevel_w=0.007, segs=1)
    seat = add_bevel_box(f"{prefix}_Seat", -0.235, 0.235, -0.215, 0.225, 0.435, 0.495, mat_chair_blk, bevel_w=0.024, segs=3)
    spine = add_bevel_box(f"{prefix}_Spine", -0.038, 0.038, -0.245, -0.18, 0.43, 0.62, mat_blk_steel, bevel_w=0.009, segs=1)
    bmat = mat_chair_grn if green_back else mat_chair_blk
    bfrm = add_bevel_box(f"{prefix}_BFrm", -0.225, 0.225, -0.25, -0.22, 0.52, 0.96, mat_blk_steel, bevel_w=0.011, segs=2)
    bfrm.rotation_euler = Euler((math.radians(-7), 0, 0))
    bmsh = add_bevel_box(f"{prefix}_BMsh", -0.20, 0.20, -0.24, -0.212, 0.545, 0.935, bmat, bevel_w=0.007, segs=2)
    bmsh.rotation_euler = Euler((math.radians(-7), 0, 0))
    for side, sx in (("L", -0.25), ("R", 0.25)):
        p = add_bevel_box(f"{prefix}_AP{side}", sx - 0.013, sx + 0.013, -0.03, 0.02, 0.46, 0.635, mat_blk_steel, bevel_w=0.004, segs=1)
        pd = add_bevel_box(f"{prefix}_AD{side}", sx - 0.030, sx + 0.030, -0.125, 0.135, 0.63, 0.66, mat_chair_blk, bevel_w=0.011, segs=2)
        parts.extend([p, pd])
    parts.extend([lift, mech, seat, spine, bfrm, bmsh])
    for o in parts: o.parent = parent

def add_sled_chair(prefix, cx, cy, yaw_deg=0.0, green_back=False, chrome_frame=False):
    """Sleek tubular cantilever sled-base mesh office/visitor chair (matches IMG_8018 & IMG_8010)."""
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, 0.0))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    fmat = mat_chrome if chrome_frame else mat_blk_steel
    bmat = mat_chair_grn if green_back else mat_chair_blk
    parts = []
    # Sled bottom runners + front uprights + rear crossbars
    for side, sx in (("L", -0.23), ("R", 0.23)):
        parts.append(add_cyl(f"{prefix}_Run{side}", (sx, 0.0, 0.014), 0.013, 0.013, 0.48, fmat, segs=12, rot=(math.radians(90), 0, 0)))
        parts.append(add_cyl(f"{prefix}_Up{side}",  (sx, 0.21, 0.23), 0.013, 0.013, 0.44, fmat, segs=12))
        parts.append(add_cyl(f"{prefix}_Top{side}", (sx, 0.0, 0.44),  0.013, 0.013, 0.42, fmat, segs=12, rot=(math.radians(90), 0, 0)))
        parts.append(add_bevel_box(f"{prefix}_Arm{side}", sx - 0.022, sx + 0.022, -0.15, 0.16, 0.62, 0.648, mat_chair_blk, bevel_w=0.008, segs=2))
        parts.append(add_cyl(f"{prefix}_ArmP{side}", (sx, 0.14, 0.53), 0.011, 0.011, 0.19, fmat, segs=10))
    parts.append(add_cyl(f"{prefix}_RearBar", (0, -0.23, 0.014), 0.013, 0.013, 0.46, fmat, segs=12, rot=(0, math.radians(90), 0)))
    seat = add_bevel_box(f"{prefix}_Seat", -0.225, 0.225, -0.21, 0.21, 0.44, 0.49, mat_chair_blk, bevel_w=0.020, segs=3)
    bfrm = add_bevel_box(f"{prefix}_BFrm", -0.22, 0.22, -0.245, -0.218, 0.51, 0.93, mat_blk_steel, bevel_w=0.010, segs=2)
    bfrm.rotation_euler = Euler((math.radians(-6), 0, 0))
    bmsh = add_bevel_box(f"{prefix}_BMsh", -0.195, 0.195, -0.236, -0.210, 0.535, 0.905, bmat, bevel_w=0.007, segs=2)
    bmsh.rotation_euler = Euler((math.radians(-6), 0, 0))
    parts.extend([seat, bfrm, bmsh])
    for o in parts: o.parent = parent

def add_hero_monitor(prefix, cx, cy, z_desk, yaw_deg=0.0, is_imac=False, screen_mode="ide", w=0.58, h=0.34, pink_kb=False):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, z_desk))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    body_mat = mat_al_silver if is_imac else mat_blk_steel
    scr_mat = {"ide": mat_scr_ide, "doc": mat_scr_doc, "3d": mat_scr_3d}.get(screen_mode, mat_scr_off)
    parts = []
    if is_imac:
        base = add_bevel_box(f"{prefix}_Base", -0.095, 0.095, -0.085, 0.085, 0.0, 0.008, mat_al_silver, bevel_w=0.003, segs=2)
        stand = add_bevel_box(f"{prefix}_Stand", -0.065, 0.065, -0.045, -0.025, 0.008, 0.17, mat_al_silver, bevel_w=0.003, segs=2)
        stand.rotation_euler = Euler((math.radians(10), 0, 0))
        chin = add_bevel_box(f"{prefix}_Chin", -w/2, w/2, -0.012, 0.012, 0.11, 0.165, mat_al_silver, bevel_w=0.004, segs=2)
        parts.extend([base, stand, chin])
    else:
        base = add_cyl(f"{prefix}_Base", (0, -0.01, 0.007), 0.11, 0.105, 0.014, mat_blk_steel, segs=20)
        stand = add_bevel_box(f"{prefix}_Stand", -0.022, 0.022, -0.038, -0.01, 0.012, 0.23, mat_blk_steel, bevel_w=0.004, segs=2)
        parts.extend([base, stand])
    z0 = 0.162 if is_imac else 0.122
    pnl = add_bevel_box(f"{prefix}_Panel", -w/2, w/2, -0.016, 0.010, z0, z0 + h, body_mat, bevel_w=0.005, segs=2)
    # Outward +Y normal UV quad!
    scr = add_uv_quad(
        f"{prefix}_Screen",
        [(-w/2 + 0.012, 0.012, z0 + 0.012), (-w/2 + 0.012, 0.012, z0 + h - 0.012),
         (w/2 - 0.012, 0.012, z0 + h - 0.012), (w/2 - 0.012, 0.012, z0 + 0.012)],
        scr_mat, uvs=[(0,0), (0,1), (1,1), (1,0)]
    )
    dmat = add_bevel_box(f"{prefix}_Mat", -0.34, 0.34, 0.06, 0.36, 0.0, 0.004, mat_deskmat, bevel_w=0.002, segs=1)
    kb = add_bevel_box(f"{prefix}_KB", -0.175, 0.175, 0.13, 0.255, 0.004, 0.022, mat_al_silver if is_imac else mat_blk_steel, bevel_w=0.004, segs=2)
    kmat = mat_pink_kb if pink_kb else (mat_paper if is_imac else mat_chair_blk)
    keys = add_bevel_box(f"{prefix}_Keys", -0.165, 0.165, 0.14, 0.245, 0.022, 0.028, kmat, bevel_w=0.002, segs=1)
    mouse = add_bevel_box(f"{prefix}_Mouse", 0.215, 0.275, 0.16, 0.245, 0.004, 0.030, mat_paper if is_imac else mat_blk_steel, bevel_w=0.011, segs=2)
    parts.extend([pnl, scr, dmat, kb, keys, mouse])
    for o in parts: o.parent = parent

def add_laptop(prefix, cx, cy, z_desk, yaw_deg=0.0, dark=False):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, z_desk))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    bmat = mat_blk_steel if dark else mat_al_silver
    base = add_bevel_box(f"{prefix}_Base", -0.16, 0.16, -0.11, 0.11, 0.0, 0.012, bmat, bevel_w=0.004, segs=2)
    lid = add_bevel_box(f"{prefix}_Lid", -0.16, 0.16, -0.115, -0.105, 0.012, 0.22, bmat, bevel_w=0.003, segs=2)
    lid.rotation_euler = Euler((math.radians(-16), 0, 0))
    scr = add_uv_quad(
        f"{prefix}_Scr",
        [(-0.15, -0.102, 0.025), (-0.15, -0.102, 0.21), (0.15, -0.102, 0.21), (0.15, -0.102, 0.025)],
        mat_scr_ide if dark else mat_scr_doc, uvs=[(0,0), (0,1), (1,1), (1,0)]
    )
    scr.rotation_euler = Euler((math.radians(-16), 0, 0))
    for o in (base, lid, scr): o.parent = parent

def add_radiator(prefix, x_center, y0, y1, z0=0.04, z1=0.68, n_fins=15):
    """Multi-fin grey cast-iron radiator along East window wall (matches IMG_8019 & Photo 6)."""
    dy = (y1 - y0) / max(1, n_fins)
    for k in range(n_fins):
        fy = y0 + (k + 0.5) * dy
        add_bevel_box(f"{prefix}_Fin{k:02d}", x_center - 0.065, x_center + 0.065, fy - dy*0.30, fy + dy*0.30, z0, z1, mat_radiator, bevel_w=0.008, segs=2)
    add_cyl(f"{prefix}_TopBar", (x_center, 0.5*(y0+y1), z1 - 0.06), 0.024, 0.024, y1 - y0 + 0.04, mat_radiator, segs=12, rot=(math.radians(90), 0, 0))
    add_cyl(f"{prefix}_BotBar", (x_center, 0.5*(y0+y1), z0 + 0.06), 0.024, 0.024, y1 - y0 + 0.04, mat_radiator, segs=12, rot=(math.radians(90), 0, 0))

def add_standing_ac_hero(prefix, cx, cy, yaw_deg, mat_body, with_camera=False):
    parent = bpy.data.objects.new(prefix, None)
    parent.location = Vector((cx, cy, 0.0))
    parent.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))
    col_furn.objects.link(parent)
    parts = [
        add_bevel_box(f"{prefix}_Body", -0.24, 0.24, -0.18, 0.18, 0.0, 1.80, mat_body, bevel_w=0.018, segs=3),
        add_bevel_box(f"{prefix}_TopVent", -0.19, 0.19, 0.172, 0.190, 1.38, 1.72, mat_blk_steel, bevel_w=0.005, segs=1),
        add_bevel_box(f"{prefix}_LED", -0.06, 0.06, 0.175, 0.188, 1.18, 1.25, mat_blk_steel, bevel_w=0.003, segs=1),
        add_bevel_box(f"{prefix}_BotGrille", -0.20, 0.20, 0.172, 0.186, 0.14, 0.62, mat_cream_ac, bevel_w=0.004, segs=1),
    ]
    if with_camera:
        # Tiny white tabletop security camera on top of Room A NE AC (IMG_8019.JPG!)
        parts.append(add_cyl(f"{prefix}_CamBase", (-0.06, 0.06, 1.815), 0.035, 0.032, 0.03, mat_white_ac, segs=14))
        parts.append(add_cyl(f"{prefix}_CamHead", (-0.06, 0.06, 1.865), 0.034, 0.034, 0.07, mat_white_ac, segs=16))
        parts.append(add_cyl(f"{prefix}_CamLens", (-0.06, 0.095, 1.868), 0.015, 0.015, 0.012, mat_blk_steel, segs=12, rot=(math.radians(90), 0, 0)))
    for o in parts: o.parent = parent

def add_white_pedestal(name, xmin, xmax, ymin, ymax, face_dir='-Y'):
    add_bevel_box(f"{name}_Case", xmin, xmax, ymin, ymax, 0.04, 0.67, mat_white_dsk, bevel_w=0.007, segs=2)
    add_bevel_box(f"{name}_Plinth", xmin + 0.02, xmax - 0.02, ymin + 0.02, ymax - 0.02, 0.0, 0.04, mat_blk_steel, bevel_w=0.003, segs=1)
    for d in range(3):
        z0 = 0.065 + d * 0.198
        if face_dir == '-Y':
            add_bevel_box(f"{name}_Drw{d}", xmin + 0.012, xmax - 0.012, ymin - 0.012, ymin + 0.004, z0, z0 + 0.182, mat_white_dsk, bevel_w=0.005, segs=2)
            add_bevel_box(f"{name}_Hdl{d}", 0.5*(xmin+xmax)-0.06, 0.5*(xmin+xmax)+0.06, ymin - 0.024, ymin - 0.010, z0 + 0.125, z0 + 0.140, mat_al_silver, bevel_w=0.003, segs=1)
        elif face_dir == '+X':
            add_bevel_box(f"{name}_Drw{d}", xmax - 0.004, xmax + 0.012, ymin + 0.012, ymax - 0.012, z0, z0 + 0.182, mat_white_dsk, bevel_w=0.005, segs=2)
            add_bevel_box(f"{name}_Hdl{d}", xmax + 0.010, xmax + 0.024, 0.5*(ymin+ymax)-0.06, 0.5*(ymin+ymax)+0.06, z0 + 0.125, z0 + 0.140, mat_al_silver, bevel_w=0.003, segs=1)

def add_oak_pedestal(name, xmin, xmax, ymin, ymax):
    add_bevel_box(f"{name}_Case", xmin, xmax, ymin, ymax, 0.04, 0.68, mat_oak, bevel_w=0.006, segs=2)
    add_bevel_box(f"{name}_Plinth", xmin + 0.02, xmax - 0.02, ymin + 0.02, ymax - 0.02, 0.0, 0.04, mat_blk_steel, bevel_w=0.003, segs=1)
    for d in range(3):
        z0 = 0.07 + d * 0.20
        add_bevel_box(f"{name}_Drw{d}", xmin + 0.015, xmax - 0.015, ymin - 0.012, ymin + 0.004, z0, z0 + 0.18, mat_oak, bevel_w=0.005, segs=2)

def add_u_leg_ew(name, xmin, xmax, y_pos, z_top=0.72, mat=mat_white_leg, t=0.042):
    add_bevel_box(f"{name}_L", xmin, xmin + t, y_pos - t/2, y_pos + t/2, 0.0, z_top, mat, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_R", xmax - t, xmax, y_pos - t/2, y_pos + t/2, 0.0, z_top, mat, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_B", xmin, xmax, y_pos - t/2, y_pos + t/2, 0.0, t, mat, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_T", xmin, xmax, y_pos - t/2, y_pos + t/2, z_top - t, z_top, mat, bevel_w=0.004, segs=1)

def add_u_leg_ns(name, x_pos, ymin, ymax, z_top=0.72, mat=mat_blk_steel, t=0.044):
    add_bevel_box(f"{name}_S", x_pos - t/2, x_pos + t/2, ymin, ymin + t, 0.0, z_top, mat, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_N", x_pos - t/2, x_pos + t/2, ymax - t, ymax, 0.0, z_top, mat, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_B", x_pos - t/2, x_pos + t/2, ymin, ymax, 0.0, t, mat, bevel_w=0.004, segs=1)
    add_bevel_box(f"{name}_T", x_pos - t/2, x_pos + t/2, ymin, ymax, z_top - t, z_top, mat, bevel_w=0.004, segs=1)

def add_spot(name, loc, target, energy=95.0, color=(1.0, 0.74, 0.43), spot_deg=60.0, blend=0.55):
    ld = bpy.data.lights.new(name=name, type='SPOT')
    ld.energy = energy; ld.color = color
    ld.spot_size = math.radians(spot_deg); ld.spot_blend = blend
    ld.shadow_soft_size = 0.12
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).normalized().to_track_quat('-Z', 'Y').to_euler()
    col_lgt.objects.link(lo)

# ------------------------------------------------------------------------------
# 3. ROOM B FINISHING TOUCHES (Blue-Wave Desk Orientation + East Radiator)
# ------------------------------------------------------------------------------
for obj in list(bpy.data.objects):
    if obj.name.startswith(("RoomB_BlueWave", "RoomB_Radiator")):
        bpy.data.objects.remove(obj, do_unlink=True)

# Blue-Wave Corner Single iMac Desk (exact match to IMG_8003.JPG: person sits South facing North, iMac back faces North!)
add_bevel_box("RoomB_BlueWave_Top", 2.65, 3.95, 12.50, 13.15, 0.72, 0.76, mat_oak, bevel_w=0.006, segs=2)
add_oak_pedestal("RoomB_BlueWave_PedW", 2.68, 3.12, 12.54, 13.11)
add_u_leg_ns("RoomB_BlueWave_LegE", 3.91, 12.53, 13.12, mat=mat_blk_steel)
add_bevel_box("RoomB_BlueWave_Modesty", 3.12, 3.88, 13.07, 13.11, 0.25, 0.70, mat_dark_pan, bevel_w=0.004, segs=1)
add_hero_monitor("RoomB_BlueWave_iMac", 3.55, 12.95, 0.76, yaw_deg=180.0, is_imac=True, screen_mode="doc")
add_laptop("RoomB_BlueWave_Lap", 2.98, 12.88, 0.76, yaw_deg=172.0, dark=True)
add_cyl("RoomB_BlueWave_Tumbler", (3.24, 12.74, 0.76 + 0.085), 0.036, 0.040, 0.17, mat_mug_blk, segs=16)
add_ergo_chair("RoomB_BlueWave_Chair", 3.45, 12.22, yaw_deg=12.0)

# Room B East Window Cast-Iron Radiator (Photo 6)
add_radiator("RoomB_Radiator", 7.03, 12.60, 13.55, n_fins=14)

# ------------------------------------------------------------------------------
# 4. ROOM A FULL PHOTOREAL REBUILD (Y: 0.00 .. 8.40 m)
# ------------------------------------------------------------------------------
for obj in list(bpy.data.objects):
    if obj.name.startswith(("RoomA_", "PhotoSpot_RoomA_")):
        bpy.data.objects.remove(obj, do_unlink=True)

# 4A. 11-Bay Floor-to-Ceiling Oak Bookshelf with Cabinet Doors, Knobs & 180+ Individual Books
add_bevel_box("RoomA_Shelf_Back", 0.00, 0.03, 0.45, 7.05, 0.0, 2.56, mat_oak, bevel_w=0.003, segs=1)
add_bevel_box("RoomA_Shelf_Plinth", 0.03, 0.37, 0.45, 7.05, 0.0, 0.06, mat_dark_pan, bevel_w=0.003, segs=1)
add_bevel_box("RoomA_Shelf_LowerBody", 0.03, 0.38, 0.45, 7.05, 0.06, 0.80, mat_oak, bevel_w=0.004, segs=1)
bay_w = 6.60 / 11.0
for b in range(11):
    y0 = 0.45 + b * bay_w
    y1 = y0 + bay_w
    # Individual beveled lower cabinet door + knob
    add_bevel_box(f"RoomA_Shelf_Door_{b:02d}", 0.378, 0.402, y0 + 0.008, y1 - 0.008, 0.07, 0.785, mat_oak, bevel_w=0.005, segs=2)
    add_cyl(f"RoomA_Shelf_Knob_{b:02d}", (0.415, y1 - 0.06, 0.66), 0.011, 0.011, 0.022, mat_blk_steel, segs=12, rot=(0, math.radians(90), 0))

for zh in [0.80, 1.38, 1.96, 2.53]:
    add_bevel_box(f"RoomA_Shelf_Horiz_{zh:.2f}", 0.03, 0.39, 0.45, 7.05, zh, zh + 0.026, mat_oak, bevel_w=0.004, segs=1)
for i in range(12):
    yy = 0.45 + i * bay_w
    add_bevel_box(f"RoomA_Shelf_Div_{i:02d}", 0.03, 0.39, yy - 0.013, yy + 0.013, 0.80, 2.556, mat_oak, bevel_w=0.004, segs=1)

# Dense individual books, binders & shelf props matching Photo 1 & IMG_8018.JPG
rng_bk = random.Random(2026)
for b in range(11):
    by0 = 0.45 + b * bay_w + 0.025
    by1 = 0.45 + (b + 1) * bay_w - 0.025
    for r_idx, rz in enumerate([0.826, 1.406, 1.986]):
        if b == 0 and r_idx == 2:
            # Dark stereo/equipment unit on top-left bay (exact detail from Photo 1!)
            add_bevel_box("RoomA_Shelf_EquipBox", 0.08, 0.34, by0 + 0.04, by1 - 0.04, rz, rz + 0.36, mat_blk_steel, bevel_w=0.008, segs=2)
            continue
        if r_idx == 2 and rng_bk.random() < 0.35:
            # Sparse decorative/white boxes on top shelf
            add_bevel_box(f"RoomA_Shelf_Box_{b}_{r_idx}", 0.10, 0.33, by0 + 0.08, by0 + 0.32, rz, rz + 0.24, mat_paper, bevel_w=0.006, segs=1)
            continue
        # Fill bay with a realistic row of 7-13 individual books of varying thicknesses & heights
        cur_y = by0 + rng_bk.uniform(0.0, 0.08)
        n_books = rng_bk.randint(6, 12)
        for k in range(n_books):
            th = rng_bk.uniform(0.018, 0.042)
            if cur_y + th > by1 - 0.03:
                break
            bh = rng_bk.uniform(0.20, 0.31)
            bd = rng_bk.uniform(0.18, 0.27)
            bk = add_bevel_box(
                f"RoomA_Bk_{b}_{r_idx}_{k}",
                0.35 - bd, 0.35, cur_y, cur_y + th - 0.002, rz, rz + bh,
                rng_bk.choice(BOOK_MATS), bevel_w=0.003, segs=1
            )
            cur_y += th

# 4B. SW Corner Plush Cream Lounge Armchair (Photo 2)
ac_p = bpy.data.objects.new("RoomA_Armchair", None)
ac_p.location = Vector((0.92, 0.76, 0.0))
ac_p.rotation_euler = Euler((0, 0, math.radians(-22)))
col_furn.objects.link(ac_p)
arm_parts = [
    add_bevel_box("RoomA_Armchair_Base", -0.38, 0.38, -0.36, 0.36, 0.12, 0.30, mat_cream_sf, bevel_w=0.035, segs=3),
    add_bevel_box("RoomA_Armchair_Cush", -0.32, 0.32, -0.30, 0.36, 0.30, 0.45, mat_cream_sf, bevel_w=0.045, segs=3),
    add_bevel_box("RoomA_Armchair_Back", -0.38, 0.38, -0.38, -0.20, 0.40, 0.98, mat_cream_sf, bevel_w=0.055, segs=3),
    add_bevel_box("RoomA_Armchair_ArmL", -0.42, -0.30, -0.32, 0.34, 0.30, 0.64, mat_cream_sf, bevel_w=0.04, segs=3),
    add_bevel_box("RoomA_Armchair_ArmR",  0.30,  0.42, -0.32, 0.34, 0.30, 0.64, mat_cream_sf, bevel_w=0.04, segs=3),
    add_bevel_box("RoomA_Armchair_Pil",  -0.18,  0.18, -0.20, -0.08, 0.45, 0.72, mat_pillow, bevel_w=0.04, segs=3),
]
for lx in (-0.30, 0.30):
    for ly in (-0.28, 0.28):
        arm_parts.append(add_cyl(f"RoomA_Armchair_Leg_{lx}_{ly}", (lx, ly, 0.06), 0.018, 0.026, 0.12, mat_dark_pan, segs=12))
for o in arm_parts: o.parent = ac_p

# 4C. Room A Desk Island 1 (Center-West Double-Sided White Desks + Olive-Green Dividers)
add_bevel_box("RoomA_Desk1_TopW", 1.75, 2.395, 1.30, 6.70, 0.72, 0.755, mat_white_dsk, bevel_w=0.005, segs=2)
add_bevel_box("RoomA_Desk1_TopE", 2.405, 3.05, 1.30, 6.70, 0.72, 0.755, mat_white_dsk, bevel_w=0.005, segs=2)
for ly in [1.34, 2.68, 4.02, 5.36, 6.66]:
    add_u_leg_ew(f"RoomA_Desk1_Leg_{ly:.1f}", 1.78, 3.02, ly, z_top=0.72, mat=mat_white_leg)
# Segmented olive-green acoustic dividers with aluminum clips
for idx, (dy0, dy1) in enumerate([(1.42, 2.60), (2.74, 3.94), (4.08, 5.28), (5.42, 6.60)]):
    add_bevel_box(f"RoomA_Desk1_Div_{idx}", 2.385, 2.415, dy0, dy1, 0.76, 1.11, mat_green_div, bevel_w=0.008, segs=2)
    add_bevel_box(f"RoomA_Desk1_ClipA_{idx}", 2.375, 2.425, dy0 + 0.14, dy0 + 0.18, 0.755, 0.80, mat_al_silver, bevel_w=0.003, segs=1)
    add_bevel_box(f"RoomA_Desk1_ClipB_{idx}", 2.375, 2.425, dy1 - 0.18, dy1 - 0.14, 0.755, 0.80, mat_al_silver, bevel_w=0.003, segs=1)
# White rolling 3-drawer pedestals
add_white_pedestal("RoomA_Desk1_PedSW", 1.78, 2.18, 1.40, 1.84, face_dir='-Y')
add_white_pedestal("RoomA_Desk1_PedME", 2.62, 3.02, 3.30, 3.74, face_dir='+X')
add_white_pedestal("RoomA_Desk1_PedNE", 2.62, 3.02, 6.18, 6.62, face_dir='+X')

for idx, my in enumerate([1.98, 3.32, 4.66, 6.00]):
    # West side
    add_hero_monitor(f"RoomA_Mon1W_{idx}", 2.18, my, 0.755, yaw_deg=90.0, is_imac=(idx == 0),
                     screen_mode=["ide", "doc", "3d", "ide"][idx], pink_kb=(idx == 1))
    if idx % 2 == 0:
        add_ergo_chair(f"RoomA_Chair1W_{idx}", 1.32, my + 0.04, yaw_deg=-86.0)
    else:
        add_sled_chair(f"RoomA_Chair1W_{idx}", 1.34, my - 0.04, yaw_deg=-94.0, green_back=True)
    # East side
    add_hero_monitor(f"RoomA_Mon1E_{idx}", 2.62, my, 0.755, yaw_deg=-90.0,
                     screen_mode=["doc", "ide", "doc", "3d"][idx], pink_kb=(idx == 0))
    if idx in (0, 2):
        add_ergo_chair(f"RoomA_Chair1E_{idx}", 3.46, my - 0.03, yaw_deg=95.0)
    else:
        add_sled_chair(f"RoomA_Chair1E_{idx}", 3.44, my + 0.04, yaw_deg=85.0, green_back=True)
    # Lived-in desk clutter (mugs, notebooks, power strip)
    add_cyl(f"RoomA_D1_Mug_{idx}", (2.82, my - 0.34, 0.755 + 0.052), 0.034, 0.038, 0.104,
            mat_mug_w if idx % 2 == 0 else mat_mug_teal, segs=16)
    add_bevel_box(f"RoomA_D1_Bk_{idx}", 1.85, 2.08, my + 0.28, my + 0.46, 0.755, 0.785, BOOK_MATS[idx], bevel_w=0.003, segs=1)
    add_bevel_box(f"RoomA_D1_Pwr_{idx}", 2.48, 2.55, my - 0.46, my - 0.24, 0.755, 0.782, mat_paper, bevel_w=0.004, segs=1)

add_laptop("RoomA_Desk1_Lap", 2.84, 5.15, 0.755, yaw_deg=-78.0, dark=True)
# Iconic orange ribbed cylindrical trash bin & grey bin beside Row 1 (IMG_8018.JPG & Photo 2!)
add_cyl("RoomA_OrangeBin", (3.18, 4.10, 0.155), 0.105, 0.130, 0.31, mat_orange_bn, segs=20)
add_cyl("RoomA_GreyBin",   (3.16, 6.52, 0.145), 0.100, 0.125, 0.29, mat_grey_bin, segs=20)

# 4D. Room A Desk Island 2 (East Window-Side White Desks + Olive-Green Dividers)
add_bevel_box("RoomA_Desk2_TopW", 4.95, 5.595, 1.50, 6.50, 0.72, 0.755, mat_white_dsk, bevel_w=0.005, segs=2)
add_bevel_box("RoomA_Desk2_TopE", 5.605, 6.25, 1.50, 6.50, 0.72, 0.755, mat_white_dsk, bevel_w=0.005, segs=2)
for ly in [1.54, 3.18, 4.82, 6.46]:
    add_u_leg_ew(f"RoomA_Desk2_Leg_{ly:.1f}", 4.98, 6.22, ly, z_top=0.72, mat=mat_white_leg)
for idx, (dy0, dy1) in enumerate([(1.62, 3.08), (3.26, 4.72), (4.90, 6.38)]):
    add_bevel_box(f"RoomA_Desk2_Div_{idx}", 5.585, 5.615, dy0, dy1, 0.76, 1.11, mat_green_div, bevel_w=0.008, segs=2)
add_white_pedestal("RoomA_Desk2_PedNW", 4.98, 5.38, 6.02, 6.46, face_dir='-Y')
for idx, my in enumerate([2.25, 3.90, 5.55]):
    add_hero_monitor(f"RoomA_Mon2W_{idx}", 5.38, my, 0.755, yaw_deg=90.0, screen_mode=["ide", "3d", "doc"][idx])
    add_sled_chair(f"RoomA_Chair2W_{idx}", 4.52, my + (0.05 if idx == 1 else -0.03), yaw_deg=-86.0 if idx % 2 == 0 else -95.0, green_back=True)
    add_cyl(f"RoomA_D2_Mug_{idx}", (5.12, my + 0.32, 0.755 + 0.052), 0.035, 0.039, 0.104, mat_mug_w, segs=16)
add_laptop("RoomA_Desk2_Lap", 5.18, 3.45, 0.755, yaw_deg=82.0)

# 4E. Room A North Wall: Large Screen + Oak Console + Awards/Trophies + Water Dispenser + NE AC + Radiators
add_bevel_box("RoomA_LargeScreen_Frm", 3.12, 6.32, 8.25, 8.33, 1.34, 2.78, mat_blk_steel, bevel_w=0.008, segs=2)
add_bevel_box("RoomA_LargeScreen_Pnl", 3.15, 6.29, 8.235, 8.255, 1.37, 2.75, mat_scr_off, bevel_w=0.002, segs=1)
add_bevel_box("RoomA_Console_Top", 3.00, 6.26, 7.68, 8.32, 0.76, 0.80, mat_oak, bevel_w=0.006, segs=2)
add_u_leg_ns("RoomA_Console_LegE", 6.22, 7.72, 8.28, z_top=0.76, mat=mat_blk_steel)
add_u_leg_ns("RoomA_Console_LegW", 3.05, 7.72, 8.28, z_top=0.76, mat=mat_white_leg)
add_oak_pedestal("RoomA_Console_Ped", 4.48, 5.05, 7.72, 8.28)
add_white_pedestal("RoomA_WhiteCab", 2.48, 2.96, 7.72, 8.28, face_dir='-Y')

# Detailed Awards & Trophies on Console Table (exact match to IMG_8019.JPG!)
# 1. Crystal trophy 1
add_bevel_box("RoomA_Trophy1_Base", 3.50, 3.64, 7.98, 8.10, 0.80, 0.85, mat_blk_steel, bevel_w=0.004, segs=1)
add_bevel_box("RoomA_Trophy1_Col",  3.53, 3.61, 8.01, 8.07, 0.85, 1.14, mat_glass_clr, bevel_w=0.006, segs=2)
# 2. Red-framed Golden Award Plaque (award_gold_plaque.png)
plq = add_uv_quad("RoomA_AwardPlaque_Gold",
    [(3.85, 8.08, 0.805), (4.35, 8.08, 0.805), (4.35, 8.14, 1.12), (3.85, 8.14, 1.12)], mat_aw_gold)
# 3. Two tall crystal trophies
for ti, tx in enumerate([4.56, 4.74]):
    add_bevel_box(f"RoomA_Trophy{ti+2}_Base", tx - 0.055, tx + 0.055, 7.98, 8.08, 0.80, 0.84, mat_blk_steel, bevel_w=0.004, segs=1)
    add_bevel_box(f"RoomA_Trophy{ti+2}_Col",  tx - 0.032, tx + 0.032, 8.00, 8.06, 0.84, 1.12 + ti*0.04, mat_glass_clr, bevel_w=0.005, segs=2)
# 4. Silver-framed & Gold-framed Certificates tilted back
add_uv_quad("RoomA_Cert_Silver1",
    [(5.02, 8.06, 0.805), (5.30, 8.06, 0.805), (5.30, 8.13, 1.14), (5.02, 8.13, 1.14)], mat_aw_silv)
add_uv_quad("RoomA_Cert_Silver2",
    [(5.45, 8.06, 0.805), (5.84, 8.06, 0.805), (5.84, 8.13, 1.09), (5.45, 8.13, 1.09)], mat_aw_silv)

# Water Dispenser + 2 Blue 18.9L Water Jugs (IMG_8019.JPG!)
add_bevel_box("RoomA_WaterDisp_Body", 6.30, 6.60, 7.94, 8.26, 0.0, 0.88, mat_white_ac, bevel_w=0.012, segs=2)
add_bevel_box("RoomA_WaterDisp_Recess", 6.35, 6.55, 7.92, 7.96, 0.56, 0.78, mat_grey_bin, bevel_w=0.004, segs=1)
add_cyl("RoomA_WaterJug_Top", (6.45, 8.10, 1.10), 0.135, 0.135, 0.42, mat_water_jug, segs=22)
add_cyl("RoomA_WaterJug_Spare", (6.52, 7.56, 0.21), 0.135, 0.135, 0.42, mat_water_jug, segs=22)
add_cyl("RoomA_WaterJug_Neck", (6.52, 7.56, 0.45), 0.032, 0.032, 0.07, mat_water_jug, segs=14)

# Room A NE Corner Standing AC with tiny white camera on top (IMG_8019.JPG!)
add_standing_ac_hero("RoomA_NE_StandingAC", 6.86, 8.06, yaw_deg=180.0, mat_body=mat_cream_ac, with_camera=True)
# Room A East Window Cast-Iron Radiators
add_radiator("RoomA_Radiator_N", 7.03, 6.10, 7.50, n_fins=18)
add_radiator("RoomA_Radiator_S", 7.03, 2.00, 3.35, n_fins=16)

# Room A Subtle Warm Accent Spots (Blue Logo wall + North Large Screen console)
add_spot("PhotoSpot_RoomA_Logo", (3.60, 0.85, 3.40), (3.60, 0.05, 2.10), energy=85.0, color=(1.0, 0.82, 0.62), spot_deg=65.0)
add_spot("PhotoSpot_RoomA_Awards", (4.70, 7.20, 3.40), (4.70, 8.15, 1.10), energy=80.0, color=(1.0, 0.78, 0.50), spot_deg=65.0)

# ------------------------------------------------------------------------------
# 5. GLASS MEETING ROOM FULL PHOTOREAL REBUILD (X: 2.45..7.20, Y: 8.40..12.00)
# ------------------------------------------------------------------------------
for obj in list(bpy.data.objects):
    if obj.name.startswith(("Meeting_", "PhotoSpot_Meeting_")):
        bpy.data.objects.remove(obj, do_unlink=True)

# Conference Table (2-piece beveled white top + dark metal legs)
add_bevel_box("Meeting_Table_TopW", 3.65, 4.796, 9.65, 10.75, 0.72, 0.76, mat_white_dsk, bevel_w=0.006, segs=2)
add_bevel_box("Meeting_Table_TopE", 4.804, 5.95, 9.65, 10.75, 0.72, 0.76, mat_white_dsk, bevel_w=0.006, segs=2)
for lx in [3.70, 4.76, 4.84, 5.90]:
    for ly in [9.70, 10.70]:
        add_bevel_box(f"Meeting_Leg_{lx:.2f}_{ly:.2f}", lx - 0.026, lx + 0.026, ly - 0.026, ly + 0.026, 0.0, 0.72, mat_blk_steel, bevel_w=0.004, segs=1)

# West Main Monitor (facing West toward entrance/head chair)
add_hero_monitor("Meeting_MainMonitor", 4.12, 10.20, 0.76, yaw_deg=90.0, screen_mode="3d", w=0.68, h=0.40)

# Ender-3 Style Black Gantry 3D Printer on East/SE end of table (IMG_8010.JPG!)
p3d = bpy.data.objects.new("Meeting_3DPrinter", None)
p3d.location = Vector((5.58, 9.95, 0.76))
p3d.rotation_euler = Euler((0, 0, math.radians(-18)))
col_furn.objects.link(p3d)
p3_parts = [
    add_bevel_box("Meeting_3DP_Base", -0.22, 0.22, -0.22, 0.22, 0.0, 0.055, mat_blk_steel, bevel_w=0.005, segs=1),
    add_bevel_box("Meeting_3DP_Bed",  -0.14, 0.14, -0.14, 0.14, 0.07, 0.088, mat_chair_blk, bevel_w=0.003, segs=1),
    add_bevel_box("Meeting_3DP_ColL", -0.21, -0.17, -0.02, 0.02, 0.055, 0.48, mat_blk_steel, bevel_w=0.003, segs=1),
    add_bevel_box("Meeting_3DP_ColR",  0.17,  0.21, -0.02, 0.02, 0.055, 0.48, mat_blk_steel, bevel_w=0.003, segs=1),
    add_bevel_box("Meeting_3DP_TopB", -0.21,  0.21, -0.02, 0.02, 0.46, 0.495, mat_blk_steel, bevel_w=0.003, segs=1),
    add_bevel_box("Meeting_3DP_XBar", -0.17,  0.17, -0.015, 0.015, 0.24, 0.27, mat_blk_steel, bevel_w=0.003, segs=1),
    add_bevel_box("Meeting_3DP_Head", -0.035, 0.035, -0.03, 0.04, 0.20, 0.28, mat_blk_steel, bevel_w=0.004, segs=1),
    # Spool holder + bronze/brown filament spool on top!
    add_bevel_box("Meeting_3DP_SpArm", -0.14, -0.11, -0.015, 0.015, 0.495, 0.62, mat_blk_steel, bevel_w=0.003, segs=1),
    add_cyl("Meeting_3DP_Spool", (-0.125, 0.02, 0.61), 0.10, 0.10, 0.055, mat_filament, segs=24, rot=(math.radians(90), 0, 0)),
]
for o in p3_parts: o.parent = p3d

# White Epson-style Projector on table (IMG_8010.JPG!)
proj = bpy.data.objects.new("Meeting_Projector", None)
proj.location = Vector((5.02, 9.88, 0.76))
proj.rotation_euler = Euler((0, 0, math.radians(-10)))
col_furn.objects.link(proj)
pr_parts = [
    add_bevel_box("Meeting_Proj_Body", -0.15, 0.15, -0.12, 0.12, 0.0, 0.085, mat_white_ac, bevel_w=0.012, segs=2),
    add_cyl("Meeting_Proj_Lens", (-0.07, 0.122, 0.044), 0.028, 0.028, 0.018, mat_blk_steel, segs=18, rot=(math.radians(90), 0, 0)),
    add_cyl("Meeting_Proj_Glass", (-0.07, 0.132, 0.044), 0.022, 0.022, 0.005, mat_glass_clr, segs=16, rot=(math.radians(90), 0, 0)),
]
for o in pr_parts: o.parent = proj

# Power Strip + Clear Water Bottle (red cap) + Open Cardboard Box on table (IMG_8010.JPG!)
add_bevel_box("Meeting_PowerStrip", 4.52, 4.78, 10.12, 10.20, 0.76, 0.79, mat_paper, bevel_w=0.004, segs=1)
add_cyl("Meeting_WaterBottle", (5.16, 10.16, 0.76 + 0.10), 0.032, 0.030, 0.20, mat_glass_clr, segs=16)
add_cyl("Meeting_WaterCap",    (5.16, 10.16, 0.76 + 0.21), 0.015, 0.015, 0.02, mat_red_cap, segs=12)

# Open Cardboard Delivery Box on NE corner of conference table
add_bevel_box("Meeting_OpenBox_Bot", 5.52, 5.90, 10.32, 10.68, 0.76, 0.94, mat_card_raw, bevel_w=0.004, segs=1)
add_bevel_box("Meeting_OpenBox_In",  5.54, 5.88, 10.34, 10.66, 0.90, 0.945, mat_paper, bevel_w=0.003, segs=1)
flap1 = add_bevel_box("Meeting_OpenBox_F1", 5.52, 5.90, 10.68, 10.82, 0.94, 0.952, mat_card_raw, bevel_w=0.002, segs=1)
flap1.rotation_euler = Euler((math.radians(22), 0, 0))

# Chairs: 1 ergonomic caster chair West + 4 sleek chrome sled-base black mesh visitor chairs!
add_ergo_chair("Meeting_Chair_W",  3.22, 10.20, yaw_deg=-90.0)
add_sled_chair("Meeting_Chair_S1", 4.42, 9.24,  yaw_deg=6.0,   chrome_frame=True)
add_sled_chair("Meeting_Chair_S2", 5.18, 9.24,  yaw_deg=-5.0,  chrome_frame=True)
add_sled_chair("Meeting_Chair_N1", 4.45, 11.16, yaw_deg=174.0, chrome_frame=True)
add_sled_chair("Meeting_Chair_N2", 5.25, 11.16, yaw_deg=186.0, chrome_frame=True)

# Black Server Rack Cabinet with Perforated/Glass Door + LEDs + Textured Cardboard Box on top
add_bevel_box("Meeting_Rack_Body", 2.95, 4.15, 8.50, 9.05, 0.0, 1.08, mat_blk_steel, bevel_w=0.010, segs=2)
add_bevel_box("Meeting_Rack_Glass", 3.04, 4.06, 9.04, 9.06, 0.08, 1.00, mat_glass_clr, bevel_w=0.003, segs=1)
for u in range(5):
    zu = 0.22 + u * 0.14
    add_bevel_box(f"Meeting_Rack_U{u}", 3.10, 4.00, 8.85, 9.01, zu, zu + 0.08, mat_chair_blk, bevel_w=0.003, segs=1)
    add_bevel_box(f"Meeting_Rack_LED{u}", 3.92, 3.95, 9.01, 9.02, zu + 0.03, zu + 0.045, mat_led_grn if u % 2 == 0 else mat_led_blu, bevel_w=0.001, segs=1)
add_bevel_box("Meeting_CardboardBox", 3.16, 3.94, 8.56, 8.98, 1.08, 1.44, mat_cardboard, bevel_w=0.006, segs=1)

# Meeting Room NE White Standing AC + Gathered Beige Curtain along NW Glass
add_standing_ac_hero("Meeting_WhiteAC", 6.68, 11.55, yaw_deg=180.0, mat_body=mat_white_ac)
for c_i in range(6):
    add_cyl(f"Meeting_Curtain_{c_i}", (2.56, 11.45 + c_i * 0.085, 1.42), 0.042, 0.052, 2.84, mat_curtain, segs=14)

# 3 Warm 3000K Wall-Wash Spotlights along Meeting Room South Poster Wall (exact match to IMG_8010.JPG!)
for i, sx in enumerate([3.55, 4.65, 5.75]):
    add_spot(f"PhotoSpot_Meeting_{i}", (sx, 9.15, 3.30), (sx, 8.48, 1.80), energy=105.0, color=(1.0, 0.72, 0.38), spot_deg=56.0)

# ------------------------------------------------------------------------------
# 6. CORRIDOR FULL PHOTOREAL REBUILD (X: 0.00..2.45, Y: 8.40..12.00)
# ------------------------------------------------------------------------------
for obj in list(bpy.data.objects):
    if obj.name.startswith(("Corridor_", "PhotoSpot_Corridor_")):
        bpy.data.objects.remove(obj, do_unlink=True)

# West High Bar Counter (White top + sleek black square-tube steel frame, IMG_8009.JPG!)
add_bevel_box("Corridor_Counter_Top", 0.02, 0.60, 8.85, 11.15, 0.98, 1.02, mat_white_dsk, bevel_w=0.005, segs=2)
for ly in [8.90, 10.00, 11.10]:
    add_u_leg_ew(f"Corridor_Counter_Leg_{ly:.1f}", 0.04, 0.57, ly, z_top=0.98, mat=mat_blk_steel, t=0.036)
add_bevel_box("Corridor_Counter_Rail", 0.28, 0.32, 8.90, 11.10, 0.24, 0.275, mat_blk_steel, bevel_w=0.003, segs=1)

# 2 White-Top Black-Frame High Bar Stools tucked under counter (IMG_8009.JPG!)
for s_i, sy in enumerate([9.45, 10.35]):
    st = bpy.data.objects.new(f"Corridor_Stool_{s_i}", None)
    st.location = Vector((0.36, sy, 0.0))
    st.rotation_euler = Euler((0, 0, math.radians(4 if s_i == 0 else -3)))
    col_furn.objects.link(st)
    sp = [
        add_bevel_box(f"Corridor_StSeat_{s_i}", -0.17, 0.17, -0.17, 0.17, 0.66, 0.695, mat_white_dsk, bevel_w=0.006, segs=2),
        add_bevel_box(f"Corridor_StBarF_{s_i}", -0.15, 0.15, -0.16, -0.14, 0.22, 0.24, mat_blk_steel, bevel_w=0.002, segs=1),
        add_bevel_box(f"Corridor_StBarB_{s_i}", -0.15, 0.15,  0.14,  0.16, 0.22, 0.24, mat_blk_steel, bevel_w=0.002, segs=1),
    ]
    for lx in (-0.15, 0.15):
        for ly in (-0.15, 0.15):
            sp.append(add_bevel_box(f"Corridor_StLeg_{s_i}_{lx}_{ly}", lx - 0.012, lx + 0.012, ly - 0.012, ly + 0.012, 0.0, 0.66, mat_blk_steel, bevel_w=0.002, segs=1))
    for o in sp: o.parent = st

# Black Network Rack on Counter + Glass Front + Ethernet Cables + 3 Routers with 6 Antennas (IMG_8009.JPG!)
add_bevel_box("Corridor_NetRack_Body", 0.05, 0.52, 8.95, 9.52, 1.02, 1.58, mat_blk_steel, bevel_w=0.008, segs=2)
add_bevel_box("Corridor_NetRack_Glass", 0.515, 0.530, 9.01, 9.46, 1.08, 1.52, mat_glass_clr, bevel_w=0.002, segs=1)
for sw in range(3):
    zs = 1.15 + sw * 0.12
    add_bevel_box(f"Corridor_NetRack_Sw{sw}", 0.18, 0.49, 9.02, 9.45, zs, zs + 0.05, mat_chair_blk, bevel_w=0.002, segs=1)
    add_cyl(f"Corridor_EthB_{sw}", (0.495, 9.15 + sw*0.08, zs + 0.02), 0.006, 0.006, 0.18, mat_eth_blu, segs=8, rot=(math.radians(35), 0, 0))
    add_cyl(f"Corridor_EthY_{sw}", (0.495, 9.25 + sw*0.05, zs + 0.02), 0.006, 0.006, 0.16, mat_eth_yel, segs=8, rot=(math.radians(-30), 0, 0))
# 3 Black Wi-Fi Routers + 6 Vertical Antennas on top of Rack!
for r_i, ry in enumerate([9.06, 9.24, 9.42]):
    add_bevel_box(f"Corridor_Router_{r_i}", 0.16, 0.36, ry - 0.06, ry + 0.06, 1.58, 1.615, mat_blk_steel, bevel_w=0.004, segs=1)
    add_cyl(f"Corridor_AntA_{r_i}", (0.20, ry - 0.04, 1.72), 0.005, 0.004, 0.22, mat_blk_steel, segs=8, rot=(math.radians(-8), 0, 0))
    add_cyl(f"Corridor_AntB_{r_i}", (0.20, ry + 0.04, 1.72), 0.005, 0.004, 0.22, mat_blk_steel, segs=8, rot=(math.radians(8), 0, 0))

# HP Multifunction Black Laser Printer (IMG_8009.JPG!)
add_bevel_box("Corridor_Printer_Base", 0.10, 0.48, 9.86, 10.34, 1.02, 1.24, mat_blk_steel, bevel_w=0.010, segs=2)
add_bevel_box("Corridor_Printer_Scan", 0.09, 0.49, 9.85, 10.35, 1.24, 1.32, mat_blk_steel, bevel_w=0.008, segs=2)
add_bevel_box("Corridor_Printer_ADF",  0.14, 0.42, 9.94, 10.26, 1.32, 1.365, mat_blk_steel, bevel_w=0.006, segs=2)
add_bevel_box("Corridor_Printer_Tray", 0.47, 0.56, 9.96, 10.24, 1.04, 1.06, mat_paper, bevel_w=0.002, segs=1)

# 2 Stacked Dark-Blue A4 Paper Ream Boxes + Leaning Flat Mop & Broom/Dustpan (IMG_8009.JPG!)
add_bevel_box("Corridor_PaperBox1", 0.14, 0.46, 10.66, 10.98, 1.02, 1.075, mat_blue_box, bevel_w=0.004, segs=1)
add_bevel_box("Corridor_PaperBox2", 0.15, 0.45, 10.67, 10.97, 1.075, 1.13, mat_blue_box, bevel_w=0.004, segs=1)
add_bevel_box("Corridor_MopPad",    0.08, 0.22, 11.24, 11.34, 0.02, 0.38, mat_white_ac, bevel_w=0.008, segs=2)
add_cyl("Corridor_MopHandle",       (0.14, 11.29, 0.78), 0.012, 0.012, 1.18, mat_al_silver, segs=10, rot=(0, math.radians(-5), 0))
add_bevel_box("Corridor_Dustpan",   0.18, 0.42, 11.40, 11.62, 0.0, 0.09, mat_white_ac, bevel_w=0.008, segs=2)
add_cyl("Corridor_BroomHandle",     (0.28, 11.50, 0.48), 0.011, 0.011, 0.88, mat_al_silver, segs=10, rot=(math.radians(8), 0, 0))

add_spot("PhotoSpot_Corridor_Counter", (1.25, 10.00, 3.20), (0.30, 10.00, 1.20), energy=75.0, color=(1.0, 0.80, 0.56), spot_deg=72.0)

# ------------------------------------------------------------------------------
# 7. Pack All Textures, Re-export PBR GLB & Render All 5 Views (Cycles CPU 48 spp)
# ------------------------------------------------------------------------------
try:
    bpy.ops.file.pack_all()
except Exception:
    pass

if col_gs:
    for o in col_gs.objects: o.hide_viewport = True; o.hide_render = True
if col_guides:
    for o in col_guides.objects: o.hide_viewport = True; o.hide_render = True

bpy.ops.export_scene.gltf(
    filepath=GLB_PATH, export_format='GLB', use_visible=True,
    export_materials='EXPORT', export_image_format='JPEG',
)
print(f"Exported Full-Office Photoreal PBR GLB: {GLB_PATH} ({os.path.getsize(GLB_PATH)/1048576:.1f} MiB)", flush=True)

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

def look_at_quat(loc, target):
    fwd = (Vector(target) - Vector(loc)).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()
    return Matrix(((right.x, up.x, -fwd.x), (right.y, up.y, -fwd.y), (right.z, up.z, -fwd.z))).to_quaternion()

RENDER_VIEWS = [
    ("01_pbr_roomB_raw.png",           "Hero_RoomB_Cam", None, None, None),
    ("02_pbr_corridor_raw.png",        None, (1.85, 11.75, 1.48), (0.35, 9.65, 1.05), 18.0),
    ("03_pbr_meeting_raw.png",         None, (6.55, 11.20, 1.55), (3.55, 9.35, 1.15), 16.0),
    ("04_pbr_roomA_raw.png",           None, (1.05, 1.25, 1.58),  (4.40, 6.20, 1.20), 16.5),
    ("05_pbr_roomB_from_east_raw.png", None, (6.75, 15.25, 1.55), (1.20, 15.10, 1.25), 15.5),
]

for fname, existing_cam, loc, tgt, lens in RENDER_VIEWS:
    tmp_cam = None; tmp_data = None
    if existing_cam and bpy.data.objects.get(existing_cam):
        scene.camera = bpy.data.objects[existing_cam]
    else:
        tmp_data = bpy.data.cameras.new("Temp_RenderCam")
        tmp_data.lens = lens
        tmp_cam = bpy.data.objects.new("Temp_RenderCam", tmp_data)
        tmp_cam.rotation_mode = 'QUATERNION'
        tmp_cam.location = Vector(loc)
        tmp_cam.rotation_quaternion = look_at_quat(Vector(loc), Vector(tgt))
        scene.collection.objects.link(tmp_cam)
        scene.camera = tmp_cam
    scene.render.filepath = os.path.join(RENDERS_DIR, fname)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {fname}", flush=True)
    if tmp_cam:
        bpy.data.objects.remove(tmp_cam, do_unlink=True)
        bpy.data.cameras.remove(tmp_data)

# Restore EEVEE + 13-View 3DGS + WalkthroughCam & Save Main .blend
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
print("FULL OFFICE PHOTOREAL UPGRADE COMPLETE!", flush=True)
