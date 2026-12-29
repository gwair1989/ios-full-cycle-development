# Create the Xcode image set

Write verified exports to a temporary directory, not into the repository root. Choose the existing catalog assigned to the affected target, then run the bundled generator from this skill directory:

```zsh
scripts/generate_xcode_imageset.zsh \
  --input "/absolute/path/to/exported-file" \
  --catalog "/absolute/path/to/Assets.xcassets" \
  --name "projectAssetName"
```

When the catalog uses an existing group directory, pass its path relative to the catalog:

```zsh
scripts/generate_xcode_imageset.zsh \
  --input "/absolute/path/to/exported-file" \
  --catalog "/absolute/path/to/Assets.xcassets" \
  --group "Feature/Artwork" \
  --name "projectAssetName"
```

Never create or guess a group solely to organize this import. Reuse an existing group and inspect its `Contents.json` plus ancestor groups to determine whether it provides a namespace.

For PNG input, treat the input as 3x and create:

- `projectAssetName.png` at 1x
- `projectAssetName@2x.png` at 2x
- `projectAssetName@3x.png` at 3x
- `Contents.json` with universal 1x, 2x, and 3x slots

For SVG or PDF input, copy one 1x vector file and create `Contents.json` with vector preservation enabled.

Set rendering intent explicitly when the design or project convention requires it:

- Pass `--rendering-intent template` for a monochrome tintable asset.
- Pass `--rendering-intent original` for artwork that must retain its colors.
- Omit the option to preserve Xcode's default behavior. During a safe replacement, inherit a supported existing intent when the option is omitted.

If the design supplies light, dark, high-contrast, language-direction, device, or other appearance variants, do not collapse them into this one-input generator. Build the complete variant image set by following the project's existing catalog structure, then validate every slot and build the target.

The generator refuses to overwrite an existing `.imageset`. Inspect the existing asset and its references first. Pass `--replace` only when replacement is within the user's requested change and the chosen catalog and asset name have been verified. Replacement is allowed only for a plain image set shaped like this generator's output, optionally with a supported rendering intent. The generator must refuse appearances, localization, compression settings, device variants, other metadata, or untracked files so nothing can be silently discarded.
