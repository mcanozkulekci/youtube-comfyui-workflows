# References

[Home](../README.md) · [Report](REPORT.md)

## This experiment

- [Render Saga AI video](https://www.youtube.com/watch?v=aDSKkuRG1FI): the published visual narrative. Chapter timings in this repository follow the final video package, not the earlier script's estimated timings.
- [Media manifest](../data/media_manifest.json): locally audited source containers and embedded prompt graphs, with SHA-256 identifiers.

## Upstream projects

These links identify the methods and implementations used by the project. They are not independent support for this report's subjective model ranking. Upstream code and model packaging can change; links checked 13 September 2026.

1. [Wan2.2 — official repository](https://github.com/Wan-Video/Wan2.2). Includes the Wan2.2 Animate release. The specific archived route here uses a Q4_K_M quantization.
2. [VACE — official repository](https://github.com/ali-vilab/VACE) and [VideoX-Fun](https://github.com/aigc-apps/VideoX-Fun). The video uses Wan2.2 **VACE-Fun** high/low experts; do not conflate those files with the original Wan2.1 VACE release.
3. [LTX-2 — official repository](https://github.com/Lightricks/LTX-2). The archived model filenames identify LTX 2.5 and the separate 2.3 union-control adapter.
4. [MiniMax H3 — official project portal](https://design.minimax.io/h3). The audited graph names and nodes identify the FL2VA + Fun ControlNet route used here.
5. [FLUX.2 — official inference repository](https://github.com/black-forest-labs/flux2). Used in the style-image stage.
6. [Depth Anything 3 — official repository](https://github.com/ByteDance-Seed/Depth-Anything-3) and [Video Depth Anything — official repository](https://github.com/DepthAnything/Video-Depth-Anything). Both preprocessing families appear in the archived selection.
7. [DWPose — official repository](https://github.com/IDEA-Research/DWPose). Body-pose preprocessing for the selected human-motion routes.
8. [ComfyUI](https://github.com/Comfy-Org/ComfyUI), especially the [LTX node implementation](https://github.com/Comfy-Org/ComfyUI/blob/master/comfy_extras/nodes_lt.py), used to interpret the archived bypass wiring. Current implementation inspection is not a substitute for the missing historical version lock.

## Attribution and rights

Report author: **Render Saga AI**. Upstream models, software, nodes and third-party assets retain their respective terms. This repository does not relicense those works or distribute model weights. It includes no general assertion that every referenced model permits every commercial use; consult the relevant upstream terms for the files you use.
