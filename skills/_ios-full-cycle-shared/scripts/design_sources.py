"""Provider-specific rules for UI Plan and pipeline evidence."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Callable

import figcraft


@dataclass(frozen=True)
class Provider:
    node_id: re.Pattern
    example: str
    normalize: Callable[[str], str]
    version: re.Pattern
    version_hint: str
    verify_local: Callable[[Path, str, str, set[str]], None] | None = None

    def verify(self, file: Path | None, revision: str, parent: str, nodes: set[str]) -> None:
        if self.verify_local:
            if file is None:
                raise ValueError("Pass --design-file for the pinned local document")
            self.verify_local(file, revision, parent, nodes)
        elif file is not None:
            raise ValueError("--design-file applies only to local design sources")


def verify_figcraft(file: Path, revision: str, parent: str, nodes: set[str]) -> None:
    figcraft.Document(file, revision).require_scope(parent, nodes)


PROVIDERS = {
    "figma": Provider(
        re.compile(r"[0-9]+[:-][0-9]+"), "a Figma node ID such as 123:456",
        lambda node: node.replace("-", ":"), re.compile(r"[^\s<>]+"), "a Figma version or hash",
    ),
    "figcraft": Provider(
        figcraft.NODE_ID, "a FigCraft ID such as 42",
        str, re.compile(r"[0-9a-f]{64}"), "the lowercase SHA-256 of the saved FigCraft file",
        verify_figcraft,
    ),
}
