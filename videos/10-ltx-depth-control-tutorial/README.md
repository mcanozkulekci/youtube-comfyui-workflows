# Blender Depth to Cinematic Video with LTX-2.5

Companion to [Blender Depth to Cinematic Video with LTX-2.5 | ComfyUI Tutorial](https://www.youtube.com/watch?v=EFw5H5F1aJY).

The video walks through one corridor shot: the camera, the doorway spacing and the walkers are animated in Blender, then LTX-2.5 generates a different look that follows them.

## The graph

The ComfyUI API graph is the one from video 02: [corridor_ltx25_union_depth_16+6steps_v5.api.json](../02-clay-to-cinema/workflows/corridor_ltx25_union_depth_16+6steps_v5.api.json).

Wiring: depth MP4 -> Union depth control, first-frame PNG -> image conditioning, sampler -> decode -> MP4.

## The two input files

| File | What it must be |
|---|---|
| `depth.mp4` | Camera depth of the whole shot, 16:9, constant 24 fps, at least 33 frames |
| `reference.png` | The first colour frame of the same shot (here: the opening Cycles frame), same dimensions as the depth video |

Both come from the same active camera, lens, frame range and crop. If the camera or the start frame changes, export both again. Two files can both be 16:9 and still fail the size check: a 1920x1080 depth clip needs a 1920x1080 still.

## Depth pass

- Grayscale camera depth: near surfaces light, far surfaces dark. Ours is rendered by replacing surfaces with an emission material; Blender's Z pass remapped in the compositor works too.
- Neon lights and atmosphere were hidden from the geometric pass.
- The fix shown in the video: with the far distance at 30 m the corridor went pale and the doorway layers were hard to separate. Near 0.8 m, far 16 m, gamma 2.4 made the change in depth readable. Choose the limits from your own scene and check the beginning, middle and end before exporting the sequence.

## Starter run

| Setting | Value |
|---|---|
| Frames | 33 at 24 fps (about 1.4 s) |
| Output size | 896 x 512 |
| Sampling steps | 16 + 6 |
| Seed | 7 |
| Time on a 16 GB RTX 5070 Ti | about two minutes in our sample starter test |

Use a fixed seed while you are still diagnosing the shot, record which depth file, reference frame, prompt and graph you ran, and change one variable per run. The five-second corridor in the video came from a separate showreel workflow at a larger output size.

## Review checklist

- Doorway position, amount of camera movement, number and placement of walkers. Watch once at speed, then step through the difficult moments.
- Seeds: we ran four on the corridor; one lost some red in the walls, another changed the foreground waistcoat to a light jacket. Seed 7 kept the costume and palette closest to the reference.
- Colour: our first pass pushed the corridor towards pink. We used the corresponding Cycles frames as a colour reference and smoothed the correction over time.
- Faces, wardrobe and head count where a face becomes large in the frame.

## Run it for you

The runner that validates the two files and runs the starter profile, with setup notes, is the paid [LTX Depth Control for Blender & ComfyUI](https://agensi.io/skills/ltx-depth-control-for-blender-comfyui) skill on Agensi. Everything on this page is enough to do it by hand.
