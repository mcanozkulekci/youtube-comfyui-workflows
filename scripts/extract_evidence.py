#!/usr/bin/env python3
"""Extract archived ComfyUI API prompts and media facts; never submit a GPU job.

Requires ffprobe and Pillow. Source media is not distributed in this repository.
Usage: python scripts/extract_evidence.py /path/to/video01/media
"""
import argparse
import hashlib
import json
import subprocess
from fractions import Fraction
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REPLACEMENTS = {
    "mco_face.png": "identity_reference.png",
    "mco_sheet_wide_warm.png": "identity_sheet.png",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(graph):
    return json.dumps(graph, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("media", type=Path)
    args = parser.parse_args()
    records, inventory = [], {}
    for name in json.loads((ROOT / "data/selection.json").read_text()):
        path = args.media / name
        record = {"source_file": name, "sha256": digest(path.read_bytes())}
        if path.suffix == ".png":
            with Image.open(path) as im:
                tags = im.info
                record.update(kind="image", width=im.width, height=im.height)
        else:
            probe = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)
            ]))
            video = next(s for s in probe["streams"] if s["codec_type"] == "video")
            tags = probe["format"].get("tags", {})
            record.update(kind="video", width=video["width"], height=video["height"],
                          frames=int(video["nb_frames"]) if video.get("nb_frames", "").isdigit() else None,
                          fps=video["r_frame_rate"], duration_seconds=float(video["duration"]),
                          audio_stream=any(s["codec_type"] == "audio" for s in probe["streams"]))
        if "prompt" in tags:
            graph = json.loads(tags["prompt"])
            assert all(isinstance(v, dict) and "class_type" in v for v in graph.values())
            record["original_graph_sha256_canonical"] = digest(canonical(graph))
            changes = []
            models, inputs, controls, samplers = [], [], set(), []
            for node_id, node in graph.items():
                cls = node["class_type"]
                inventory.setdefault(cls, set()).add(name)
                for key, value in node.get("inputs", {}).items():
                    if key in {"api_key", "token", "password", "secret"} and value:
                        raise ValueError(f"Nonempty credential field in {name}: {node_id}.{key}")
                    if isinstance(value, str) and value in REPLACEMENTS:
                        node["inputs"][key] = REPLACEMENTS[value]
                        changes.append({"node": node_id, "field": key, "reason": "personal reference filename replaced"})
                    if isinstance(value, str) and value.endswith((".safetensors", ".gguf", ".pth", ".onnx", ".pt")):
                        models.append(value)
                if cls in {"LoadImage", "LoadVideo"}:
                    inputs.append({"node": node_id, "class_type": cls, "inputs": node["inputs"]})
                if cls in {"VideoDepthAnythingProcess", "DA3Inference", "DWPreprocessor"}:
                    controls.add(cls)
                if cls in {"KSampler", "KSamplerAdvanced", "RandomNoise", "BasicScheduler", "ManualSigmas", "KSamplerSelect"}:
                    samplers.append({"node": node_id, "class_type": cls, "inputs": node["inputs"]})
            target = "workflows/api/" + path.stem + ".api.json"
            (ROOT / target).write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n")
            record.update(workflow=target, exported_graph_sha256_canonical=digest(canonical(graph)),
                          export_changes=changes, node_count=len(graph), model_filenames=sorted(set(models)),
                          media_inputs=inputs, preprocessing_nodes_present=sorted(controls), samplers=samplers)
        records.append(record)
    (ROOT / "data/media_manifest.json").write_text(json.dumps(records, indent=2) + "\n")
    (ROOT / "data/node_inventory.json").write_text(json.dumps({k: sorted(v) for k, v in sorted(inventory.items())}, indent=2) + "\n")
    lines = ["# Archived workflow catalogue", "", "[Home](../README.md) · [Report](REPORT.md) · [Reproduction guide](REPRODUCIBILITY.md)", "",
             "Extracted from the source media used by the video assembler. These are API prompt graphs, not UI-layout exports. Filenames and graph membership do not prove that every branch executed. See the report's LTX audit.", "",
             "| Source / graph | Output dimensions | Frames / fps | Audio stream |", "|---|---|---|---|"]
    for r in records:
        if "workflow" not in r:
            continue
        frames = f"{r['frames']} / {float(Fraction(r['fps'])):g}" if r["kind"] == "video" else "Still"
        audio = ("Yes" if r["audio_stream"] else "No") if r["kind"] == "video" else "—"
        lines.append(f"| [{r['source_file']}](../{r['workflow']}) | {r['width']} × {r['height']} | {frames} | {audio} |")
    lines += ["", "An audio stream is a container fact, not a quality or synchronization score. Dimensions describe saved output; LTX includes latent upscaling.", "",
              "## Required inputs and model filenames", "", "The [manifest](../data/media_manifest.json) lists each graph's input slots, model filenames, sampler settings, hashes and export changes. The [node inventory](../data/node_inventory.json) lists all node classes, including dormant branches.", "",
              "Source clips, style images, identity references, model weights and complete run logs are not bundled. Two personal reference filenames are replaced with `identity_reference.png` and `identity_sheet.png`; those images are not included. No generation parameter or connection is intentionally changed.", ""]
    (ROOT / "docs/WORKFLOWS.md").write_text("\n".join(lines))
    print(f"Audited {len(records)} media files; exported {sum('workflow' in r for r in records)} API graphs.")


if __name__ == "__main__":
    main()
