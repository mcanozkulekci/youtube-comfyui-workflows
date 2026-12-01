# Reproduction guide

[Home](../README.md) · [Report](REPORT.md) · [Workflow catalogue](WORKFLOWS.md)

## What can be reproduced from this release?

You can inspect the saved graphs, their prompts and settings, and their relationship to the output metadata. You can adapt the graphs to your own inputs. Exact visual reproduction is incomplete because source footage, style images, identity references, model-weight hashes, full environment versions and some custom-node code are not bundled. No fresh GPU run was performed for this documentation release.

| Artifact | Available here? |
|---|---|
| Archived API graphs and text prompts | Yes, 25 graphs |
| Output dimensions, frame rates and file hashes | Yes, 33 media records |
| Exact sampler settings and referenced model filenames | Yes, in graphs and manifest |
| Original media, Blender/Unreal scenes and identity images | No |
| Model weights and their hashes | No |
| Full ComfyUI/custom-node commit lock | No |
| Full trial ledger and timing logs | No |
| Local custom `RSFilmGrain` implementation | No |

## Using a graph with your own inputs

1. Read the [audit](AUDIT.md), then choose a graph in the [catalogue](WORKFLOWS.md). Preserve the archived file and make a separate working copy.
2. Use a ComfyUI build and node packages that expose its node classes. These JSONs are API prompt graphs, not fully laid-out UI workflow exports. Use a compatible API-graph importer or an API client; successful JSON parsing alone does not prove UI import or runtime compatibility.
3. Inspect the selected graph's `LoadVideo` and `LoadImage` nodes. The [manifest](../data/media_manifest.json) lists them by node ID. Put your files in the installation's input directory and select/update their names. `identity_reference.png` and `identity_sheet.png` are placeholders for your own permitted reference images.
4. Install the appropriate model files and nodes using their upstream documentation. The exact filenames referenced by each archived graph are in the manifest; they are historical identifiers, not promises that every current package offers the same filename or behavior.
5. Inspect the source shot at the beginning, middle and end. Split at cuts. Match the style image's subject count, pose and framing to the source. Check depth and pose previews before sampling.
6. Keep original fps and length explicit. Resize, pad, trim or resample deliberately for the selected model, and record those operations. Do not turn a 30-fps input into a 16-fps result by merely changing the output tag and call it synchronized.
7. For H3, resolve `RSFilmGrain` before queuing. If you replace it with a direct decode-to-video connection, record the change as an adaptation, not an exact replay. For LTX, inspect all optional branches and the first-frame bypass; changing the bypass is a new experiment.
8. Validate required classes and inputs against the running server's object information before queueing. First test a short clip at a configuration that fits your machine. This repository does not download models, launch services or submit generation jobs automatically.

## Dependency map

The [node inventory](../data/node_inventory.json) is authoritative for class names present in these graphs, including unused branches. Package names below are starting points from the source workflow documentation, not a complete version lock.

| Component | Starting point / qualification |
|---|---|
| Core video, model loaders and native model-specific nodes | [ComfyUI](https://github.com/Comfy-Org/ComfyUI) |
| GGUF Wan loaders | [ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF) |
| DWPose and auxiliary preprocessors | [comfyui_controlnet_aux](https://github.com/Fannovel16/comfyui_controlnet_aux) |
| Utility / resizing nodes | [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes), plus version-dependent core classes |
| LTX integration | [ComfyUI-LTXVideo](https://github.com/Lightricks/ComfyUI-LTXVideo), plus core classes |
| Video Depth Anything | [ComfyUI-Video-Depth-Anything](https://github.com/yuvraj108c/ComfyUI-Video-Depth-Anything) |
| DA3 | Match `LoadDA3Model`, `DA3Inference` and `DA3Render` in the selected installation |
| `RSFilmGrain` and any unresolved utility/API nodes | Not fully packaged here; inspect the graph and resolve explicitly |

## Controlled rerun protocol

For a follow-up comparison, freeze each source clip and style image and record hashes. Use the same intended time interval and camera path for each model, while documenting any model-specific resampling. Compare frames at common source timestamps rather than equal frame indices or looped editorial panels.

Use several preregistered seeds per configuration and retain all completed outputs, failures and timeouts. A shared numeric seed does not give different model architectures equivalent noise, but it provides a reproducible seed policy within each route. Record setup time, queue wait, loading, preprocessing, sampling, upscaling and total elapsed time separately. Distinguish cold-start and warm-cache runs.

Have multiple blinded raters score layout, shape, subject count, pose, temporal artifacts and perceived realism separately. Do not substitute a single beauty score for source fidelity. Publish the rating rubric and per-trial records before deriving rankings or success percentages.

For LTX, vary first-frame conditioning on/off and the adapter in separate experiments. For the cafe, vary depth source, reference-pose agreement and depth/pose/combined controls separately. Label unavailable model/control combinations rather than inventing equivalence.

## Evidence extraction and checks

The exporter takes the original production media directory as its only positional argument. It uses the fixed [selection](../data/selection.json) derived from filenames in the video assembler, and does not copy media into the repository.

```sh
python -m pip install Pillow
# Install ffprobe through your preferred FFmpeg distribution.
python scripts/extract_evidence.py /path/to/video01/media
python scripts/check_release.py
git diff --check
```

Extraction rewrites the manifest, node inventory, catalogue and API exports. Run it in a clean working copy so changes are reviewable. Validation checks file integrity and graph references; it does not execute ComfyUI or establish image quality.
