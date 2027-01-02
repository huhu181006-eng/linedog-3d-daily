# 🐶 Linedog 3D Daily (每日线条小狗 3D 模型馆)

[![CI](https://github.com/huhu181006-eng/linedog-3d-daily/actions/workflows/ci.yml/badge.svg)](https://github.com/huhu181006-eng/linedog-3d-daily/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![3D Gallery](https://img.shields.io/badge/3D%20Gallery-GitHub%20Pages-ff8c42.svg)](https://huhu181006-eng.github.io/linedog-3d-daily/)

An automated open-source 2D-to-3D pipeline that converts the 90 check-in Linedog 2D illustrations into **watertight 3D-printable relief charms (`.stl`)** and **full-color 3D models (`.glb`)**, publishing one new model every day at **11:00 AM (Asia/Shanghai)**.

> **Live Interactive 3D Gallery:** https://huhu181006-eng.github.io/linedog-3d-daily/  
> **Progress:** **20 / 90** daily models published

---

## ✨ Features

- **Pure-Python 2D → 3D Sculpted Relief Pipeline** (`scripts/generate_3d.py`):
  - Automatic foreground segmentation supporting both alpha-transparent and opaque-background GIFs (border BFS flood-fill preserves white fur).
  - Chamfer distance transform pillowing for rounded 2.5D plush relief + raised crisp black line-art ridges + integrated keychain loop.
  - Watertight closed manifold **binary `.stl`** (64 mm scale, flat `z=0` print bed contact, ready for Bambu Studio / PrusaSlicer / Cura).
  - Vertex-colored **glTF 2.0 `.glb`** with smooth averaged normals & sRGB-to-linear conversion for instant 3D browser preview.
- **Interactive WebGL 3D Gallery** (`docs/index.html`):
  - Hosted on GitHub Pages with Three.js `GLTFLoader` + `OrbitControls`, turntable rotation, studio lighting, and one-click `.stl` / `.glb` downloads.
- **Automated Daily Release Workflow** (`scripts/publish_daily.py`):
  - Tracks published progress in `docs/catalog.json`, updates this README gallery, runs unit tests, commits, pushes, and attaches `.stl` + `.glb` to a GitHub Release.

---

## 🖼️ Published 3D Models Gallery

| # | Preview | Model | Mesh | Downloads & 3D View | Date |
| :---: | :---: | :--- | :--- | :--- | :---: |
| **#020** | ![small-flower](docs/models/020-small-flower/preview.png) | **头戴小花** (`small-flower`) <br> _心动特辑_ | 52,548 tris <br> 64.0 × 56.4 × 6.2 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#020-small-flower) · [STL](docs/models/020-small-flower/model.stl) · [GLB](docs/models/020-small-flower/model.glb) | 2027-01-02 |
| **#019** | ![gift-flower](docs/models/019-gift-flower/preview.png) | **送你小花** (`gift-flower`) <br> _心动特辑_ | 47,456 tris <br> 49.4 × 64.0 × 6.6 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#019-gift-flower) · [STL](docs/models/019-gift-flower/model.stl) · [GLB](docs/models/019-gift-flower/model.glb) | 2027-01-01 |
| **#018** | ![hold-rose](docs/models/018-hold-rose/preview.png) | **叼着玫瑰** (`hold-rose`) <br> _心动特辑_ | 38,424 tris <br> 52.4 × 64.0 × 6.2 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#018-hold-rose) · [STL](docs/models/018-hold-rose/model.stl) · [GLB](docs/models/018-hold-rose/model.glb) | 2026-12-31 |
| **#017** | ![gift-heart](docs/models/017-gift-heart/preview.png) | **爱心礼盒** (`gift-heart`) <br> _心动特辑_ | 23,668 tris <br> 64.0 × 60.7 × 6.0 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#017-gift-heart) · [STL](docs/models/017-gift-heart/model.stl) · [GLB](docs/models/017-gift-heart/model.glb) | 2026-12-30 |
| **#016** | ![small-heart](docs/models/016-small-heart/preview.png) | **悄悄比心** (`small-heart`) <br> _心动特辑_ | 58,088 tris <br> 56.6 × 64.0 × 6.5 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#016-small-heart) · [STL](docs/models/016-small-heart/model.stl) · [GLB](docs/models/016-small-heart/model.glb) | 2026-12-29 |
| **#015** | ![receive-heart](docs/models/015-receive-heart/preview.png) | **满怀爱意** (`receive-heart`) <br> _心动特辑_ | 42,912 tris <br> 57.3 × 64.0 × 6.3 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#015-receive-heart) · [STL](docs/models/015-receive-heart/model.stl) · [GLB](docs/models/015-receive-heart/model.glb) | 2026-12-28 |
| **#014** | ![toss-heart](docs/models/014-toss-heart/preview.png) | **花式比心** (`toss-heart`) <br> _心动特辑_ | 27,632 tris <br> 58.3 × 64.0 × 6.3 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#014-toss-heart) · [STL](docs/models/014-toss-heart/model.stl) · [GLB](docs/models/014-toss-heart/model.glb) | 2026-12-27 |
| **#013** | ![throw-heart](docs/models/013-throw-heart/preview.png) | **抛洒喜欢** (`throw-heart`) <br> _心动特辑_ | 21,528 tris <br> 64.0 × 59.2 × 6.2 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#013-throw-heart) · [STL](docs/models/013-throw-heart/model.stl) · [GLB](docs/models/013-throw-heart/model.glb) | 2026-12-26 |
| **#012** | ![heart-delivered](docs/models/012-heart-delivered/preview.png) | **心意签收** (`heart-delivered`) <br> _心动特辑_ | 45,988 tris <br> 64.0 × 51.3 × 6.0 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#012-heart-delivered) · [STL](docs/models/012-heart-delivered/model.stl) · [GLB](docs/models/012-heart-delivered/model.glb) | 2026-12-25 |
| **#011** | ![heart-coming](docs/models/011-heart-coming/preview.png) | **爱心发射** (`heart-coming`) <br> _心动特辑_ | 50,596 tris <br> 54.7 × 64.0 × 6.3 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#011-heart-coming) · [STL](docs/models/011-heart-coming/model.stl) · [GLB](docs/models/011-heart-coming/model.glb) | 2026-12-24 |
| **#010** | ![catch-heart](docs/models/010-catch-heart/preview.png) | **接住爱心** (`catch-heart`) <br> _心动特辑_ | 42,876 tris <br> 63.5 × 64.0 × 6.2 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#010-catch-heart) · [STL](docs/models/010-catch-heart/model.stl) · [GLB](docs/models/010-catch-heart/model.glb) | 2026-12-23 |
| **#009** | ![bring-heart](docs/models/009-bring-heart/preview.png) | **捧心献礼** (`bring-heart`) <br> _心动特辑_ | 37,772 tris <br> 47.2 × 64.0 × 6.1 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#009-bring-heart) · [STL](docs/models/009-bring-heart/model.stl) · [GLB](docs/models/009-bring-heart/model.glb) | 2026-12-22 |
| **#008** | ![blow-heart](docs/models/008-blow-heart/preview.png) | **飞吻吹心** (`blow-heart`) <br> _心动特辑_ | 30,528 tris <br> 64.0 × 46.0 × 6.3 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#008-blow-heart) · [STL](docs/models/008-blow-heart/model.stl) · [GLB](docs/models/008-blow-heart/model.glb) | 2026-12-21 |
| **#007** | ![bump-you](docs/models/007-bump-you/preview.png) | **撞进心里** (`bump-you`) <br> _心动特辑_ | 46,572 tris <br> 64.0 × 60.3 × 6.3 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#007-bump-you) · [STL](docs/models/007-bump-you/model.stl) · [GLB](docs/models/007-bump-you/model.glb) | 2026-12-20 |
| **#006** | ![high-five](docs/models/006-high-five/preview.png) | **默契击掌** (`high-five`) <br> _心动特辑_ | 66,036 tris <br> 64.0 × 59.6 × 6.3 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#006-high-five) · [STL](docs/models/006-high-five/model.stl) · [GLB](docs/models/006-high-five/model.glb) | 2026-12-19 |
| **#005** | ![best-friend](docs/models/005-best-friend/preview.png) | **天下第一好** (`best-friend`) <br> _心动特辑_ | 28,556 tris <br> 64.0 × 35.7 × 6.0 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#005-best-friend) · [STL](docs/models/005-best-friend/model.stl) · [GLB](docs/models/005-best-friend/model.glb) | 2026-12-18 |
| **#004** | ![piggyback](docs/models/004-piggyback/preview.png) | **背你回家** (`piggyback`) <br> _心动特辑_ | 47,380 tris <br> 51.1 × 64.0 × 6.2 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#004-piggyback) · [STL](docs/models/004-piggyback/model.stl) · [GLB](docs/models/004-piggyback/model.glb) | 2026-12-17 |
| **#003** | ![walk-together](docs/models/003-walk-together/preview.png) | **并肩散步** (`walk-together`) <br> _心动特辑_ | 42,752 tris <br> 64.0 × 47.2 × 6.3 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#003-walk-together) · [STL](docs/models/003-walk-together/model.stl) · [GLB](docs/models/003-walk-together/model.glb) | 2026-12-16 |
| **#002** | ![nuzzle](docs/models/002-nuzzle/preview.png) | **蹭蹭脸颊** (`nuzzle`) <br> _心动特辑_ | 57,400 tris <br> 60.5 × 64.0 × 6.4 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#002-nuzzle) · [STL](docs/models/002-nuzzle/model.stl) · [GLB](docs/models/002-nuzzle/model.glb) | 2026-12-15 |
| **#001** | ![snuggle](docs/models/001-snuggle/preview.png) | **依偎贴贴** (`snuggle`) <br> _心动特辑_ | 58,260 tris <br> 64.0 × 57.2 × 6.5 mm | [3D Viewer](https://huhu181006-eng.github.io/linedog-3d-daily/#001-snuggle) · [STL](docs/models/001-snuggle/model.stl) · [GLB](docs/models/001-snuggle/model.glb) | 2026-12-14 |

---

## 🚀 Usage

### Prerequisites
- Python 3.10+ with `Pillow` and `numpy`

### Generate a single 3D model from any 2D image

```bash
python scripts/generate_3d.py --input path/to/dog.gif --out-dir out/my-dog --code "#001" --slug my-dog --title "My Dog"
```

### Run automated tests

```bash
python -m unittest discover -s tests -v
```

### Publish the next daily check-in model

```bash
python scripts/publish_daily.py
# Or test locally without pushing/releasing:
python scripts/publish_daily.py --dry-run
```

---

## 📄 License & Assets Notice

- **Code & 3D Generator Pipeline**: [MIT License](LICENSE) © 2026 huhu181006-eng
- **Character Artwork**: Derived 3D relief models originate from third-party Linedog stickers included strictly for personal/non-commercial creative demonstration; the generator itself works with any custom 2D PNG/GIF artwork.
