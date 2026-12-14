# 🐶 Linedog 3D Daily (每日线条小狗 3D 模型馆)

[![CI](https://github.com/huhu181006-eng/linedog-3d-daily/actions/workflows/ci.yml/badge.svg)](https://github.com/huhu181006-eng/linedog-3d-daily/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![3D Gallery](https://img.shields.io/badge/3D%20Gallery-GitHub%20Pages-ff8c42.svg)](https://huhu181006-eng.github.io/linedog-3d-daily/)

An automated open-source 2D-to-3D pipeline that converts the 90 check-in Linedog 2D illustrations into **watertight 3D-printable relief charms (`.stl`)** and **full-color 3D models (`.glb`)**, publishing one new model every day at **11:00 AM (Asia/Shanghai)**.

> **Live Interactive 3D Gallery:** https://huhu181006-eng.github.io/linedog-3d-daily/  
> **Progress:** **0 / 90** daily models published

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

_No models published yet. The first daily 3D charm will appear on the next scheduled run at 11:00 (Asia/Shanghai)._

---

## 🚀 Usage

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/publish_daily.py --dry-run
```

---

## 📄 License & Assets Notice

- **Code & 3D Generator Pipeline**: [MIT License](LICENSE) © 2026 huhu181006-eng
- **Character Artwork**: Derived 3D relief models originate from third-party Linedog stickers included strictly for personal/non-commercial creative demonstration; the generator itself works with any custom 2D PNG/GIF artwork.
