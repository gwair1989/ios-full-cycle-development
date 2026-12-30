#!/usr/bin/env python3
"""Read-only, bounded discovery for an iOS repository; prints JSON to stdout."""
import argparse
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import sys

sys.dont_write_bytecode = True
import git_preflight


# Share the runner's checks without importing code from the inspected checkout.
runner_path = Path(__file__).resolve().with_name("agent.py")
spec = importlib.util.spec_from_file_location("ios_skill_runner", runner_path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def instruction(path, root):
    info = {"exists": path.exists(), "symlink": path.is_symlink(), "resolved": None}
    if info["symlink"]:
        try:
            target = path.resolve()
            info.update(resolved=str(target), outside_root=root != target and root not in target.parents)
        except (OSError, RuntimeError) as error:
            info["error"] = str(error)
    return info


def summarize(report, limit=8):
    """Sample project paths, retaining all instruction, error and Git evidence."""
    summary = dict(report)
    for key in ("containers", "internal_workspaces", "shared_schemes", "build_files",
                "directories", "context_files", "depth_limited"):
        paths = report[key]
        summary[key] = paths[:limit]
        omitted = key + "_omitted"
        summary[omitted] = report.get(omitted, 0) + max(0, len(paths) - limit)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("--summary", action="store_true",
                        help="Sample up to eight paths per inventory list and show omitted counts. "
                             "Retain instructions, errors, tool versions and the Git report.")
    args = parser.parse_args()
    root = Path(args.repository).resolve()
    if not root.is_dir():
        parser.error("Repository directory does not exist")
    ignored = {".git", ".agent-local", ".worktrees", "node_modules", "DerivedData", ".build", "Pods"}
    projects, internal_workspaces, docs, folders, schemes = [], [], [], [], []
    build_files, depth_limited, unreadable = [], [], []
    local_tools = {"openspec": []}
    instruction_names = ("AGENTS.md", "AGENTS.override.md", "agent.md", "CLAUDE.md", "README.md")
    instructions = {name: instruction(root / name, root) for name in instruction_names}
    rule_names = {name.lower() for name in instruction_names if name != "README.md"}
    stack = [(root, 0)]
    while stack:
        directory, depth = stack.pop()
        try:
            entries = sorted(directory.iterdir())
        except OSError as error:
            unreadable.append({"path": str(directory.relative_to(root)), "error": str(error)})
            continue
        for entry in entries:
            if entry.name in ignored:
                if entry.name == "node_modules":
                    # Projects pin these CLIs locally, so PATH alone reports them as missing.
                    for name, found in local_tools.items():
                        binary = shutil.which(name, path=str(entry / ".bin"))
                        if binary:
                            found.append(str(Path(binary).relative_to(root)))
                continue
            relative = str(entry.relative_to(root))
            if entry.name.lower() in rule_names:
                instructions[relative] = instruction(entry, root)
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name == "project.xcworkspace" and entry.parent.suffix == ".xcodeproj":
                    internal_workspaces.append(relative)
                elif entry.suffix in (".xcodeproj", ".xcworkspace"):
                    projects.append(relative)
                if depth < 3:
                    folders.append(relative)
                if depth < 6:
                    stack.append((entry, depth + 1))
                else:
                    depth_limited.append(relative)
                continue
            if entry.suffix == ".xcscheme" and "xcshareddata" in entry.parts:
                schemes.append(relative)
            elif entry.suffix in (".md", ".xctestplan") or entry.name in ("Package.swift", "Package.resolved", "codemagic.yaml", "Makefile"):
                docs.append(relative)
            if (entry.suffix in (".xcconfig", ".xctestplan", ".pbxproj", ".xcproj")
                    or entry.name in ("Package.swift", "Package.resolved", "Podfile.lock", "Cartfile.resolved",
                                      "Makefile", "codemagic.yaml", ".gitlab-ci.yml", "Jenkinsfile")
                    or entry.parent.parts[-2:] == (".github", "workflows")
                    or "scripts" in entry.relative_to(root).parts[:-1]):
                build_files.append(relative)
    report = {"root": str(root), "containers": projects, "shared_schemes": schemes,
              "internal_workspaces": internal_workspaces, "instruction_files": instructions,
              "build_files": build_files, "directories": folders, "context_files": docs[:120],
              "context_files_omitted": max(0, len(docs) - 120),
              "depth_limited": depth_limited, "unreadable": unreadable, "local_tools": local_tools,
              "tools": {name: shutil.which(name) for name in (
                  "xcodebuild", "xcrun", "swiftformat", "swiftlint", "xcbeautify", "python3",
                  "git", "node", "npm", "openspec")}}
    report["git"] = git_preflight.inspect(root)
    report["macos"] = platform.mac_ver()[0] or None
    report["xcode"] = runner.tool_result(["xcodebuild", "-version"], root)
    report["toolchain"] = runner.developer_tools(root, report["xcode"])
    if report["xcode"]["exit_code"] == 0 and report["tools"]["xcrun"]:
        report["swift_compiler"] = runner.tool_result(["xcrun", "swift", "--version"], root)
        report["simulator_sdk"] = runner.tool_result(["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"], root)
    if args.summary:
        print(json.dumps(summarize(report), separators=(",", ":")))
    else:
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
