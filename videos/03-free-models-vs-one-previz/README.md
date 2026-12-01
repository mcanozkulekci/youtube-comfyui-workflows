# 03 - Free AI Video Models vs One Blender Previz

Companion to [Free AI Video Models vs One Blender Previz](https://www.youtube.com/watch?v=suKOZ8xGrII).

One grey Blender previz, several open video models. The per-scene graphs that produced the clips in the grids are already in the repository root ([workflows/api](../../workflows/api), documented in [docs/WORKFLOWS.md](../../docs/WORKFLOWS.md)). This folder adds the clean, reusable templates of the same pipeline.

| File | What it does |
|---|---|
| `workflows/01_flux2_style_frame.json` | Flux.2 style frame from a Blender render (the look reference) |
| `workflows/02_wan22_vace_depth_pose.json` | Wan 2.2 VACE driven by depth + pose from the previz |
| `workflows/03_wan22_vace_depth_only.json` | Wan 2.2 VACE driven by depth only |
| `workflows/04_ltx25_union_control_flux_frame.json` | LTX-2.5 IC-LoRA union control + Flux.2 frame |
| `workflows/05_minimax_h3_fun_controlnet_flux_frame.json` | MiniMax H3 + Fun ControlNet (depth) + Flux.2 frame |
| `workflows/06_wan22_animate_character_pose.json` | Wan 2.2 Animate, character pose transfer |
| `workflows/07_wan22_lownoise_refiner_v2v.json` | Wan 2.2 low-noise refiner (video to video) |
| `workflows/08_ltx25_deblur_pass.json` | LTX-2.5 deblur / detail pass |
| `workflows/ui_LTX25_v004_union_control_ingredients.json` | UI version of the LTX-2.5 union-control graph (Turkish notes inside) |

All graphs are ComfyUI exports from the actual runs on an RTX 5070 Ti 16 GB. Model weights, source scenes, input videos and reference images are not included; file names inside the graphs (LoadImage / LoadVideo) refer to your own inputs.

`api_key` fields in the LTX graphs are intentionally empty. The old September pipeline (SDXL style frame + LTX-2 19B) and the generated-3D turntables (TRELLIS.2, Hunyuan3D) are not included.

Credits: Lightricks LTX-2.5 IC-LoRA union-control template, Wan 2.2 / VACE, MiniMax H3, Black Forest Labs Flux.2, Depth Anything 3, Kijai KJNodes.
