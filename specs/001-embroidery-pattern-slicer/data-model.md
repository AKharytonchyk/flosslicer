# Data Model: Image-to-Embroidery Pattern Slicer

**Feature**: 001-embroidery-pattern-slicer · **Date**: 2026-07-15

These are the **frozen contracts** (Pydantic v2 models in `backend/src/flosslicer/
models/`). They are the single source of truth; stages, CLI, API, and UI types all
derive from them. Freeze this module before implementing stages (Constitution
Principle I). All physical quantities are in **millimeters**; pixels appear only as
internal grid dimensions on artifacts. Field lists below are conceptual (name — type
— meaning/validation), not final code.

---

## Configuration

### SizeSpec
- `mode` — enum `wh | hoop`.
- `width_mm`, `height_mm` — float > 0 (when `mode=wh`).
- `hoop_diameter_mm` — float > 0 (when `mode=hoop`; a square fit is derived).
- Validation: exactly the fields for the chosen `mode` are set; positive.

### ThreadSpec
- `catalog` — string, default `"dmc"` (must resolve to a loaded catalog).
- `strands` — int in 1..6.
- Validation: strands within catalog's supported range.

### RunConfig  *(the one object that drives a run)*
- `size` — SizeSpec.
- `thread` — ThreadSpec.
- `target_colors` — int in ~2..64 (the requested palette size N).
- `oversample_k` — float ≈ 2–3 (working-resolution oversample).
- `direction_mode` — enum `simple | flow`.
- `enrich` — EnrichConfig (see below); default all-off.
- `overrides` — Overrides (per-cluster + per-region; see below).
- `seed` — int (the single seed; drives ALL randomness).
- `mode` — enum `draft | full`.
- Validation: `target_colors` within bounds; seed present; enrich flags only
  requested where a fallback exists.

### EnrichConfig
- `matte` — enum `off | auto | manual`.
- `manual_mask_ref` — optional artifact ref (when `matte=manual`).
- `semantic` — bool (auto-label areas).
- `depth` — bool (form-following direction).
- `model_variant` — enum `full | small` (tier-selected; overridable).
- Rule: any `auto`/`true` value must have a classical fallback path.

### DerivedParams  *(computed in preprocess from thread width; not maker-entered)*
- `w_mm` — float, effective stitched line width (labeled **estimate**).
- `px_per_mm` — float = `oversample_k / w_mm`.
- `grid_w`, `grid_h` — int working-grid pixels = `size × px_per_mm`.
- `density_per_mm` — float = `1 / (0.85 · w_mm)` (fill rows per mm).
- `min_region_area_mm2` — float ≈ `(2·w_mm)²`.
- `blur_scale_mm` — float ≈ `w_mm`.
- `is_estimate` — bool = true (all values derived from the width estimate).

---

## Image & enrich artifacts

### SourceImage
- `ref` — content-addressed path/hash of the uploaded raster.
- `orig_w_px`, `orig_h_px` — int (original pixels, internal).
- `format` — enum `jpeg | png | …`.
- Validation: decodable raster; rejected clearly if corrupt/unsupported.

### EnrichArtifacts  *(stage 0 output; frozen to disk, hashed into cache)*
- `matte_ref` — optional grayscale mask artifact (foreground vs background).
- `labels_ref` — optional per-pixel semantic label map + label legend.
- `depth_ref` — optional depth map artifact.
- `model_ids` — record of which model + variant + runtime produced each (provenance).
- `is_estimate` — bool = true.
- Rule: absence of any field ⇒ downstream uses the classical/manual fallback.

---

## Color & palette

### ThreadColor  *(one catalog entry; data from `palettes/dmc.json`)*
- `code` — string (e.g., DMC "310").
- `name` — string (e.g., "Black").
- `srgb` — (r,g,b) 0..255.
- `lab` — (L,a,b) precomputed for matching.

### ThreadPalette
- `catalog` — string id.
- `threads` — list[ThreadColor].
- Derived: KD-tree over `lab` for nearest-candidate prefilter.

### ColorHierarchy  *(built once in palette; enables monotone cuts)*
- `leaves` — list of base color clusters (Lab centroid + pixel weight).
- `merges` — dendrogram: ordered list of `(child_a, child_b) → parent` with merge
  distance, weighted by pixel count.
- Invariant: cutting at N yields clusters that are unions of cuts at any M > N
  (**monotone**; 16→8 only merges).

### PaletteCluster
- `id` — stable int.
- `lab_centroid` — (L,a,b).
- `coverage` — float 0..1 (pixel fraction).
- `thread` — ThreadColor (auto-snapped) — nullable when `leave_as_fabric`.
- `thread_override` — optional ThreadColor (maker swap).
- `match_delta_e` — float CIEDE2000 to chosen thread (**estimate**, → match quality).
- `leave_as_fabric` — bool (excluded from stitching + shopping list).

### PaletteResult  *(palette stage output; feeds all three preview layers)*
- `hierarchy` — ColorHierarchy.
- `clusters` — list[PaletteCluster] at the current cut N.
- `indexed_ref` — cut-at-N indexed image artifact (cluster id per grid pixel).
- `requested_n` — int (target).
- `distinct_count` — int (TRUE distinct threads after snapping/collisions;
  ≤ requested_n).
- `collisions` — list of cluster-id groups that snapped to the same thread.
- Rule: `distinct_count` is reported honestly, never padded to `requested_n`.

---

## Geometry, direction, stitches

### Region  *(segment + vectorize output; the unit of per-region control)*
- `id` — stable int.
- `cluster_id` — which PaletteCluster/thread it belongs to.
- `outer` — polygon ring in mm (Shapely-compatible coords).
- `holes` — list of interior rings in mm.
- `veins` — list of interior polylines in mm (for stroke/open-mesh).
- `area_mm2` — float ≥ `min_region_area_mm2` (sub-min regions are merged away).
- `semantic_label` — optional string (from enrich; seeds default style).
- `fill_style` — FillStyle (auto default, overridable).
- `render_mode` — enum `fill | stroke | fill_and_stroke`.
- `direction` — DirectionField.
- `stitch_count` — int (populated after stitch; shown in the inspector).

### FillStyle
- `kind` — enum `satin | long_and_short | open_mesh | seed_scatter | french_knots |
  stroke_only`.
- `params` — style-specific (e.g., open_mesh: density, angle_spread, min_length,
  center_bias; long_and_short: stagger, jitter, row_spacing derived from density).
- Rule: chosen automatically from shape/size/label; any value is maker-overridable.

### DirectionField
- `mode` — enum `simple | flow`.
- `angle_deg` — float (when `simple`).
- `field_ref` — artifact ref to a per-grid double-angle vector field (when `flow`).
- `handle` — optional maker nudge (angle offset / seed vector) for declarative tuning.

### Stitch
- `kind` — enum `run | satin | knot | seed`.
- `points` — list of (x_mm, y_mm) (2 for a straight stitch; 1 + marker for a knot).
- `thread_code` — string.
- Validation: every segment length within `[min_len, max_len]`; density within limits.

### StitchPlan  *(final planned artifact; the preview + export source)*
- `regions` — list[Region] (with resolved styles/directions/counts).
- `order` — ordered list of region ids grouped by thread color.
- `stitches` — ordered list[Stitch] following `order`, with jumps recorded.
- `color_changes` — int (re-threading count).
- `totals` — per-thread stitch counts + estimated lengths.
- `config_hash`, `seed` — provenance for reproducibility.
- Invariant: regenerating from the same (SourceImage, RunConfig, frozen
  EnrichArtifacts) yields a byte-identical StitchPlan.

---

## Outputs & project

### ExportArtifact
- `kind` — enum `chart_pdf | legend | plan_json | machine_pes | machine_dst`.
- `ref` — path to the produced file.
- `available` — bool (machine kinds may be unavailable → reported, not fatal).
- Rule: chart/legend/plan_json always available; machine files optional.

### ShoppingListItem  *(rows of the legend/shopping list)*
- `thread` — ThreadColor.
- `coverage` — float 0..1.
- `match_quality` — label derived from `match_delta_e` (**estimate**).
- `estimated_amount` — value + unit (e.g., skeins) (**estimate**).

### Project  *(save/reopen unit)*
- `source` — SourceImage (ref + hash).
- `config` — RunConfig (incl. seed).
- `overrides` — Overrides (per-cluster thread/leave-as-fabric; per-region
  style/render_mode/direction handle).
- `enrich_artifacts` — refs to frozen EnrichArtifacts (if any).
- `schema_version` — int.
- Invariant: reopening + regenerating with unchanged fields reproduces the plan
  exactly.

---

## Stage input/output & cache keys

| Stage | Reads (inputs) | Config fields in cache key | Produces |
|-------|----------------|----------------------------|----------|
| 0 enrich *(opt)* | SourceImage | `enrich.*`, `model_variant`, device | EnrichArtifacts (frozen) |
| 1 preprocess | SourceImage, EnrichArtifacts? | `size`, `thread`, `oversample_k`, matte source | DerivedParams + Lab working image |
| 2 palette | Lab image, ThreadPalette | `target_colors`, `overrides.clusters`, catalog | PaletteResult (hierarchy + cut@N + stats) |
| 3 segment | indexed image, DerivedParams, labels? | `min_region_area`, SLIC on/off | list[Region] (pre-vector) |
| 4 vectorize | regions (raster masks) | simplify tolerance (∝ w) | Region rings/holes/veins in mm |
| 5 direction | regions, Lab image, depth? | `direction_mode`, per-region handle | DirectionField per region |
| 6 stitch | regions, directions, DerivedParams | `fill_style` overrides, density, `seed` | Stitch lists per region + counts |
| 7 order | regions + stitches | (color grouping; `seed` for tie-breaks) | ordered StitchPlan + jumps |
| 8 export | StitchPlan, PaletteResult | export kind, machine format | ExportArtifact(s) |

**Cache invalidation summary**: changing `target_colors` or cluster overrides
invalidates from **stage 2** down (instant color tuning). Changing `size`, `thread`,
or `oversample_k` changes `DerivedParams` and invalidates from **stage 1** down (the
heavier re-slice). Toggling an enrich flag invalidates from **stage 0/1** down.
