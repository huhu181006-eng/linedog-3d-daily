#!/usr/bin/env python3
"""
Convert a 2D Linedog check-in GIF/PNG into a watertight 3D-printable relief charm:
  - model.stl   : Binary STL (mm scale, flat back z=0, puffed 2.5D relief + raised ink lines + keychain loop)
  - model.glb   : Colored glTF 2.0 binary with smooth vertex normals & sRGB->linear vertex colors
  - preview.png : High-contrast studio preview card (2D artwork + shaded 3D height render)
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def extract_best_frame(image_path: Path) -> Image.Image:
    """Pick the most expressive / largest foreground frame from a GIF (or single image)."""
    im = Image.open(image_path)
    n_frames = getattr(im, "n_frames", 1)
    if n_frames <= 1:
        return im.convert("RGBA")

    # Sample up to 8 evenly spaced frames and pick the one with rich foreground coverage
    sample_indices = sorted(set(int(round(i * (n_frames - 1) / min(7, n_frames - 1))) for i in range(min(8, n_frames))))
    best_frame = None
    best_score = -1.0

    for idx in sample_indices:
        im.seek(idx)
        rgba = im.convert("RGBA")
        arr = np.asarray(rgba)
        alpha = arr[:, :, 3]
        if int(alpha[0, 0]) < 15:
            fg_ratio = float((alpha > 80).mean())
        else:
            # Estimate non-white/non-corner area
            corner = arr[0, 0, :3].astype(np.int16)
            diff = np.abs(arr[:, :, :3].astype(np.int16) - corner).max(axis=2)
            fg_ratio = float((diff > 28).mean())
        # Slightly prefer middle frames if coverage is tied
        mid_bonus = 1.0 - abs(idx / max(1, n_frames - 1) - 0.45) * 0.08
        score = fg_ratio * mid_bonus
        if score > best_score:
            best_score = score
            best_frame = rgba.copy()

    return best_frame if best_frame is not None else im.convert("RGBA")


def build_foreground_mask(rgba: np.ndarray) -> np.ndarray:
    """Return boolean mask of the dog foreground, handling both transparent and opaque-background GIFs."""
    h, w, _ = rgba.shape
    alpha = rgba[:, :, 3]

    corner_alphas = [int(alpha[0, 0]), int(alpha[0, w - 1]), int(alpha[h - 1, 0]), int(alpha[h - 1, w - 1])]
    if min(corner_alphas) < 20:
        return alpha > 80

    # Opaque background: BFS flood-fill from image borders matching corner color
    rgb = rgba[:, :, :3].astype(np.int16)
    corner_rgb = np.median(
        np.array([rgb[0, 0], rgb[0, w - 1], rgb[h - 1, 0], rgb[h - 1, w - 1]]),
        axis=0,
    )
    bg = np.zeros((h, w), dtype=bool)
    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    def try_seed(y: int, x: int) -> None:
        if not visited[y, x] and np.max(np.abs(rgb[y, x] - corner_rgb)) <= 36:
            visited[y, x] = True
            bg[y, x] = True
            q.append((y, x))

    for x in range(w):
        try_seed(0, x)
        try_seed(h - 1, x)
    for y in range(h):
        try_seed(y, 0)
        try_seed(y, w - 1)

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx]:
                if np.max(np.abs(rgb[ny, nx] - corner_rgb)) <= 36:
                    visited[ny, nx] = True
                    bg[ny, nx] = True
                    q.append((ny, nx))

    return ~bg


def keep_largest_and_near_components(mask: np.ndarray, min_ratio: float = 0.015) -> np.ndarray:
    """Remove tiny stray dust pixels while keeping secondary hearts/stars near the dog."""
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    components: list[list[tuple[int, int]]] = []
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not visited[y, x]:
                comp: list[tuple[int, int]] = []
                q = deque([(y, x)])
                visited[y, x] = True
                while q:
                    cy, cx = q.popleft()
                    comp.append((cy, cx))
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                            visited[ny, nx] = True
                            q.append((ny, nx))
                components.append(comp)
    if not components:
        return mask
    largest = max(len(c) for c in components)
    min_pixels = max(12, int(largest * min_ratio))
    out = np.zeros_like(mask)
    for comp in components:
        if len(comp) >= min_pixels:
            ys, xs = zip(*comp)
            out[ys, xs] = True
    return out


def blur_array(arr: np.ndarray, radius: float) -> np.ndarray:
    """Smooth a float32 2D array via Pillow GaussianBlur."""
    if radius <= 0:
        return arr.astype(np.float32)
    mn = float(arr.min())
    mx = float(arr.max())
    if mx - mn < 1e-8:
        return arr.astype(np.float32)
    norm = np.clip((arr - mn) / (mx - mn) * 255.0, 0, 255).astype(np.uint8)
    img = Image.fromarray(norm, mode="L").filter(ImageFilter.GaussianBlur(radius=radius))
    return (np.asarray(img, dtype=np.float32) / 255.0) * (mx - mn) + mn


def chamfer_distance_inside(mask: np.ndarray) -> np.ndarray:
    """Fast 2-pass Chamfer (3-4) Euclidean distance transform inside a boolean mask."""
    h, w = mask.shape
    inf = 1e6
    dist = np.where(mask, inf, 0.0).astype(np.float32)
    # Forward pass
    for y in range(h):
        row = dist[y]
        prev = dist[y - 1] if y > 0 else None
        for x in range(w):
            v = row[x]
            if v == 0.0:
                continue
            if x > 0 and row[x - 1] + 1.0 < v:
                v = row[x - 1] + 1.0
            if prev is not None:
                if prev[x] + 1.0 < v:
                    v = prev[x] + 1.0
                if x > 0 and prev[x - 1] + 1.4142 < v:
                    v = prev[x - 1] + 1.4142
                if x + 1 < w and prev[x + 1] + 1.4142 < v:
                    v = prev[x + 1] + 1.4142
            row[x] = v
    # Backward pass
    for y in range(h - 1, -1, -1):
        row = dist[y]
        nxt = dist[y + 1] if y + 1 < h else None
        for x in range(w - 1, -1, -1):
            v = row[x]
            if v == 0.0:
                continue
            if x + 1 < w and row[x + 1] + 1.0 < v:
                v = row[x + 1] + 1.0
            if nxt is not None:
                if nxt[x] + 1.0 < v:
                    v = nxt[x] + 1.0
                if x + 1 < w and nxt[x + 1] + 1.4142 < v:
                    v = nxt[x + 1] + 1.4142
                if x > 0 and nxt[x - 1] + 1.4142 < v:
                    v = nxt[x - 1] + 1.4142
            row[x] = v
    return dist


def dilate_mask_circle(mask: np.ndarray, radius_px: int) -> np.ndarray:
    """Smooth circular dilation using Pillow MaxFilter + Gaussian rounding."""
    if radius_px <= 0:
        return mask.copy()
    img = Image.fromarray((mask.astype(np.uint8) * 255), mode="L")
    img = img.filter(ImageFilter.GaussianBlur(radius=radius_px * 0.72))
    # Any pixel within ~radius_px of foreground gets elevated above threshold
    arr = np.asarray(img, dtype=np.float32)
    return arr >= 18.0


def build_height_and_color_fields(
    image_path: Path,
    grid_size: int = 152,
    target_mm: float = 64.0,
    add_keychain_loop: bool = True,
) -> dict[str, Any]:
    """Generate clean base mask, sculptural heightmap (mm), and RGB vertex color grid."""
    frame = extract_best_frame(image_path)
    raw = np.asarray(frame)
    raw_fg = keep_largest_and_near_components(build_foreground_mask(raw))

    # Tight-crop around foreground so every dog fills the 64mm charm consistently
    ys, xs = np.where(raw_fg)
    if len(ys) == 0:
        raise ValueError(f"No foreground pixels detected in {image_path}")

    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    cropped = frame.crop((x0, y0, x1, y1))

    # Place inside square canvas with safe margin for base rim + top keychain loop
    margin_top = 20 if add_keychain_loop else 12
    margin_side = 12
    margin_bottom = 12
    avail_w = grid_size - 2 * margin_side
    avail_h = grid_size - margin_top - margin_bottom
    scale = min(avail_w / cropped.width, avail_h / cropped.height)
    new_w = max(16, int(round(cropped.width * scale)))
    new_h = max(16, int(round(cropped.height * scale)))
    resized = cropped.resize((new_w, new_h), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (grid_size, grid_size), (255, 255, 255, 0))
    paste_x = (grid_size - new_w) // 2
    paste_y = margin_top + (avail_h - new_h) // 2
    canvas.paste(resized, (paste_x, paste_y))

    rgba = np.asarray(canvas)
    fg = keep_largest_and_near_components(build_foreground_mask(rgba))

    # Rounded charm backing silhouette around the dog
    base_mask = dilate_mask_circle(fg, radius_px=7)

    # Ensure everything connects into one solid printable piece (bridge floating hearts if any)
    # by dilating slightly more when multiple disconnected regions exist
    base_ys, base_xs = np.where(base_mask)
    top_y = int(base_ys.min())
    center_x = int(round(float(base_xs[base_ys <= top_y + 10].mean())))

    loop_ring = np.zeros_like(base_mask)
    loop_hole = np.zeros_like(base_mask)
    if add_keychain_loop:
        yy, xx = np.ogrid[:grid_size, :grid_size]
        loop_cy = max(9, top_y - 3)
        loop_cx = int(np.clip(center_x, 14, grid_size - 15))
        dist2 = (yy - loop_cy) ** 2 + (xx - loop_cx) ** 2
        loop_ring = dist2 <= 8.5 ** 2
        loop_hole = dist2 <= 4.0 ** 2
        # Add short neck bridging loop to top of silhouette
        neck = (np.abs(xx - loop_cx) <= 5) & (yy >= loop_cy) & (yy <= min(grid_size - 1, top_y + 5))
        base_mask = (base_mask | loop_ring | neck) & (~loop_hole)

    # Keep only the single main connected component so STL is 1 solid printable piece
    base_mask = keep_largest_and_near_components(base_mask, min_ratio=0.5)
    fg = fg & base_mask

    # Compute sculptural 2.5D relief heightmap (in mm)
    base_h = 2.0  # mm flat backing plate
    dist_fg = chamfer_distance_inside(fg)
    max_d = max(1.0, float(dist_fg.max()))
    norm_d = np.clip(dist_fg / max_d, 0.0, 1.0)

    # Smooth domed pillow curvature (chubby plush feel): sqrt-like easing
    pillow = np.power(norm_d, 0.58) * 3.4
    pillow = blur_array(pillow, radius=1.6) * fg.astype(np.float32)

    # Detect iconic dark cartoon outlines & rosy/colored accents
    rgb_f = rgba[:, :, :3].astype(np.float32) / 255.0
    luma = 0.299 * rgb_f[:, :, 0] + 0.587 * rgb_f[:, :, 1] + 0.114 * rgb_f[:, :, 2]
    sat = rgb_f.max(axis=2) - rgb_f.min(axis=2)

    ink_strength = np.clip((0.48 - luma) / 0.35, 0.0, 1.0) * fg.astype(np.float32)
    ink_ridge = blur_array(ink_strength, radius=0.65) * 0.85

    accent_lift = np.clip((sat - 0.16) / 0.4, 0.0, 1.0) * fg.astype(np.float32) * 0.28

    height_mm = np.zeros((grid_size, grid_size), dtype=np.float32)
    height_mm[base_mask] = base_h
    height_mm[fg] = base_h + 0.45 + pillow[fg] + ink_ridge[fg] + accent_lift[fg]

    # Subtle bevel along base edge
    dist_base = chamfer_distance_inside(base_mask)
    edge_bevel = np.clip(dist_base / 2.2, 0.55, 1.0)
    rim_only = base_mask & (~fg)
    height_mm[rim_only] = base_h * edge_bevel[rim_only]

    # Vertex/cell RGB color map (warm ivory on backing rim, crisp artwork color on dog)
    ivory = np.array([0.985, 0.955, 0.905], dtype=np.float32)
    color_rgb = np.broadcast_to(ivory, (grid_size, grid_size, 3)).copy()
    # Blend foreground colors cleanly with white under-layer where alpha is semi-transparent
    alpha_f = (rgba[:, :, 3:4].astype(np.float32) / 255.0)
    blended_fg = rgb_f * alpha_f + ivory * (1.0 - alpha_f)
    color_rgb[fg] = np.clip(blended_fg[fg], 0.0, 1.0)

    active_ys, active_xs = np.where(base_mask)
    span_px = max(int(active_xs.max() - active_xs.min() + 1), int(active_ys.max() - active_ys.min() + 1))
    mm_per_px = target_mm / max(1, span_px)

    return {
        "base_mask": base_mask,
        "fg_mask": fg,
        "height_mm": height_mm,
        "color_rgb": color_rgb,
        "canvas_rgba": rgba,
        "mm_per_px": mm_per_px,
    }


def build_watertight_mesh(
    base_mask: np.ndarray,
    height_mm: np.ndarray,
    color_rgb: np.ndarray,
    mm_per_px: float,
) -> dict[str, np.ndarray]:
    """
    Build a watertight indexed mesh (top relief + flat bottom z=0 + vertical perimeter walls).
    Coordinates are centered in X/Y (Y up in GLB or Z up in STL; we keep Z-up for STL and
    export rotated/standard orientation in GLB).
    """
    h, w = base_mask.shape
    ys, xs = np.where(base_mask)
    cx = (xs.min() + xs.max() + 1) * 0.5
    cy = (ys.min() + ys.max() + 1) * 0.5

    # Compute corner-grid vertex heights (H+1, W+1) by averaging adjacent active cells
    h_sum = np.zeros((h + 1, w + 1), dtype=np.float32)
    h_cnt = np.zeros((h + 1, w + 1), dtype=np.float32)
    c_sum = np.zeros((h + 1, w + 1, 3), dtype=np.float32)

    m_f = base_mask.astype(np.float32)
    h_m = height_mm * m_f
    c_m = color_rgb * m_f[:, :, None]

    for dy in (0, 1):
        for dx in (0, 1):
            h_sum[dy : dy + h, dx : dx + w] += h_m
            h_cnt[dy : dy + h, dx : dx + w] += m_f
            c_sum[dy : dy + h, dx : dx + w] += c_m

    valid_v = h_cnt > 0
    z_top = np.zeros((h + 1, w + 1), dtype=np.float32)
    z_top[valid_v] = h_sum[valid_v] / h_cnt[valid_v]
    v_col = np.zeros((h + 1, w + 1, 3), dtype=np.float32)
    v_col[valid_v] = c_sum[valid_v] / h_cnt[valid_v, None]

    # Map valid grid corners to compact top-vertex and bottom-vertex indices
    top_idx = np.full((h + 1, w + 1), -1, dtype=np.int32)
    vy, vx = np.where(valid_v)
    n_grid_v = len(vy)
    top_idx[vy, vx] = np.arange(n_grid_v, dtype=np.int32)
    bot_idx = np.where(top_idx >= 0, top_idx + n_grid_v, -1)

    # World coordinates in mm: +X right, +Y up (flip image row y), +Z thickness
    wx = (vx.astype(np.float32) - cx) * mm_per_px
    wy = (cy - vy.astype(np.float32)) * mm_per_px
    wz_top = z_top[vy, vx]
    wz_bot = np.zeros_like(wz_top)

    top_pos = np.stack([wx, wy, wz_top], axis=1)
    bot_pos = np.stack([wx, wy, wz_bot], axis=1)
    positions = np.concatenate([top_pos, bot_pos], axis=0).astype(np.float32)

    ivory = np.array([0.96, 0.93, 0.88], dtype=np.float32)
    top_colors = v_col[vy, vx]
    bot_colors = np.broadcast_to(ivory, (n_grid_v, 3)).copy()
    colors = np.concatenate([top_colors, bot_colors], axis=0).astype(np.float32)

    # Top & Bottom triangles for every active cell (y, x)
    # Image y increases downward -> world wy decreases -> corners:
    # tl=(y,x), tr=(y,x+1), bl=(y+1,x), br=(y+1,x+1)
    # Outward +Z normal requires CCW in world XY: (tl -> bl -> br) and (tl -> br -> tr)
    tl_t = top_idx[ys, xs]
    tr_t = top_idx[ys, xs + 1]
    bl_t = top_idx[ys + 1, xs]
    br_t = top_idx[ys + 1, xs + 1]

    top_tris_1 = np.stack([tl_t, bl_t, br_t], axis=1)
    top_tris_2 = np.stack([tl_t, br_t, tr_t], axis=1)

    # Outward -Z normal (reversed winding)
    tl_b = bot_idx[ys, xs]
    tr_b = bot_idx[ys, xs + 1]
    bl_b = bot_idx[ys + 1, xs]
    br_b = bot_idx[ys + 1, xs + 1]

    bot_tris_1 = np.stack([tl_b, br_b, bl_b], axis=1)
    bot_tris_2 = np.stack([tl_b, tr_b, br_b], axis=1)

    tri_chunks = [top_tris_1, top_tris_2, bot_tris_1, bot_tris_2]

    # Perimeter vertical side walls wherever an active cell borders an inactive cell
    padded = np.pad(base_mask, 1, mode="constant", constant_values=False)

    def add_walls(mask_edge: np.ndarray, a_top: np.ndarray, b_top: np.ndarray, a_bot: np.ndarray, b_bot: np.ndarray) -> None:
        if not np.any(mask_edge):
            return
        at, bt, ab, bb = a_top[mask_edge], b_top[mask_edge], a_bot[mask_edge], b_bot[mask_edge]
        tri_chunks.append(np.stack([at, bt, bb], axis=1))
        tri_chunks.append(np.stack([at, bb, ab], axis=1))

    # Top neighbor empty (north, normal +Y): edge goes tr -> tl on top
    north_edge = base_mask & (~padded[0:h, 1 : w + 1])
    add_walls(
        north_edge,
        top_idx[0:h, 1 : w + 1],
        top_idx[0:h, 0:w],
        bot_idx[0:h, 1 : w + 1],
        bot_idx[0:h, 0:w],
    )
    # Bottom neighbor empty (south, normal -Y): edge goes bl -> br on top
    south_edge = base_mask & (~padded[2 : h + 2, 1 : w + 1])
    add_walls(
        south_edge,
        top_idx[1 : h + 1, 0:w],
        top_idx[1 : h + 1, 1 : w + 1],
        bot_idx[1 : h + 1, 0:w],
        bot_idx[1 : h + 1, 1 : w + 1],
    )
    # Left neighbor empty (west, normal -X): edge goes tl -> bl on top
    west_edge = base_mask & (~padded[1 : h + 1, 0:w])
    add_walls(
        west_edge,
        top_idx[0:h, 0:w],
        top_idx[1 : h + 1, 0:w],
        bot_idx[0:h, 0:w],
        bot_idx[1 : h + 1, 0:w],
    )
    # Right neighbor empty (east, normal +X): edge goes br -> tr on top
    east_edge = base_mask & (~padded[1 : h + 1, 2 : w + 2])
    add_walls(
        east_edge,
        top_idx[1 : h + 1, 1 : w + 1],
        top_idx[0:h, 1 : w + 1],
        bot_idx[1 : h + 1, 1 : w + 1],
        bot_idx[0:h, 1 : w + 1],
    )

    indices = np.concatenate(tri_chunks, axis=0).astype(np.uint32)

    # Compute smooth per-vertex normals
    p0 = positions[indices[:, 0]]
    p1 = positions[indices[:, 1]]
    p2 = positions[indices[:, 2]]
    face_normals = np.cross(p1 - p0, p2 - p0)

    v_normals = np.zeros_like(positions, dtype=np.float32)
    np.add.at(v_normals, indices[:, 0], face_normals)
    np.add.at(v_normals, indices[:, 1], face_normals)
    np.add.at(v_normals, indices[:, 2], face_normals)
    norms = np.linalg.norm(v_normals, axis=1, keepdims=True)
    v_normals = np.where(norms > 1e-8, v_normals / np.maximum(norms, 1e-8), np.array([0.0, 0.0, 1.0], dtype=np.float32))

    # Unit face normals for binary STL
    fn_len = np.linalg.norm(face_normals, axis=1, keepdims=True)
    unit_fn = np.where(fn_len > 1e-8, face_normals / np.maximum(fn_len, 1e-8), np.array([0.0, 0.0, 1.0], dtype=np.float32))

    return {
        "positions": positions,
        "normals": v_normals.astype(np.float32),
        "colors": colors,
        "indices": indices,
        "face_normals": unit_fn.astype(np.float32),
    }


def write_binary_stl(mesh: dict[str, np.ndarray], out_path: Path, label: str = "Linedog 3D Daily") -> None:
    """Write standard little-endian binary STL in millimeter units."""
    pos = mesh["positions"]
    idx = mesh["indices"]
    fn = mesh["face_normals"]
    n_tris = len(idx)

    header = f"{label} - Watertight 3D Relief Charm (mm)".encode("ascii", errors="ignore")[:80].ljust(80, b"\x00")
    stl_dtype = np.dtype(
        [
            ("normal", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ]
    )
    records = np.zeros(n_tris, dtype=stl_dtype)
    records["normal"] = fn
    records["v0"] = pos[idx[:, 0]]
    records["v1"] = pos[idx[:, 1]]
    records["v2"] = pos[idx[:, 2]]
    records["attr"] = 0

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(header)
        f.write(struct.pack("<I", n_tris))
        records.tofile(f)


def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, np.power((c + 0.055) / 1.055, 2.4)).astype(np.float32)


def write_glb(mesh: dict[str, np.ndarray], out_path: Path, name: str = "LinedogCharm") -> None:
    """Write a valid glTF 2.0 binary (.glb) with POSITION, NORMAL, and linear RGB COLOR_0."""
    # Scale to meters for glTF standard (~0.064m) and keep upright facing +Z so Three.js OrbitControls looks straight at the charm
    pos = (mesh["positions"] * 0.001).astype(np.float32)
    pos[:, 2] -= float(pos[:, 2].mean())
    normals = mesh["normals"].astype(np.float32)
    colors_lin = srgb_to_linear(np.clip(mesh["colors"], 0.0, 1.0))
    indices = mesh["indices"].reshape(-1).astype(np.uint32)

    buf_pos = pos.tobytes()
    buf_nrm = normals.tobytes()
    buf_col = colors_lin.tobytes()
    buf_idx = indices.tobytes()

    def pad4(b: bytes, pad_byte: bytes = b"\x00") -> bytes:
        rem = len(b) % 4
        return b if rem == 0 else b + pad_byte * (4 - rem)

    off_pos = 0
    off_nrm = off_pos + len(buf_pos)
    off_col = off_nrm + len(buf_nrm)
    off_idx = off_col + len(buf_col)
    bin_blob = pad4(buf_pos + buf_nrm + buf_col + buf_idx, b"\x00")

    pos_min = pos.min(axis=0).tolist()
    pos_max = pos.max(axis=0).tolist()

    gltf = {
        "asset": {"version": "2.0", "generator": "linedog-3d-daily"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "materials": [
            {
                "name": "CharmClay",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                    "metallicFactor": 0.04,
                    "roughnessFactor": 0.45,
                },
            }
        ],
        "meshes": [
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ],
            }
        ],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": off_pos, "byteLength": len(buf_pos), "target": 34962},
            {"buffer": 0, "byteOffset": off_nrm, "byteLength": len(buf_nrm), "target": 34962},
            {"buffer": 0, "byteOffset": off_col, "byteLength": len(buf_col), "target": 34962},
            {"buffer": 0, "byteOffset": off_idx, "byteLength": len(buf_idx), "target": 34963},
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": len(pos),
                "type": "VEC3",
                "min": pos_min,
                "max": pos_max,
            },
            {
                "bufferView": 1,
                "componentType": 5126,
                "count": len(normals),
                "type": "VEC3",
            },
            {
                "bufferView": 2,
                "componentType": 5126,
                "count": len(colors_lin),
                "type": "VEC3",
            },
            {
                "bufferView": 3,
                "componentType": 5125,
                "count": len(indices),
                "type": "SCALAR",
            },
        ],
    }

    json_bytes = pad4(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total_len))
        f.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
        f.write(json_bytes)
        f.write(struct.pack("<I4s", len(bin_blob), b"BIN\x00"))
        f.write(bin_blob)


def render_preview_png(
    fields: dict[str, Any],
    out_path: Path,
    title: str = "",
    code: str = "",
) -> None:
    """Render a crisp 640x640 studio preview image with soft lighting on the 3D relief."""
    base_mask = fields["base_mask"]
    height_mm = fields["height_mm"]
    color_rgb = fields["color_rgb"]

    # Compute surface gradient normals for studio Phong shading
    gy, gx = np.gradient(height_mm)
    scale_grad = 1.0 / max(fields["mm_per_px"], 0.1)
    nx = -gx * scale_grad
    ny = gy * scale_grad
    nz = np.ones_like(nx)
    n_len = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx, ny, nz = nx / n_len, ny / n_len, nz / n_len

    # Key light (top-left) + warm rim fill
    l1 = np.array([-0.42, 0.52, 0.74], dtype=np.float32)
    l1 /= np.linalg.norm(l1)
    l2 = np.array([0.48, -0.35, 0.80], dtype=np.float32)
    l2 /= np.linalg.norm(l2)

    diff1 = np.clip(nx * l1[0] + ny * l1[1] + nz * l1[2], 0.0, 1.0)
    diff2 = np.clip(nx * l2[0] + ny * l2[1] + nz * l2[2], 0.0, 1.0)

    # Half-vector specular for glossy 3D charm sheen
    h1 = l1 + np.array([0.0, 0.0, 1.0], dtype=np.float32)
    h1 /= np.linalg.norm(h1)
    spec = np.power(np.clip(nx * h1[0] + ny * h1[1] + nz * h1[2], 0.0, 1.0), 26.0) * 0.24

    shade = 0.42 + 0.56 * diff1 + 0.16 * diff2
    shaded = np.clip(color_rgb * shade[:, :, None] + spec[:, :, None], 0.0, 1.0)

    # Compose onto soft pastel studio background with drop shadow
    h, w = base_mask.shape
    bg = np.zeros((h, w, 3), dtype=np.float32)
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    bg[:, :, 0] = 0.99 - 0.03 * yy
    bg[:, :, 1] = 0.96 - 0.04 * yy
    bg[:, :, 2] = 0.92 - 0.05 * yy

    shadow_src = np.roll(np.roll(base_mask.astype(np.float32), 4, axis=0), 3, axis=1)
    shadow = blur_array(shadow_src, radius=3.5) * 0.22
    bg = np.clip(bg * (1.0 - shadow[:, :, None]), 0.0, 1.0)

    comp = np.where(base_mask[:, :, None], shaded, bg)
    img = Image.fromarray((np.clip(comp, 0.0, 1.0) * 255).astype(np.uint8), mode="RGB")
    img = img.resize((640, 640), Image.Resampling.LANCZOS)

    draw = ImageDraw.Draw(img)
    badge = f"3D RELIEF CHARM  {code}".strip()
    if badge:
        draw.rounded_rectangle([(20, 20), (260, 56)], radius=14, fill=(45, 36, 30))
        draw.text((34, 31), badge, fill=(255, 248, 238))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)


def generate_dog_3d(
    image_path: Path,
    out_dir: Path,
    code: str = "#001",
    slug: str = "linedog",
    title: str = "Linedog",
    grid_size: int = 152,
    target_mm: float = 64.0,
) -> dict[str, Any]:
    """Full 2D -> 3D pipeline producing model.stl, model.glb, preview.png, and mesh stats."""
    fields = build_height_and_color_fields(image_path, grid_size=grid_size, target_mm=target_mm)
    mesh = build_watertight_mesh(
        fields["base_mask"],
        fields["height_mm"],
        fields["color_rgb"],
        fields["mm_per_px"],
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    stl_path = out_dir / "model.stl"
    glb_path = out_dir / "model.glb"
    preview_path = out_dir / "preview.png"

    write_binary_stl(mesh, stl_path, label=f"Linedog {code} {slug}")
    write_glb(mesh, glb_path, name=f"Linedog_{slug}")
    render_preview_png(fields, preview_path, title=title, code=code)

    pos = mesh["positions"]
    dims = (pos.max(axis=0) - pos.min(axis=0)).tolist()

    return {
        "stl_path": str(stl_path),
        "glb_path": str(glb_path),
        "preview_path": str(preview_path),
        "triangles": int(len(mesh["indices"])),
        "vertices": int(len(pos)),
        "dimensions_mm": [round(float(d), 2) for d in dims],
        "stl_bytes": stl_path.stat().st_size,
        "glb_bytes": glb_path.stat().st_size,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Convert a 2D linedog image into 3D STL + colored GLB")
    parser.add_argument("--input", required=True, type=Path, help="Input 2D GIF/PNG path")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory")
    parser.add_argument("--code", default="#001")
    parser.add_argument("--slug", default="linedog")
    parser.add_argument("--title", default="Linedog")
    parser.add_argument("--grid-size", type=int, default=152)
    parser.add_argument("--target-mm", type=float, default=64.0)
    args = parser.parse_args()

    stats = generate_dog_3d(
        image_path=args.input,
        out_dir=args.out_dir,
        code=args.code,
        slug=args.slug,
        title=args.title,
        grid_size=args.grid_size,
        target_mm=args.target_mm,
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
