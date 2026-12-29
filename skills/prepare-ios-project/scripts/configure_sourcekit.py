#!/usr/bin/env python3
"""Bind the selected, already built Xcode scheme to SourceKit-LSP in this checkout."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def tool_path():
    local = Path.home() / ".local/bin/xcode-build-server"
    if os.access(local, os.X_OK):
        return local
    binary = shutil.which("xcode-build-server")
    if not binary:
        raise ValueError("xcode-build-server unavailable")
    return Path(binary).absolute()


def verify(path, binary, workspace, scheme, derived):
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or data.get("kind") != "xcode" or data.get("scheme") != scheme:
        raise ValueError("Check the existing build server kind and scheme")
    if data.get("workspace") != str(workspace):
        raise ValueError("Workspace differs from the selected checkout")
    args = data.get("argv")
    if not isinstance(args, list) or len(args) != 1 or not isinstance(args[0], str):
        raise ValueError("Unexpected build server command")
    if not Path(args[0]).is_absolute() or not binary.samefile(args[0]):
        raise ValueError("Check the configured xcode-build-server executable")
    root = data.get("build_root")
    if not isinstance(root, str) or not Path(root).is_absolute() or not Path(root).is_dir():
        raise ValueError("Missing DerivedData for this build")
    if derived is not None and Path(root).resolve() != derived:
        raise ValueError("DerivedData differs from the selected build")


def exclude_local_file(dest):
    if shutil.which("git") and not subprocess.run(
        ["git", "rev-parse", "--git-dir"], capture_output=True
    ).returncode:
        tracked = subprocess.check_output(["git", "ls-files", "--", dest.name])
        if tracked:
            raise ValueError("Tracked buildServer.json. Preserve the project policy")
        ignored = subprocess.run(["git", "check-ignore", "-q", "--", dest.name])
        if ignored.returncode == 0:
            return
        if ignored.returncode != 1:
            ignored.check_returncode()
    ignore = dest.with_name(".gitignore")
    if ignore.is_symlink():
        raise ValueError("Check the symlinked .gitignore manually")
    old = ignore.read_bytes() if ignore.exists() else b""
    rule = b"/buildServer.json"
    if old.splitlines()[-1:] != [rule]:
        newline = b"\r\n" if b"\r\n" in old else b"\n"
        with ignore.open("ab") as stream:
            if old and not old.endswith(b"\n"):
                stream.write(newline)
            stream.write(rule + newline)


def configure(container, scheme, derived=None):
    root = Path.cwd().resolve()
    dest = root / "buildServer.json"
    project = container.suffix == ".xcodeproj"
    workspace = (container / "project.xcworkspace" if project else container).resolve()
    if workspace.suffix != ".xcworkspace" or not workspace.is_dir() or not workspace.is_relative_to(root):
        raise ValueError("Expected a generated Xcode workspace inside this project root")
    if not scheme.strip():
        raise ValueError("Use the explicit scheme from the successful build")
    if derived is not None:
        derived = derived.expanduser().resolve(strict=True)
        if not derived.is_dir():
            raise ValueError("Expected the DerivedData directory from the build")
    if dest.is_symlink() or (dest.exists() and not dest.is_file()):
        raise ValueError("Preserving non-regular buildServer.json")
    binary = tool_path()
    if dest.exists():
        verify(dest, binary, workspace, scheme, derived)
        return "Existing buildServer.json matches the selection. Preserved unchanged."

    command = [str(binary), "config", "-scheme", scheme]
    if derived is not None:
        # The explicit build-root path skips the CLI's project-to-workspace conversion.
        command.extend(["-workspace", str(workspace), "--build_root", str(derived)])
    else:
        # The CLI quotes these values in a shell command for showBuildSettings.
        if "'" in str(workspace) or "'" in scheme:
            raise ValueError("Pass --derived-data for paths or schemes containing an apostrophe")
        command.extend(["-project" if project else "-workspace", str(container.resolve())])
    with tempfile.TemporaryDirectory(prefix="sourcekit-") as tmp:
        subprocess.run(command, cwd=tmp, check=True, timeout=120)
        generated = Path(tmp) / dest.name
        verify(generated, binary, workspace, scheme, derived)
        exclude_local_file(dest)
        with dest.open("xb") as stream:
            stream.write(generated.read_bytes())
    return "Created local buildServer.json for " + scheme


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--project", type=Path)
    group.add_argument("--workspace", type=Path)
    parser.add_argument("--scheme", required=True)
    parser.add_argument("--derived-data", type=Path)
    args = parser.parse_args()
    container = args.project or args.workspace
    if container.suffix != (".xcodeproj" if args.project else ".xcworkspace"):
        parser.error("Pass the selected .xcodeproj or .xcworkspace")
    try:
        print(configure(container, args.scheme, args.derived_data))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"SourceKit-LSP setup incomplete · {error}\n")


if __name__ == "__main__":
    main()
