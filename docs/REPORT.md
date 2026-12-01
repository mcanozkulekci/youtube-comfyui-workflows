# From Blender Previz to Local AI Video: An Exploratory Case Study on a 16 GB GPU

**Render Saga AI · Technical report v1.0 · 13 September 2026**
Production period reported by the project: 6–11 September 2026.
[Watch the video](https://www.youtube.com/watch?v=aDSKkuRG1FI) · [Home](../README.md) · [Evidence audit](AUDIT.md)

## Abstract

This case study examines whether Blender previsualization and lit Unreal Engine footage can guide local generative video while retaining scene layout, object shape and human motion. The production compared Wan 2.2 VACE-Fun, MiniMax H3, LTX 2.5 and Wan 2.2 Animate on a reported NVIDIA RTX 5070 Ti with 16 GB VRAM. The examples span a carved stone lion, cars and generated 3D turntables, a cafe rebuilt from blocks into a mannequin scene, a corridor crowd, and a three-shot Unreal fight sequence. Observations favor different workflows for different inputs rather than a universal winner. A subsequent audit of source-media metadata exposes unequal resolutions, frame rates, depth preprocessors and conditioning paths, including bypassed first-frame conditioning in four LTX graphs. These confounds limit causal claims about the models. We release archived API graphs, an evidence manifest and a rerun protocol so readers can inspect the configurations and distinguish practical findings from unresolved hypotheses.

## 1. Research question

The production question was: **Which local workflow gives a usable shot from a deliberately authored previz, within the practical limits of a 16 GB card?**

Three kinds of fidelity matter separately:

1. **Scene fidelity:** camera framing, object placement, silhouette and recognizable set geometry.
2. **Performance fidelity:** subject count, pose, gesture and interaction with other objects.
3. **Appearance consistency:** materials, identity, lighting and detail across time.

A clip can look more photographic while becoming less faithful to the source. Good first-frame appearance also does not establish temporal consistency.

## 2. Study design and evidence

This was an iterative production exploration, not a preregistered benchmark. Prompts, controls and representations evolved in response to failures. The finished video contains selected and edited examples; its panels can loop clips, and the final edit uses a common delivery frame rate.

The retrospective audit used three sources:

- The local production script, assembler and published-video chapter list to identify what the video actually discusses and which media it uses.
- Embedded ComfyUI `prompt` metadata and media-stream specifications from the source files. The [manifest](../data/media_manifest.json) records hashes, graph paths, model filenames, inputs and sampler parameters.
- Topic-specific production notes and workflow documentation from the creator's own project notes. These contextual notes are secondary evidence when they conflict with the saved graphs.

The exported selection contains **33 source-media files and 25 embedded graphs**, including preprocessing and style-image graphs. These are neither 25 independent video trials nor the complete experiment population. The source media is retained locally and not included in this release; hashes provide identifiers, not independent access to the missing files.

The video reports **12 scenes, 74 successful runs and a 6-of-7 preference for Wan in the original scene set**. This release does not contain the full job ledger, failure denominator or independent ratings needed to recompute those totals. They are treated as historical production claims, not audited sample sizes or statistical results.

## 3. Workflow and configurations

### 3.1 Intended workflow

```mermaid
flowchart LR
    A[Blender previz or Unreal shot] --> B[Frame zero]
    B --> C[Flux.2 style image]
    A --> D[Depth: VDA or DA3]
    A --> E[DWPose when applicable]
    C --> F[Wan VACE-Fun]
    D --> F
    E --> F
    C --> G[H3 FL2VA]
    D --> G
    C --> H[Wan Animate]
    E --> H
    D --> I[LTX union control]
    C -. First-frame route bypassed in audited examples .-> I
```

This diagram distinguishes the intended common preparation from the actual model-specific conditioning. DWPose is not a universal input, and the original lion Wan/LTX examples use Video Depth Anything rather than DA3. The H3 examples use a style image as the first frame and a depth ControlNet. Wan Animate uses a reference image and body pose without depth. See the [audit](AUDIT.md) for the LTX branch analysis.

### 3.2 Hardware and execution context

The production identifies its inference hardware as an RTX 5070 Ti 16 GB. The graphs corroborate memory-oriented model formats: Q4_K_M GGUF for the Wan models and NVFP4 variants for the H3 and LTX transformers. The audit was performed on archived files; it did not monitor that GPU or rerun generation.

Exact historical driver versions, complete node commit hashes, CPU/RAM specifications, peak memory traces, cache state and model-weight hashes are not supplied per run. Therefore 16 GB is the reported tested card capacity, not a proven minimum or a guarantee for every installation. No hardware or system setting is changed by downloading this repository.

### 3.3 Representative saved outputs

| Example | Model route | Saved output | Frames / fps | Key graph settings |
|---|---|---|---|---|
| Lion | Wan VACE-Fun | 832 × 480 | 81 / 24 | Q4_K_M high/low experts, 20-step schedule split at step 10, CFG 3.5, shift 8; VDA depth + image reference |
| Lion | H3 FL2VA | 1344 × 768 | 73 / 24 | NVFP4, 4-step turbo, `res_multistep`, DA3 Fun ControlNet, first-frame image |
| Lion | LTX 2.5 | 1920 × 1024 | 81 / 24 | NVFP4 distilled model, 2.3 union-control adapter, VDA, two-stage latent upscale; first-frame bypass |
| Cafe mannequin | Wan Animate | 832 × 480 | 49 / 16 | Q4_K_M, 20 steps, Euler/simple, CFG 3.5, body-only DWPose + reference image |
| Cafe mannequin | LTX 2.5 | 1920 × 1024 | 81 / 30 | DA3 route, two-stage latent upscale; first-frame bypass |
| Unreal shot 3 | Wan VACE-Fun | 832 × 352 | 41 / 24 | Depth + pose control and reference image |
| Unreal shot 3 | Wan Animate | 832 × 352 | 41 / 16 | Body pose + reference image |

These are container and graph observations, not a normalized comparison. Saved LTX resolution includes latent upscaling. The same 41 frames last about 1.71 seconds at 24 fps and 2.56 seconds at 16 fps; therefore identical frame counts do not establish synchronized performance. The [full catalogue](WORKFLOWS.md) lists each output separately.

## 4. Observations by video section

The descriptions below report the creator's qualitative assessment in the video and corresponding production notes. They are not blinded ratings or newly computed image-quality metrics.

### 4.1 Stone lion — [01:28](https://www.youtube.com/watch?v=aDSKkuRG1FI&t=88s)

The subject is a rigid carved statue with irregular, organic-looking surface detail, not a moving animal. The reported Wan and H3 results retain the lion and cave composition more convincingly than the selected LTX result, whose rock surfaces become soft and clay-like. H3 is described as brighter.

The original narration attributes the LTX failure to the 2.3 control adapter used with a 2.5 model. The adapter mismatch is present in the graph, but causation is not established. First-frame conditioning is also bypassed, and other controls differ. A matched adapter-and-conditioning ablation is required before assigning the failure to one component.

### 4.2 Cars and generated 3D — [02:04](https://www.youtube.com/watch?v=aDSKkuRG1FI&t=124s)

The Porsche example tests rigid shape and camera movement. The reported preference is Wan for shape retention, while LTX gives an acceptable car result with less reliable small details. Hunyuan3D dragon and TRELLIS.2 car turntables extend the question to generated 3D assets. Wan outputs are presented as retaining their structure.

The assembled turntable panel shows the dragon input and Wan results; it does not display a complete model-by-scene matrix. The broader claim about LTX dragon deformation comes from production notes rather than a complete comparison in that panel. These examples do not establish that one model always preserves geometry or another always fails on organic shapes.

### 4.3 Cafe: blocks versus mannequin — [02:31](https://www.youtube.com/watch?v=aDSKkuRG1FI&t=151s)

Colored blocks were repeatedly interpreted as furniture or set elements. Rebuilding the foreground figure with a rigged mannequin produced a more legible body and usable pose extraction. The selected H3, LTX and Animate outputs are described as clean; the VACE result contains an additional pale bust behind the seated man.

A plausible mechanism is disagreement between the depth silhouette and the styled seated pose. The production notes also identify helper geometry as a source of unwanted figures. These are useful diagnostic hypotheses, but changing the scene representation also changed the controls and references. The report does not assign all improvement to the mannequin alone or derive a success probability from “first try.”

Wan Animate avoids the depth-conditioning conflict in this example, but that does not mean it guarantees identity, background or object-interaction fidelity. The separate LTX block-cafe example uses an Ingredients route and should not be collapsed into the four first-frame-bypass examples.

### 4.4 Corridor crowd — [03:15](https://www.youtube.com/watch?v=aDSKkuRG1FI&t=195s)

The HAH scene contains a group and a walker moving toward the camera. H3 is reported to preserve the crowd and mural more convincingly; the selected LTX output retains a plastic mannequin appearance. This is the crowd experiment in the video, not the later Red Corridor architectural presentation.

The walker occluding the lens is a previz issue that can propagate into generated output. The useful rule is to inspect the full source camera path for unwanted occlusion. The video's 1.5-metre suggestion is scene-specific advice, not a measured universal clearance rule. Readable mural text in one selected result is not a text-generation accuracy benchmark.

### 4.5 Unreal Engine fight — [03:40](https://www.youtube.com/watch?v=aDSKkuRG1FI&t=220s)

The lit source sequence is split at edits into three shots. Production notes prefer VACE depth+pose for framing and performance. H3 is reported to work better on brighter close shots and to merge two fighters in the dark wide shot across four variants. Animate is described as retaining both fighters and the kick in the selected example.

There is an important editorial limitation: the three-panel comparison uses VACE **shot 3**, H3 **shot 2**, and Animate **shot 3**. It is a collection of examples, not a same-shot three-model test. Four reported H3 failures on one setup suggest a repeatable problem in that setup; they do not prove a general failure on all dark wide shots.

Practical lessons are to split input at cuts, inspect frame zero and the final frame before writing prompts, and check whether small subjects remain separable in the control signal.

## 5. Timing and cost interpretation

| Route | Time presented in the video | Status in this release |
|---|---|---|
| Wan VACE | 19.0 min per clip | Narrated median; raw timing population not bundled |
| H3 | 2.2 min per clip; roughly 3 min in examples | Different summaries; not recomputed here |
| LTX 2.5 | 2.3 min per clip | Narrated median; includes a different output/upscale path |
| Wan Animate | 5.2 min per clip | Narrated median; workflow notes also give about 9 min for 49 frames |
| Wan, short Unreal shots | 6–7 min | Production-note estimate for a shorter configuration |

The report preserves the disagreement instead of manufacturing a harmonized speed ranking. Graph metadata records settings, not elapsed job time. Queue delay, model loading, preprocessing, cached nodes, frame count, precision and output resolution can all change the measured quantity. No confidence interval or speedup ratio is justified by the available timing summaries.

“Local” and “no credits” refer to the compared video inference workflow. They do not mean zero electricity, hardware or storage cost. The finished YouTube production also used cloud tools outside the compared workflow, for example for thumbnail work; the end-to-end publishing process was therefore not entirely local. No complete production-cost benchmark is supplied.

## 6. Limitations and next experiment

The principal limitations are selected examples, adaptive prompt tuning, missing trial denominators, no blind raters, no quantitative fidelity metrics, unequal control paths and temporal sampling, different quantization/upscaling configurations, and incomplete environment capture. Audio stream presence has been checked in the files, but audio realism and synchronization have not been scored.

A useful next experiment would freeze source frames and prompts, verify every conditioning branch, retain all trials across several seeds, and compare common timestamps. It should separately vary the LTX adapter and first-frame setting, and separately vary depth-only, pose-only and combined controls for the cafe failure. The [reproduction guide](REPRODUCIBILITY.md) gives a concrete recording protocol.

## 7. Conclusion

The project demonstrates a practical route from authored 3D footage to generated video on the reported 16 GB setup. Its most transferable lesson is to choose and inspect the representation: clear body geometry, useful control signals and compatible reference poses can matter as much as the chosen model. Wan VACE, H3, LTX and Animate remain useful candidates for different shots, but the available evidence supports configuration-specific observations rather than a universal model ranking. The archived graphs make both the useful results and the comparison's weaknesses inspectable.

## References and artifact availability

See [upstream references](REFERENCES.md), [archived graphs](WORKFLOWS.md), [claim corrections](AUDIT.md), and the [machine-readable manifest](../data/media_manifest.json). The report's own findings come from this project's media and notes; upstream papers describe their respective methods and do not validate this comparison.
