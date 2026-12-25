import os
import numpy as np
from PIL import Image, ImageFilter

RENDERS = "/Users/Admin1/Desktop/sharp-3dgs/unified_office_3d/renders"

def phone_grade(in_path, out_path):
    """iPhone-like optical bloom + warm/cool split-tone + micro-sharpening + subtle CMOS grain."""
    im = Image.open(in_path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0

    # 1. Optical highlight bloom/halation on overhead LEDs & warm wall-wash spots
    bright = np.clip((arr - 0.78) / 0.22, 0.0, 1.0)
    b_im = Image.fromarray((bright * 255).astype(np.uint8))
    bloom_s = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=9)), dtype=np.float32) / 255.0
    bloom_l = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=28)), dtype=np.float32) / 255.0
    arr = np.clip(arr + bloom_s * 0.20 + bloom_l * 0.13, 0.0, 1.0)

    # 2. Gentle phone S-curve contrast + warm highlight / clean cool shadow balance
    arr = np.clip(arr * 1.04 - 0.015, 0.0, 1.0)
    arr = arr * arr * (3.0 - 2.0 * arr) * 0.22 + arr * 0.78
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    arr[..., 0] = np.clip(arr[..., 0] + 0.014 * lum, 0.0, 1.0)
    arr[..., 2] = np.clip(arr[..., 2] + 0.012 * (1.0 - lum), 0.0, 1.0)

    # 3. Subtle phone unsharp mask
    u_im = Image.fromarray((arr * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=1.2, percent=55, threshold=3))
    arr = np.asarray(u_im, dtype=np.float32) / 255.0

    # 4. Fine CMOS luminance grain
    rng = np.random.default_rng(42)
    grain = rng.normal(0.0, 0.0085, size=arr.shape[:2] + (1,)).astype(np.float32)
    arr = np.clip(arr + grain * (1.15 - 0.6 * lum[..., None]), 0.0, 1.0)

    Image.fromarray((arr * 255).astype(np.uint8)).save(out_path, quality=94)
    print(f"Phone-graded: {os.path.basename(out_path)}")

for raw, out in [
    ("01_pbr_roomB_raw.png",           "01_pbr_roomB.png"),
    ("02_pbr_corridor_raw.png",        "02_pbr_corridor.png"),
    ("03_pbr_meeting_raw.png",         "03_pbr_meeting.png"),
    ("04_pbr_roomA_raw.png",           "04_pbr_roomA.png"),
    ("05_pbr_roomB_from_east_raw.png", "05_pbr_roomB_from_east.png"),
]:
    p_in = os.path.join(RENDERS, raw)
    if os.path.exists(p_in):
        phone_grade(p_in, os.path.join(RENDERS, out))
