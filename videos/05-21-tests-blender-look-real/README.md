# 05 - 21 Tests to Make Blender Look Real With AI

Companion to [I Ran 21 Tests to Make Blender Look Real With AI](https://www.youtube.com/watch?v=dYUACwGpMgA).

| Segment | Where |
|---|---|
| Red Corridor, four cameras (lit Blender + Flux.2 frame -> Wan / H3 / LTX) | `workflows/red_corridor/` (API + UI pairs) |
| Lit vs grey input, YDA and corridor cameras | `workflows/lit_vs_gray/` (`gray1_<scene>_<camera>_<model>`) |
| Unreal fight (ue1-ue3) and crowd block vs mannequin | repository root [workflows/api](../../workflows/api) (`*__ue1/ue2c/ue3`, `*__hahman`) |
| SCAIL-2 character replacement, RIFE vs native, DLSS | see credits below |

**SCAIL-2 / character swap:** these runs were built on the free Prompt Mastery pack from "I Made an AI Character Sit With Me and Have a Conversation" (SCAIL-2 Replacement + Flux 2 Klein character swap). Get the original from Prompt Mastery: https://www.youtube.com/@PromptMastery (links in that video's description). Those runs used personal source footage, so our adapted graphs are not published.

All graphs are ComfyUI exports from the actual runs on an RTX 5070 Ti 16 GB. Model weights, source scenes, input videos and reference images are not included; file names inside the graphs (LoadImage / LoadVideo) refer to your own inputs.

Other credits: Wan 2.2 / VACE, MiniMax H3, Lightricks LTX, Black Forest Labs Flux.2, Depth Anything 3, Blueforcer ComfyUI-DLSS5-Enhancer, Fannovel16 ComfyUI-Frame-Interpolation, 4x-UltraSharp (Kim2091).
