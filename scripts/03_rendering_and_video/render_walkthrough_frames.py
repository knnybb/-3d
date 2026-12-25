import os, glob, time
import bpy

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
BLEND_PATH = os.path.join(OUT, "office_unified_space.blend")
FRAMES_RAW = os.path.join(OUT, "renders", "video_frames_raw")
os.makedirs(FRAMES_RAW, exist_ok=True)
for old in glob.glob(os.path.join(FRAMES_RAW, "*.png")):
    os.remove(old)

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

# Hide 3DGS PointClouds & floorplan wireframes for clean pure-PBR photoreal movie
for cname in ("01_Office_3DGS_Splats", "04_Architectural_Floorplan_Guides"):
    c = bpy.data.collections.get(cname)
    if c:
        for o in c.objects:
            o.hide_viewport = True
            o.hide_render = True

cam = bpy.data.objects.get("WalkthroughCam")
scene.camera = cam

# Optimized fast Cycles CPU cinema settings (Persistent Data + Adaptive + OIDN)
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 8
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.10
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 2
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 1
scene.cycles.transmission_bounces = 1
scene.cycles.transparent_max_bounces = 2
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.render.use_persistent_data = True

scene.render.resolution_x = 640
scene.render.resolution_y = 360
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = 0.10

# Render 120 keyframes across the 480-frame (16.0s) real walkthrough path (step = 4 -> 7.5 fps base)
frame_list = list(range(1, 481, 4))
total = len(frame_list)
t_start = time.time()
print(f"Starting fast Cycles animation render: {total} keyframes (640x360 @ 8 spp)...", flush=True)

for idx, f in enumerate(frame_list):
    scene.frame_set(f)
    out_png = os.path.join(FRAMES_RAW, f"frame_{idx:04d}.png")
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    if (idx + 1) % 20 == 0 or idx == 0 or (idx + 1) == total:
        elapsed = time.time() - t_start
        avg = elapsed / (idx + 1)
        eta = avg * (total - idx - 1)
        print(f"[{idx+1:3d}/{total}] src_frame={f:3d} | elapsed={elapsed:.1f}s | avg={avg:.2f}s/f | ETA={eta:.0f}s", flush=True)

print(f"ALL {total} RAW KEYFRAMES RENDERED in {time.time() - t_start:.1f}s!", flush=True)
