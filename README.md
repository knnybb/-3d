# Office 3D Digital Twin (Apple SHARP 3DGS + Blender Cycles GI + Three.js WebGL)

基于 **Apple SHARP (`ml-sharp`) 3D Gaussian Splatting**、**Blender 5.3 Cycles 光追全局光照烘焙** 与 **Three.js ACES PBR** 构建的四功能区办公室高精度 3D 数字孪生项目。

涵盖 **Room A（主办公区与 11 格书架）**、**走廊（吧台与机柜）**、**玻璃会议室（3D 打印机与投影）** 与 **Room B（南北向三岛橡木工位）**，采用统一米制建筑坐标系（`7.20 m × 17.80 m × 3.60 m`）。

## 效果预览

| Room B 主视角 | 走廊吧台与机柜 | 玻璃会议室 |
| :---: | :---: | :---: |
| ![Room B](docs/previews/01_pbr_roomB.png) | ![Corridor](docs/previews/02_pbr_corridor.png) | ![Meeting Room](docs/previews/03_pbr_meeting.png) |

| Room A 书架与工位 | Room B 东窗回看 | 16 秒一镜到底分镜 |
| :---: | :---: | :---: |
| ![Room A](docs/previews/04_pbr_roomA.png) | ![Room B East](docs/previews/05_pbr_roomB_from_east.png) | ![Storyboard](docs/previews/walkthrough_storyboard.jpg) |

## 目录结构

```text
office-3d-digital-twin/
├── web/                              # 浏览器 3D 交互引擎（支持 GitHub Pages 直接托管）
│   ├── pbr_viewer.html               # Three.js r170 ACES PBR + Cycles GI + Bloom + 剖面切换
│   ├── index.html                    # 3DGS 实拍点云浏览器引擎（支持与 PBR 一键互切）
│   ├── viewer.js                     # WebGL 3DGS 渲染器核心脚本
│   ├── office_pbr_web_baked.glb      # Cycles 光追 GI 烘焙 WebGL 模型（8.7 MB）
│   ├── transforms.json               # 13 视角空间标定变换矩阵
│   └── start_3d_viewer.command       # macOS 一键本地启动器（自动分配空闲端口）
├── scripts/
│   ├── 01_3dgs_reconstruction/       # 多视角 Apple SHARP 点云自动配准与合并
│   ├── 02_blender_modeling/          # HD 纹理生成、四区全量写实建模与材质修复
│   ├── 03_rendering_and_video/       # Cycles 渲染、iPhone 风格后期调色与 VSE 成片封装
│   └── 04_web_baking/                # 1,612 网格 UV 展开、2K GI 光照贴图烘焙与 GLB 导出
└── docs/previews/                    # 1280×800 最终渲染图与漫游分镜图
```

## 快速预览（浏览器 3D 交互）

### 方式一：本地一键启动（macOS）
双击 `web/start_3d_viewer.command`，或在终端运行：

```bash
cd web
python3 -m http.server 8890 --bind 127.0.0.1
```

随后在浏览器打开本地端口对应的 `pbr_viewer.html` 即可交互漫游。

### 方式二：GitHub Pages 在线托管
推送到 GitHub 后，在仓库 **Settings → Pages** 中启用 Pages（Branch 选择 `main`，目录选择 `/ (root)`），等待构建完成后访问 `/web/pbr_viewer.html` 路径即可在线展示 3D 场景。

## 交互快捷键
- **视角操作**：左键旋转 · 右键平移 · 滚轮缩放
- **自由漫游**：`W / A / S / D` 移动 · `Q / E` 升降 · `Shift` 加速
- **机位直达**：数字键 `1`–`7` 平滑切换各功能区及全景剖面俯视
- **自动巡游**：`Space` 开启/暂停 16 秒一镜到底自动漫游

## 重建管线说明（Blender 5.3 + Python 3）

1. **多视角 3DGS 配准**：`scripts/01_3dgs_reconstruction/`（依赖 Apple SHARP `.ply` 输出）
2. **高清纹理与全区建模**：先用标准 Python（`Pillow`）运行 `generate_hd_textures.py`，再用 Blender 无头模式依次执行建模与材质脚本
3. **Cycles 成片渲染**：`render_walkthrough_frames.py` → `post_phone_grade_video.py` → `encode_mp4_vse.py`
4. **WebGL 光追烘焙**：`blender --background office_unified_space.blend --python scripts/04_web_baking/bake_web_lightmaps_glb.py`

> 注：原始实拍照片、超 100 MB 的 `.blend` / `.ply` 源工程文件及 44 MB `.splat` 点云已通过 `.gitignore` 排除，不纳入 Git 仓库。
