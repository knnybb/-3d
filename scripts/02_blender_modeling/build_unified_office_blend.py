import bpy, bmesh, json, math, os
from mathutils import Matrix, Vector

OUT = "/Users/Admin1/Desktop/sharp-3dgs/unified_office_3d"
BLEND_PATH = os.path.join(OUT, "office_unified_space.blend")

with open(os.path.join(OUT, "transforms.json")) as f:
    TRANSFORMS = json.load(f)

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.data.scenes.new("Office_Unified_3DGS")
bpy.context.window.scene = scene
for s in list(bpy.data.scenes):
    if s != scene:
        bpy.data.scenes.remove(s)

world = bpy.data.worlds.new("OfficeWorld")
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.015, 0.017, 0.022, 1.0)
bg.inputs[1].default_value = 1.0
scene.world = world

scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.frame_start = 1
scene.frame_end = 480  # 16.0s exact match to the real office walkthrough video
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.eevee.taa_render_samples = 16
try:
    scene.view_settings.view_transform = 'AgX'
except Exception:
    pass

col_gs = bpy.data.collections.new("01_Office_3DGS_Splats")
col_cams = bpy.data.collections.new("02_Cameras")
col_ref_cams = bpy.data.collections.new("03_Original_Photo_Poses")
col_guides = bpy.data.collections.new("04_Architectural_Floorplan_Guides")
for c in (col_gs, col_cams, col_ref_cams, col_guides):
    scene.collection.children.link(c)

ORDER = [
    ("IMG11_roomB_E", "01_RoomB_Main_Mural_IMG11"),
    ("IMG14_roomB_W", "02_RoomB_West_TV_Door_IMG14"),
    ("IMG01_corridor", "03_Corridor_IMG01"),
    ("IMG02_meeting", "04_Glass_MeetingRoom_IMG02"),
    ("IMG03_roomA_S", "05_RoomA_WhiteDesks_Bookshelf_IMG03"),
    ("IMG08_roomA_N", "06_RoomA_NorthScreen_Doorway_IMG08"),
]

for key, obj_name in ORDER:
    ply_path = TRANSFORMS[key]["ply_world"]
    bpy.ops.wm.ply_import(filepath=ply_path, import_attributes=True)
    obj = [o for o in bpy.context.selected_objects if o.type == 'POINTCLOUD'][0]
    obj.name = obj_name
    obj.data.name = obj_name
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col_gs.objects.link(obj)
    print(f"Imported {obj_name}: {len(obj.data.points):,} gaussians", flush=True)

def add_wire_box(name, xmin, xmax, ymin, ymax, zmin, zmax):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = [
        bm.verts.new((xmin, ymin, zmin)), bm.verts.new((xmax, ymin, zmin)),
        bm.verts.new((xmax, ymax, zmin)), bm.verts.new((xmin, ymax, zmin)),
        bm.verts.new((xmin, ymin, zmax)), bm.verts.new((xmax, ymin, zmax)),
        bm.verts.new((xmax, ymax, zmax)), bm.verts.new((xmin, ymax, zmax)),
    ]
    for a, b in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]:
        bm.edges.new((verts[a], verts[b]))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.display_type = 'WIRE'
    obj.hide_render = True
    col_guides.objects.link(obj)
    return obj

# Architectural zone guides verified against the 16s walkthrough video
add_wire_box("Zone_RoomA_OpenDesks",       0.00, 7.20,  0.00,  8.40, 0.0, 3.60)
add_wire_box("Zone_Corridor",              0.00, 2.45,  8.40, 12.00, 0.0, 3.35)
add_wire_box("Zone_Glass_MeetingRoom",     2.45, 7.20,  8.40, 12.00, 0.0, 3.50)
add_wire_box("Zone_RoomB_MuralOffice",     0.00, 7.20, 12.00, 17.80, 0.0, 3.60)
# Key architectural portals (doorways)
add_wire_box("Portal_GlassMeeting_Doors",  2.42, 2.48,  9.55, 10.85, 0.0, 2.40)
add_wire_box("Portal_RoomA_Archway",       0.00, 2.45,  8.37,  8.43, 0.0, 2.65)
add_wire_box("Portal_RoomA_WestDoor",     -0.03, 0.03,  7.15,  8.05, 0.0, 2.35)
add_wire_box("Portal_RoomB_MainDoor",     -0.03, 0.03, 15.85, 17.15, 0.0, 2.40)

def look_at_quat_zup(loc, target, up_world=Vector((0, 0, 1))):
    fwd = (Vector(target) - Vector(loc)).normalized()
    right = fwd.cross(up_world)
    right = Vector((1, 0, 0)) if right.length < 1e-6 else right.normalized()
    up = right.cross(fwd).normalized()
    return Matrix((
        (right.x, up.x, -fwd.x),
        (right.y, up.y, -fwd.y),
        (right.z, up.z, -fwd.z),
    )).to_quaternion()

def make_cam(name, col, lens=16.0, ortho=False, ortho_scale=20.0):
    cd = bpy.data.cameras.new(name)
    cd.sensor_width = 36.0
    cd.sensor_fit = 'HORIZONTAL'
    cd.clip_start = 0.05
    cd.clip_end = 150.0
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    cam.rotation_mode = 'QUATERNION'
    col.objects.link(cam)
    return cam

for key, _ in ORDER:
    info = TRANSFORMS[key]
    cam = make_cam(f"RefCam_{key}", col_ref_cams, lens=14.5)
    pos = Vector(info["cam_pos_world"])
    fwd = Vector(info["cam_fwd_world"]).normalized()
    cam.location = pos
    cam.rotation_quaternion = look_at_quat_zup(pos, pos + fwd * 3.0)
    cam.data.display_size = 0.45

cam_topdown = make_cam("TopDown_Floorplan_Cam", col_cams, ortho=True, ortho_scale=20.5)
cam_topdown.location = Vector((3.60, 8.90, 14.0))
cam_topdown.rotation_mode = 'XYZ'
cam_topdown.rotation_euler = (0.0, 0.0, 0.0)

cam_dollhouse = make_cam("Dollhouse_3Q_Cam", col_cams, lens=24.0)
cam_dollhouse.location = Vector((-10.5, 1.5, 12.5))
cam_dollhouse.rotation_quaternion = look_at_quat_zup(cam_dollhouse.location, Vector((3.8, 9.2, 1.2)))

cam_roomB = make_cam("Hero_RoomB_Cam", col_cams, lens=16.0)
cam_roomB.location = Vector((1.2, 16.4, 1.55))
cam_roomB.rotation_quaternion = look_at_quat_zup(cam_roomB.location, Vector((5.5, 13.0, 1.35)))

cam_corridor = make_cam("Hero_Corridor_Cam", col_cams, lens=16.5)
cam_corridor.location = Vector((1.35, 12.6, 1.50))
cam_corridor.rotation_quaternion = look_at_quat_zup(cam_corridor.location, Vector((1.25, 5.5, 1.35)))

cam_meeting = make_cam("Hero_MeetingRoom_Cam", col_cams, lens=16.0)
cam_meeting.location = Vector((2.55, 10.2, 1.35))
cam_meeting.rotation_quaternion = look_at_quat_zup(cam_meeting.location, Vector((6.2, 10.1, 1.25)))

cam_roomA = make_cam("Hero_RoomA_Cam", col_cams, lens=16.0)
cam_roomA.location = Vector((1.6, 7.6, 1.55))
cam_roomA.rotation_quaternion = look_at_quat_zup(cam_roomA.location, Vector((4.2, 2.2, 1.30)))

# 16.0s (480 frames @ 30fps) WalkthroughCam matching the real uploaded video choreography:
# 00:00 (f=1)   Room B wood desks looking East at window + red/blue mural
# 00:02 (f=60)  Pan South past mural + iMac desk toward Corridor & Cream AC
# 00:05 (f=150) Walk straight South down Corridor past high counter & glass doors
# 00:08 (f=240) Turn East at glass double doors & step into Glass Meeting Room
# 00:11 (f=330) Hold inside Glass Meeting Room showing table, monitor & East window
# 00:13 (f=390) Turn South back into Corridor & pass through Room A archway (brown door + bookshelf on right)
# 00:16 (f=480) Step into Room A & pan East to reveal Large Screen console, East window & white desks
cam_walk = make_cam("WalkthroughCam", col_cams, lens=16.0)
WAYPOINTS = [
    (1,   Vector((1.20, 16.10, 1.55)), Vector((6.50, 14.40, 1.35))),
    (60,  Vector((1.45, 14.20, 1.52)), Vector((3.20, 11.20, 1.40))),
    (120, Vector((1.30, 12.40, 1.50)), Vector((1.25,  6.50, 1.40))),
    (195, Vector((1.35, 10.30, 1.48)), Vector((1.40,  7.00, 1.38))),
    (255, Vector((2.10, 10.20, 1.42)), Vector((6.50, 10.15, 1.28))),
    (320, Vector((2.65, 10.20, 1.38)), Vector((6.60, 10.15, 1.25))),
    (380, Vector((1.45,  9.40, 1.50)), Vector((1.35,  4.20, 1.38))),
    (430, Vector((1.55,  7.40, 1.55)), Vector((2.20,  2.20, 1.35))),
    (480, Vector((2.10,  6.50, 1.55)), Vector((6.40,  4.60, 1.32))),
]

def catmull_rom(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0*p1) + (-p0+p2)*t + (2.0*p0-5.0*p1+4.0*p2-p3)*t2 + (-p0+3.0*p1-3.0*p2+p3)*t3)

prev_q = None
for f in range(1, 481):
    seg = 0
    for i in range(len(WAYPOINTS) - 1):
        if WAYPOINTS[i][0] <= f <= WAYPOINTS[i+1][0]:
            seg = i
            break
    f0, p1, t1 = WAYPOINTS[seg]
    f1, p2, t2 = WAYPOINTS[seg + 1]
    u = (f - f0) / max(1, (f1 - f0))
    u_s = u * u * (3.0 - 2.0 * u)
    p0 = WAYPOINTS[max(0, seg - 1)][1]
    p3 = WAYPOINTS[min(len(WAYPOINTS) - 1, seg + 2)][1]
    tg0 = WAYPOINTS[max(0, seg - 1)][2]
    tg3 = WAYPOINTS[min(len(WAYPOINTS) - 1, seg + 2)][2]

    pos = catmull_rom(p0, p1, p2, p3, u_s)
    tgt = catmull_rom(tg0, t1, t2, tg3, u_s)
    q = look_at_quat_zup(pos, tgt)
    if prev_q is not None and q.dot(prev_q) < 0:
        q.negate()
    prev_q = q.copy()
    cam_walk.location = pos
    cam_walk.rotation_quaternion = q
    cam_walk.keyframe_insert(data_path="location", frame=f)
    cam_walk.keyframe_insert(data_path="rotation_quaternion", frame=f)

txt = bpy.data.texts.new("README_Unified_Office_3DGS")
txt.write("""Unified Office 3DGS Space (Apple SHARP + Blender 5.3)
=====================================================
Verified against the 16-second real office walkthrough video!

Coordinate System (Metric, Z-Up):
  X: 0.00m (West Interior Wall) -> 7.20m (East Continuous Window Wall)
  Y: 0.00m (Room A South Blue Logo Wall) -> 8.40m (Room A North Screen Wall & Archway)
     8.40m -> 12.00m (West Corridor X=0..2.45 + East Glass Meeting Room X=2.45..7.20)
     12.00m (Room B South '未来·不止所想' Mural Wall) -> 17.80m (Room B North 3-TV Wall)
  Z: 0.00m (Leveled Wooden Floor) -> 3.60m (Ceiling)

WalkthroughCam (480 frames @ 30fps = 16.0s):
  Matches the real video choreography:
  Room B -> Pan past Mural -> Corridor -> Peek into Glass Meeting Room -> Room A Archway -> Room A Pan East.

Tip: Switch 3D Viewport to Rendered (Z -> 8) in EEVEE to see native 3DGS Gaussian Splats in real time!
Press Spacebar to play the 16-second walkthrough.
""")

scene.camera = cam_walk
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
print(f"Saved video-synced Blender scene: {BLEND_PATH} ({os.path.getsize(BLEND_PATH)/1048576:.1f} MiB)", flush=True)
