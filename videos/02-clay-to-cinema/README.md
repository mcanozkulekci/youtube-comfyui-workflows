# Video 02 - Free Blender to AI Workflow: Claude Opus 5.5 + ComfyUI LTX-2.5 in 39 Seconds

[Repository home](../../README.md)

Companion page for the Render Saga AI YouTube video *Free Blender to AI Workflow | Claude Opus 5.5 + ComfyUI LTX-2.5 in 39 Seconds*.

A 39-second showreel of three Blender shots. Every shot starts as a grey Workbench clay build-up (objects drop into place), wipes into the Cycles final, and two shots also go through an LTX-2.5 AI pass in ComfyUI. Recorded 2026-09-26 on one RTX 5070 Ti (16 GB).

![Thumbnail](previews/thumbnail.jpg)

## Free workflows in this release

| File | What it does |
|---|---|
| [corridor_ltx25_union_depth_16+6steps_v5.api.json](workflows/corridor_ltx25_union_depth_16+6steps_v5.api.json) | LTX-2.5 22B distilled + LTX-2.3 union-control IC-LoRA (ref0.5). Control = Blender camera-Z depth video, first frame = Cycles frame 1. 896x512 → built-in 2x latent stage to 1792x1024, 121 frames. Sigmas densified 8→16 (stage 1) and 3→6 (stage 2). Prompt routed to the local Gemma encoder. |
| [drift_ltx25_union_depth_16+6steps.api.json](workflows/drift_ltx25_union_depth_16+6steps.api.json) | Same graph for the BMW drift shot (depth range 2–70 m). |
| [dlss5_2x_cinematic_4k_upscale.api.json](workflows/dlss5_2x_cinematic_4k_upscale.api.json) | ComfyUI-DLSS5-Enhancer: 2x Performance, Cinematic 1.0, preset M, 1080p → 3840x2160, neural-rendering verification on. |
| [blender_camera_depth.py](scripts/blender_camera_depth.py) | Blender EEVEE pass: every surface becomes an emission of normalised camera-Z depth (near white, far black). Interiors need a tight range (corridor: 0.8–16 m, gamma 2.4); 0.8–30 m came out washed white. |
| [color_match.py](scripts/color_match.py) | Grade lock: per-frame Lab mean/std transfer from the matching Cycles frame onto the LTX output (strength 0.85, 5-frame smoothing). Fixes LTX drifting the deep red toward pink. |
| [ff_multi.py](scripts/ff_multi.py) | FaceFusion inswapper_128 per character, face picked by a reference frame, identity = a front render of that character's own 3D scan. |

API graphs load with ComfyUI's *Load (API)*. Point the video loader at your depth video, the image loader at your first frame, and replace `<your_folder>` with your own paths. Models are not included: LTX-2.5 22B distilled (nvfp4), LTX-2.3 union-control IC-LoRA, LTX-2.5 video VAE and latent spatial upscaler, Gemma 4 12B text encoder.

## Shots

### Red Corridor club

Seven scanned people (Sketchfab, CC BY) walk through the red corridor. One RenderPeople mocap walk is transferred to the other RenderPeople scans by copying world-space bone orientations (a plain local copy bent the arms because the scans have different rest poses). Subtle handheld camera noise. Cycles 256 spp, OptiX, OIDN, 1080p24, 120 frames, 49.6 min.

![Previz / Cycles / LTX-2.5 v5](previews/corridor_compare.jpg)

[Workflow](workflows/corridor_ltx25_union_depth_16+6steps_v5.api.json)

What it took to get the LTX pass right:

- First draft: red drifted to pink after one second, identities changed, extra shirtless men appeared. The "shirtless" man was the grey-t-shirt scan reading as skin under red light.
- Fix: the prompt names all seven people with hair and clothes in screen order; the negative bans *shirtless, extra people, pink colour cast*; the output grade is locked to the Cycles frames with `color_match.py`.
- Tried and rejected: the LTX-2.5 Ingredients IC-LoRA (1.3 / 1.0) with a Blender character sheet - frames went dark and murky and walkers became silhouettes, with both a grey and a red-lit sheet.
- Seed sweep 7 / 11 / 23 / 42 with identical settings: 11 lost the red walls, 42 turned the waistcoat into a white jacket; seed 7 kept.
- Face lock on the one walker facing camera (FaceFusion inswapper_128, weight 0.5, pixel boost 256); the others are back-to-camera or in profile.

### City drift

BMW M4 CSL drifting through a rain-soaked cyberpunk street. Tyre contacts are ray-cast to the road every frame (the first version floated), the path is checked against lamp posts and kerbs, city scaled x20 to match the car. Volumetric ground fog, 26k rain streaks, neon billboards, 4000 W headlights.

![Previz / Cycles / LTX-2.5](previews/drift_compare.jpg)

[Workflow](workflows/drift_ltx25_union_depth_16+6steps.api.json)

### Matrix pills

Red and blue pill product shot with falling code, Cycles, same clay build-up and wipe.

## Limits

- LTX passes are faithful to layout and motion; faces are prompt-level except the one face-locked walker.
- 4K is a DLSS upscale of the 1080p edit, not native 4K. The title cards were rendered natively at 4K because a full-film DLSS pass repainted the logos.
- Drift smoke in the film is keyframed volume puffs, not a fluid simulation.
- Visual review used sampled frames; audio levels were measured, not listened to.

## Credits

- "City" by golukumar (Sketchfab, Free Standard)
- "BMW M4csl" by Mpgs.studio3DModels (CC BY)
- Nathan, Sophia, Eric, Carla, Claudia by Renderpeople (CC BY)
- "Realistic woman walking (animated)" by Jungle Jim (CC BY)
- "Walk-japanese-man" by ddd / endonoriko (CC BY)
- Pipeline run with Claude Opus 5.5 (Claude Code).

3D models are not redistributed here.
