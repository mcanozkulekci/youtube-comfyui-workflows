# 07 - Best Free ComfyUI Workflows for a 16GB GPU

Companion to [Best Free ComfyUI Workflows for a 16GB GPU](https://www.youtube.com/watch?v=AGAgX9pjZT8).

The three workflows in this video are **free Gumroad packs by The AI Brief**. They are not ours, so they are not copied here; please download them from the author:

1. Krea Multi-Scene + LTX Director (LTX 2.3)
2. MiniMax H3 RefMod Influencer Pipeline
3. Video Upscale: RTX Video Super Resolution vs SeedVR2

What we changed to run them on an RTX 5070 Ti 16 GB / 64 GB RAM, and what we measured:

| Pack | Our local setup | Measured |
|---|---|---|
| Krea + LTX Director | LTX Director with Q4 model + Gemma FP4 encoder; 768x448, 121 frames, 24 fps, 8 steps | 5 Krea stills (768x448, 12 steps) 77 s; LTX Director clip 93-109 s; ~15.9 GB VRAM peak |
| H3 RefMod | Pruned Singularity int8 + NVFP4 text encoder + Turbo LoRA, dual pass 3+3 steps, 512x288 -> 768x448, 124 frames | identity sheet from 5 stills 18 s; clip 60 s. The "Acc 8-step" LoRA is **not** compatible with the pruned model (adaLN shape error); use the Turbo pairing |
| RTX VSR vs SeedVR2 | 768x448 -> 1536x896, 121 frames; SeedVR2 3B FP8 | RTX ULTRA 30 s first run, 8.5 s warm |

Underlying nodes: Comfy-Org Nvidia RTX nodes, SeedVR2 (numz), Lightricks LTX, MiniMax H3.
