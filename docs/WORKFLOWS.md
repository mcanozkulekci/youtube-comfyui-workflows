# Archived workflow catalogue

[Home](../README.md) · [Report](REPORT.md) · [Reproduction guide](REPRODUCIBILITY.md)

Extracted from the source media used by the video assembler. These are API prompt graphs, not UI-layout exports. Filenames and graph membership do not prove that every branch executed. See the report's LTX audit.

| Source / graph | Output dimensions | Frames / fps | Audio stream |
|---|---|---|---|
| [blender_h3__da3__cafeman_00001_.mp4](../workflows/api/blender_h3__da3__cafeman_00001_.api.json) | 1344 × 768 | 73 / 24 | Yes |
| [blender_h3__da3__hahman_00001_.mp4](../workflows/api/blender_h3__da3__hahman_00001_.api.json) | 1344 × 768 | 73 / 24 | Yes |
| [blender_h3__da3__lion_00001_.mp4](../workflows/api/blender_h3__da3__lion_00001_.api.json) | 1344 × 768 | 73 / 24 | Yes |
| [blender_h3__da3__ue1_00001_.mp4](../workflows/api/blender_h3__da3__ue1_00001_.api.json) | 1344 × 576 | 39 / 24 | Yes |
| [blender_h3__da3__ue2c_00001_.mp4](../workflows/api/blender_h3__da3__ue2c_00001_.api.json) | 1344 × 576 | 39 / 24 | Yes |
| [blender_ltx25__flux__lion_00001_.mp4](../workflows/api/blender_ltx25__flux__lion_00001_.api.json) | 1920 × 1024 | 81 / 24 | Yes |
| [blender_ltx25__flux__porsche_00001_.mp4](../workflows/api/blender_ltx25__flux__porsche_00001_.api.json) | 1920 × 1024 | 81 / 24 | Yes |
| [blender_ltx25__flux_da3__cafeman_00001_.mp4](../workflows/api/blender_ltx25__flux_da3__cafeman_00001_.api.json) | 1920 × 1024 | 81 / 30 | Yes |
| [blender_ltx25__flux_da3__hahman_00001_.mp4](../workflows/api/blender_ltx25__flux_da3__hahman_00001_.api.json) | 1920 × 1024 | 81 / 30 | Yes |
| [extras__man1hc_dwpose_00001_.mp4](../workflows/api/extras__man1hc_dwpose_00001_.api.json) | 1820 × 1024 | 81 / 24 | No |
| [flux2__cafeman_sf_00001_.png](../workflows/api/flux2__cafeman_sf_00001_.api.json) | 1344 × 768 | Still | — |
| [flux2__hahman_sf_00001_.png](../workflows/api/flux2__hahman_sf_00001_.api.json) | 1344 × 768 | Still | — |
| [flux2__lion_sf_00001_.png](../workflows/api/flux2__lion_sf_00001_.api.json) | 1344 × 768 | Still | — |
| [flux2__porsche_sf_00001_.png](../workflows/api/flux2__porsche_sf_00001_.api.json) | 1344 × 768 | Still | — |
| [flux2__ue1_sf_00001_.png](../workflows/api/flux2__ue1_sf_00001_.api.json) | 1536 × 640 | Still | — |
| [flux2__ue3_sf_00001_.png](../workflows/api/flux2__ue3_sf_00001_.api.json) | 1536 × 640 | Still | — |
| [ltx25_cafe__cafe_ing25_seed7_00001_.mp4](../workflows/api/ltx25_cafe__cafe_ing25_seed7_00001_.api.json) | 1792 × 1024 | 121 / 24 | Yes |
| [wan_animate__cafeman_00001_.mp4](../workflows/api/wan_animate__cafeman_00001_.api.json) | 832 × 480 | 49 / 16 | No |
| [wan_animate__ue3_00001_.mp4](../workflows/api/wan_animate__ue3_00001_.api.json) | 832 × 352 | 41 / 16 | No |
| [wan_vace__car3d_00001_.mp4](../workflows/api/wan_vace__car3d_00001_.api.json) | 832 × 480 | 81 / 24 | No |
| [wan_vace__dragon_00001_.mp4](../workflows/api/wan_vace__dragon_00001_.api.json) | 832 × 480 | 81 / 24 | No |
| [wan_vace__lion_00001_.mp4](../workflows/api/wan_vace__lion_00001_.api.json) | 832 × 480 | 81 / 24 | No |
| [wan_vace__porsche_00001_.mp4](../workflows/api/wan_vace__porsche_00001_.api.json) | 832 × 480 | 81 / 24 | No |
| [wan_vace_both__cafeman_00001_.mp4](../workflows/api/wan_vace_both__cafeman_00001_.api.json) | 832 × 480 | 81 / 24 | No |
| [wan_vace_both__ue3_00001_.mp4](../workflows/api/wan_vace_both__ue3_00001_.api.json) | 832 × 352 | 41 / 24 | No |

An audio stream is a container fact, not a quality or synchronization score. Dimensions describe saved output; LTX includes latent upscaling.

## Required inputs and model filenames

The [manifest](../data/media_manifest.json) lists each graph's input slots, model filenames, sampler settings, hashes and export changes. The [node inventory](../data/node_inventory.json) lists all node classes, including dormant branches.

Source clips, style images, identity references, model weights and complete run logs are not bundled. Two personal reference filenames are replaced with `identity_reference.png` and `identity_sheet.png`; those images are not included. No generation parameter or connection is intentionally changed.
