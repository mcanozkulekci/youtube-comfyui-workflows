# 04 - GPT-6 Astra on a Blender Previz (YDA Center)

Companion to [I Tested GPT-6 Astra on a Blender Previz](https://www.youtube.com/watch?v=1_QlHGX9PDA).

A Blender previz of the YDA Center (Ankara) with four cameras (aerial, crane, orbit, street). Each camera goes Blender previz -> Flux.2 style frame -> Wan 2.2 VACE + DA3 depth / MiniMax H3 + DA3 / LTX-2.5 + DA3 (2x latent upscale). GPT-6 Astra ran the job as the agent.

Note: some of our earlier text called the H3 model "HunyuanVideo 1.5". It is **MiniMax H3**; HunyuanVideo was not used.

| File | Camera | Model |
|---|---|---|
| `workflows/wan_vace_da3__yda_aerial_00001_.api.json` | aerial | Wan 2.2 VACE Fun A14B Q4 + Depth Anything 3 |
| `workflows/blender_h3__da3__yda_aerial_00002_.api.json` | aerial | MiniMax H3 FL2VA nvfp4 + Fun ControlNet + DA3, turbo 4-step LoRA |
| `workflows/blender_ltx25__flux_da3__yda_aerial_00001_.api.json` | aerial | LTX-2.5 22B distilled nvfp4 + IC-LoRA union ref0.5 + DA3, 2x latent upscaler |

These three were extracted from the metadata of the rendered clips. The crane, orbit and street graphs follow the same templates as [03](../03-free-models-vs-one-previz/README.md) (01, 03, 04, 05) with different inputs.

All graphs are ComfyUI exports from the actual runs on an RTX 5070 Ti 16 GB. Model weights, source scenes, input videos and reference images are not included; file names inside the graphs (LoadImage / LoadVideo) refer to your own inputs.
