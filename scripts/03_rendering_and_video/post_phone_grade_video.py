import os, glob
import numpy as np
from PIL import Image, ImageFilter
from concurrent.futures import ThreadPoolExecutor

OUT = "/Users/Admin1/Desktop/sharp-3dgs/unified_office_3d"
RAW_DIR = os.path.join(OUT, "renders", "video_frames_raw")
GRD_DIR = os.path.join(OUT, "renders", "video_frames_hd")
STORY_PATH = os.path.join(OUT, "renders", "walkthrough_storyboard.jpg")
os.makedirs(GRD_DIR, exist_ok=True)
for old in glob.glob(os.path.join(GRD_DIR, "*.jpg")):
    os.remove(old)

TARGET_W, TARGET_H = 1280, 720

def grade_single(args):
    idx, path = args
    im = Image.open(path).convert("RGB").resize((TARGET_W, TARGET_H), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0

    # 1. Optical highlight bloom/halation
    bright = np.clip((arr - 0.78) / 0.22, 0.0, 1.0)
    b_im = Image.fromarray((bright * 255).astype(np.uint8))
    bloom_s = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=8)), dtype=np.float32) / 255.0
    bloom_l = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=24)), dtype=np.float32) / 255.0
    arr = np.clip(arr + bloom_s * 0.18 + bloom_l * 0.11, 0.0, 1.0)

    # 2. Gentle iPhone S-curve + warm highlight / cool shadow split-tone
    arr = np.clip(arr * 1.04 - 0.015, 0.0, 1.0)
    arr = arr * arr * (3.0 - 2.0 * arr) * 0.22 + arr * 0.78
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    arr[..., 0] = np.clip(arr[..., 0] + 0.014 * lum, 0.0, 1.0)
    arr[..., 2] = np.clip(arr[..., 2] + 0.012 * (1.0 - lum), 0.0, 1.0)

    # 3. Crisp HD unsharp mask
    u_im = Image.fromarray((arr * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=3))
    arr = np.asarray(u_im, dtype=np.float32) / 255.0

    # 4. Frame-unique subtle CMOS grain
    rng = np.random.default_rng(1000 + idx)
    grain = rng.normal(0.0, 0.0075, size=arr.shape[:2] + (1,)).astype(np.float32)
    arr = np.clip(arr + grain * (1.15 - 0.6 * lum[..., None]), 0.0, 1.0)
    return idx, (arr * 255).astype(np.uint8)

if __name__ == "__main__":
    raw_files = sorted(glob.glob(os.path.join(RAW_DIR, "frame_*.png")))
    n = len(raw_files)
    print(f"Phone-grading & upscaling {n} frames to {TARGET_W}x{TARGET_H}...", flush=True)

    graded = [None] * n
    with ThreadPoolExecutor(max_workers=8) as ex:
        for idx, img_arr in ex.map(grade_single, enumerate(raw_files)):
            graded[idx] = img_arr

    # Build smooth 24 fps sequence (358 frames = ~15.0-16.0s) via 3x weighted sub-frame blending + fade in/out
    out_frames = []
    for i in range(n):
        f0 = graded[i].astype(np.float32)
        out_frames.append(graded[i])
        if i + 1 < n:
            f1 = graded[i + 1].astype(np.float32)
            out_frames.append((f0 * 0.67 + f1 * 0.33).astype(np.uint8))
            out_frames.append((f0 * 0.33 + f1 * 0.67).astype(np.uint8))

    total_out = len(out_frames)
    for k, fr in enumerate(out_frames):
        alpha = 1.0
        if k < 10:
            alpha = (k + 1) / 10.0
        elif k >= total_out - 14:
            alpha = max(0.0, (total_out - 1 - k) / 14.0)
        if alpha < 0.999:
            fr = (fr.astype(np.float32) * alpha).astype(np.uint8)
        Image.fromarray(fr).save(os.path.join(GRD_DIR, f"hd_{k:04d}.jpg"), quality=93)

    # Create 6-panel storyboard contact sheet (3x2) for visual QA
    picks = [int(p * (n - 1)) for p in (0.02, 0.20, 0.42, 0.62, 0.80, 0.96)]
    tw, th = 640, 360
    sheet = Image.new("RGB", (tw * 3, th * 2), (20, 20, 22))
    for si, pi in enumerate(picks):
        tile = Image.fromarray(graded[pi]).resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(tile, ((si % 3) * tw, (si // 3) * th))
    sheet.save(STORY_PATH, quality=92)
    print(f"Saved {total_out} HD frames + storyboard: {STORY_PATH}", flush=True)
