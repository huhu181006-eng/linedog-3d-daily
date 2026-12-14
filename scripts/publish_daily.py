#!/usr/bin/env python3
"""
Daily Linedog 3D Model Publisher.
Reads the 90 check-in 2D dogs from linedog-couple/public/dogs-catalog.js, picks the next
unpublished dog, generates a watertight .stl + colored .glb + preview.png, updates
docs/catalog.json & README.md, verifies outputs, commits, pushes to GitHub, and creates a Release.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from generate_3d import generate_dog_3d

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_COUPLE_DIR = REPO_ROOT.parent / "linedog-couple"
CATALOG_JSON = REPO_ROOT / "docs" / "catalog.json"
MODELS_DIR = REPO_ROOT / "docs" / "models"
README_PATH = REPO_ROOT / "README.md"
GITHUB_REPO = "huhu181006-eng/linedog-3d-daily"
PAGES_URL = "https://huhu181006-eng.github.io/linedog-3d-daily"


def load_checkin_dex(couple_dir: Path) -> list[dict[str, Any]]:
    """Parse CHECKIN_PUPPY_DEX array directly from dogs-catalog.js."""
    catalog_js = couple_dir / "public" / "dogs-catalog.js"
    text = catalog_js.read_text(encoding="utf-8")
    match = re.search(r"export\s+const\s+CHECKIN_PUPPY_DEX\s*=\s*(\[[\s\S]*?\n\]);", text)
    if not match:
        raise RuntimeError(f"Could not parse CHECKIN_PUPPY_DEX in {catalog_js}")
    return json.loads(match.group(1))


def load_published_catalog() -> dict[str, Any]:
    if CATALOG_JSON.exists():
        return json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    return {"repo": GITHUB_REPO, "pagesUrl": PAGES_URL, "totalSourceDogs": 90, "models": []}


def render_readme(catalog: dict[str, Any]) -> str:
    models = catalog.get("models", [])
    rows = []
    for m in reversed(models):
        folder = m["folder"]
        viewer_link = f"{PAGES_URL}/#{folder}"
        stl_link = f"docs/models/{folder}/model.stl"
        glb_link = f"docs/models/{folder}/model.glb"
        dims = " × ".join(f"{d:.1f}" for d in m["dimensions_mm"]) + " mm"
        rows.append(
            f"| **{m['code']}** | ![{m['slug']}](docs/models/{folder}/preview.png) | "
            f"**{m['title']}** (`{m['slug']}`) <br> _{m['series']}_ | "
            f"{m['triangles']:,} tris <br> {dims} | "
            f"[3D Viewer]({viewer_link}) · [STL]({stl_link}) · [GLB]({glb_link}) | {m['published_date']} |"
        )

    if rows:
        gallery_md = (
            "| # | Preview | Model | Mesh | Downloads & 3D View | Date |\n"
            "| :---: | :---: | :--- | :--- | :--- | :---: |\n"
            + "\n".join(rows)
        )
    else:
        gallery_md = "_No models published yet. The first daily 3D charm will appear on the next scheduled run at 11:00 (Asia/Shanghai)._"

    return f"""# 🐶 Linedog 3D Daily (每日线条小狗 3D 模型馆)

[![CI](https://github.com/{GITHUB_REPO}/actions/workflows/ci.yml/badge.svg)](https://github.com/{GITHUB_REPO}/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![3D Gallery](https://img.shields.io/badge/3D%20Gallery-GitHub%20Pages-ff8c42.svg)]({PAGES_URL}/)

An automated open-source 2D-to-3D pipeline that converts the 90 check-in Linedog 2D illustrations into **watertight 3D-printable relief charms (`.stl`)** and **full-color 3D models (`.glb`)**, publishing one new model every day at **11:00 AM (Asia/Shanghai)**.

> **Live Interactive 3D Gallery:** {PAGES_URL}/  
> **Progress:** **{len(models)} / {catalog.get('totalSourceDogs', 90)}** daily models published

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

{gallery_md}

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
"""


def run_cmd(cmd: list[str], cwd: Path = REPO_ROOT) -> str:
    env = os.environ.copy()
    gh_dir = r"C:\Program Files\GitHub CLI"
    if os.path.isdir(gh_dir) and gh_dir.lower() not in env.get("PATH", "").lower():
        env["PATH"] = f"{env.get('PATH', '')};{gh_dir}"
    resolved_cmd = list(cmd)
    resolved_exe = shutil.which(resolved_cmd[0], path=env.get("PATH"))
    if resolved_exe:
        resolved_cmd[0] = resolved_exe
    res = subprocess.run(resolved_cmd, cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
    return res.stdout.strip()


def publish_next(
    couple_dir: Path,
    slug_override: str | None = None,
    dry_run: bool = False,
    no_push: bool = False,
) -> dict[str, Any]:
    dex = load_checkin_dex(couple_dir)
    catalog = load_published_catalog()
    published_slugs = {m["slug"] for m in catalog.get("models", [])}

    target = None
    if slug_override:
        for entry in dex:
            if entry["slug"] == slug_override:
                target = entry
                break
        if target is None:
            raise ValueError(f"Slug '{slug_override}' not found in CHECKIN_PUPPY_DEX")
    else:
        for entry in dex:
            if entry["slug"] not in published_slugs:
                target = entry
                break

    if target is None:
        return {"status": "completed_all", "message": f"All {len(dex)} check-in dogs have already been published!"}

    no = int(target["no"])
    code = target["code"]
    slug = target["slug"]
    title = target["title"]
    series = target["series"]
    quote = target["quote"]
    src_path = couple_dir / "public" / target["src"]
    if not src_path.exists():
        raise FileNotFoundError(f"Source 2D image not found: {src_path}")

    folder = f"{no:03d}-{slug}"
    out_dir = MODELS_DIR / folder

    if dry_run:
        tmp_dir = REPO_ROOT / ".tmp-dry-run" / folder
        stats = generate_dog_3d(src_path, tmp_dir, code=code, slug=slug, title=title)
        return {"status": "dry_run_ok", "folder": folder, "dog": target, "stats": stats}

    stats = generate_dog_3d(src_path, out_dir, code=code, slug=slug, title=title)
    now_cn = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
    published_date = now_cn.strftime("%Y-%m-%d")

    meta = {
        "no": no,
        "code": code,
        "slug": slug,
        "folder": folder,
        "title": title,
        "series": series,
        "quote": quote,
        "published_date": published_date,
        "published_at": now_cn.isoformat(timespec="seconds"),
        "triangles": stats["triangles"],
        "vertices": stats["vertices"],
        "dimensions_mm": stats["dimensions_mm"],
        "stl_bytes": stats["stl_bytes"],
        "glb_bytes": stats["glb_bytes"],
        "files": {
            "stl": f"models/{folder}/model.stl",
            "glb": f"models/{folder}/model.glb",
            "preview": f"models/{folder}/preview.png",
        },
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Replace or append entry in docs/catalog.json
    models = [m for m in catalog.get("models", []) if m["slug"] != slug]
    models.append(meta)
    models.sort(key=lambda m: m["no"])
    catalog["totalSourceDogs"] = len(dex)
    catalog["updatedAt"] = now_cn.isoformat(timespec="seconds")
    catalog["models"] = models
    CATALOG_JSON.parent.mkdir(parents=True, exist_ok=True)
    CATALOG_JSON.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    README_PATH.write_text(render_readme(catalog), encoding="utf-8")

    # Run automated test suite before committing
    run_cmd([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"])

    result: dict[str, Any] = {
        "status": "generated",
        "folder": folder,
        "code": code,
        "slug": slug,
        "title": title,
        "triangles": stats["triangles"],
        "dimensions_mm": stats["dimensions_mm"],
        "viewer_url": f"{PAGES_URL}/#{folder}",
    }

    if no_push:
        return result

    # Stage, commit, push, and publish GitHub Release
    run_cmd(["git", "add", f"docs/models/{folder}", "docs/catalog.json", "README.md"])
    status_out = run_cmd(["git", "status", "--porcelain"])
    if status_out:
        run_cmd(["git", "commit", "-m", f"feat(models): publish {code} {title} ({slug}) 3D charm"])
    run_cmd(["git", "push", "origin", "main"])

    tag = f"day-{no:03d}-{slug}"
    stl_asset = f"{out_dir / 'model.stl'}#linedog-{folder}.stl"
    glb_asset = f"{out_dir / 'model.glb'}#linedog-{folder}.glb"
    notes = (
        f"## 🐶 {code} {title} (`{slug}`)\n\n"
        f"- **Series**: {series}\n"
        f"- **Quote**: {quote}\n"
        f"- **Mesh**: {stats['triangles']:,} triangles · "
        f"{' × '.join(f'{d:.1f}' for d in stats['dimensions_mm'])} mm (watertight binary STL + vertex-colored GLB)\n"
        f"- **Interactive 3D Viewer**: {PAGES_URL}/#{folder}\n\n"
        f"Download the `.stl` file below to 3D print directly, or `.glb` for 3D viewers."
    )

    # Create or update release idempotently
    try:
        release_url = run_cmd(
            [
                "gh",
                "release",
                "create",
                tag,
                stl_asset,
                glb_asset,
                "--repo",
                GITHUB_REPO,
                "--title",
                f"{code} {title} ({slug}) — Daily 3D Charm",
                "--notes",
                notes,
            ]
        )
    except RuntimeError as exc:
        if "already exists" in str(exc):
            release_url = f"https://github.com/{GITHUB_REPO}/releases/tag/{tag}"
        else:
            raise

    result["status"] = "published"
    result["release_tag"] = tag
    result["release_url"] = release_url
    result["repo_url"] = f"https://github.com/{GITHUB_REPO}"
    return result


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Publish the next daily Linedog 3D model to GitHub")
    parser.add_argument("--couple-dir", type=Path, default=DEFAULT_COUPLE_DIR)
    parser.add_argument("--slug", default=None, help="Optional specific dog slug to build")
    parser.add_argument("--dry-run", action="store_true", help="Generate into .tmp-dry-run without modifying catalog/git")
    parser.add_argument("--no-push", action="store_true", help="Update catalog/README locally without git push or release")
    args = parser.parse_args()

    res = publish_next(
        couple_dir=args.couple_dir,
        slug_override=args.slug,
        dry_run=args.dry_run,
        no_push=args.no_push,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
