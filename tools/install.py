"""Install a closed set of skills without replacing unrelated entries."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills"
REGISTRY = json.loads(Path(__file__).with_name("skills.json").read_text())
PUBLIC = tuple(key for key in REGISTRY if not key.startswith("_"))
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")


def dependencies(names):
    ordered = []
    visiting = set()

    def visit(name):
        if name in ordered:
            return
        if name in visiting or name not in REGISTRY or Path(name).name != name:
            raise ValueError(f"Invalid skill dependency {name!r}")
        visiting.add(name)
        for dep in REGISTRY[name]["requires"]:
            visit(dep)
        visiting.remove(name)
        ordered.append(name)

    for name in names:
        visit(name)
    return ordered


def check_source(name):
    src = SOURCE / name
    files = list(REGISTRY[name].get("files", []))
    if name in PUBLIC:
        files += ["SKILL.md", "agents/openai.yaml"]
    for rel in files:
        if not (src / rel).is_file():
            kind = "skill file" if name in PUBLIC else "shared resource"
            raise ValueError(f"required {kind} missing: {name}/{rel}")
    if src.is_symlink() or any(p.is_symlink() for p in src.rglob("*")):
        raise ValueError(f"Distribution must contain real files in {src}")


def identical_copy(src, dest):
    if dest.is_symlink() or not dest.is_dir():
        return False
    for item in src.rglob("*"):
        if item.name in IGNORE(None, [item.name]) or "__pycache__" in item.parts:
            continue
        existing = dest / item.relative_to(src)
        if existing.is_symlink():
            return False
        if item.is_dir():
            if not existing.is_dir():
                return False
        elif not existing.is_file() or existing.read_bytes() != item.read_bytes():
            return False
    return True


def owned(dest):
    return dest.is_symlink() and dest.resolve() == SOURCE / dest.name


def uninstall(target, selected, dry_run):
    names = selected or [*PUBLIC, *[n for n in REGISTRY if n not in PUBLIC]]
    removed = {name for name in names if owned(target / name)}
    for name in PUBLIC:
        if name not in removed and (target / name / "SKILL.md").is_file():
            needed = set(dependencies([name])) & removed
            if needed:
                raise ValueError(f"Still needed by {name}: {', '.join(sorted(needed))}")
    for name in names:
        path = target / name
        if name in removed:
            print("unlink", path)
            if not dry_run:
                path.unlink()
        elif os.path.lexists(path):
            print("preserve", path)


def install(target, names, args):
    actions = {}
    for name in dependencies(names):
        check_source(name)
        dest = target / name
        if owned(dest):
            if not args.copy:
                continue
            actions[name] = "convert"
        elif not os.path.lexists(dest):
            actions[name] = "create"
        elif identical_copy(SOURCE / name, dest):
            continue
        elif args.force:
            actions[name] = "backup"
        else:
            raise ValueError(f"Existing entry differs: {dest}. Inspect it or use --force to back it up.")
    for name, action in actions.items():
        print(action, "copy" if args.copy else "link", target / name)
    if not actions:
        print("Already installed")
    if args.dry_run or not actions:
        return
    backups = target.parent / ".skill-backups"
    if "backup" in actions.values():
        if backups.is_symlink() or backups == target:
            raise ValueError(f"Unsafe backup directory: {backups}")
        backups.mkdir(exist_ok=True)
    target.mkdir(parents=True, exist_ok=True)
    # Stage every copy before moving a single destination. Renames stay on the same volume.
    with tempfile.TemporaryDirectory(prefix=".ios-install-", dir=target) as tmp:
        stage = Path(tmp)
        for name in actions:
            if args.copy:
                shutil.copytree(SOURCE / name, stage / name, ignore=IGNORE)
            else:
                (stage / name).symlink_to(SOURCE / name, target_is_directory=True)
        moved, created = {}, []
        try:
            for name, action in actions.items():
                dest = target / name
                if action != "create":
                    if action == "backup":
                        old = backups / (name + ".bak-" + uuid.uuid4().hex)
                        print("backup", dest, "->", old)
                    else:
                        old = stage / (name + ".old")
                    dest.rename(old)
                    moved[dest] = old
                if os.path.lexists(dest):
                    raise FileExistsError(dest)
                (stage / name).rename(dest)
                created.append(dest)
        except BaseException:
            for dest in reversed(created):
                dest.rename(stage / dest.name)
            for dest, old in moved.items():
                old.rename(dest)
            raise


def main():
    parser = argparse.ArgumentParser(prog="install.sh", description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", default="~/.claude/skills", help="Skills folder (default ~/.claude/skills)")
    parser.add_argument("--skill", choices=PUBLIC, action="append", help="Repeat to select several. Default installs all.")
    parser.add_argument("--copy", action="store_true", help="Create portable copies in place of symbolic links")
    parser.add_argument("--force", action="store_true", help="Move conflicting entries to ../.skill-backups")
    parser.add_argument("--dry-run", action="store_true", help="Print the plan without filesystem changes")
    parser.add_argument("--uninstall", action="store_true", help="Remove only selected links to this checkout")
    args = parser.parse_args()
    if not args.target.strip() or (args.uninstall and (args.force or args.copy)):
        parser.error("Use a nonempty target and uninstall without --copy or --force")
    target = Path(args.target).expanduser().resolve()
    if target == ROOT or ROOT in target.parents or target in ROOT.parents:
        parser.error("Choose a dedicated skills directory outside the distribution")
    try:
        if args.uninstall:
            uninstall(target, list(dict.fromkeys(args.skill or [])), args.dry_run)
        else:
            install(target, args.skill or PUBLIC, args)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
