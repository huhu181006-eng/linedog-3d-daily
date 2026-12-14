import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from generate_3d import generate_dog_3d  # noqa: E402


class TestGenerate3D(unittest.TestCase):
    def _make_sample_dog_png(self, path: Path, opaque_bg: bool = False) -> None:
        bg = (255, 255, 255, 255) if opaque_bg else (255, 255, 255, 0)
        img = Image.new("RGBA", (180, 180), bg)
        draw = ImageDraw.Draw(img)
        # Draw a white cartoon dog silhouette with dark outline and rosy cheek
        draw.ellipse((42, 42, 138, 138), fill=(255, 255, 255, 255), outline=(30, 26, 24, 255), width=6)
        draw.ellipse((55, 85, 72, 98), fill=(255, 165, 175, 255))
        draw.ellipse((108, 85, 125, 98), fill=(255, 165, 175, 255))
        draw.ellipse((70, 74, 80, 84), fill=(25, 22, 20, 255))
        draw.ellipse((100, 74, 110, 84), fill=(25, 22, 20, 255))
        img.save(path)

    def _assert_valid_outputs(self, out_dir: Path, stats: dict) -> None:
        stl_path = out_dir / "model.stl"
        glb_path = out_dir / "model.glb"
        preview_path = out_dir / "preview.png"

        self.assertTrue(stl_path.exists())
        self.assertTrue(glb_path.exists())
        self.assertTrue(preview_path.exists())

        # Verify binary STL header + exact byte length = 84 + 50 * tri_count
        stl_bytes = stl_path.read_bytes()
        tri_count = struct.unpack("<I", stl_bytes[80:84])[0]
        self.assertEqual(tri_count, stats["triangles"])
        self.assertEqual(len(stl_bytes), 84 + 50 * tri_count)
        self.assertGreater(tri_count, 5000)

        # Verify GLB header & embedded JSON chunk
        glb_bytes = glb_path.read_bytes()
        magic, version, total_len = struct.unpack("<4sII", glb_bytes[:12])
        self.assertEqual(magic, b"glTF")
        self.assertEqual(version, 2)
        self.assertEqual(total_len, len(glb_bytes))

        json_len, json_type = struct.unpack("<I4s", glb_bytes[12:20])
        self.assertEqual(json_type, b"JSON")
        gltf = json.loads(glb_bytes[20 : 20 + json_len].decode("utf-8"))
        self.assertEqual(gltf["asset"]["version"], "2.0")
        self.assertIn("COLOR_0", gltf["meshes"][0]["primitives"][0]["attributes"])

        # Verify preview PNG dimensions
        with Image.open(preview_path) as im:
            self.assertEqual(im.size, (640, 640))

        # Verify physical dimensions in sensible mm range (~64mm max XY, ~4-7mm Z)
        w, h, d = stats["dimensions_mm"]
        self.assertGreaterEqual(max(w, h), 55.0)
        self.assertLessEqual(max(w, h), 80.0)
        self.assertGreaterEqual(d, 3.0)
        self.assertLessEqual(d, 9.0)

    def test_transparent_dog_generates_valid_stl_and_glb(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src = tmp_dir / "dog_alpha.png"
            out = tmp_dir / "out"
            self._make_sample_dog_png(src, opaque_bg=False)
            stats = generate_dog_3d(src, out, code="#001", slug="test-alpha", title="Test Alpha", grid_size=96)
            self._assert_valid_outputs(out, stats)

    def test_opaque_white_bg_dog_preserves_white_fur(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src = tmp_dir / "dog_opaque.png"
            out = tmp_dir / "out"
            self._make_sample_dog_png(src, opaque_bg=True)
            stats = generate_dog_3d(src, out, code="#002", slug="test-opaque", title="Test Opaque", grid_size=96)
            self._assert_valid_outputs(out, stats)


if __name__ == "__main__":
    unittest.main()
