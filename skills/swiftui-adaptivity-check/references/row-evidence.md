# Choose evidence for each matrix row

- **Actual design/mock matching the app appearance available:** use recorded provenance/pin and run the shared helper when
  `sips` is available. Only rows with real references enter the batch plan:

  ```bash
  python3 <shared-root>/scripts/design_geometry.py batch \
    --plan <artifact-root>/reports/matrix.json --project-root <project-root> \
    --out <artifact-root>/reports/matrix-result.json
  ```

  Use the [design geometry plan](../../_ios-full-cycle-shared/references/design-geometry.md).
  Record `render_scale` and `mock_scale` per pair using native pixels per point. Include
  measured `elements` for required labels, icons and controls when available. Check clipping
  parents inside artwork as well as the viewport. Record actual markers, JSON, OCR coverage
  and any missing measurements. Compare the structural grid only at matching logical sizes.
  Follow the [design source contract](../../_ios-full-cycle-shared/references/design-source.md) only when fetching new evidence.
- **No matching design/mock, or no `sips`:** mark geometry `not-run` with its reason. Inspect **every
  row** against native bounds/project invariants. Do not fabricate a design from another render,
  stretch a reference-device capture into a mock, or emit a mechanical clean marker.
  Direct review is a complete supported validation path.
