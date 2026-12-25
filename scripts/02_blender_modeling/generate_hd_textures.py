import os, random
from PIL import Image, ImageDraw

OUT_DIR = "/Users/Admin1/Desktop/sharp-3dgs/unified_office_3d/textures_hd"
os.makedirs(OUT_DIR, exist_ok=True)

# 1. Dark IDE Code Screen (VS Code / Cursor)
im = Image.new("RGB", (640, 360), (22, 25, 32))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, 115, 360], fill=(28, 31, 39))
d.rectangle([0, 0, 640, 24], fill=(35, 39, 48))
d.rectangle([115, 258, 640, 360], fill=(17, 19, 24))
d.line([(115, 24), (115, 360)], fill=(48, 52, 64), width=2)
d.line([(115, 258), (640, 258)], fill=(48, 52, 64), width=2)
# Sidebar file tree
for y in range(36, 240, 14):
    d.rectangle([18, y, 18 + random.Random(y).randint(35, 82), y + 5], fill=(110, 122, 145))
# Code lines
rng = random.Random(10)
colors = [(130, 170, 255), (195, 232, 141), (247, 140, 108), (199, 146, 234), (215, 222, 235)]
for y in range(36, 248, 11):
    x = 130 + rng.choice([0, 16, 32, 48])
    for _ in range(rng.randint(2, 6)):
        w = rng.randint(18, 72)
        if x + w > 620:
            break
        d.rectangle([x, y, x + w, y + 5], fill=rng.choice(colors))
        x += w + 8
for y in range(270, 350, 10):
    d.rectangle([128, y, 128 + rng.randint(85, 360), y + 4], fill=(120, 175, 145))
im.save(os.path.join(OUT_DIR, "screen_ide.png"))

# 2. Bright Browser / Document Screen
im2 = Image.new("RGB", (640, 360), (242, 245, 249))
d2 = ImageDraw.Draw(im2)
d2.rectangle([0, 0, 640, 34], fill=(224, 228, 236))
d2.rectangle([16, 48, 168, 344], fill=(255, 255, 255))
d2.rectangle([184, 48, 624, 344], fill=(255, 255, 255))
d2.rectangle([206, 68, 602, 148], fill=(48, 110, 212))
d2.rectangle([226, 92, 430, 110], fill=(235, 242, 255))
d2.rectangle([226, 118, 360, 128], fill=(185, 210, 250))
for y in range(66, 320, 18):
    d2.rectangle([30, y, 145, y + 7], fill=(205, 212, 224))
for y in range(168, 328, 14):
    d2.rectangle([206, y, 206 + rng.randint(180, 385), y + 6], fill=(178, 186, 200))
im2.save(os.path.join(OUT_DIR, "screen_doc.png"))

# 3. 3D / Data Dashboard Screen (Dark Blender/CAD vibe)
im3 = Image.new("RGB", (640, 360), (34, 36, 42))
d3 = ImageDraw.Draw(im3)
d3.rectangle([0, 0, 640, 26], fill=(44, 47, 54))
d3.rectangle([480, 26, 640, 360], fill=(40, 42, 48))
# Subtle viewport grid
for gx in range(30, 470, 32):
    d3.line([(gx, 30), (gx, 350)], fill=(52, 55, 62), width=1)
for gy in range(40, 350, 32):
    d3.line([(10, gy), (475, gy)], fill=(52, 55, 62), width=1)
d3.polygon([(180, 240), (280, 115), (365, 235)], outline=(245, 162, 65), fill=(72, 92, 125))
for y in range(45, 320, 22):
    d3.rectangle([498, y, 620, y + 10], fill=(75, 82, 96))
im3.save(os.path.join(OUT_DIR, "screen_3d.png"))

# 4. Geometric Door Mat (matching IMG_8006.JPG grey/cream/charcoal blocks)
mat_im = Image.new("RGB", (256, 512), (185, 180, 172))
dm = ImageDraw.Draw(mat_im)
dm.rectangle([0, 0, 255, 511], outline=(52, 52, 56), width=12)
blocks = [
    (16, 16, 120, 110, (70, 68, 66)), (120, 16, 240, 90, (214, 208, 198)),
    (16, 110, 95, 230, (140, 136, 130)), (95, 90, 240, 200, (92, 90, 88)),
    (16, 230, 150, 340, (216, 211, 202)), (150, 200, 240, 360, (64, 62, 61)),
    (16, 340, 110, 495, (105, 102, 98)), (110, 360, 240, 495, (176, 171, 163)),
]
for x0, y0, x1, y1, col in blocks:
    dm.rectangle([x0, y0, x1, y1], fill=col)
mat_im.save(os.path.join(OUT_DIR, "doormat_geo.png"))

# 5. Red-bordered Golden Award Plaque (matching IMG_8019.JPG)
aw1 = Image.new("RGB", (512, 360), (225, 178, 52))
da1 = ImageDraw.Draw(aw1)
da1.rectangle([0, 0, 511, 359], outline=(115, 24, 18), width=26)
da1.rectangle([32, 32, 479, 327], outline=(165, 42, 26), width=5)
da1.ellipse([236, 54, 276, 94], fill=(195, 45, 25))
da1.rectangle([110, 118, 402, 136], fill=(140, 32, 20))
da1.rectangle([185, 168, 327, 204], fill=(165, 28, 20))
da1.rectangle([140, 240, 372, 252], fill=(125, 38, 22))
da1.rectangle([290, 278, 435, 290], fill=(125, 38, 22))
aw1.save(os.path.join(OUT_DIR, "award_gold_plaque.png"))

# 6. Silver-framed Certificate (matching IMG_8019.JPG)
aw2 = Image.new("RGB", (360, 480), (242, 240, 234))
da2 = ImageDraw.Draw(aw2)
da2.rectangle([0, 0, 359, 479], outline=(192, 196, 202), width=20)
da2.rectangle([28, 28, 331, 451], outline=(150, 155, 162), width=3)
da2.rectangle([90, 68, 270, 96], fill=(55, 62, 78))
for y in range(132, 340, 22):
    da2.rectangle([58, y, 302, y + 8], fill=(130, 135, 145))
da2.ellipse([240, 355, 295, 410], outline=(185, 42, 38), width=5)
aw2.save(os.path.join(OUT_DIR, "award_cert_silver.png"))

# 7. Cardboard Box Texture with packing tape & shipping icons
cb = Image.new("RGB", (512, 512), (168, 128, 84))
dcb = ImageDraw.Draw(cb)
for y in range(0, 512, 6):
    dcb.line([(0, y), (512, y)], fill=(158, 118, 76), width=1)
dcb.rectangle([226, 0, 286, 512], fill=(195, 168, 118))  # packing tape
dcb.rectangle([42, 360, 185, 458], fill=(235, 232, 224), outline=(80, 75, 70), width=3)  # shipping label
for y in range(376, 444, 12):
    dcb.rectangle([54, y, 168, y + 5], fill=(60, 60, 62))
dcb.rectangle([330, 390, 470, 455], outline=(65, 50, 38), width=4)
cb.save(os.path.join(OUT_DIR, "cardboard_box.png"))

print("Generated 7 HD procedural textures in", OUT_DIR)
