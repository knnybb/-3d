import os, json, struct, zlib
import numpy as np

ROOT = "/Users/Admin1/Desktop/sharp-3dgs"
OUT = os.path.join(ROOT, "unified_office_3d")
RAW_PHO = os.path.join(OUT, "ply_pho_raw")
PLY_OUT = os.path.join(OUT, "ply_aligned")
RENDERS_DIR = os.path.join(OUT, "renders")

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
    if len(sub) < 500: sub = pts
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

# Build reference 2D occupancy map from existing 6-view unified cloud + architectural wall priors
RES = 0.05  # 5 cm grid
X0, X1 = -1.5, 9.0
Y0, Y1 = -1.5, 19.5
GX = int(round((X1 - X0) / RES))
GY = int(round((Y1 - Y0) / RES))

ref_arr, props_ref = read_ply_full(os.path.join(OUT, "office_unified_3dgs.ply"))
ref_op = 1.0 / (1.0 + np.exp(-np.clip(ref_arr['opacity'], -20, 20)))
ref_m = (ref_op > 0.35) & (ref_arr['z'] >= 0.45) & (ref_arr['z'] <= 2.65)
rx = np.clip(((ref_arr['x'][ref_m] - X0) / RES).astype(np.int32), 0, GX - 1)
ry = np.clip(((ref_arr['y'][ref_m] - Y0) / RES).astype(np.int32), 0, GY - 1)
ref_grid = np.zeros((GY, GX), dtype=np.float32)
np.add.at(ref_grid, (ry, rx), 1.0)
ref_grid = np.log1p(ref_grid)
ref_grid /= (ref_grid.max() + 1e-6)

# Add sharp architectural wall priors (high weight on known walls!)
def draw_wall(grid, x_a, y_a, x_b, y_b, weight=1.6):
    n = int(max(abs(x_b - x_a), abs(y_b - y_a)) / (RES * 0.5)) + 2
    xs = np.linspace(x_a, x_b, n)
    ys = np.linspace(y_a, y_b, n)
    ix = np.clip(((xs - X0) / RES).astype(np.int32), 0, GX - 1)
    iy = np.clip(((ys - Y0) / RES).astype(np.int32), 0, GY - 1)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            w = weight if (dx == 0 and dy == 0) else weight * 0.45
            grid[np.clip(iy + dy, 0, GY - 1), np.clip(ix + dx, 0, GX - 1)] += w

# Outer walls
draw_wall(ref_grid, 0.0, 0.0, 0.0, 17.8)       # West wall
draw_wall(ref_grid, 7.2, 0.0, 7.2, 17.8)       # East window wall
draw_wall(ref_grid, 0.0, 0.0, 7.2, 0.0)        # Room A South wall
draw_wall(ref_grid, 0.0, 17.8, 7.2, 17.8)      # Room B North wall
# Internal partitions
draw_wall(ref_grid, 2.45, 8.40, 7.2, 8.40)     # Room A North / Meeting South wall
draw_wall(ref_grid, 2.45, 12.00, 7.2, 12.00)   # Room B South / Meeting North wall
draw_wall(ref_grid, 2.45, 8.40, 2.45, 12.00)   # Corridor / Meeting glass partition

# Smooth ref_grid slightly for smooth basin of attraction
def blur3(g):
    out = np.zeros_like(g)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            w = 0.25 if (dx == 0 and dy == 0) else (0.125 if dx == 0 or dy == 0 else 0.0625)
            out += w * np.roll(np.roll(g, dy, axis=0), dx, axis=1)
    return out

ref_smooth = blur3(blur3(ref_grid))

# Zone & camera-pose priors for the 7 new blind-spot views:
# (cam_x_range, cam_y_range, expected_cam_fwd_azimuth_deg_in_world, clip_world, color_tag)
# Note: in world Z-up, +Y is North (0 deg), -X is West (+90 deg), -Y is South (180 deg), +X is East (-90 deg).
# In rectified local frame, camera looks roughly along +Y_local (plus small yaw offset).
# So rotating by world_rot_deg = 0 keeps camera looking ~+Y (North), 180 -> ~-Y (South), -90 -> ~+X (East), +90 -> ~-X (West).
NEW_VIEWS = {
    "PHO_8006_roomB_N": {
        "file": "IMG_8006.ply",
        "cam_x": (0.2, 2.8), "cam_y": (12.0, 15.8),
        "cand_rots": [0.0, -90.0], # looking N / NE (North 3-TV wall + West door on left)
        "scales": np.linspace(0.84, 1.06, 12),
        "clip_world": (-0.20, 7.45, 11.90, 17.95, -0.08, 3.75),
        "color_tag": (0, 255, 255),
    },
    "PHO_8008_corridor": {
        "file": "IMG_8008.ply",
        "cam_x": (0.2, 2.3), "cam_y": (9.2, 12.6),
        "cand_rots": [180.0], # looking South down corridor into Room A
        "scales": np.linspace(0.88, 1.12, 13),
        "clip_world": (-0.20, 2.55, 7.50, 12.15, -0.08, 3.65),
        "color_tag": (255, 255, 0),
    },
    "PHO_8010_meet_SW": {
        "file": "IMG_8010.ply",
        "cam_x": (5.0, 7.2), "cam_y": (10.0, 12.0),
        "cand_rots": [90.0], # NE corner looking SW (West glass door at X=2.45)
        "scales": np.linspace(0.88, 1.14, 14),
        "clip_world": (2.35, 7.35, 8.38, 11.95, -0.08, 3.65),
        "color_tag": (255, 140, 0),
    },
    "PHO_8011_meet_NW": {
        "file": "IMG_8011.ply",
        "cam_x": (5.0, 7.2), "cam_y": (8.4, 10.6),
        "cand_rots": [90.0, 0.0], # SE corner looking NW (north wall + glass door)
        "scales": np.linspace(0.88, 1.14, 14),
        "clip_world": (2.35, 7.35, 8.38, 11.95, -0.08, 3.65),
        "color_tag": (160, 255, 60),
    },
    "PHO_8013_meet_S": {
        "file": "IMG_8013.ply",
        "cam_x": (3.2, 6.2), "cam_y": (9.8, 11.9),
        "cand_rots": [180.0], # looking straight South at "融通技术 致知笃行" wall
        "scales": np.linspace(0.88, 1.14, 14),
        "clip_world": (2.40, 7.30, 8.38, 11.85, -0.08, 3.65),
        "color_tag": (255, 80, 160),
    },
    "PHO_8018_roomA_NE": {
        "file": "IMG_8018.ply",
        "cam_x": (0.2, 3.5), "cam_y": (0.2, 3.5),
        "cand_rots": [0.0, -90.0], # SW corner looking NE (desks + big screen + east window)
        "scales": np.linspace(0.86, 1.08, 12),
        "clip_world": (-0.20, 7.45, -0.20, 8.55, -0.08, 3.75),
        "color_tag": (80, 220, 255),
    },
    "PHO_8021_roomA_NW": {
        "file": "IMG_8021.ply",
        "cam_x": (4.0, 7.2), "cam_y": (0.2, 3.5),
        "cand_rots": [0.0, 90.0], # SE corner looking NW (11-bay bookshelf + desks)
        "scales": np.linspace(0.86, 1.08, 12),
        "clip_world": (-0.20, 7.45, -0.20, 8.55, -0.08, 3.75),
        "color_tag": (220, 120, 255),
    },
}

results = {}
new_vis_pts, new_vis_rgb, new_vis_tag = [], [], []

for name, cfg in NEW_VIEWS.items():
    path = os.path.join(RAW_PHO, cfg["file"])
    arr, props = read_ply_full(path)
    op = 1.0 / (1.0 + np.exp(-np.clip(arr['opacity'], -20, 20)))
    m_fit = (op > 0.4) & (arr['z'] > 0.3) & (arr['z'] < 12.0)
    pts_fit = np.stack([arr['x'][m_fit], arr['z'][m_fit], -arr['y'][m_fit]], axis=1).astype(np.float64)

    n_flr, d_flr = fit_floor_plane(pts_fit)
    R_lvl = rotation_to_z(n_flr)
    pts_lvl = pts_fit @ R_lvl.T
    pts_lvl[:, 2] += d_flr
    yaw_deg = find_dominant_yaw(pts_lvl)
    R_z_local = rot_z(yaw_deg)
    pts_rect = pts_lvl @ R_z_local.T

    # Sample wall/furniture points for fast 2D correlation
    mw = (pts_rect[:, 2] >= 0.55) & (pts_rect[:, 2] <= 2.55) & (pts_rect[:, 1] > 0.4) & (pts_rect[:, 1] < 9.5)
    p_corr = pts_rect[mw, :2]
    if len(p_corr) > 12000:
        p_corr = p_corr[np.random.default_rng(7).choice(len(p_corr), 12000, replace=False)]

    # Coarse-to-fine search over (world_rot_deg, scale, tx, ty)
    best = (-1e9, 0.0, 1.0, 0.0, 0.0)
    cx0, cx1 = cfg["cam_x"]
    cy0, cy1 = cfg["cam_y"]
    tx_grid = np.linspace(cx0, cx1, int((cx1 - cx0) / 0.20) + 1)
    ty_grid = np.linspace(cy0, cy1, int((cy1 - cy0) / 0.20) + 1)

    xmin_c, xmax_c, ymin_c, ymax_c, _, _ = cfg["clip_world"]

    for wrot in cfg["cand_rots"]:
        Rw = rot_z(wrot)[:2, :2]
        p_rot = p_corr @ Rw.T
        for s in cfg["scales"]:
            ps = p_rot * s
            # Precompute integer offset indices
            px_s = (ps[:, 0] / RES).astype(np.int32)
            py_s = (ps[:, 1] / RES).astype(np.int32)
            for tx in tx_grid:
                ix = px_s + int(round((tx - X0) / RES))
                vx = (ix >= 0) & (ix < GX)
                if vx.mean() < 0.7: continue
                for ty in ty_grid:
                    iy = py_s + int(round((ty - Y0) / RES))
                    v = vx & (iy >= 0) & (iy < GY)
                    # Penalize points leaking outside target zone clip box
                    w_x = ps[:, 0] + tx
                    w_y = ps[:, 1] + ty
                    inside = (w_x >= xmin_c - 0.15) & (w_x <= xmax_c + 0.15) & (w_y >= ymin_c - 0.15) & (w_y <= ymax_c + 0.15)
                    score = float(ref_smooth[iy[v], ix[v]].mean()) - 0.8 * float((~inside).mean())
                    if score > best[0]:
                        best = (score, wrot, float(s), float(tx), float(ty))

    # Fine refinement around best (yaw +/- 3 deg, scale +/- 0.03, tx/ty +/- 0.25m in 0.04m steps)
    _, b_wrot, b_s, b_tx, b_ty = best
    best_fine = (-1e9, b_wrot, b_s, b_tx, b_ty)
    for dw in (-2.0, -1.0, 0.0, 1.0, 2.0):
        Rw = rot_z(b_wrot + dw)[:2, :2]
        p_rot = p_corr @ Rw.T
        for ds in (-0.02, 0.0, 0.02):
            s = b_s + ds
            ps = p_rot * s
            px_s = (ps[:, 0] / RES).astype(np.int32)
            py_s = (ps[:, 1] / RES).astype(np.int32)
            for tx in np.linspace(b_tx - 0.24, b_tx + 0.24, 13):
                ix = px_s + int(round((tx - X0) / RES))
                vx = (ix >= 0) & (ix < GX)
                for ty in np.linspace(b_ty - 0.24, b_ty + 0.24, 13):
                    iy = py_s + int(round((ty - Y0) / RES))
                    v = vx & (iy >= 0) & (iy < GY)
                    w_x = ps[:, 0] + tx
                    w_y = ps[:, 1] + ty
                    inside = (w_x >= xmin_c - 0.15) & (w_x <= xmax_c + 0.15) & (w_y >= ymin_c - 0.15) & (w_y <= ymax_c + 0.15)
                    score = float(ref_smooth[iy[v], ix[v]].mean()) - 0.8 * float((~inside).mean())
                    if score > best_fine[0]:
                        best_fine = (score, b_wrot + dw, float(s), float(tx), float(ty))

    score, wrot, s, tx, ty = best_fine
    R_total = rot_z(wrot) @ R_z_local @ R_lvl @ R_CV_TO_ZUP
    t_vec = np.array([tx, ty, d_flr * s], dtype=np.float64)

    pts_cv = np.stack([arr['x'], arr['y'], arr['z']], axis=1).astype(np.float64)
    pts_w = (pts_cv @ R_total.T) * s + t_vec

    max_scale = np.exp(np.maximum.reduce([arr['scale_0'], arr['scale_1'], arr['scale_2']])) * s
    xmin, xmax, ymin, ymax, zmin, zmax = cfg["clip_world"]
    keep = (
        (op > 0.10) &
        (max_scale < 0.30) &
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

    cam_fwd = (R_total @ np.array([0., 0., 1.])).tolist()
    cam_up  = (R_total @ np.array([0., -1., 0.])).tolist()

    results[name] = {
        "ply_world": out_path,
        "num_gaussians": int(len(out_arr)),
        "scale": round(s, 4),
        "yaw_rect_deg": round(float(yaw_deg), 2),
        "world_rot_deg": round(float(wrot), 2),
        "cam_pos_world": [round(float(tx), 3), round(float(ty), 3), round(float(d_flr * s), 3)],
        "cam_fwd_world": [round(v, 4) for v in cam_fwd],
        "cam_up_world":  [round(v, 4) for v in cam_up],
        "clip_world": list(cfg["clip_world"]),
        "corr_score": round(score, 4),
    }

    op_k = op[keep]
    vm = (op_k > 0.35) & (pw_k[:, 2] >= 0.15) & (pw_k[:, 2] <= 2.65)
    C0 = 0.28209479177387814
    rgb_k = np.clip(0.5 + C0 * np.stack([out_arr['f_dc_0'][vm], out_arr['f_dc_1'][vm], out_arr['f_dc_2'][vm]], axis=1), 0, 1)
    new_vis_pts.append(pw_k[vm])
    new_vis_rgb.append((rgb_k * 255).astype(np.uint8))
    new_vis_tag.append(np.tile(np.array(cfg["color_tag"], dtype=np.uint8), (vm.sum(), 1)))
    print(f"{name:18s} | score={score:.3f} | wrot={wrot:+6.1f} | s={s:.3f} | cam={results[name]['cam_pos_world']} | kept={len(out_arr):7d}")

# Merge all 6 original + 7 new = 13 views!
with open(os.path.join(OUT, "transforms.json")) as f:
    orig_tr = json.load(f)

all_tr = {}
chunks = []
orig_vis_pts, orig_vis_rgb = [], []
C0 = 0.28209479177387814
for k, v in orig_tr.items():
    if k.startswith("PHO_"): continue
    all_tr[k] = v
    a, _ = read_ply_full(v["ply_world"])
    chunks.append(a)
    op = 1.0 / (1.0 + np.exp(-np.clip(a['opacity'], -20, 20)))
    vm = (op > 0.35) & (a['z'] >= 0.15) & (a['z'] <= 2.65)
    orig_vis_pts.append(np.stack([a['x'][vm], a['y'][vm], a['z'][vm]], axis=1))
    rgb_k = np.clip(0.5 + C0 * np.stack([a['f_dc_0'][vm], a['f_dc_1'][vm], a['f_dc_2'][vm]], axis=1), 0, 1)
    orig_vis_rgb.append((rgb_k * 255).astype(np.uint8))

for k, v in results.items():
    all_tr[k] = v
    a, _ = read_ply_full(v["ply_world"])
    chunks.append(a)

merged = np.concatenate(chunks)
merged_path = os.path.join(OUT, "office_unified_3dgs.ply")
write_ply_vertices(merged_path, merged, props_ref)
print(f"\nMerged 13-view unified PLY: {merged_path} ({len(merged):,} gaussians, {os.path.getsize(merged_path)/1048576:.1f} MiB)")

with open(os.path.join(OUT, "transforms.json"), "w") as f:
    json.dump(all_tr, f, indent=2)

# Render 13-view Top-Down Floorplan (Left: Full 13-view RGB | Right: Orig=Gray + New 7 Views=Bright Colors)
W, H = 525, 1050
img_rgb = np.full((H, W, 3), 18, dtype=np.uint8)
img_cmp = np.full((H, W, 3), 18, dtype=np.uint8)
for xm in range(-1, 10):
    px = int((xm + 1.5) / 10.5 * W)
    if 0 <= px < W:
        col = [70, 50, 50] if xm in (0, 7) else [35, 35, 42]
        img_rgb[:, px] = col; img_cmp[:, px] = col
for ym in range(-1, 20):
    py = H - 1 - int((ym + 1.5) / 21.0 * H)
    if 0 <= py < H:
        col = [50, 70, 50] if ym in (0, 8, 12, 18) else [35, 35, 42]
        img_rgb[py, :] = col; img_cmp[py, :] = col

pts_orig = np.concatenate(orig_vis_pts, axis=0)
rgb_orig = np.concatenate(orig_vis_rgb, axis=0)
pts_new = np.concatenate(new_vis_pts, axis=0)
rgb_new = np.concatenate(new_vis_rgb, axis=0)
tag_new = np.concatenate(new_vis_tag, axis=0)

for z_lo, z_hi in [(0.15, 1.25), (1.25, 2.65)]:
    m = (pts_orig[:, 2] >= z_lo) & (pts_orig[:, 2] < z_hi)
    p = pts_orig[m]
    px = ((p[:, 0] + 1.5) / 10.5 * W).astype(np.int32)
    py = H - 1 - ((p[:, 1] + 1.5) / 21.0 * H).astype(np.int32)
    ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
    img_rgb[py[ok], px[ok]] = rgb_orig[m][ok]
    img_cmp[py[ok], px[ok]] = [95, 95, 105]

    m2 = (pts_new[:, 2] >= z_lo) & (pts_new[:, 2] < z_hi)
    p2 = pts_new[m2]
    px2 = ((p2[:, 0] + 1.5) / 10.5 * W).astype(np.int32)
    py2 = H - 1 - ((p2[:, 1] + 1.5) / 21.0 * H).astype(np.int32)
    ok2 = (px2 >= 0) & (px2 < W) & (py2 >= 0) & (py2 < H)
    img_rgb[py2[ok2], px2[ok2]] = rgb_new[m2][ok2]
    img_cmp[py2[ok2], px2[ok2]] = tag_new[m2][ok2]

for name, info in all_tr.items():
    cx, cy, _ = info["cam_pos_world"]
    fx, fy, _ = info["cam_fwd_world"]
    px = int((cx + 1.5) / 10.5 * W)
    py = H - 1 - int((cy + 1.5) / 21.0 * H)
    is_new = name.startswith("PHO_")
    if 4 <= px < W-4 and 4 <= py < H-4:
        img_rgb[py-3:py+4, px-3:px+4] = [0, 255, 128] if is_new else [255, 255, 0]
        img_cmp[py-3:py+4, px-3:px+4] = [255, 255, 255] if is_new else [140, 140, 140]
    for st in np.linspace(0, 1.1, 25):
        lx = int((cx + fx*st + 1.5) / 10.5 * W)
        ly = H - 1 - int((cy + fy*st + 1.5) / 21.0 * H)
        if 0 <= lx < W and 0 <= ly < H:
            img_rgb[ly, lx] = [0, 255, 255]
            img_cmp[ly, lx] = [255, 255, 0] if is_new else [120, 120, 120]

out_fp = os.path.join(RENDERS_DIR, "01_unified_topdown_floorplan_13views.png")
write_png(out_fp, np.concatenate([img_rgb, img_cmp], axis=1))
print("Saved:", out_fp)
