# 08 - Blender Porsche to Photoreal Ad With Free AI

Companion to [Blender Porsche to Photoreal Ad With Free AI](https://www.youtube.com/watch?v=FDzgmJDYEGc).

A 60 s night spot in Poznan's Old Market Square: Blender EEVEE car and drift, MiniMax H3 driver inserts, RIFE 24->30 fps, DLSS 2x Cinematic to 4K.

| Folder | Contents |
|---|---|
| `workflows/h3_driver_inserts/` | MiniMax H3 Ref2VA graphs (API + UI) for the four driver shots: 1024x576, 124 frames, 8 steps, five reference images (two face refs, outfit, car, location), no control video |
| `workflows/rife_24_to_30/` | RIFE 4.9 frame interpolation per shot |
| `workflows/dlss_4k/` | final DLSS5 2x upscale to 3840x2160 (+ run evidence) |
| `prompts/` | the H3 prompt for each insert |
| `scripts/` | `insert_h3.py` (builds and queues the H3 graphs), `rife30.py`, `dlss_final.py`, Blender: `car_rig.py`, `motion_poz2.py` (kinematic drift), `build_poz_film3.py` |

H3 recipe: Singularity Ref2VA pruned v1.3 int8 + turbo v4 step600 EMA + MiniMax H3 People LoRA. This mirrors the "God Tier" setting of Prompt Mastery's free **Best MiniMax H3 Realistic Skin Workflow** (https://www.youtube.com/@PromptMastery); credit to Prompt Mastery, drbaph (EMA-600), fal (People LoRA) and T8mars (H3 T8 sampler).

Paths in the scripts are placeholders (`<HOME>`, `<COMFY_OUTPUT>`). The car model and textures (third-party) and the reference images are not included.

All graphs are ComfyUI exports from the actual runs on an RTX 5070 Ti 16 GB. Model weights, source scenes, input videos and reference images are not included; file names inside the graphs (LoadImage / LoadVideo) refer to your own inputs.
