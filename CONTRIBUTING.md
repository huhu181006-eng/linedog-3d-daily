# Contributing to Linedog 3D Daily

Contributions to the 2D-to-3D mesh sculpting pipeline (`scripts/generate_3d.py`) and the interactive Three.js gallery (`docs/index.html`) are welcome!

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Please ensure all unit tests pass (STL binary format, watertight bounds, GLB glTF 2.0 header/JSON validity) before opening a pull request.
