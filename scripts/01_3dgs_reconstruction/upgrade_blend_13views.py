import os, json
import bpy

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
BLEND_PATH = os.path.join(OUT, "office_unified_space.blend")
GLB_PATH = os.path.join(OUT, "office_pbr_twin.glb")
TRANSFORMS_JSON = os.path.join(OUT, "transforms.json")
POSTER_HD = os.path.join(OUT, "renders", "meeting_poster_hd.jpg")

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

with open(TRANSFORMS_JSON) as f:
    tr = json.load(f)

col_splats = bpy.data.collections.get("01_Office_3DGS_Splats")
col_hero = bpy.data.collections.get("07_Hero_Furniture_and_Decals")

# Find existing Live_BoxClip base node group
base_ng = None
for ng in bpy.data.node_groups:
    if ng.name.startswith("Live_BoxClip"):
        base_ng = ng
        break

# Ensure 01_Office_3DGS_Splats is visible before importing
col_splats.hide_viewport = False
col_splats.hide_render = False

added = 0
for name, info in tr.items():
    if not name.startswith("PHO_"):
        continue
    obj_name = f"Splat_{name}"
    if obj_name in bpy.data.objects:
        old = bpy.data.objects[obj_name]
        bpy.data.objects.remove(old, do_unlink=True)

    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.ply_import(filepath=info["ply_world"], import_attributes=True)
    pcs = [o for o in bpy.context.selected_objects if o.type == 'POINTCLOUD']
    if not pcs:
        print(f"WARNING: No pointcloud imported for {name}")
        continue
    obj = pcs[0]
    obj.name = obj_name
    obj.data.name = obj_name
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col_splats.objects.link(obj)

    if base_ng is not None:
        ng_v = base_ng.copy()
        ng_v.name = f"Live_BoxClip_{name}"
        xmin, xmax, ymin, ymax, zmin, zmax = info["clip_world"]
        vals = {
            "X Min": xmin, "X Max": xmax,
            "Y Min": ymin, "Y Max": ymax,
            "Z Min": zmin, "Z Max": zmax,
        }
        for item in ng_v.interface.items_tree:
            if item.item_type == 'SOCKET' and item.in_out == 'INPUT' and item.name in vals:
                item.default_value = float(vals[item.name])
        mod = obj.modifiers.new(name="Live_BoxClip", type='NODES')
        mod.node_group = ng_v

    added += 1
    print(f"Imported native 3DGS {obj_name}: {len(obj.data.points):,} gaussians + Live_BoxClip", flush=True)

# Upgrade Meeting Room South Wall poster texture to HD straight-on crop from IMG_8013.JPG
if os.path.exists(POSTER_HD):
    for mat in bpy.data.materials:
        if "Meet" in mat.name and "Poster" in mat.name and mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image:
                    img_hd = bpy.data.images.load(POSTER_HD, check_existing=True)
                    img_hd.pack()
                    n.image = img_hd
                    print(f"Upgraded {mat.name} texture to meeting_poster_hd.jpg", flush=True)

# Add Room A NE Corner Standing White AC (verified in IMG_8019.JPG)
if col_hero and "RoomA_NE_WhiteAC_Body" not in bpy.data.objects:
    mat_white = bpy.data.materials.get("PBR_WhiteMetal") or bpy.data.materials.get("PBR_WhiteDesk")
    mat_dark = bpy.data.materials.get("PBR_DarkMetal")
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(6.82, 8.05, 0.92))
    ac = bpy.context.active_object
    ac.name = "RoomA_NE_WhiteAC_Body"
    ac.scale = (0.48, 0.34, 1.84)
    bpy.ops.object.transform_apply(scale=True)
    if mat_white: ac.data.materials.append(mat_white)
    for c in list(ac.users_collection): c.objects.unlink(ac)
    col_hero.objects.link(ac)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(6.82, 7.87, 1.48))
    vent = bpy.context.active_object
    vent.name = "RoomA_NE_WhiteAC_Vent"
    vent.scale = (0.36, 0.03, 0.24)
    bpy.ops.object.transform_apply(scale=True)
    if mat_dark: vent.data.materials.append(mat_dark)
    for c in list(vent.users_collection): c.objects.unlink(vent)
    col_hero.objects.link(vent)
    print("Added RoomA_NE_WhiteAC", flush=True)

# Re-export updated pure-mesh PBR Digital Twin GLB (now with HD meeting poster + RoomA NE AC!)
bpy.ops.object.select_all(action='DESELECT')
for col_name in ("04_Architectural_Shell", "07_Hero_Furniture_and_Decals"):
    c = bpy.data.collections.get(col_name)
    if c:
        for o in c.all_objects:
            if o.type == 'MESH' and not o.hide_render:
                o.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=GLB_PATH,
    export_format='GLB',
    use_selection=True,
    export_apply=True,
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_image_format='JPEG',
    export_jpeg_quality=85,
)
print(f"Re-exported PBR Digital Twin GLB: {GLB_PATH} ({os.path.getsize(GLB_PATH)/1048576:.1f} MiB)", flush=True)

# Restore EEVEE + WalkthroughCam + Save compressed .blend
scene.render.engine = 'BLENDER_EEVEE'
cam = bpy.data.objects.get("WalkthroughCam")
if cam:
    scene.camera = cam
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
print(f"UPGRADE 13-VIEW BLEND COMPLETE: {BLEND_PATH} ({os.path.getsize(BLEND_PATH)/1048576:.1f} MiB, +{added} new views)", flush=True)
