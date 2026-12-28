# FigCraft local documents

Use a saved `.figcraft` file as the source of truth. No Figma account, Figma probe,
`FIGMA_ACCESS_TOKEN`, editor window or MCP configuration is required.
Use the installed [reader](../scripts/figcraft.py) with Python 3.9+.
The example variables below stand for verified local paths and IDs. Keep the absolute
file path in ignored runtime state, including when the implementation runs in a worktree.

## Map and pin

```sh
reader="<shared-root>/scripts/figcraft.py"
python3 "$reader" inspect "$file"
python3 "$reader" inspect "$file" --node "$page" --document-id "$alias" --limit 40
python3 "$reader" inspect "$file" --node "$parent" --document-id "$alias" --version "$sha"
```

The first read lists pages and the SHA-256 of the saved file. Use that value as `sha`
for subsequent reads. Use a stable portable document alias such as `checkout-mobile`
and reuse it across revisions. Follow `next_offset` with `--offset` until the relevant list
is complete. Distinguish current work from drafts, component libraries and archived flows.
If several roots fit the request, show their IDs and names and ask which to use. Never
pick the first page or treat every child as a screen. Only the selected root's `design_pin`
goes into the plan. IDs are positive decimal strings. The archive format version and the
context report's version are unrelated to the design revision.

`inspect` reads only the current graph in a native version 1 archive. It works without
FigCraft installed. Unsupported archives, stale versions and nonexistent roots require
a corrected input. Keep the source unchanged. To recheck freshness, repeat the pinned
parent read with the recorded version. Pass `--design-file "$file"` to **every** real
`ui_plan.py validate` invocation for FigCraft. It checks the file hash and membership
of every screen and asset under the root without running a renderer.

## Context and references

Prefer the official `figcraft-cli` on PATH. Probe `figcraft-cli --version`, then use a scoped
context call to verify the engine. The helper uses a confined headless session and writes
only new evidence files. Use fresh paths inside an existing ignored artifact directory.
Save the plan's parent and revision in `parent` and `sha`. For a single-screen scope the
parent and screen can be the same.

```sh
python3 "$reader" context "$file" --parent "$parent" --version "$sha" --node "$screen" --out "$cache/$screen.json"
python3 "$reader" export "$file" --parent "$parent" --version "$sha" --node "$screen" --out "$cache/$screen-ref.png"
```

Read the summary first. Query the saved context selectively for explicit properties,
derived bounds, tokens, text, components, variables, fonts and assets. Check `missing` for absent design decisions such as breakpoints. Resolve `truncated`
results with smaller child reads and record unsupported properties. Check `missing_fonts`
per selected screen. If substitution affects the result, obtain a faithful reference or
leave the affected visual verdict open. Match the full frame's point dimensions at 1×.
Use the native app captures, geometry helper and visual review from the comparison skill.
FigCraft's browser comparison alone cannot establish iOS fidelity.

## Exact assets

At stage 2 or during an explicit asset import, inspect the selected artwork's own context
and reference before exporting it. Use the exact layer, including masks and effects.
For an SVG or PDF use 1× and preserve painted bounds. For raster or mixed artwork use a
3× PNG, verify its bounds and feed the verified export to the existing imageset generator.

```sh
python3 "$reader" export "$file" --parent "$parent" --version "$sha" --node "$icon" --out "$cache/$icon.svg"
python3 "$reader" export "$file" --parent "$parent" --version "$sha" --node "$art" --scale 3 --out "$cache/$art-3x.png"
```

Inspect SVG safety and rendering before use. Keep export hashes and node IDs. Never substitute
an archive thumbnail, an unadjusted image fill or a screenshot for production artwork.

## Alternative engine

If CLI access is absent, a registered [FigCraft MCP](https://github.com/storytold/figcraft/blob/main/docs/mcp.md)
can provide the same evidence. Use an isolated headless session with the saved input inside
the read root and only the private output folder writable. Verify the pin before and after
reads. Open the exact saved file with `open_file`, check for stale tabs or repairs, and verify
the selected IDs with `get_node`. Use `design_context` for each required child, `export`
with explicit IDs and scale for full PNG references and exact artwork, and `screenshot` only
when the returned size is sufficient. Check warnings and truncation. Avoid writes to the
design, arbitrary commands and unsaved window selections. If neither engine is available,
keep the local inventory and report the missing context, render or export capability.
