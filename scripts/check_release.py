#!/usr/bin/env python3
"""Offline release checks. Does not call ComfyUI or validate GPU execution."""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
errors = []
records = json.loads((ROOT / "data/media_manifest.json").read_text())
graphs = [r for r in records if "workflow" in r]
selection = json.loads((ROOT / "data/selection.json").read_text())
if [r["source_file"] for r in records] != selection:
    errors.append("Manifest does not match the fixed source selection")
expected = {r["workflow"] for r in graphs}
actual = {str(p.relative_to(ROOT)) for p in (ROOT / "workflows/api").glob("*.json")}
if actual != expected:
    errors.append("Workflow files do not match manifest")

for record in graphs:
    path = ROOT / record["workflow"]
    graph = json.loads(path.read_text())
    canonical = json.dumps(graph, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    if hashlib.sha256(canonical).hexdigest() != record["exported_graph_sha256_canonical"]:
        errors.append(f"Graph hash mismatch: {path.name}")
    if not record["export_changes"] and record["original_graph_sha256_canonical"] != record["exported_graph_sha256_canonical"]:
        errors.append(f"Unexplained graph modification: {path.name}")
    if len(graph) != record["node_count"]:
        errors.append(f"Node count mismatch: {path.name}")
    for node_id, node in graph.items():
        if not isinstance(node.get("class_type"), str) or not isinstance(node.get("inputs"), dict):
            errors.append(f"Invalid node: {path.name} / {node_id}")
            continue
        for key, value in node["inputs"].items():
            if isinstance(value, list) and len(value) == 2 and isinstance(value[0], str) and isinstance(value[1], int):
                if value[0] not in graph or value[1] < 0:
                    errors.append(f"Broken edge: {path.name} / {node_id}.{key}")
            if key.lower() in {"api_key", "password", "secret", "token"} and value:
                errors.append(f"Nonempty credential field: {path.name} / {node_id}.{key}")
    if record["source_file"].startswith("blender_ltx25__"):
        if graph["5014:5506"]["inputs"]["value"] is not False:
            errors.append(f"Archived bypass changed: {path.name}")
        if graph["5014:5019"]["class_type"] != "ComfyNotNode":
            errors.append(f"Unexpected boolean node: {path.name}")
        for node_id in ["9002:3159", "5517:4970"]:
            if graph[node_id]["inputs"]["bypass"] != ["5014:5019", 0]:
                errors.append(f"Archived bypass connection changed: {path.name}")

link_count = 0
for path in ROOT.rglob("*.md"):
    if ".git" in path.parts:
        continue
    text = path.read_text()
    for target in re.findall(r"\]\(([^\s)]+)(?:\s+\"[^\"]*\")?\)", text):
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or not parts.path:
            continue
        link_count += 1
        dest = (path.parent / unquote(parts.path)).resolve()
        if not dest.is_relative_to(ROOT) or not dest.exists():
            errors.append(f"Broken relative link: {path.relative_to(ROOT)} -> {target}")
    if re.search(r"!\[[^\]]*\]\([^)]*\.gif(?:\?|\))", text, flags=re.I):
        errors.append(f"Inline GIF: {path.relative_to(ROOT)}")

for path in ROOT.rglob("*"):
    if not path.is_file() or ".git" in path.parts or path.suffix not in {".json", ".md", ".py"} or path == Path(__file__).resolve():
        continue
    text = path.read_text()
    if re.search(r"/Users/|[A-Za-z]:\\\\Users\\\\|tail[0-9a-f]+\.ts\.net|-----BEGIN [A-Z ]*PRIVATE KEY-----", text):
        errors.append(f"Private machine path/address/key marker: {path.relative_to(ROOT)}")

if errors:
    raise SystemExit("\n".join(errors))
print(f"PASS: {len(records)} media records, {len(graphs)} graphs, {link_count} relative links; hashes and graph edges valid.")
print("Static archive validation only; no GPU runtime or visual-quality claim.")
