#!/usr/bin/env python3
"""Validate the skills of this package and exercise read-only discovery in a fixture."""
import hashlib
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit


SKILLS = Path(__file__).resolve().parents[1] / "skills"
ROOT = SKILLS / "_ios-full-cycle-shared"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(args, cwd, env=None):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=45)
    require(result.returncode == 0, f"{args[0]} failed: {result.stderr[:600]}")
    return result.stdout


def snapshot(root):
    return {
        str(p.relative_to(root)): (
            os.readlink(p) if p.is_symlink() else hashlib.sha256(p.read_bytes()).hexdigest()
        )
        for p in root.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(root).parts
    }


def check_probe_selection(project):
    """Exercise the packaged CLI with isolated tools and no changes to the host selection."""
    with tempfile.TemporaryDirectory(prefix="ios-tool-selection-") as directory:
        tools = Path(directory)
        args = [sys.executable, str(ROOT / "scripts/probe.py"), str(project), "--summary"]
        env = dict(os.environ, PATH=str(tools), DEVELOPER_DIR="")
        absent = json.loads(run(args, project, env))
        require(absent["toolchain"]["status"] == "unavailable" and absent["xcode"]["error"],
                "Discovery without developer tools should return usable JSON")

        for name, script in {
            "xcode-select": 'echo "${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"',
            "pkgutil": 'echo "version: 27.3.0.0.1"',
            "xcodebuild": 'echo "selection failed" >&2\nexit 1',
        }.items():
            tool = tools / name
            tool.write_text("#!/bin/sh\n" + script + "\n")
            tool.chmod(0o755)
        for override, status in (("/Library/Developer/CommandLineTools", "command_line_tools"),
                                 (str(tools / "Missing Xcode.app"), "invalid_override")):
            report = json.loads(run(args, project, dict(env, DEVELOPER_DIR=override)))
            info = report["toolchain"]
            require(info["status"] == status and info["hint"] and info["clt_version"] == "27.3.0.0.1",
                    f"Wrong toolchain diagnosis for {override}")
            require(info["developer_dir"] == info["developer_dir_override"] == override
                    and info["default_developer_dir"] == "/Applications/Xcode.app/Contents/Developer",
                    "Lost the distinction between the effective and default developer directory")
            require(report["xcode"]["error"] == "selection failed" and "simulator_sdk" not in report,
                    "Failed selection lost its cause or reported an SDK")


def check_probe():
    with tempfile.TemporaryDirectory(prefix="ios-skill-validation-") as temporary:
        project = Path(temporary) / "Existing App With Spaces"
        scheme = project / "Example.xcodeproj/xcshareddata/xcschemes/Example.xcscheme"
        scheme.parent.mkdir(parents=True)
        scheme.write_text('<Scheme version="1.7"/>\n')
        (project / "AGENTS.md").write_text("Keep the existing folders and decisions.\n")
        (project / "CLAUDE.md").symlink_to("AGENTS.md")
        (project / "README.md").write_text("Manual project documentation.\n")
        (project / "Sources").mkdir()
        (project / "Sources/CLAUDE.md").symlink_to("../AGENTS.md")
        internal = project / "Example.xcodeproj/project.xcworkspace"
        internal.mkdir()
        inputs = {".github/workflows/ci.yml", "scripts/verify", "Config/App.xcconfig",
                  "Example.xcodeproj/project.xcproj", "Legacy.xcodeproj/project.pbxproj", "Full CI.xctestplan"}
        for relative in inputs:
            path = project / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        docs = project / "Docs"
        docs.mkdir()
        for number in range(125):
            (docs / f"{number}.md").touch()
        for number in range(12):
            (project / "scripts" / f"check-{number}.sh").touch()
        source = project / "Sources/Example.swift"
        source.write_text("// Staged user work.\n")
        run(["git", "init", "--quiet"], project)
        run(["git", "add", "Sources/Example.swift"], project)
        run(["git", "add", "README.md"], project)
        readme = project / "README.md"
        stamp = readme.stat()
        os.utime(readme, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 10_000_000_000))
        source.write_text("// Staged user work.\n// Additional unstaged work.\n")
        (project / "node_modules").mkdir()
        (project / "node_modules/ignored.md").write_text("Ignored dependency context.\n")
        package = project / "tools/openspec/node_modules/@fission-ai/openspec/bin/openspec.js"
        package.parent.mkdir(parents=True)
        package.write_text("#!/usr/bin/env node\nthrow new Error('The probe must not run project tools');\n")
        package.chmod(0o755)
        binary = project / "tools/openspec/node_modules/.bin/openspec"
        binary.parent.mkdir()
        binary.symlink_to("../@fission-ai/openspec/bin/openspec.js")
        (project / "node_modules/.bin").mkdir()
        (project / "node_modules/.bin/openspec").write_text("Not executable.\n")
        before = snapshot(project)
        index = (project / ".git/index").read_bytes()
        status = run(["git", "--no-optional-locks", "status", "--porcelain"], project)
        results = [
            json.loads(run([sys.executable, str(ROOT / "scripts/probe.py"), str(project)], project))
            for _ in range(2)
        ]
        require(results[0] == results[1], "Probe rerun changed its report")
        report = results[0]
        state = report["git"]
        require(state["state"] == "repository" and state["head_state"] == "unborn",
                "Git preflight missed the initial checkout")
        require("Sources/Example.swift" in state["staged"]["paths"]
                and "Sources/Example.swift" in state["unstaged"]["paths"]
                and state["untracked"]["count"] > 0 and state["worktree_count"] == 1,
                "Git preflight lost local changes or the current worktree")
        require(set(report["containers"]) == {"Example.xcodeproj", "Legacy.xcodeproj"}, "Project was not discovered")
        require(report["internal_workspaces"] == [str(internal.relative_to(project))], "Internal workspace missing")
        require(report["context_files_omitted"] > 0 and len(report["context_files"]) == 120, "Context limit missing")
        require(report["instruction_files"]["Sources/CLAUDE.md"]["resolved"] == str(project.resolve() / "AGENTS.md"),
                "Nested instruction link missing")
        require(inputs <= set(report["build_files"]),
                "Build inputs lost from bounded inventory")
        require(report["shared_schemes"] == [str(scheme.relative_to(project))], "Scheme missing")
        require(report["instruction_files"]["CLAUDE.md"]["symlink"], "CLAUDE symlink not detected")
        require(not any("node_modules" in x for x in report["context_files"]), "Probe traversed dependencies")
        require(report["local_tools"] == {"openspec": [str(binary.relative_to(project))]},
                "Project-local OpenSpec was lost or a non-executable file was accepted")
        require("mobilebuildmcp" not in report["tools"], "PATH cannot establish MCP server availability")
        summary = json.loads(run([sys.executable, str(ROOT / "scripts/probe.py"),
                                  str(project), "--summary"], project))
        for key in ("git", "instruction_files", "unreadable", "tools", "local_tools", "xcode", "toolchain",
                    "swift_compiler", "simulator_sdk"):
            require(summary.get(key) == report.get(key), f"Summary changed {key} evidence")
        for key in ("build_files", "context_files", "containers", "shared_schemes", "directories",
                    "internal_workspaces", "depth_limited"):
            omitted = key + "_omitted"
            require(summary[key] == report[key][:8], f"Unexpected summary sample for {key}")
            require(len(summary[key]) + summary[omitted] == len(report[key]) + report.get(omitted, 0),
                    f"Lost omitted paths in {key}")
        require(len(json.dumps(summary)) < len(json.dumps(report)), "Summary failed to reduce a large inventory")
        check_probe_selection(project)
        require(snapshot(project) == before, "Probe changed fixture files")
        require((project / ".git/index").read_bytes() == index, "Probe changed the Git index")
        require(run(["git", "--no-optional-locks", "status", "--porcelain"], project) == status, "Probe changed Git status")


def check_examples():
    folder = ROOT / "config"
    base = json.loads((folder / "agent-build.example.json").read_text())
    strict = json.loads((folder / "test-regime.example.json").read_text())
    required = {"budgets", "problem_log", "foreign_simulator_wait_seconds", "stall_seconds"}
    require(required.isdisjoint(base) and required <= strict.keys(), "Strict policies must be opt-in")
    require(set(base["test_targets"]) == set(strict["unit_test_targets"] + strict["ui_test_targets"]),
            "Strict example lost a required target")


@lru_cache(maxsize=None)
def heading_ids(path):
    """GitHub-style fragments for the ATX headings used in this package."""
    source = re.sub(r"^ *```.*?^ *```[ \t]*$", "", path.read_text(), flags=re.M | re.S)
    anchors = set()
    for title in re.findall(r"^#{1,6}[ \t]+(.+)$", source, re.M):
        slug = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
        candidate, number = slug, 0
        while candidate in anchors:
            number += 1
            candidate = f"{slug}-{number}"
        anchors.add(candidate)
    return anchors


def check_link(path, raw):
    link = urlsplit(raw.strip().strip("<>"))
    if link.scheme or link.netloc:
        return None
    destination = (path.parent / unquote(link.path)).resolve() if link.path else path
    require(destination.is_relative_to(SKILLS), f"Non-portable link in {path.name}: {raw}")
    require(destination.exists(), f"Broken link in {path.name}: {raw}")
    if link.fragment and destination.suffix == ".md":
        require(unquote(link.fragment) in heading_ids(destination), f"Broken section in {path.name}: {raw}")
    return destination


def check_modules(graph):
    """Verify the short paths from preparation and test diagnosis to their modules."""
    project = SKILLS / "prepare-ios-project/SKILL.md"
    tests = SKILLS / "prepare-ios-tests/SKILL.md"
    shared = ROOT / "references"
    nested = tests.parent / "references"
    change = SKILLS / "ios-change/SKILL.md"
    design = change.parent / "references/design.md"
    alias = SKILLS / "figma-full-cycle/SKILL.md"
    require(change in graph[alias] and design in graph[change], "Missing design route")
    sources = shared / "design-source.md"
    for entry in (design, SKILLS / "figma-feature-spec/SKILL.md", SKILLS / "import-figma-assets/SKILL.md",
                  SKILLS / "figma-design-compare/SKILL.md"):
        require(sources in graph[entry], f"Missing design source contract in {entry.parent.name}")
    for provider in ("figma-mcp-acquisition.md", "figcraft.md"):
        require(shared / provider in graph[sources], f"Missing design provider {provider}")
    for number in range(9):
        stage = design.parent / f"stages/stage-{number}.md"
        require(stage in graph[design], f"Missing stage {number}")

    commands = shared / "build-commands.md"
    git = shared / "git-workflow.md"
    measure = nested / "diagnosis.md"
    install = nested / "install.md"
    verify = nested / "verification.md"
    routes = {
        "command_edit": (project, git, commands),
        "diagnosis": (tests, commands, measure),
        "installation": (tests, git, commands, measure, install, verify),
        "installation_rules": (install, nested / "levels.md", nested / "test-rules.md",
                               nested / "problem-log.md", nested / "local-package.md"),
        "test_audit": (verify, nested / "audit.md"),
        "preparation": (project, shared / "discovery.md", project.parent / "references/documents.md",
                        shared / "workflows.md", shared / "verification.md"),
    }
    for name, (start, *targets) in routes.items():
        for target in targets:
            require(target in graph[start], f"{name}: missing link from {start.name} to {target.name}")
    require(graph[measure].isdisjoint({install, verify}), "Keep diagnosis independent of installation")

def main():
    graph = {}
    for path in SKILLS.rglob("*.md"):
        links = re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", path.read_text())
        graph[path] = {check_link(path, raw) for raw in links
                       if not any(marker in raw for marker in ("{{", "<", "$"))}
    check_modules(graph)
    check_examples()
    check_probe()
    print(f"OK {len(graph)} documents, linked stages, isolated discovery and opt-in settings")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(1)
