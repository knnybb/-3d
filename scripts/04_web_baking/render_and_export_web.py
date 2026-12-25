import os, struct, zlib, time
import numpy as np

OUT = "/Users/Admin1/Desktop/sharp-3dgs/unified_office_3d"
PLY_PATH = os.path.join(OUT, "office_unified_3dgs.ply")
RENDERS_DIR = os.path.join(OUT, "renders")
os.makedirs(RENDERS_DIR, exist_ok=True)
SH_C0 = 0.28209479177387814

def read_ply(path):
    with open(path, 'rb') as f:
        props, n_verts, in_v = [], 0, False
        while True:
            line = f.readline().decode('ascii', errors='ignore').rstrip('\r\n')
            if line.startswith('element vertex '):
                n_verts = int(line.split()[-1]); in_v = True
            elif line.startswith('element '): in_v = False
            elif in_v and line.startswith('property '):
                p = line.split(); props.append((p[2], p[1]))
            elif line == 'end_header': break
        dt = np.dtype([(name, '<f4') for name, _ in props])
        arr = np.fromfile(f, dtype=dt, count=n_verts)
    return arr

def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

def render_perspective(pts, rgb, scales_max, cam_pos, target, W=640, H=420, fov_x_deg=92.0):
    cam_pos = np.array(cam_pos, dtype=np.float64)
    target = np.array(target, dtype=np.float64)
    fwd = target - cam_pos
    fwd /= np.linalg.norm(fwd)
    up_w = np.array([0., 0., 1.])
    right = np.cross(fwd, up_w)
    if np.linalg.norm(right) < 1e-6: right = np.array([1., 0., 0.])
    else: right /= np.linalg.norm(right)
    up = np.cross(right, fwd)

    rel = pts - cam_pos
    zc = rel @ fwd
    valid = (zc > 0.25) & (zc < 26.0)
    rel = rel[valid]; zc = zc[valid]; col = rgb[valid]; sm = scales_max[valid]

    xc = rel @ right
    yc = rel @ up
    fx = (W * 0.5) / np.tan(np.deg2rad(fov_x_deg * 0.5))
    fy = fx
    u = (W * 0.5 + fx * (xc / zc)).astype(np.int32)
    v = (H * 0.5 - fy * (yc / zc)).astype(np.int32)

    in_view = (u >= 1) & (u < W - 1) & (v >= 1) & (v < H - 1)
    u = u[in_view]; v = v[in_view]; zc = zc[in_view]; col = col[in_view]; sm = sm[in_view]

    # Sort back-to-front (painter's algorithm) so nearest points cleanly overwrite
    order = np.argsort(-zc)
    u = u[order]; v = v[order]; col = col[order]; zc = zc[order]; sm = sm[order]

    img = np.full((H, W, 3), 16, dtype=np.uint8)
    # 2x2 splat footprint for solid surface coverage
    img[v, u] = col
    img[v, u + 1] = col
    img[v + 1, u] = col
    # larger splats (projected radius > 1.5 px) get 3x3
    big = (fx * sm / zc) > 1.2
    if big.any():
        vb, ub, cb = v[big], u[big], col[big]
        img[vb - 1, ub] = cb
        img[vb, ub - 1] = cb
        img[vb + 1, ub + 1] = cb
    return img

def quat_mul_wxyz(q1, q2):
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2[:, 0], q2[:, 1], q2[:, 2], q2[:, 3]
    return np.stack([
        w1*w2 - x1*x2 - y1*y2 - z1*z2,
        w1*x2 + x1*w2 + y1*z2 - z1*y2,
        w1*y2 - x1*z2 + y1*w2 + z1*x2,
        w1*z2 + x1*y2 - y1*x2 + z1*w2,
    ], axis=1)

t0 = time.time()
arr = read_ply(PLY_PATH)
n = len(arr)
print(f"Loaded {n:,} gaussians in {time.time()-t0:.2f}s")

pts = np.stack([arr['x'], arr['y'], arr['z']], axis=1).astype(np.float64)
alpha = 1.0 / (1.0 + np.exp(-np.clip(arr['opacity'], -20, 20)))
rgb_f = np.clip(0.5 + SH_C0 * np.stack([arr['f_dc_0'], arr['f_dc_1'], arr['f_dc_2']], axis=1), 0.0, 1.0)
rgb_u8 = (rgb_f * 255.0).astype(np.uint8)
scales = np.exp(np.stack([arr['scale_0'], arr['scale_1'], arr['scale_2']], axis=1)).astype(np.float32)
scales_max = scales.max(axis=1)

# 1. Render 6 perspective 3D verification views from the unified space
m_vis = alpha > 0.25
p_v, c_v, s_v = pts[m_vis], rgb_u8[m_vis], scales_max[m_vis]

CAM_SPECS = [
    ("01_Dollhouse_3Q",   (-7.5,  2.5,  9.5), (3.6,  9.5, 1.2), 62.0),
    ("02_RoomB_Mural",    ( 1.2, 16.4,  1.55), (5.5, 13.0, 1.35), 95.0),
    ("03_RoomB_WestTV",   ( 5.8, 15.8,  1.55), (0.8, 13.2, 1.35), 95.0),
    ("04_Corridor_South", ( 1.3, 12.2,  1.50), (1.2,  4.5, 1.35), 88.0),
    ("05_MeetingRoom",    ( 2.55, 10.2, 1.35), (6.5, 10.1, 1.25), 92.0),
    ("06_RoomA_OpenDesk", ( 1.6,  7.6,  1.55), (4.5,  2.0, 1.30), 95.0),
]

panels = []
for label, pos, tgt, fov in CAM_SPECS:
    img = render_perspective(p_v, c_v, s_v, pos, tgt, W=640, H=420, fov_x_deg=fov)
    write_png(os.path.join(RENDERS_DIR, f"preview_{label}.png"), img)
    panels.append(img)
    print(f"Rendered preview_{label}.png")

grid = np.vstack([
    np.hstack(panels[0:3]),
    np.hstack(panels[3:6]),
])
write_png(os.path.join(RENDERS_DIR, "02_unified_3d_views_grid.png"), grid)
print("Saved renders/02_unified_3d_views_grid.png")

# 2. Export WebGL-optimized unified .splat (top 1,400,000 gaussians by visual importance)
# Convert Blender Z-up (X, Y, Z) -> OpenCV WebGL (x = X - 3.6, y = -(Z - 1.5), z = Y - 9.0)
# Rotation matrix R_zup_to_cv = [[1,0,0],[0,0,-1],[0,1,0]] -> quaternion (w, x, y, z) = (cos(pi/4), sin(pi/4), 0, 0)
t1 = time.time()
importance = (scales[:, 0] * scales[:, 1] * scales[:, 2]) * alpha
N_WEB = min(1400000, n)
idx = np.argpartition(-importance, N_WEB - 1)[:N_WEB]
idx = idx[np.argsort(-importance[idx])]

pos_w = pts[idx]
pos_cv = np.stack([pos_w[:, 0] - 3.6, -(pos_w[:, 2] - 1.5), pos_w[:, 1] - 9.0], axis=1).astype("<f4")
sc_web = scales[idx].astype("<f4")

q_conv = np.array([np.cos(np.pi / 4.0), np.sin(np.pi / 4.0), 0.0, 0.0], dtype=np.float64)
q_in = np.stack([arr['rot_0'][idx], arr['rot_1'][idx], arr['rot_2'][idx], arr['rot_3'][idx]], axis=1).astype(np.float64)
q_in /= np.maximum(np.linalg.norm(q_in, axis=1, keepdims=True), 1e-8)
q_cv = quat_mul_wxyz(q_conv, q_in).astype(np.float32)

rgba = np.empty((N_WEB, 4), dtype=np.uint8)
rgba[:, :3] = rgb_u8[idx]
rgba[:, 3] = np.clip(alpha[idx] * 255.0, 0, 255).astype(np.uint8)
rot_u8 = np.clip(q_cv * 128.0 + 128.0, 0, 255).astype(np.uint8)

buf = np.empty((N_WEB, 32), dtype=np.uint8)
buf[:, 0:24] = np.concatenate([pos_cv, sc_web], axis=1).view(np.uint8).reshape(N_WEB, 24)
buf[:, 24:32] = np.concatenate([rgba, rot_u8], axis=1)
splat_path = os.path.join(OUT, "office_unified_web.splat")
buf.tofile(splat_path)
print(f"Exported {splat_path}: {N_WEB:,} splats, {os.path.getsize(splat_path)/1048576:.1f} MiB in {time.time()-t1:.1f}s")
