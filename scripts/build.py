#!/usr/bin/env python3
"""Build the offline Project Insight report from agent-created analysis files."""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import subprocess
sys.dont_write_bytecode = True
import git_window
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

STATUS = {"fact", "intent", "inference", "unknown", "conflict"}
MAX_IMAGE = 8 * 1024 * 1024
MAX_JSON = 10 * 1024 * 1024
MAX_NOTES = 4 * 1024 * 1024
MERMAID_TYPES = ("flowchart", "sequenceDiagram", "stateDiagram-v2", "erDiagram")
# The report owns colours and layout, so every diagram looks the same.
MERMAID_BLOCKED = re.compile(r"^\s*(classDef|style|linkStyle|click|href)\b", re.M)
EXTERNAL_URL = re.compile(r"""url\s*\(\s*(?!\s|['"]?\s*#)[^)]""", re.I)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def string(value, label):
    require(isinstance(value, str) and bool(value.strip()), f"{label}: expected non-empty string")
    return value

def array(value, label):
    require(isinstance(value, list), f"{label}: expected array")
    return value

def object_(value, label):
    require(isinstance(value, dict), f"{label}: expected object")
    return value

def strings(value, label):
    return [string(item, label) for item in array(value, label)]

def read_json(path):
    require(path.stat().st_size <= MAX_JSON, f"JSON exceeds {MAX_JSON} bytes: {path.name}")
    return json.loads(path.read_text(encoding="utf-8"))

def safe_path(base, relative):
    require(isinstance(relative, str) and bool(relative), "Expected a relative path")
    p = Path(relative)
    require(not p.is_absolute() and ".." not in p.parts and "\\" not in relative, f"Unsafe relative path: {relative}")
    target = (base / p).resolve()
    require(target.is_relative_to(base.resolve()), f"Path escapes output directory: {relative}")
    return target

def check_status(item, label):
    status = item.get("status")
    require(status in STATUS, f"{label}: invalid status")
    evidence = strings(item.get("evidence"), f"{label}.evidence")
    require(status not in {"fact", "conflict"} or bool(evidence), f"{label}: fact/conflict needs evidence")

def validate_model(model):
    object_(model, "model")
    require(type(model.get("schema_version")) is int and model["schema_version"] == 1, "schema_version must be 1")
    string(model.get("name"), "name")
    string(model.get("summary"), "summary")
    analysis = object_(model.get("analysis"), "analysis")
    timestamp = string(analysis.get("timestamp"), "analysis.timestamp")
    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    require(dt.tzinfo is not None, "analysis.timestamp must include timezone")
    string(analysis.get("agent"), "analysis.agent")
    string(analysis.get("scope"), "analysis.scope")
    require("commit" in analysis and (analysis["commit"] is None or (isinstance(analysis["commit"], str) and re.fullmatch(r"[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", analysis["commit"]))), "analysis.commit must be full Git hash or null")
    require("dirty" in analysis and (analysis["dirty"] is None or type(analysis["dirty"]) is bool), "analysis.dirty must be true, false or null")
    strings(model.get("tech_stack"), "tech_stack")
    for i, entry in enumerate(array(model.get("findings"), "findings")):
        label = f"findings[{i}]"
        item = object_(entry, label)
        string(item.get("title"), label + ".title")
        string(item.get("description"), label + ".description")
        check_status(item, label)
    for i, entry in enumerate(array(model.get("diagrams"), "diagrams")):
        label = f"diagrams[{i}]"
        item = object_(entry, label)
        string(item.get("title"), label + ".title")
        string(item.get("description"), label + ".description")
        string(item.get("file"), label + ".file")
        check_status(item, label)
        nodes = object_(item.get("nodes", {}), label + ".nodes")
        require(not nodes or item["file"].lower().endswith(".mmd"), label + ".nodes: only for .mmd flowcharts")
        for key, raw in nodes.items():
            node = object_(raw, f"{label}.nodes.{key}")
            string(node.get("title"), f"{label}.nodes.{key}.title")
            string(node.get("description"), f"{label}.nodes.{key}.description")
            strings(node.get("evidence"), f"{label}.nodes.{key}.evidence")
            if "diagram" in node:
                target = string(node["diagram"], f"{label}.nodes.{key}.diagram")
                require(target != item["file"] and any(isinstance(d, dict) and d.get("file") == target for d in model["diagrams"]),
                        f"{label}.nodes.{key}.diagram: must name another diagram in this report")
    files = array(model.get("files"), "files")
    for i, entry in enumerate(files):
        label = f"files[{i}]"
        item = object_(entry, label)
        path = string(item.get("path"), label + ".path")
        require(not Path(path).is_absolute() and ".." not in Path(path).parts and "\\" not in path, label + ".path must be root-relative")
        string(item.get("purpose"), label + ".purpose")
        strings(item.get("evidence"), label + ".evidence")

    for i, entry in enumerate(array(model.get("iterations", []), "iterations")):
        label=f"iterations[{i}]"
        item=object_(entry,label)
        for key in ("title","description"): string(item.get(key),label+"."+key)
        require(item.get("outcome") in ("active","reverted","superseded","unclear"),
                label+": expected active/reverted/superseded/unclear")
        commits=strings(item.get("commits"),label+".commits")
        require(commits and all(git_window.SHA.fullmatch(c) for c in commits),label+": full lowercase commit hashes required")
        require(strings(item.get("evidence"),label+".evidence"),label+": evidence required")

def encode_diagram(out, relative):
    require(Path(relative).parts and Path(relative).parts[0] == "diagrams", "Image must be under diagrams/: " + relative)
    path = safe_path(out, relative)
    require(path.is_file(), "Diagram not found: " + relative)
    require(path.stat().st_size <= MAX_IMAGE, "Diagram too large: " + relative)
    data = path.read_bytes()
    suffix = path.suffix.lower()
    if suffix == ".svg":
        require(not re.search(rb"<!\s*(DOCTYPE|ENTITY)", data, re.I), "DTD/entity not allowed in SVG: " + relative)
        # UTF-8 only; reject XML style-sheet processing instructions.
        source = data.decode("utf-8")
        require("<?xml-stylesheet" not in source.lower(), "External stylesheet not allowed: " + relative)
        svg = ET.fromstring(source)
        require(svg.tag.split("}")[-1] == "svg", "Expected SVG root: " + relative)
        require(bool(svg.get("viewBox")), "SVG requires viewBox: " + relative)
        allowed = {"svg","g","defs","title","desc","rect","circle","ellipse","line","polyline","polygon","path","text","tspan","marker","clipPath","mask","linearGradient","radialGradient","stop","pattern","use","symbol","style","textPath"}
        for elem in svg.iter():
            tag = elem.tag.split("}")[-1]
            require(tag in allowed, f"Unsupported SVG element {tag}: {relative}")
            for key, raw in elem.attrib.items():
                key = key.split("}")[-1].lower()
                require(not key.startswith("on"), "Event handler not allowed: " + relative)
                if key == "href":
                    require(raw.startswith("#"), "External href not allowed: " + relative)
                require(not EXTERNAL_URL.search(raw), "External URL not allowed: " + relative)
                require("@import" not in raw.lower(), "CSS import not allowed: " + relative)
            if tag == "style":
                style = elem.text or ""
                require("@import" not in style.lower() and not EXTERNAL_URL.search(style), "External CSS reference not allowed: " + relative)
        mime = "image/svg+xml"
    elif suffix == ".mmd":
        source = data.decode("utf-8")
        require(len(source) <= 50000, "Mermaid source too long: " + relative)
        require("%%{" not in source and not re.match(r"\s*---", source), "Mermaid config is set by the report, remove it: " + relative)
        first = next((l.strip() for l in source.splitlines() if l.strip() and not l.strip().startswith("%%")), "")
        require(first.split(" ")[0] in MERMAID_TYPES, "Mermaid must start with " + ", ".join(MERMAID_TYPES) + ": " + relative)
        blocked = MERMAID_BLOCKED.search(source)
        require(not blocked, f"Remove '{blocked.group(1) if blocked else ''}'; use :::main, :::ext or :::warn: {relative}")
        return {"mermaid": source}
    elif suffix == ".png":
        require(data.startswith(b"\x89PNG\r\n\x1a\n"), "Invalid PNG: " + relative)
        mime = "image/png"
    else:
        raise ValueError("Use MMD, SVG or PNG: " + relative)
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")

def atomic_write(path, body):
    fd, temp = tempfile.mkstemp(prefix=".building-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def load_history(out):
    history_dir = out / "history"
    require(not history_dir.is_symlink(), "history must not be a symlink")
    snapshots = []
    for p in sorted(history_dir.glob("*.json")):
        require(not p.is_symlink(), "Snapshot must not be a symlink: " + p.name)
        # A snapshot can contain multiple base64 diagrams; allow larger than model JSON.
        require(p.stat().st_size <= 100 * 1024 * 1024, "Snapshot exceeds 100 MB: " + p.name)
        snap = json.loads(p.read_text(encoding="utf-8"))
        object_(snap, p.name)
        string(snap.get("id"), p.name + ".id")
        string(snap.get("published_at"), p.name + ".published_at")
        old_state = object_(snap.get("state"), p.name + ".state")
        validate_model(old_state.get("model"))
        require(isinstance(old_state.get("notes"), str), p.name + ": missing notes")
        object_(old_state.get("images"), p.name + ".images")
        require(hashlib.sha256(canonical(old_state).encode("utf-8")).hexdigest() == snap.get("digest"), "Snapshot hash mismatch: " + p.name)
        snapshots.append(snap)
    snapshots.sort(key=lambda s: s["published_at"])
    return snapshots

def preview(root):
    root=root.resolve()
    require(root.is_dir(),"Missing project directory")
    out=root/".project-insight"
    require(not out.is_symlink(),"Report root cannot be a symlink")
    history=load_history(out)
    before=history[-1]["state"]["model"]["analysis"] if history else None
    print(json.dumps(git_window.inspect(root,before,details=True),ensure_ascii=False,indent=2))

def build(root):
    root = root.resolve()
    require(root.is_dir(), "Project directory not found")
    out = root / ".project-insight"
    require(out.is_dir() and not out.is_symlink(), "Create a real .project-insight directory and project.json first")
    model_path = safe_path(out, "project.json")
    require(model_path.is_file(), "Missing .project-insight/project.json; ask the agent to analyze the project first")
    model = read_json(model_path)
    validate_model(model)
    notes_path = safe_path(out, "notes.md")
    if not notes_path.exists():
        atomic_write(out / "notes.md", "")
    require(notes_path.stat().st_size <= MAX_NOTES, "notes.md too large")
    notes = notes_path.read_text(encoding="utf-8")
    images = {d["file"]: encode_diagram(out, d["file"]) for d in model["diagrams"]}
    for d in model["diagrams"]:
        if d.get("nodes"):
            source = images[d["file"]]["mermaid"]
            require(source.lstrip().startswith("flowchart"), "nodes only work with flowchart: " + d["file"])
            for key in d["nodes"]:
                require(re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", source), f"nodes.{key} is not in {d['file']}")
    state = {"model": model, "notes": notes, "images": images}
    snapshots=load_history(out)
    previous=snapshots[-1]["state"] if snapshots else None
    before=previous["model"]["analysis"] if previous else None
    a=model["analysis"]
    # A record-only build must not shift the Git baseline or reinterpret past graphs.
    if before and before["timestamp"] == a["timestamp"]:
        require(previous["model"] == model and previous["images"] == images,
                "Model or diagrams changed: use a fresh analysis timestamp, then rebuild.")
        if "git" in previous: state["git"]=previous["git"]
    else:
        window=git_window.inspect(root,before)
        if window["kind"] not in {"incomplete","nogit"}:
            require(a["commit"]==window["head"] and a["dirty"]==window["dirty"],
                    "Git HEAD or worktree status differs from analysis. Run --inspect and recheck.")
        git_window.check_milestones(root,window,model.get("iterations",[]))
        state["git"]=window
    digest=hashlib.sha256(canonical(state).encode("utf-8")).hexdigest()
    history_dir=out/"history"
    history_dir.mkdir(exist_ok=True)
    new_snapshot = None
    if snapshots and snapshots[-1]["digest"] == digest:
        current = snapshots[-1]
    else:
        now = datetime.now(timezone.utc)
        stamp = now.strftime("%Y%m%dT%H%M%S%fZ")
        current = {"id": stamp + "-" + digest[:10], "published_at": now.isoformat(), "digest": digest, "state": state}
        new_snapshot = current
        snapshots.append(current)
    data = {"current_id": current["id"], "snapshots": snapshots}
    # Prevent closing a script tag or injecting markup via strings from source files.
    packed = canonical(data).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    template = (Path(__file__).resolve().parents[1] / "assets" / "template.html").read_text(encoding="utf-8")
    require(template.count("__PROJECT_INSIGHT_DATA__") == 1, "Broken report template")
    uses_mermaid = any(isinstance(i, dict) for s in snapshots for i in s["state"]["images"].values())
    library = ""
    if uses_mermaid:
        source = (Path(__file__).resolve().parents[1] / "assets" / "mermaid.min.js").read_text(encoding="utf-8")
        library = "<script>" + source.replace("</script", "<\\/script") + "</script>\n"
    require(template.count("__MERMAID_LIB__") == 1, "Broken report template")
    html = template.replace("__MERMAID_LIB__", library, 1).replace("__PROJECT_INSIGHT_DATA__", packed, 1)
    if new_snapshot:
        snapshot_path = history_dir / (current["id"] + ".json")
        require(not snapshot_path.exists(), "Snapshot already exists; retry")
        serialized=json.dumps(current,ensure_ascii=False,indent=2)
        require(len(serialized.encode("utf-8")) <= 100*1024*1024,"Reduce diagram sizes: snapshot exceeds 100 MB")
        atomic_write(snapshot_path,serialized)
    require(not (out / "index.html").is_symlink(), "index.html must not be a symlink")
    atomic_write(out / "index.html", html)
    size = (out / "index.html").stat().st_size
    print("Generated:", out / "index.html")
    print(f"Snapshots: {len(snapshots)} | Diagrams: {len(images)} | HTML: {size:,} bytes")
    if size > 15 * 1024 * 1024:
        print("Note: report includes all history and may be slow to open; keep diagrams compact.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="Local project root (default: current directory)")
    parser.add_argument("--inspect", action="store_true", help="Read-only Git comparison against the last published analysis")
    args = parser.parse_args()
    try:
        (preview if args.inspect else build)(args.project)
    except (OSError, ValueError, TypeError, KeyError, ET.ParseError, subprocess.TimeoutExpired) as exc:
        print(f"Project Insight: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
