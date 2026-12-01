# Corrections and evidence audit

[Home](../README.md) · [Technical report](REPORT.md) · [Graphs](WORKFLOWS.md)

This page preserves the distinction between the video's concise narration, historical production notes, and what the saved artifacts establish. Graph checks are static; the original execution trace and historical node implementation hashes are not bundled.

| Simplified claim | Artifact-level finding | Interpretation |
|---|---|---|
| Every model gets the same controls and Flux frame | Control routes differ; four LTX first-frame routes have bypass enabled by a boolean chain | This is not an equal-conditioning model comparison |
| DA3 is used everywhere | The exported lion and Porsche Wan/LTX examples contain VDA; later mannequin graphs contain DA3 | Identify the preprocessor per graph |
| The clips all cover about 80 frames | Source outputs include 39, 41, 49, 73, 81 and 121 frames, at 16, 24 or 30 fps | Compare source timing, not only the delivery edit |
| H3 is Ref2VA | Selected H3 graphs load `MiniMax_H3_FL2VA_pruned_nvfp4.safetensors` and use `MiniMaxH3ImageToVideo` with Fun ControlNet | Describe these runs as the FL2VA first-frame + depth route |
| LTX distortion is caused by the 2.3/2.5 mismatch | The mismatch exists, but first-frame bypass and other settings are confounds | Causal explanation remains a hypothesis |
| VACE versus H3 versus Animate, Unreal comparison | Assembler selects UE3 VACE, UE2 H3, UE3 Animate | The montage is not a same-shot test |
| Twelve scenes and 74 successful runs | No complete trial ledger in this release | Do not convert the totals into a measured success rate |
| No cloud, no credits | Describes local video-model inference; narration and thumbnail used hosted services | Do not extend it to all production stages |

## LTX first-frame branch

The following source outputs share this configuration:

- [Lion](../workflows/api/blender_ltx25__flux__lion_00001_.api.json)
- [Porsche](../workflows/api/blender_ltx25__flux__porsche_00001_.api.json)
- [Cafe mannequin](../workflows/api/blender_ltx25__flux_da3__cafeman_00001_.api.json)
- [Corridor mannequin](../workflows/api/blender_ltx25__flux_da3__hahman_00001_.api.json)

In each graph:

1. `5014:5506` is a `PrimitiveBoolean` with value `false`.
2. `5014:5019` is `ComfyNotNode`, consuming that value.
3. Both `9002:3159` and `5517:4970` are `LTXVImgToVideoInplace` nodes whose `bypass` input is connected to the negated value.
4. The text path's `5014:5556` switch is also `false`, choosing the supplied text rather than the image-assisted prompt branch.

Under the standard boolean-node semantics, both image-conditioning bypass inputs evaluate to true. The current upstream [`LTXVImgToVideoInplace` implementation](https://github.com/Comfy-Org/ComfyUI/blob/master/comfy_extras/nodes_lt.py) returns the latent without applying image conditioning when bypass is true. A loaded style image or a filename containing `flux` therefore does not demonstrate active style-frame conditioning. This is a static inference about the saved graph, not a replay of the historical execution. Exact installed node revisions remain missing.

Do not silently repair these archived graphs: they are evidence of the original configuration. A future rerun should save a new graph, state the changed boolean, and compare both variants with the same input, seed and environment. The separate [block-cafe Ingredients graph](../workflows/api/ltx25_cafe__cafe_ing25_seed7_00001_.api.json) has additional identity guidance and must be analyzed separately.

## Other configuration details worth preserving

- H3 graphs include `RSFilmGrain` after video decode, with intensity 0.05. Their delivered texture is not purely the model's raw decode. This release does not include that custom node's implementation.
- LTX graphs include optional `GemmaAPITextEncode` nodes with empty API keys. Their presence does not prove an external request occurred; the archived switch settings select the local path. These optional branches are retained for fidelity and should be inspected before any rerun.
- Wan Animate's cafe graph requests body keypoints and disables hand/face detection. It trims 49 source frames and outputs at 16 fps; the cafe input container is 30 fps. This does not preserve source speed automatically.
- The Wan dragon graph names `TT_hy20mv_dragon.mp4`, whereas the edit's displayed dragon source is a separately named 72-frame turntable. Without matching the underlying input files, do not claim frame-for-frame identity between the displayed source and the graph's driving clip.

## Export integrity

The [manifest](../data/media_manifest.json) records each source file's SHA-256 and canonical JSON hashes before and after export. Only personal identity-reference filenames are normalized to generic placeholders. Prompts, graph connections and generation settings are otherwise retained. The full media bytes, private references and internal memory documents are not uploaded.

An embedded graph records configuration associated with a file. It is not an execution log, a model-weight checksum, proof of a node branch executing, or a runtime measurement.
