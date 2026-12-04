# Claude + Blender + Free Local AI: Full Film Workflow

Companion to the Render Saga AI video of the same name (4 December 2026). The video shows how a 110-second crash film was made from a grey Blender previz on one RTX 5070 Ti with 16 GB.

## The split

| Part | Made with |
|---|---|
| Drive plan, animation, damage, cameras, grey previz | Claude (Fable 5.2), as Python stage scripts run in Blender through an MCP bridge |
| Cars | Blender Cycles (pass built by Claude Opus 5.5) |
| Smoke | Wan 2.2 VACE in ComfyUI, inside a mask rendered in Blender |
| People | MiniMax H3 in ComfyUI, from reference pictures |
| 4K | RTX Video Super Resolution x3 |

Rule of thumb from the project: if something must match the previous shot exactly (a car body, damage, the barrier), render it. If Blender would need days to make it look alive (smoke, dust, people), let a video model paint it, inside limits Blender sets (a mask, a reference render, a frame count).

## What is here

- [`scripts/`](scripts): the stage scripts Claude wrote for the grey previz, in run order. Paths are replaced by `<PROJECT>` and `<SOURCE_PACK>`.
- [`prompts.md`](prompts.md): the smoke prompt and refine settings, the H3 settings and the prompt phrases that fixed shots, Cycles and finishing settings.

| Script | What it does |
|---|---|
| `01_export_track.py` | Reads the track out of the Blender scene |
| `02_plan_drive.py` | Plans both cars outside Blender, in real units, and writes the drive plan |
| `03a_build_drive.py` | Builds the car animation from the plan |
| `03b_build_damage.py` | Crush shape keys and detached parts from the first rail contact on |
| `03c_build_cameras.py` | The four cameras |
| `03d_verify_scene.py` | Distance from every vertex of the car to the rail on every frame; reports the first contact frame |
| `04_render_clay.py` | Renders the grey previz with Workbench |
| `v3_rig.py` | The car rig baker the stages share |

## What is not here, and why

- The track and the two Porsche models. They are DoubleJump course assets, so the scene file and anything exported from it (the track geometry, the drive plan computed on it) cannot be shared. The scripts will not run without a scene of your own; read them for the method.
- Reference pictures of people, generated footage and the film itself.

## Numbers from the video

- Brief: silver 911 GT3 against a graphite GT3 R, four shots of 57, 65, 81 and 57 frames at 24 fps (260 frames, 10.8 s).
- Drive plan: the centre line already needs 1.4 g at the right-hander apex (radius 61 m at 105 km/h). Racing lines are built from a bounded second derivative of the sideways offset; free control points gave 3 to 5 g. The slide is designed; rigid-body physics starts at the first rail contact (frame 166).
- Grey previz: Workbench, 1280 x 720; the four shots render in 2.8 + 2.8 + 21.6 + 34.1 s.
- Twelve AI video workflows tried on the previz first: 48 runs, about 4.6 hours. They followed the camera, but none kept the cars stable through the crash.
- Final film, GPU time on one 16 GB card: people 4 h 10 min (34 MiniMax H3 runs), cars 65 min (Cycles), smoke 39 min (Wan 2.2 VACE), 4K upscale 59 min. About 7 hours. Single runs on one PC, not a benchmark.
