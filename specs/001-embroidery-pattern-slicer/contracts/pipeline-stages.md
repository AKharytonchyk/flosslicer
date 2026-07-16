# Contract: Pipeline Stages

**Feature**: 001-embroidery-pattern-slicer

The pipeline is the library's core contract. Each stage is a **pure function**: same
inputs + same config fields ⇒ same output. A stage may read only the outputs of
earlier stages. Every stage is runnable and testable in isolation (via `cli
stage <name>`), and memoized on a hash of `(input artifact hashes + the config
fields it reads + stage version)`. Types below reference the frozen contracts in
[../data-model.md](../data-model.md).

## Common conventions

- Signature shape: `run(inputs…, cfg: RunConfig, *, rng: Generator, cache: Cache)
  -> Output`. The `rng` is derived once from `cfg.seed`.
- Determinism: no wall-clock, no unseeded RNG, no hash-order iteration; tie-breaks
  sort on total keys.
- Units: inputs/outputs carry mm for physical geometry; grid pixels only on raster
  artifacts.
- Failure: stages raise typed errors (e.g., `UnsupportedImage`, `EmptyPlan`) that
  adapters translate to CLI exit codes / HTTP status.

## Stage 0 — enrich *(optional, capability-gated)*

```
enrich(image: SourceImage, cfg.enrich, device) -> EnrichArtifacts
```
- Runs selected models (matte / semantic / depth) at the tier-selected variant.
- Writes each output to disk; returns refs + provenance; hashes into the cache.
- Fallback: if ML off/unavailable → returns empty EnrichArtifacts (no error); every
  requested assist degrades to its classical/manual path downstream.
- Cache key: `image hash + enrich flags + model_variant + device class`.

## Stage 1 — preprocess

```
preprocess(image, enrich?, cfg) -> (DerivedParams, lab_image)
```
- Thread-width calibration → DerivedParams (w, px_per_mm, grid, density,
  min_region_area, blur_scale).
- Resize to working grid; edge-preserving denoise (bilateral/guided); apply enrich
  matte if present else full frame / manual mask; convert to CIELAB.
- Cache key: `image hash + matte ref + size + thread + oversample_k`.

## Stage 2 — palette

```
palette(lab_image, ThreadPalette, cfg) -> PaletteResult
```
- Build ColorHierarchy once (over-segment → weighted agglomerative merge).
- Cut at `cfg.target_colors` (monotone); snap clusters to nearest DMC by CIEDE2000
  (KD-tree prefilter + exact re-rank); detect collisions; apply per-cluster overrides
  and `leave_as_fabric`; compute coverage + match stats + `distinct_count`.
- Cache key: `lab_image hash + target_colors + cluster overrides + catalog`.
- Note: the hierarchy sub-result is cached independently of N so dragging N reuses it.

## Stage 3 — segment

```
segment(indexed_image, DerivedParams, labels?) -> list[Region]
```
- Connected components on the indexed image (optional SLIC first); merge sub-min-area
  regions into nearest neighbor via a region-adjacency graph; attach semantic labels.
- Cache key: `indexed_image hash + min_region_area + slic flag`.

## Stage 4 — vectorize

```
vectorize(regions) -> list[Region]  # rings/holes/veins in mm
```
- Marching-squares contours → Shapely → Douglas-Peucker simplify (tolerance ∝ w) →
  light smoothing; extract interior vein polylines where needed.
- Cache key: `regions hash + simplify tolerance`.

## Stage 5 — direction

```
direction(regions, lab_image, depth?, cfg) -> list[DirectionField]
```
- `simple`: one angle per region from PCA of the mask.
- `flow`: solve Laplace `∇²θ = 0` on a double-angle field, constrained by the image
  structure tensor + boundary; add depth-gradient constraint if a depth map exists.
- Cache key: `regions hash + direction_mode + depth ref + per-region handles`.

## Stage 6 — stitch

```
stitch(regions, directions, DerivedParams, cfg, rng) -> list[Region]  # + Stitch lists
```
- Select a fill-style generator per region (shape/size/label; overridable); generate
  stitches; a region may be filled, stroked, or both.
- Clamp every stitch to length limits; validate density (physical realizability);
  populate `stitch_count`.
- Cache key: `regions+directions hash + fill_style overrides + density + seed`.

## Stage 7 — order

```
order(regions_with_stitches, rng) -> StitchPlan
```
- Group by thread color (minimize re-threading); order regions within a color by
  nearest-neighbor + 2-opt over centroids; assemble ordered stitches; record jumps
  and color-change count.
- Cache key: `regions+stitches hash + seed`.

## Stage 8 — export

```
export(plan: StitchPlan, palette: PaletteResult, kind) -> ExportArtifact
```
- `chart_pdf`: numbered regions + per-region direction arrows + style marks (ReportLab).
- `legend`: thread legend / shopping list with coverage, match quality, estimated
  amounts (all estimates labeled).
- `plan_json`: StitchPlan serialized for the preview.
- `machine_pes` / `machine_dst`: optional via pyembroidery; `available=false` (not an
  error) when unsupported for the setup.
- Cache key: `plan hash + palette hash + export kind + machine format`.

## Runner

```
runner.slice(image, cfg, mode) -> StitchPlan          # composes stages 0..7
runner.run_stage(name, …) -> StageOutput              # isolation runs
```
- Composes stages with the stage cache; records per-stage timing; `mode=draft` uses a
  lower `oversample_k` / cheaper settings and stops at the preview layers; `mode=full`
  runs the complete plan.
- Guarantees incremental re-slice: only stages whose cache key changed recompute.
