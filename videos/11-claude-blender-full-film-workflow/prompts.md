# Prompts and settings

## Smoke: Wan 2.2 VACE-Fun A14B (Q4_K_M, low-noise model)

Prompt:

> Extremely thick, dense white tyre smoke and grey dust in live-action motorsport film footage under an overcast sky: huge billowing clouds rolling low over the race track, soft volumetric light, wispy turbulent edges, drifting slowly in the wind, realistic.

- Mask: rendered in Blender as soft transparent spheres, white where smoke may exist, the car cut out of it. 2 to 3 s per frame; as a volume the same mask cost about 60 s per frame.
- vid2vid refine: the guide video is the start latent, steps 11 to 20 of 20, euler / simple, cfg 3.5, shift 8, 832 x 352.
- An 81-frame chunk took 306 to 411 s. The first method (inpainting from scratch, 832 x 480, all 20 steps) took 1,001 s for 81 frames.

What did not work:

- A clean plate as the control video: the mask was repainted with no smoke. The control inside the mask must already contain a rough version of the effect.
- A flat smoke guide blended through a binary mask: a grey bubble with a hard round edge. Use the real puff density as the alpha.
- Inpainting dense smoke from scratch: the guide was ignored and a figure appeared in the cloud. Refine from the guide instead.

## People: MiniMax H3 (Singularity Ref2VA, pruned int8)

- No control video. References: face, outfit, and Cycles stills of the exact car and place (cars only, rendered from the angles the people shots needed).
- 1280 x 544, 124 frames, 8 steps. 34 runs took 224 to 892 s each, median 406 s.

Prompt phrases that fixed shots:

| Problem | Phrase that fixed it |
|---|---|
| A tight framing hid the face | `medium-wide from four metres, face clearly visible` |
| One location picture: an invented glass pit lane and a light grey car | a second location picture, plus `no pit lane, no glass buildings` and `dark graphite, almost black` |
| The impact described mid-shot was skipped | `the crash is happening from the very first frame`, plus concrete body motion |

H3 still inserts internal cuts for action prompts even when asked for one continuous shot; trim them. Its clips have a small motion step every 12 frames; the 24 to 30 fps interpolation re-interpolates exactly those frames.

## Cars: Blender Cycles

1280 x 720 (picture area 1280 x 536 in the final film), 30 fps, 192 samples, adaptive sampling 0.025, denoise. 2.6 to 5.8 s per frame; 869 frames in 65 min. Volume smoke in Cycles cost up to 176 s per frame and was dropped.

## Finish

- Colour match of the H3 shots to the Cycles shots: lightness only. A full colour transfer shifted the wardrobe.
- RTX Video Super Resolution x3, 720p to 4K: 3,801 frames in 59 min.
