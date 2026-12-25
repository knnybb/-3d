import os, glob
import bpy

OUT = "/Users/Admin1/Desktop/sharp-3dgs/unified_office_3d"
HD_DIR = os.path.join(OUT, "renders", "video_frames_hd")
MP4_PATH = os.path.join(OUT, "renders", "office_walkthrough_photoreal_720p.mp4")

frames = sorted(glob.glob(os.path.join(HD_DIR, "hd_*.jpg")))
assert len(frames) > 0, f"No HD frames found in {HD_DIR}"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = len(frames)

# Blender 5.x video output API: set media_type='VIDEO' first!
if hasattr(scene.render.image_settings, "media_type"):
    scene.render.image_settings.media_type = 'VIDEO'
else:
    scene.render.image_settings.file_format = 'FFMPEG'

scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'HIGH'
scene.render.ffmpeg.ffmpeg_preset = 'GOOD'
scene.render.ffmpeg.gopsize = 24
scene.render.filepath = MP4_PATH

if not scene.sequence_editor:
    scene.sequence_editor_create()

seq = scene.sequence_editor.strips.new_image(
    name="WalkthroughHD",
    filepath=frames[0],
    channel=1,
    frame_start=1
)
for f in frames[1:]:
    seq.elements.append(os.path.basename(f))

bpy.ops.render.render(animation=True)
print(f"ENCODED MP4: {MP4_PATH} ({os.path.getsize(MP4_PATH)/1048576:.2f} MiB, {len(frames)} frames @ 24 fps = {len(frames)/24.0:.1f}s)", flush=True)
