# 06 - Can AI Fake Blender Physics? Destruction vs Water

Companion to [Can AI Fake Blender Physics? Destruction vs Water](https://www.youtube.com/watch?v=dtHJQrwEoN4).

Two Blender simulations (a sphere through a 135-shard Bullet wall, 960x540; a Mantaflow FLIP liquid pour, 1280x720) pushed through open video models with the Blender camera-Z depth as control.

| Folder | Contents |
|---|---|
| `destruction/blender/` | `build.py` (rigid-body wall), `render.py`, `depth.py` (camera-Z depth pass) |
| `destruction/prompts/` | positive / negative prompts used for the wall |
| `destruction/workflows/` | Flux.2 reference still, Wan 2.2 VACE + Blender depth, Wan low-noise refiner 0.35, MiniMax H3 + depth, DLSS 4K versions of every take, `settings.json` |
| `liquid/workflows/` | Wan 2.2 VACE, MiniMax H3 + depth, DLSS 4K versions |

`*.verified.json` files are the run evidence (inputs, outputs, timings) for each graph and comparison edit.

**LTX 2.3 takes:** the LTX 2.3 graph is derived from Mickmumpitz's "AI-RENDERING" package, so it is not redistributed here. Get it from Mickmumpitz (https://www.youtube.com/@mickmumpitz). The `ltx23_depth_dlss4k` files are only our DLSS upscale of that output.

The liquid Blender scene builder and the batch runners are not in this release.

All graphs are ComfyUI exports from the actual runs on an RTX 5070 Ti 16 GB. Model weights, source scenes, input videos and reference images are not included; file names inside the graphs (LoadImage / LoadVideo) refer to your own inputs.
