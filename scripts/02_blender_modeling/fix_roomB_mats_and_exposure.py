import os
import bpy
from mathutils import Vector, Matrix

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
RENDERS_DIR = os.path.join(OUT, "renders")
BLEND_PATH = os.path.join(OUT, "office_unified_space.blend")
GLB_PATH = os.path.join(OUT, "office_pbr_twin.glb")

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene
col_gs = bpy.data.collections.get("01_Office_3DGS_Splats")
col_guides = bpy.data.collections.get("04_Architectural_Floorplan_Guides")

mat_oak       = bpy.data.materials.get("Mat_Oak_Furniture")
mat_blk_steel = bpy.data.materials.get("PR_BlackSteel")
mat_chrome    = bpy.data.materials.get("PR_Chrome")
mat_al_silver = bpy.data.materials.get("PR_AppleSilver")
mat_chair_blk = bpy.data.materials.get("PR_ChairMeshBlk")
mat_chair_grn = bpy.data.materials.get("PR_ChairMeshGrn")
mat_deskmat   = bpy.data.materials.get("PR_DeskMat")
mat_paper     = bpy.data.materials.get("PR_PaperWhite")
mat_mug_w     = bpy.data.materials.get("PR_MugWhite")
mat_mug_teal  = bpy.data.materials.get("PR_MugTeal")
mat_dark_pan  = bpy.data.materials.get("PR_DarkBrownPanel")
mat_blue_book = bpy.data.materials.get("PR_BkNavy")
mat_scr_doc   = bpy.data.materials.get("PR_ScreenDoc")
mat_scr_ide   = bpy.data.materials.get("PR_ScreenIDE")
mat_scr_3d    = bpy.data.materials.get("PR_Screen3D")

# Tone down bright white screen emission so it doesn't blow out highlights
if mat_scr_doc and mat_scr_doc.node_tree:
    bsdf = next((n for n in mat_scr_doc.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.42

def set_mat(obj, mat):
    if obj.type == 'MESH' and obj.data and mat:
        obj.data.materials.clear()
        obj.data.materials.append(mat)

# Restore all orphaned material slots on RoomB_Desk_* and RoomB_Clutter_*
fixed_count = 0
for obj in bpy.data.objects:
    if obj.type != 'MESH' or not obj.data:
        continue
    n = obj.name
    if not (n.startswith("RoomB_Desk_") or n.startswith("RoomB_Clutter_")):
        continue
    # Only fix if slot is empty/None or explicitly targeted
    needs_fix = (len(obj.data.materials) == 0) or (obj.data.materials[0] is None)
    if not needs_fix:
        continue

    if any(k in n for k in ("_Leg", "_Grom", "_Plinth", "_PCTower", "_Hub", "_Spoke", "_Wheel", "_Mech", "_Spine", "_BackFrm", "_ArmP")):
        set_mat(obj, mat_blk_steel)
    elif "_Lift" in n:
        set_mat(obj, mat_chrome)
    elif "_BackMsh" in n:
        # Green mesh chairs on SE island (ChairE_0 and ChairW_1)
        if "Desk_SE_ChairE_0" in n or "Desk_SE_ChairW_1" in n:
            set_mat(obj, mat_chair_grn)
        else:
            set_mat(obj, mat_chair_blk)
    elif any(k in n for k in ("_Seat", "_ArmPad")):
        set_mat(obj, mat_chair_blk)
    elif "_EndPanel" in n:
        set_mat(obj, mat_dark_pan)
    elif "_Mat" in n:
        set_mat(obj, mat_deskmat)
    elif any(k in n for k in ("_Base", "_Stand", "_Chin", "_Panel", "_KB", "_Lid")):
        # Silver for iMacs (NW_MonW_0, SE_MonW_1) and Laptops; black steel for regular monitors
        if any(k in n for k in ("Desk_NW_MonW_0", "Desk_SE_MonW_1", "_Laptop_")):
            set_mat(obj, mat_al_silver)
        else:
            set_mat(obj, mat_blk_steel)
    elif "_Keys" in n or "_Mouse" in n:
        if any(k in n for k in ("Desk_NW_MonW_0", "Desk_SE_MonW_1")):
            set_mat(obj, mat_paper)
        else:
            set_mat(obj, mat_chair_blk)
    elif "_Mug" in n:
        set_mat(obj, mat_mug_teal if sum(ord(c) for c in n) % 2 == 0 else mat_mug_w)
    elif "_Bk0" in n:
        set_mat(obj, mat_blue_book)
    elif "_Bk1" in n or "_Pwr" in n:
        set_mat(obj, mat_paper)
    else:
        set_mat(obj, mat_blk_steel)
    fixed_count += 1

print(f"Restored PBR materials on {fixed_count} Room B objects!", flush=True)

# Re-export Pure-Mesh PBR GLB with all Room B materials restored!
if col_gs:
    for o in col_gs.objects: o.hide_viewport = True; o.hide_render = True
if col_guides:
    for o in col_guides.objects: o.hide_viewport = True; o.hide_render = True

bpy.ops.export_scene.gltf(
    filepath=GLB_PATH, export_format='GLB', use_visible=True,
    export_materials='EXPORT', export_image_format='JPEG',
)
print(f"Re-exported fixed PBR GLB: {GLB_PATH} ({os.path.getsize(GLB_PATH)/1048576:.1f} MiB)", flush=True)

# Re-render Room B (01, 05) and Meeting Room (03) with calibrated AgX exposure = 0.05!
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 36
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.render.resolution_x = 1280
scene.render.resolution_y = 800
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = 0.05

def look_at_quat(loc, target):
    fwd = (Vector(target) - Vector(loc)).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()
    return Matrix(((right.x, up.x, -fwd.x), (right.y, up.y, -fwd.y), (right.z, up.z, -fwd.z))).to_quaternion()

for fname, existing_cam, loc, tgt, lens in [
    ("01_pbr_roomB_raw.png",           "Hero_RoomB_Cam", None, None, None),
    ("03_pbr_meeting_raw.png",         None, (6.55, 11.20, 1.55), (3.55, 9.35, 1.15), 16.0),
    ("05_pbr_roomB_from_east_raw.png", None, (6.75, 15.25, 1.55), (1.20, 15.10, 1.25), 15.5),
]:
    tmp_cam = None; tmp_data = None
    if existing_cam and bpy.data.objects.get(existing_cam):
        scene.camera = bpy.data.objects[existing_cam]
    else:
        tmp_data = bpy.data.cameras.new("Temp_FixCam")
        tmp_data.lens = lens
        tmp_cam = bpy.data.objects.new("Temp_FixCam", tmp_data)
        tmp_cam.rotation_mode = 'QUATERNION'
        tmp_cam.location = Vector(loc)
        tmp_cam.rotation_quaternion = look_at_quat(Vector(loc), Vector(tgt))
        scene.collection.objects.link(tmp_cam)
        scene.camera = tmp_cam
    scene.render.filepath = os.path.join(RENDERS_DIR, fname)
    bpy.ops.render.render(write_still=True)
    print(f"Re-rendered: {fname}", flush=True)
    if tmp_cam:
        bpy.data.objects.remove(tmp_cam, do_unlink=True)
        bpy.data.cameras.remove(tmp_data)

# Restore EEVEE + 3DGS + WalkthroughCam & Save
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
print("ROOM B MATERIAL & EXPOSURE FIX COMPLETE!", flush=True)
