---
name: figma-full-cycle
description: Run the Figma implementation workflow by its original name. Start from a Figma frame or resume an existing staged design task, including a UI-first prototype. For individual checks or imports select the matching specialist.
---

# Figma Full Cycle

Use the [iOS Change entry point](../ios-change/SKILL.md) with the [design route](../ios-change/references/design.md) and Figma provider selected. Preserve the URL, task ID, existing manifest, stage, mode, project instructions and any explicit single-screen override. Resolve the implementation root to the sibling `ios-change` directory even when invoked through a symlink.

Continue the same checkout and task record. Run one preflight and one sequence of gates. Resolve the implementation locally and never call this entry recursively. For a FigCraft document use `ios-change` with the FigCraft provider. A blocked design read leaves the dependent work pending.
