import os, time
import bpy, bmesh

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
BLEND_PATH = os.path.join(OUT, "office_unified_space.blend")
WEB_GLB = os.path.join(OUT, "office_pbr_web_baked.glb")
LM_DIR = os.path.join(OUT, "textures_hd", "lightmaps")
os.makedirs(LM_DIR, exist_ok=True)

t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

for cname in ("01_Office_3DGS_Splats", "04_Architectural_Floorplan_Guides"):
    c = bpy.data.collections.get(cname)
    if c:
        for o in c.objects:
            o.hide_viewport = True
            o.hide_render = True

# 1. Fix Oak Furniture UV Mapping so glTF exports crisp real oak wood grain
mat_oak = bpy.data.materials.get("Mat_Oak_Furniture")
if mat_oak and mat_oak.node_tree:
    nt = mat_oak.node_tree
    tc = next((n for n in nt.nodes if n.type == 'TEX_COORD'), None)
    mp = next((n for n in nt.nodes if n.type == 'MAPPING'), None)
    if tc and mp:
        for lk in list(mp.inputs["Vector"].links):
            nt.links.remove(lk)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE':
            n.projection = 'FLAT'

uv_fixed = 0
for obj in bpy.data.objects:
    if obj.type != 'MESH' or not obj.data or obj.hide_viewport:
        continue
    uses_oak = any(m and m.name == "Mat_Oak_Furniture" for m in obj.data.materials)
    if uses_oak or len(obj.data.uv_layers) == 0:
        mesh = obj.data
        if len(mesh.uv_layers) == 0:
            mesh.uv_layers.new(name="UVMap")
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        scale = 0.85
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                pos = getattr(lp.vert, "co")
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (pos.x * scale, pos.y * scale)
                elif ax >= ay:
                    lp[uv_layer].uv = (pos.y * scale, pos.z * scale)
                else:
                    lp[uv_layer].uv = (pos.x * scale, pos.z * scale)
        bm.to_mesh(mesh)
        bm.free()
        uv_fixed += 1
print(f"Generated clean cubic UVs on {uv_fixed} meshes for glTF wood grain!", flush=True)

# 2. Bake True Cycles Ray-Traced GI Lightmaps for Floor, Walls & Ceiling
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 28
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.05
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 2
scene.render.bake.use_pass_direct = True
scene.render.bake.use_pass_indirect = True
scene.render.bake.use_pass_color = True
scene.render.bake.margin = 12
scene.render.bake.use_clear = True

def smart_uv_objects(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        if o and o.type == 'MESH':
            o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        if not o.data.uv_layers.get("BakeUV"):
            o.data.uv_layers.new(name="BakeUV")
        o.data.uv_layers.active = o.data.uv_layers["BakeUV"]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')

def bake_group(group_name, obj_names, res=1536, rough_val=0.72, emit_boost=0.55):
    objs = [bpy.data.objects.get(n) for n in obj_names if bpy.data.objects.get(n)]
    if not objs:
        return
    print(f"Baking Cycles GI lightmap '{group_name}' ({len(objs)} objs @ {res}x{res})...", flush=True)
    smart_uv_objects(objs)

    img = bpy.data.images.new(f"LM_{group_name}", width=res, height=res, alpha=False)
    img.colorspace_settings.name = 'sRGB'

    added_nodes = []
    for o in objs:
        for slot in o.material_slots:
            mat = slot.material
            if mat and mat.use_nodes:
                nt = mat.node_tree
                tnode = nt.nodes.new("ShaderNodeTexImage")
                tnode.image = img
                nt.nodes.active = tnode
                added_nodes.append((nt, tnode))

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    tb = time.time()
    bpy.ops.object.bake(type='COMBINED')
    lm_path = os.path.join(LM_DIR, f"lm_{group_name}.jpg")
    img.filepath_raw = lm_path
    img.file_format = 'JPEG'
    img.save()
    print(f"  Baked {lm_path} in {time.time() - tb:.1f}s!", flush=True)

    for nt, tnode in added_nodes:
        try:
            nt.nodes.remove(tnode)
        except Exception:
            pass

    mname = f"Mat_WebBaked_{group_name}"
    if mname in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[mname])
    m = bpy.data.materials.new(mname)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Metallic"].default_value = 0.0
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = bpy.data.images.load(lm_path, check_existing=False)
    tex_node.image.colorspace_settings.name = 'sRGB'
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = "BakeUV"
    nt.links.new(uvn.outputs["UV"], tex_node.inputs["Vector"])
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_boost
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(m)
        for uvl in list(o.data.uv_layers):
            if getattr(uvl, "name") != "BakeUV":
                o.data.uv_layers.remove(uvl)

bake_group("floor", ["Arch_Floor_Oak"], res=2048, rough_val=0.32, emit_boost=0.45)
bake_group(
    "walls",
    [
        "Arch_Wall_West", "Arch_Wall_South", "Arch_Wall_North",
        "Arch_Wall_RoomA_NorthScreen", "Arch_Wall_RoomB_SouthMural",
        "Arch_Header_RoomA_Archway", "Arch_Header_Corridor_North",
        "Arch_East_KneeWall", "Arch_East_WindowHeader", "Arch_GlassRoom_HeaderWall",
    ],
    res=2048, rough_val=0.78, emit_boost=0.58
)
bake_group(
    "ceiling",
    [
        "Arch_Ceiling_Slab", "Arch_Corridor_CeilingDrop",
        "Arch_Beam_1", "Arch_Beam_2", "Arch_Beam_3", "Arch_Beam_4", "Arch_Beam_5",
    ],
    res=1024, rough_val=0.82, emit_boost=0.62
)

try:
    bpy.ops.file.pack_all()
except Exception:
    pass

bpy.ops.export_scene.gltf(
    filepath=WEB_GLB,
    export_format='GLB',
    use_visible=True,
    export_materials='EXPORT',
    export_image_format='JPEG',
    export_image_quality=88,
)
print(f"EXPORTED BAKED-GI WEB GLB: {WEB_GLB} ({os.path.getsize(WEB_GLB)/1048576:.1f} MiB) in {time.time() - t0:.1f}s!", flush=True)
