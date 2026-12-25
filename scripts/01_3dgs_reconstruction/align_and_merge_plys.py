import os, json, struct, zlib
import numpy as np

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
PLY_OUT = os.path.join(OUT, "ply_aligned")
RENDERS_DIR = os.path.join(OUT, "renders")
os.makedirs(PLY_OUT, exist_ok=True)
os.makedirs(RENDERS_DIR, exist_ok=True)

SOURCES = {
    "IMG01_corridor": f"{ROOT}/scene1_open_office/IMG01_133_2_tv_corridor.ply",
    "IMG02_meeting":  f"{ROOT}/scene2_glass_meeting_room/IMG02_134_2_meeting_room.ply",
    "IMG03_roomA_S":  f"{ROOT}/scene1_open_office/IMG03_135_2_open_desks.ply",
    "IMG08_roomA_N":  f"{ROOT}/scene1_open_office/IMG08_136_2_bookshelf.ply",
    "IMG11_roomB_E":  f"{ROOT}/scene1_open_office/IMG11_131_2_tv_redwall.ply",
    "IMG14_roomB_W":  f"{ROOT}/scene1_open_office/IMG14_132_2_marx_redwall.ply",
}

def read_ply_full(path):
    with open(path, 'rb') as f:
        props, n_verts, in_v = [], 0, False
        while True:
            line = f.readline().decode('ascii', errors='ignore').rstrip('\r\n')
            if line.startswith('element vertex '):
                n_verts = int(line.split()[-1]); in_v = True
            elif line.startswith('element '):
                in_v = False
            elif in_v and line.startswith('property '):
                p = line.split(); props.append((p[2], p[1]))
            elif line == 'end_header':
                break
        dt = np.dtype([(name, '<f4') for name, _ in props])
        arr = np.fromfile(f, dtype=dt, count=n_verts)
    return arr, props

def write_ply_vertices(path, arr, props):
    lines = ["ply", "format binary_little_endian 1.0", f"element vertex {len(arr)}"]
    for name, typ in props:
        lines.append(f"property {typ} {name}")
    lines.append("end_header\n")
    with open(path, 'wb') as f:
        f.write("\n".join(lines).encode('ascii'))
        arr.tofile(f)

def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

def fit_floor_plane(pts):
    m = (pts[:, 1] > 0.5) & (pts[:, 1] < 7.0)
    sub = pts[m]
    z_thr = np.percentile(sub[:, 2], 18)
    cand = sub[sub[:, 2] < z_thr]
    if len(cand) > 30000:
        cand = cand[np.random.default_rng(42).choice(len(cand), 30000, replace=False)]
    rng = np.random.default_rng(0)
    best_inliers, best_n, best_d = 0, np.array([0., 0., 1.]), 0.
    for _ in range(400):
        i = rng.choice(len(cand), 3, replace=False)
        p0, p1, p2 = cand[i]
        n = np.cross(p1 - p0, p2 - p0)
        norm = np.linalg.norm(n)
        if norm < 1e-6: continue
        n /= norm
        if n[2] < 0: n = -n
        if n[2] < 0.85: continue
        d = -np.dot(n, p0)
        inl = (np.abs(cand @ n + d) < 0.04).sum()
        if inl > best_inliers:
            best_inliers, best_n, best_d = inl, n, d
    inlier_pts = cand[np.abs(cand @ best_n + best_d) < 0.05]
    c = inlier_pts.mean(axis=0)
    _, _, vt = np.linalg.svd(inlier_pts - c, full_matrices=False)
    n = vt[-1]
    if n[2] < 0: n = -n
    d = -np.dot(n, c)
    return n, d

def rotation_to_z(n):
    z = np.array([0., 0., 1.])
    v = np.cross(n, z)
    s = np.linalg.norm(v)
    c = np.dot(n, z)
    if s < 1e-8: return np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * ((1 - c) / (s * s))

def find_dominant_yaw(pts):
    m = (pts[:, 2] > 1.3) & (pts[:, 2] < 2.6) & (pts[:, 1] > 0.4) & (pts[:, 1] < 9.0)
    xy = pts[m, :2]
    if len(xy) > 40000:
        xy = xy[np.random.default_rng(1).choice(len(xy), 40000, replace=False)]
    best_score, best_deg = -1, 0.0
    for deg in np.linspace(-45, 44.5, 180):
        rad = np.deg2rad(deg)
        c, s = np.cos(rad), np.sin(rad)
        rx = xy[:, 0] * c - xy[:, 1] * s
        ry = xy[:, 0] * s + xy[:, 1] * c
        hx, _ = np.histogram(rx, bins=160, range=(-8, 8))
        hy, _ = np.histogram(ry, bins=160, range=(-4, 12))
        score = float((hx.astype(np.float64)**2).sum() + (hy.astype(np.float64)**2).sum())
        if score > best_score:
            best_score, best_deg = score, deg
    return best_deg

def rotmat_to_quat_wxyz(R):
    tr = R[0, 0] + R[1, 1] + R[2, 2]
    if tr > 0:
        S = np.sqrt(tr + 1.0) * 2
        w, x, y, z = 0.25*S, (R[2,1]-R[1,2])/S, (R[0,2]-R[2,0])/S, (R[1,0]-R[0,1])/S
    elif (R[0, 0] > R[1, 1]) and (R[0, 0] > R[2, 2]):
        S = np.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        w, x, y, z = (R[2,1]-R[1,2])/S, 0.25*S, (R[0,1]+R[1,0])/S, (R[0,2]+R[2,0])/S
    elif R[1, 1] > R[2, 2]:
        S = np.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        w, x, y, z = (R[0,2]-R[2,0])/S, (R[0,1]+R[1,0])/S, 0.25*S, (R[1,2]+R[2,1])/S
    else:
        S = np.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        w, x, y, z = (R[1,0]-R[0,1])/S, (R[0,2]+R[2,0])/S, (R[1,2]+R[2,1])/S, 0.25*S
    q = np.array([w, x, y, z], dtype=np.float64)
    return q / np.linalg.norm(q)

def quat_mul_wxyz(q1, q2):
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2[:, 0], q2[:, 1], q2[:, 2], q2[:, 3]
    return np.stack([
        w1*w2 - x1*x2 - y1*y2 - z1*z2,
        w1*x2 + x1*w2 + y1*z2 - z1*y2,
        w1*y2 - x1*z2 + y1*w2 + z1*x2,
        w1*z2 + x1*y2 - y1*x2 + z1*w2,
    ], axis=1)

def rot_z(deg):
    rad = np.deg2rad(deg)
    c, s = np.cos(rad), np.sin(rad)
    return np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])

R_CV_TO_ZUP = np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]], dtype=np.float64)

CONFIG = {
    "IMG03_roomA_S": {
        "world_rot_deg": 180.0,
        "scale": 0.96,
        "anchor_rect": (0.58, 8.54),
        "anchor_world": (0.00, 0.00),
        "clip_world": (-0.25, 7.55, -0.25, 8.15, -0.08, 3.80),
        "color_tag": (60, 180, 255),
    },
    "IMG08_roomA_N": {
        "world_rot_deg": 0.0,
        "scale": 0.98,
        "anchor_rect": (-3.35, 8.20),
        "anchor_world": (0.00, 8.40),
        "clip_world": (-0.25, 7.45, 7.15, 8.65, -0.08, 3.80),
        "color_tag": (80, 255, 160),
    },
    "IMG01_corridor": {
        "world_rot_deg": 180.0,
        "scale": 1.00,
        "anchor_rect": (1.45, 5.65),
        "anchor_world": (0.00, 8.40),
        "clip_world": (-0.25, 2.55, 8.30, 11.95, -0.08, 3.65),
        "color_tag": (255, 200, 60),
    },
    "IMG02_meeting": {
        "world_rot_deg": -90.0,
        "scale": 1.08,
        "anchor_rect": (1.55, 4.45),
        "anchor_world": (7.20, 8.48),
        "clip_world": (2.42, 7.45, 8.42, 11.92, -0.08, 3.70),
        "color_tag": (255, 100, 220),
    },
    "IMG11_roomB_E": {
        "world_rot_deg": -90.0,
        "scale": 0.90,
        "anchor_rect": (5.05, 7.85),
        "anchor_world": (7.20, 12.00),
        "clip_world": (2.05, 7.55, 11.88, 17.95, -0.08, 3.80),
        "color_tag": (255, 90, 90),
    },
    "IMG14_roomB_W": {
        "world_rot_deg": 90.0,
        "scale": 0.87,
        "anchor_rect": (-4.75, 8.00),
        "anchor_world": (0.00, 12.00),
        "clip_world": (-0.25, 2.15, 11.88, 17.95, -0.08, 3.80),
        "color_tag": (180, 120, 255),
    },
}

transforms_out = {}
all_vis_pts, all_vis_rgb, all_vis_tag, combined_chunks = [], [], [], []
props_ref = None

for name, path in SOURCES.items():
    arr, props = read_ply_full(path)
    if props_ref is None:
        props_ref = props
    cfg = CONFIG[name]

    op = 1.0 / (1.0 + np.exp(-np.clip(arr['opacity'], -20, 20)))
    m_fit = (op > 0.4) & (arr['z'] > 0.3) & (arr['z'] < 13.0)
    pts_fit = np.stack([arr['x'][m_fit], arr['z'][m_fit], -arr['y'][m_fit]], axis=1).astype(np.float64)

    n_flr, d_flr = fit_floor_plane(pts_fit)
    R_lvl = rotation_to_z(n_flr)
    pts_lvl = pts_fit @ R_lvl.T
    pts_lvl[:, 2] += d_flr
    yaw_deg = find_dominant_yaw(pts_lvl)

    R_z_local = rot_z(yaw_deg)
    R_z_world = rot_z(cfg["world_rot_deg"])
    R_total = R_z_world @ R_z_local @ R_lvl @ R_CV_TO_ZUP

    s = cfg["scale"]
    ax, ay = cfg["anchor_rect"]
    a_rot = R_z_world @ np.array([ax * s, ay * s, 0.0])
    t_vec = np.array([cfg["anchor_world"][0] - a_rot[0], cfg["anchor_world"][1] - a_rot[1], d_flr * s], dtype=np.float64)

    pts_cv = np.stack([arr['x'], arr['y'], arr['z']], axis=1).astype(np.float64)
    pts_w = (pts_cv @ R_total.T) * s + t_vec

    max_scale = np.exp(np.maximum.reduce([arr['scale_0'], arr['scale_1'], arr['scale_2']])) * s
    xmin, xmax, ymin, ymax, zmin, zmax = cfg["clip_world"]
    keep = (
        (op > 0.08) &
        (max_scale < 0.35) &
        (pts_w[:, 0] >= xmin) & (pts_w[:, 0] <= xmax) &
        (pts_w[:, 1] >= ymin) & (pts_w[:, 1] <= ymax) &
        (pts_w[:, 2] >= zmin) & (pts_w[:, 2] <= zmax)
    )

    out_arr = arr[keep].copy()
    pw_k = pts_w[keep]
    out_arr['x'] = pw_k[:, 0].astype(np.float32)
    out_arr['y'] = pw_k[:, 1].astype(np.float32)
    out_arr['z'] = pw_k[:, 2].astype(np.float32)

    log_s = np.float32(np.log(s))
    out_arr['scale_0'] += log_s
    out_arr['scale_1'] += log_s
    out_arr['scale_2'] += log_s

    q_R = rotmat_to_quat_wxyz(R_total)
    q_in = np.stack([out_arr['rot_0'], out_arr['rot_1'], out_arr['rot_2'], out_arr['rot_3']], axis=1).astype(np.float64)
    q_in /= np.maximum(np.linalg.norm(q_in, axis=1, keepdims=True), 1e-12)
    q_out = quat_mul_wxyz(q_R, q_in)
    out_arr['rot_0'] = q_out[:, 0].astype(np.float32)
    out_arr['rot_1'] = q_out[:, 1].astype(np.float32)
    out_arr['rot_2'] = q_out[:, 2].astype(np.float32)
    out_arr['rot_3'] = q_out[:, 3].astype(np.float32)

    out_path = os.path.join(PLY_OUT, f"{name}_world.ply")
    write_ply_vertices(out_path, out_arr, props)
    combined_chunks.append(out_arr)

    cam_pos = t_vec.tolist()
    cam_fwd = (R_total @ np.array([0., 0., 1.])).tolist()
    cam_up  = (R_total @ np.array([0., -1., 0.])).tolist()

    transforms_out[name] = {
        "ply_world": out_path,
        "num_gaussians": int(len(out_arr)),
        "scale": float(s),
        "yaw_rect_deg": float(yaw_deg),
        "world_rot_deg": float(cfg["world_rot_deg"]),
        "cam_pos_world": [round(v, 3) for v in cam_pos],
        "cam_fwd_world": [round(v, 4) for v in cam_fwd],
        "cam_up_world":  [round(v, 4) for v in cam_up],
        "clip_world": list(cfg["clip_world"]),
    }

    op_k = op[keep]
    vm = (op_k > 0.35) & (pw_k[:, 2] >= 0.15) & (pw_k[:, 2] <= 2.65)
    C0 = 0.28209479177387814
    rgb_k = np.clip(0.5 + C0 * np.stack([out_arr['f_dc_0'][vm], out_arr['f_dc_1'][vm], out_arr['f_dc_2'][vm]], axis=1), 0, 1)
    all_vis_pts.append(pw_k[vm])
    all_vis_rgb.append((rgb_k * 255).astype(np.uint8))
    all_vis_tag.append(np.tile(np.array(cfg["color_tag"], dtype=np.uint8), (vm.sum(), 1)))
    print(f"{name:15s} | kept={len(out_arr):7d} | cam_world={transforms_out[name]['cam_pos_world']}")

merged = np.concatenate(combined_chunks)
merged_path = os.path.join(OUT, "office_unified_3dgs.ply")
write_ply_vertices(merged_path, merged, props_ref)
print(f"Combined unified PLY: {merged_path} ({len(merged):,} gaussians, {os.path.getsize(merged_path)/1048576:.1f} MiB)")

with open(os.path.join(OUT, "transforms.json"), "w") as f:
    json.dump(transforms_out, f, indent=2)

# Top-Down Unified Map (RGB | View-ID)
pts_all = np.concatenate(all_vis_pts, axis=0)
rgb_all = np.concatenate(all_vis_rgb, axis=0)
tag_all = np.concatenate(all_vis_tag, axis=0)

W, H = 525, 1050
img_rgb = np.full((H, W, 3), 18, dtype=np.uint8)
img_tag = np.full((H, W, 3), 18, dtype=np.uint8)
for xm in range(-1, 10):
    px = int((xm + 1.5) / 10.5 * W)
    if 0 <= px < W:
        col = [70, 50, 50] if xm in (0, 7) else [35, 35, 42]
        img_rgb[:, px] = col; img_tag[:, px] = col
for ym in range(-1, 20):
    py = H - 1 - int((ym + 1.5) / 21.0 * H)
    if 0 <= py < H:
        col = [50, 70, 50] if ym in (0, 8, 12, 18) else [35, 35, 42]
        img_rgb[py, :] = col; img_tag[py, :] = col

for z_lo, z_hi in [(0.15, 1.25), (1.25, 2.65)]:
    m = (pts_all[:, 2] >= z_lo) & (pts_all[:, 2] < z_hi)
    p = pts_all[m]
    px = ((p[:, 0] + 1.5) / 10.5 * W).astype(np.int32)
    py = H - 1 - ((p[:, 1] + 1.5) / 21.0 * H).astype(np.int32)
    ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
    img_rgb[py[ok], px[ok]] = rgb_all[m][ok]
    img_tag[py[ok], px[ok]] = tag_all[m][ok]

for name, info in transforms_out.items():
    cx, cy, _ = info["cam_pos_world"]
    fx, fy, _ = info["cam_fwd_world"]
    px = int((cx + 1.5) / 10.5 * W)
    py = H - 1 - int((cy + 1.5) / 21.0 * H)
    if 4 <= px < W-4 and 4 <= py < H-4:
        img_rgb[py-4:py+5, px-4:px+5] = [255, 255, 0]
        img_tag[py-4:py+5, px-4:px+5] = [255, 255, 255]
    for st in np.linspace(0, 1.2, 30):
        lx = int((cx + fx*st + 1.5) / 10.5 * W)
        ly = H - 1 - int((cy + fy*st + 1.5) / 21.0 * H)
        if 0 <= lx < W and 0 <= ly < H:
            img_rgb[ly, lx] = [0, 255, 255]
            img_tag[ly, lx] = [255, 255, 0]

write_png(os.path.join(RENDERS_DIR, "01_unified_topdown_floorplan.png"), np.concatenate([img_rgb, img_tag], axis=1))
print("Saved renders/01_unified_topdown_floorplan.png")
