#!/usr/bin/env python3
"""Read a saved FigCraft document. Use FigCraft's engine for context and exports."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path

# Only read the current graph, never extract paths, image blobs or history from the archive.
MAX_DOCUMENT_BYTES = 128 * 1024 * 1024
NODE_ID = re.compile(r"[1-9][0-9]*")
DOCUMENT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


class Document:
    def __init__(self, path: Path, version: str | None = None):
        if path.suffix.lower() != ".figcraft" or not path.is_file():
            raise ValueError("Expected a readable .figcraft file")
        self.path = path.resolve(strict=True)
        self.version = digest(self.path)
        if version is not None and self.version != version:
            raise ValueError("Stale FigCraft pin. Reconcile the changed file before reusing evidence.")
        try:
            with zipfile.ZipFile(self.path) as archive:
                if archive.namelist().count("document.json") != 1:
                    raise ValueError("Expected one document.json in the FigCraft archive")
                if archive.getinfo("document.json").file_size > MAX_DOCUMENT_BYTES:
                    raise ValueError("FigCraft document.json exceeds 128 MiB")
                data = json.loads(archive.read("document.json"))
        except (zipfile.BadZipFile, RuntimeError, zlib.error, EOFError, RecursionError) as error:
            raise ValueError(f"Cannot read FigCraft archive: {error}") from error
        if (not isinstance(data, dict) or data.get("format") != "figcraft"
                or data.get("version") != 1 or not isinstance(data.get("nodes"), dict)
                or not isinstance(data.get("pages"), list)):
            raise ValueError("Unsupported FigCraft document format. Expected a version 1 graph.")
        self.nodes = data["nodes"]
        self.pages = data["pages"]
        self.check_current()

    def check_current(self) -> None:
        if digest(self.path) != self.version:
            raise ValueError("FigCraft document changed during the read. Discard this result.")

    def node(self, key: str) -> dict:
        item = self.nodes.get(key)
        if (not NODE_ID.fullmatch(key) or not isinstance(item, dict)
                or type(item.get("id")) is not int or str(item["id"]) != key):
            raise ValueError(f"Missing or invalid FigCraft node {key!r}")
        children = item.get("children", [])
        if not isinstance(children, list) or any(type(i) is not int for i in children):
            raise ValueError(f"Invalid children of FigCraft node {key}")
        return item

    def require_scope(self, parent: str, requested: set[str]) -> None:
        """Validate membership in the selected subtree, including single-screen roots."""
        remaining = requested.copy()
        stack = [parent]
        seen = set()
        while stack:
            key = stack.pop()
            if key in seen:
                raise ValueError(f"Repeated or cyclic FigCraft node {key}")
            seen.add(key)
            node = self.node(key)
            remaining.discard(key)
            stack.extend(str(child) for child in node.get("children", []))
        if remaining:
            raise ValueError(f"Missing or out-of-scope FigCraft nodes under {parent}: {sorted(remaining)[:10]}")

    def outline(self, key: str) -> dict:
        node = self.node(key)
        return {"node_id": key, "name": str(node.get("name", ""))[:200],
                "type": node.get("type"), "width": node.get("width"), "height": node.get("height"),
                "visible": node.get("visible", True), "children": len(node.get("children", []))}

    def inspect(self, args: argparse.Namespace) -> dict:
        result = {"version": self.version, "node_count": len(self.nodes)}
        ids = self.pages
        if args.node:
            parent = self.node(args.node)
            ids = parent.get("children", [])
            result["parent"] = self.outline(args.node)
            # Only a portable logical ID belongs in tracked evidence. Paths stay local.
            if not args.document_id or not DOCUMENT_ID.fullmatch(args.document_id):
                raise ValueError("Supply --document-id with a portable document alias for the pin")
            result["design_pin"] = {"provider": "figcraft", "document_id": args.document_id,
                                    "parent_node_id": args.node, "version": self.version}
        end = args.offset + args.limit
        result["children" if args.node else "pages"] = [
            self.outline(str(i)) for i in ids[args.offset:end]
        ]
        result["next_offset"] = end if end < len(ids) else None
        return result


def engine(document: Document, command: str, params: dict, workspace: Path) -> dict:
    cli = shutil.which("figcraft-cli")
    if not cli:
        raise ValueError("figcraft-cli is required for engine reads. Use inspect for the local map.")
    script = workspace / "read.json"
    script.write_text(json.dumps([{"command": command, "params": params}]), encoding="utf-8")
    run = subprocess.run(
        [cli, "run", str(script), "--in", str(document.path),
         "--automation-read-root", str(document.path.parent), "--automation-write-root", str(workspace)],
        cwd=workspace, capture_output=True, timeout=120,
    )
    if run.returncode:
        reason = run.stderr.decode("utf-8", "replace").strip()[:400]
        raise ValueError(f"figcraft-cli {command} failed ({run.returncode}): {reason}")
    message = json.loads(run.stdout)
    if (not isinstance(message, dict) or message.get("ok") is not True
            or message.get("command") != command or not isinstance(message.get("result"), dict)):
        raise ValueError(f"Invalid figcraft-cli result for {command}")
    return message["result"]


def check_export(fmt: str, data: bytes) -> None:
    if fmt == "png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid FigCraft PNG")
    if fmt == "pdf" and not data.startswith(b"%PDF-"):
        raise ValueError("Invalid FigCraft PDF")
    if fmt == "svg":
        try:
            svg = ET.fromstring(data)
            bounds = [float(v) for v in svg.get("viewBox", "").replace(",", " ").split()]
        except (ET.ParseError, ValueError) as error:
            raise ValueError("Invalid FigCraft SVG") from error
        if (svg.tag.split("}")[-1] != "svg" or len(bounds) != 4
                or not all(0 < side < float("inf") for side in bounds[2:])):
            raise ValueError("Expected a nonempty SVG viewBox")


def save_evidence(document: Document, args: argparse.Namespace) -> dict:
    document.require_scope(args.parent, {args.node})
    if args.out.exists() or args.out.is_symlink():
        raise ValueError("Evidence already exists. Choose a fresh output file.")
    fmt = args.out.suffix.lower().lstrip(".")
    report = {"version": document.version, "node_id": args.node}
    with tempfile.TemporaryDirectory(prefix="figcraft-read-") as tmp:
        workspace = Path(tmp).resolve()
        if args.action == "context":
            if fmt != "json":
                raise ValueError("Use a .json output for context")
            context = engine(document, "inspect.designContext", {"id": int(args.node)}, workspace)
            if context.get("target", {}).get("ids") != [int(args.node)] or not context.get("nodes"):
                raise ValueError("FigCraft returned context for a different or empty selection")
            report.update(layers=context["target"].get("layers"), truncated=context.get("truncated"),
                          assets=len(context.get("assets", [])), missing=context.get("missing", []),
                          missing_fonts=[font["family"] for font in context.get("fonts", [])
                                         if not font.get("installed")])
            data = json.dumps(context, ensure_ascii=False).encode("utf-8")
        else:
            if fmt not in ("png", "svg", "pdf") or (fmt != "png" and args.scale != 1):
                raise ValueError("Export PNG at 1–3x or SVG/PDF at 1x")
            target = workspace / ("asset." + fmt)
            # A stroked path can have zero geometric height. Keep its painted extent.
            params = {"ids": [int(args.node)], "format": fmt, "scale": args.scale, "path": target.name,
                      "contentsOnly": True, "includeBoundingBox": fmt == "png"}
            result = engine(document, "file.export", params, workspace)
            if result.get("format") != fmt or result.get("warnings") or not target.is_file():
                raise ValueError(f"Unverified {fmt} export: {str(result.get('warnings', []))[:400]}")
            data = target.read_bytes()
            if not data or result.get("bytes") != len(data):
                raise ValueError("Incomplete FigCraft export")
            check_export(fmt, data)
            report.update(format=fmt, scale=args.scale)
        document.check_current()
        with args.out.open("xb") as output:
            output.write(data)
    report.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("inspect", "context", "export"):
        command = sub.add_parser(action)
        command.add_argument("file", type=Path)
        command.add_argument("--node", required=action != "inspect")
        command.add_argument("--version", required=action != "inspect", help="Expected SHA-256 of the file")
        if action == "inspect":
            command.add_argument("--document-id")
            command.add_argument("--offset", default=0, type=int)
            command.add_argument("--limit", default=40, type=int)
        else:
            command.add_argument("--parent", required=True, help="Pinned root node")
            command.add_argument("--out", required=True, type=Path)
        if action == "export":
            command.add_argument("--scale", default=1, type=int, choices=(1, 2, 3))
    args = parser.parse_args()
    if args.action == "inspect" and (args.offset < 0 or not 1 <= args.limit <= 200):
        parser.error("Use a nonnegative offset and a limit from 1 to 200")
    try:
        document = Document(args.file, args.version)
        result = document.inspect(args) if args.action == "inspect" else save_evidence(document, args)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
