# From Blender Previz to Local AI Video

**A technical companion to [I Tested 4 Local AI Video Models on a 16GB GPU](https://www.youtube.com/watch?v=aDSKkuRG1FI), by Render Saga AI.**

Can a simple 3D render carry camera, layout and performance into a generated shot? This repository documents the stone lion, cars and generated 3D turntables, cafe, corridor crowd, and Unreal Engine fight examples in the video.

**[Read the technical report →](docs/REPORT.md)**

## Free here, done for you on Agensi

Everything the videos show is free in this repository: the ComfyUI graphs, the prompts, the settings and short notes on how each piece was made.

The part that does the work for you (a runner that checks your inputs and runs the graph, setup and troubleshooting guides, pinned versions, method guides that the videos do not cover) is sold separately on Agensi:

- [LTX Depth Control for Blender & ComfyUI](https://agensi.io/skills/ltx-depth-control-for-blender-comfyui)
- [Render Saga AI Cinematic VFX Bundle](https://www.agensi.io/bundles/render-saga-ai-cinematic-vfx-bundle)

Purchased 3D assets, film or game footage and reference photos of people are never stored here. Third-party workflow packs are linked at their source instead of copied; the one exception is video 12, which includes MDMZ's H3 Character Swap graph with full credit and links to his original.

## Videos in this repository

| # | Video | Companion |
|---|---|---|
| 01 | [LTX vs H3 vs Wan vs FLUX: Same Blender Scene](https://www.youtube.com/watch?v=aDSKkuRG1FI) | This page and [docs/](docs/REPORT.md) |
| 02 | [Opus 5.5 + Blender + LTX: Previz to Real in 39s](https://www.youtube.com/watch?v=RCG5I24rzl4) | [videos/02-clay-to-cinema](videos/02-clay-to-cinema/README.md) - free LTX-2.5 / DLSS graphs, depth, grade-lock and face-lock scripts |
| 03 | [Free AI Video Models vs One Blender Previz](https://www.youtube.com/watch?v=suKOZ8xGrII) | [videos/03-free-models-vs-one-previz](videos/03-free-models-vs-one-previz/README.md) - reusable Flux.2 / Wan VACE / LTX-2.5 / H3 / Wan Animate templates |
| 04 | [I Tested GPT-6 Astra on a Blender Previz](https://www.youtube.com/watch?v=1_QlHGX9PDA) | [videos/04-gpt6-astra-blender-previz](videos/04-gpt6-astra-blender-previz/README.md) - YDA Center aerial graphs (Wan / H3 / LTX + DA3) |
| 05 | [I Ran 21 Tests to Make Blender Look Real With AI](https://www.youtube.com/watch?v=dYUACwGpMgA) | [videos/05-21-tests-blender-look-real](videos/05-21-tests-blender-look-real/README.md) - Red Corridor and lit-vs-grey graphs |
| 06 | [Can AI Fake Blender Physics? Destruction vs Water](https://www.youtube.com/watch?v=dtHJQrwEoN4) | [videos/06-blender-physics-vs-ai](videos/06-blender-physics-vs-ai/README.md) - destruction wall + liquid graphs, Blender scripts, prompts |
| 07 | [Best Free ComfyUI Workflows for a 16GB GPU](https://www.youtube.com/watch?v=AGAgX9pjZT8) | [videos/07-free-comfyui-workflows-16gb](videos/07-free-comfyui-workflows-16gb/README.md) - credits and our 16 GB settings |
| 08 | [Blender Porsche to Photoreal Ad With Free AI](https://www.youtube.com/watch?v=FDzgmJDYEGc) | [videos/08-blender-porsche-night-ad](videos/08-blender-porsche-night-ad/README.md) - H3 Ref2VA inserts, RIFE, DLSS 4K, prompts, Blender car rig |
| 09 | [I Turned a Blender Cafe Into a Real Shot With MiniMax H3](https://www.youtube.com/watch?v=xqRHKUBqsD8) | [videos/09-blender-cafe-minimax-h3](videos/09-blender-cafe-minimax-h3/README.md) - credits and our Motion Context settings |
| 10 | [Blender Depth to Cinematic Video with LTX-2.5](https://www.youtube.com/watch?v=EFw5H5F1aJY) | [videos/10-ltx-depth-control-tutorial](videos/10-ltx-depth-control-tutorial/README.md) - the two input files, the depth-range fix, starter settings, review checklist |
| 11 | [Claude + Blender + Free Local AI: Full Film Workflow](https://www.youtube.com/watch?v=8F9heez6xMQ) | [videos/11-claude-blender-full-film-workflow](videos/11-claude-blender-full-film-workflow/README.md) - the stage scripts Claude wrote, the ComfyUI graphs (Wan VACE smoke, H3 people, RTX VSR 4K), prompts, settings and GPU times |
| 12 | [I Put Myself in the Avengers: Doomsday Trailer](https://www.youtube.com/watch?v=U85xhNotCe8) | [videos/12-avengers-doomsday-recast](videos/12-avengers-doomsday-recast/README.md) - MDMZ's H3 Character Swap graph (credited), our speech/silent-shot rules and the fixes for lightning cuts and shot ends |

| Start here | What you get |
|---|---|
| [Technical report](docs/REPORT.md) | Research question, method, observations, timing caveats and conclusions |
| [Corrections and evidence audit](docs/AUDIT.md) | Where the archived graphs differ from the simplified video narration |
| [Workflow catalogue](docs/WORKFLOWS.md) | 25 API graphs extracted from the actual production media |
| [Reproduction guide](docs/REPRODUCIBILITY.md) | Required inputs, dependencies, known blockers and a controlled rerun protocol |
| [Evidence manifest](data/media_manifest.json) | 33 source-media records, output specifications, hashes and graph parameters |
| [References](docs/REFERENCES.md) | Upstream projects |

## What this release establishes

The video is an exploratory production case study on a reported RTX 5070 Ti 16 GB setup. It is not a matched, statistically controlled benchmark. The release audits the archived graphs and media; it does not claim a fresh GPU rerun.

The strongest practical observation is that previz representation and conditioning agreement matter: human-shaped mannequins were easier to interpret than blocks, and mismatched depth and reference poses were associated with extra figures. Model preferences depend on the shot and the tested configuration.

**Read the audit before interpreting the LTX comparison.** Four archived LTX graphs route a boolean through `ComfyNotNode` to bypass both first-frame conditioning nodes. The comparison therefore does not isolate model quality under equal style-frame conditioning. Clip resolution, duration, frame rate and preprocessing also differ.

## Scope

Only the subjects discussed in video 01 are included in the root report; later videos live in their own folders under `videos/`. The corridor here is the HAH crowd/mannequin experiment. Later architectural presentation films, FastH3 experiments, character recasting and enhancement trials are outside this release.

The download contains documentation and API graphs. Model weights, source scenes, source videos, identity images and full run logs are not bundled. The public video remains the visual companion. See [reproduction status](docs/REPRODUCIBILITY.md) before attempting a run.

## Citation

> Render Saga AI. *From Blender Previz to Local AI Video: An Exploratory Case Study on a 16 GB GPU*. Technical report, version 1.0, 13 September 2026. This repository; cite the commit you used.

This is a project technical report, not a peer-reviewed publication. [How to contribute evidence](CONTRIBUTING.md).
