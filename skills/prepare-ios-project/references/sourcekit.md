# Local SourceKit-LSP setup

During full preparation of a trusted Xcode checkout, configure navigation automatically after the first successful local build. Skip review, instructions-only work, CI, and pure SwiftPM packages. For SwiftPM, use the package root directly. Keep established project tooling and manual configurations intact.

## Bind the successful build

Run [configure_sourcekit.py](../scripts/configure_sourcekit.py) from the directory where local Swift searches start. Resolve the script from this skill's directory. Use the exact container and scheme selected in discovery. For generated projects, run after generation. Pick one active development scheme per checkout. Ask only when the build leaves a consequential choice unresolved.

```sh
python3 "<skill-dir>/scripts/configure_sourcekit.py" --workspace "<path>.xcworkspace" --scheme "<scheme>"
```

For a project build, replace `--workspace` and its value with `--project "<path>.xcodeproj"`. For isolated or custom DerivedData, append `--derived-data "<actual DerivedData directory>"` from that build. Use a retained build directory containing the index. Temporary runner output that has already been removed cannot support navigation.

The helper uses the installed `xcode-build-server`, validates the generated file and keeps new `buildServer.json` files out of Git. Never stage absolute machine paths. Keep existing files, including tracked, symlinked and manually edited configurations. Report mismatches and confirm any replacement separately. If tools are absent, report the missing prerequisite and continue independent checks. Do not install global tools, change the selected Xcode, or add a CI dependency.

## Verify

- Run `~/.local/bin/swift-index doctor` when available. Check that the scheme matches the build. Use `swift-index search NAME --limit 5 --json` to locate a declaration with a known cross-file caller. Run `swift-index refs FILE:LINE:COLUMN --semantic` at the declaration and `swift-index definition FILE:LINE:COLUMN` at the call. Use 1-based UTF-8 byte columns. Confirm both directions. Exit 3 or name-only candidates leave navigation unverified.
- Without that wrapper, check definition and references through an available SourceKit-LSP client. Report a missing client or suitable example as unverified. Keep build and test results separate.
- Check Git status and ignore rules. On a rerun the selected configuration must stay unchanged. In the existing local setup instructions record how to repeat the binding for a fresh checkout after building. Keep machine-specific paths out of shared docs.
