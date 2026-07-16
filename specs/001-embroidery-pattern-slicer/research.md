# Research: Image-to-Embroidery Pattern Slicer

**Feature**: 001-embroidery-pattern-slicer · **Date**: 2026-07-15

The tech direction supplied with `/speckit-plan` pre-decided the stack and
algorithms. This document records those decisions in Decision / Rationale /
Alternatives form and resolves the handful of sub-choices that were left open
(PDF library, CLI framework, determinism pinning, CIEDE2000 nearest-thread search,
flow-field angle representation, deterministic scatter, async job model). No open
`NEEDS CLARIFICATION` items remain.

---

## 1. Backend language & deterministic core stack

**Decision**: Python 3.12. Base (GPU-free, model-free) stack: NumPy, SciPy,
OpenCV-headless, scikit-image, scikit-learn, Shapely, Pillow.

**Rationale**: Python-first per the constitution; this set covers image I/O
(Pillow), array math (NumPy/SciPy), color/segmentation/morphology (scikit-image),
clustering (scikit-learn), computational geometry (Shapely), and fast CV
primitives (OpenCV). `opencv-python-headless` avoids GUI/Qt dependencies unsuitable
for a mini-PC/server context.

**Alternatives considered**: Rust/C++ core (rejected — not Python-first, higher
cost for a hobby tool); Pillow-only (rejected — lacks segmentation/geometry).

## 2. Determinism strategy (Principle V)

**Decision**: A single integer `seed` on `RunConfig` constructs one
`numpy.random.Generator` (PCG64) that is threaded explicitly into every stochastic
step (k-means init, stagger/jitter, Poisson-disk scatter, tie-breaks). All
tie-breaks sort on explicit, total keys (never hash order). For the golden and
determinism suites, thread counts are pinned (`OMP_NUM_THREADS=1`,
`OPENBLAS_NUM_THREADS=1`) and `cv2.setNumThreads(0)` to remove BLAS/OpenCV
nondeterminism; scikit-learn KMeans uses fixed `random_state` and `n_init`.

**Rationale**: Byte-identical output requires eliminating ambient nondeterminism
(wall-clock, unseeded RNG, parallel reduction order). A single seed source keeps
reproduction trivial and auditable.

**Alternatives considered**: Global `np.random.seed` (rejected — not thread-safe,
leaks across stages); tolerating small numeric drift (rejected — breaks
byte-identical goldens).

## 3. Stage cache (powers fast re-slice, Principle I & VIII)

**Decision**: A content-addressed cache. Each stage declares the exact config
fields it reads; its cache key is a stable hash of `(hashes of upstream input
artifacts + those config field values + stage version)`. Artifacts (arrays, JSON,
enrich outputs) are stored on disk keyed by hash. Changing N invalidates
`palette` and everything downstream only; changing thread/finished size changes
`DerivedParams`, invalidating from `preprocess` down.

**Rationale**: This is exactly what makes color tuning instant and thread changes an
explicit heavier re-slice. Content addressing makes the cache correct across process
restarts and enables reproducibility.

**Alternatives considered**: In-memory LRU only (rejected — lost on restart, can't
back project regeneration); timestamp/mtime invalidation (rejected — not
content-correct).

## 4. Thread-width calibration (in `preprocess`, Principle VI)

**Decision**: From finished extent S (mm) and strand count, estimate effective
stitched line width `w` (mm): single DMC strand ≈ 0.4 mm, +≈0.3 mm per added strand
(≈0.7 @2, ≈1.0 @3, ≈1.8 @6). Expose `w` as a labeled estimate the maker can
recalibrate from a stitched swatch. Derive: `px_per_mm = k / w` (oversample
k ≈ 2–3); `grid = S * px_per_mm`; fill row spacing ≈ `0.85·w` → `density = 1/(0.85·w)`;
`min_feature_width ≈ 2w` → `min_region_area ≈ (2w)²`; preprocess blur scale ≈ `w`.

**Rationale**: Makes the thread the nozzle: resolution, density, and minimum feature
all follow from `w`, so the pipeline never chases sub-stitch detail. Blurring at
scale `w` up front stops the segmenter from producing specks it cannot render.

**Alternatives considered**: Fixed DPI independent of thread (rejected — violates
Principle VI); asking the maker for raw pixel resolution (rejected — pixels are
internal).

## 5. Palette: monotone color hierarchy + DMC snapping

**Decision (hierarchy)**: Over-segment colors once (fine k-means / mini-batch or
SLIC superpixel means), then agglomeratively merge the two nearest clusters in
CIELAB (Ward-like, weighted by pixel count) into a dendrogram. Cutting the tree at
any N is O(N) and **monotone**: 16→8 merges existing clusters, never reshuffles.
The stage outputs the dendrogram + the cut-at-N indexed image + coverage/match
stats so the UI derives all three preview layers from one computation.

**Decision (DMC snap)**: Snap each cut cluster's Lab centroid to the nearest thread
by CIEDE2000. Use a KD-tree over catalog Lab as a fast Euclidean prefilter to get
the k nearest candidates, then pick the minimum by exact CIEDE2000 among them.
Detect collisions (two clusters → one thread) and report the true distinct count.
Per-cluster thread override and a `leave_as_fabric` flag are honored here.

**Rationale**: Agglomerative merging is what guarantees the "16→8 merges coherently"
UX (Principle VIII). CIEDE2000 is perceptually accurate but not a metric, so a
Euclidean-Lab KD-tree prefilter + exact re-rank keeps it fast and correct. Palettes
are DATA (`dmc.json`), never code, so adding a catalog is a data change.

**Alternatives considered**: Re-running flat k-means per N (rejected — reshuffles,
non-monotone); pure Euclidean-Lab nearest (rejected — perceptually worse matches);
CIEDE2000 brute force over the whole catalog per cluster (acceptable but slower;
prefilter is a cheap win).

## 6. Segment & vectorize

**Decision**: `segment` runs connected components on the indexed image (optionally
SLIC first for cleaner boundaries), then merges any region below `min_region_area`
into its nearest neighbor via a region-adjacency graph; semantic labels (if enrich
ran) attach to regions to seed default styles. `vectorize` extracts contours with
marching squares, converts to Shapely polygons, simplifies with Douglas-Peucker,
lightly smooths, and expresses rings in mm; interior polylines (veins) are extracted
where needed.

**Rationale**: Standard, deterministic CV/geometry; RAG merge enforces Principle VI
(no sub-min regions). Shapely gives robust polygon ops for later stitch planning.

**Alternatives considered**: Marker-based watershed (kept as a possible future
refinement); pixel-grid stitching without vectorization (rejected — no clean
contours/veins, worse chart output).

## 7. Direction field

**Decision**: Simple mode — one angle per region from PCA of the region mask. Flow
mode — a smooth orientation field solving Laplace `∇²θ = 0` as a sparse linear
system (scipy.sparse; conjugate-gradient or sparse direct solve), constrained by the
image structure tensor and the region boundary. Angles are carried as a
**double-angle unit vector** `(cos 2θ, sin 2θ)` so 0 and π identify (orientation, not
direction) and averaging/diffusion is wrap-safe. If an enrich depth map exists, its
gradient is added as a constraint so stitches follow implied 3D form.

**Rationale**: This is the embroidery analogue of a slicer's infill-direction field.
Laplace smoothing yields the flowing fields petals/fur/sea need; the double-angle
trick avoids the classic orientation-wraparound bug.

**Alternatives considered**: Per-pixel structure tensor with no smoothing (rejected —
noisy, jittery stitches); heat-method geodesic fields (heavier; deferred).

## 8. Stitch: fill-style library (Principle VI)

**Decision**: One deterministic generator per style, selected per region from
shape/size/label and overridable:
- **satin column** — skeleton → two rails → zig-zag at `density` (narrow shapes).
- **long-and-short** — rows perpendicular to the direction field with seeded
  staggered/jittered lengths that interlock; blend across color seams (broad
  shading).
- **open-mesh/scribble** — stroke the contour, then seeded sampling of straight
  chords between boundary points (density, angle-spread, min-length, optional center
  bias); no area fill, no direction field.
- **seed/scatter** — seeded Poisson-disk (Bridson) points → short strokes.
- **french knots** — seeded Poisson-disk points → knot markers.
- **stroke only** — contour + vein polylines as running/back-stitch lines.
A region may be filled, stroked, or both. Every stitch is clamped to length limits;
density is validated for physical realizability.

**Rationale**: Matches the craft's real fill vocabulary; per-style generators keep
each testable in isolation and independently overridable.

**Alternatives considered**: A single parametric fill (rejected — cannot express
French knots vs satin vs open-mesh); random (non-Poisson) scatter (rejected — clumps,
non-deterministic feel).

## 9. Order

**Decision**: Group regions by thread color to minimize re-threading; within a color,
order regions by nearest-neighbor then 2-opt improvement over centroids; record jump
stitches between regions.

**Rationale**: Fewer color changes and shorter travel match how a maker actually
stitches and how a machine file should be sequenced. NN+2-opt is a cheap, good-enough
TSP heuristic for hundreds–thousands of regions.

**Alternatives considered**: Exact TSP (rejected — overkill); no ordering (rejected —
excess re-threading, messy jumps).

## 10. Export — chart PDF library

**Decision**: ReportLab for the printable chart (numbered regions, direction arrows,
per-region marks) and the thread legend/shopping list. StitchPlan is also emitted as
JSON for the preview. Machine files (PES/DST) via pyembroidery, optional.

**Rationale**: ReportLab is the mature, dependency-light, deterministic PDF generator
for programmatic vector layout; it draws polygons/arrows/text directly without a
browser. pyembroidery is the standard open library for embroidery file formats and is
small enough to keep in the base install (export is optional at runtime, not a heavy
dep).

**Alternatives considered**: WeasyPrint/HTML→PDF (rejected — pulls a large rendering
stack, harder to place vector arrows deterministically); matplotlib PDF (usable but
heavier and awkward for precise mm layout).

## 11. CLI framework

**Decision**: Typer.

**Rationale**: Ergonomic, type-hint-driven command definitions with good help output;
lets every stage and the full run be exposed cleanly (Principle II). One small, well
scoped dependency (built on Click).

**Alternatives considered**: stdlib `argparse` (zero-dependency; viable fallback if we
later want to drop Click, but more boilerplate for the many subcommands here).

## 12. API — draft vs full, async jobs

**Decision**: FastAPI + Uvicorn, Pydantic v2. A synchronous `draft` slice endpoint
returns the palette-down preview quickly; full-quality slices run as async jobs with
a progress-reporting job store. Because the app is single-user/single-machine, the
job store is a simple in-process registry (no broker/DB).

**Rationale**: Matches Principle VIII (instant draft, honest async full). Pydantic v2
models are the same contracts the library uses, so the API is a thin serializer.

**Alternatives considered**: Celery/Redis queue (rejected — heavyweight for one
local user); making everything synchronous (rejected — long full runs would block).

## 13. Frontend

**Decision**: Vite + React + TypeScript, Tailwind, Zustand, react-dropzone. Flat and
simulation previews render on `<canvas>`; the numbered/arrowed chart overlay uses
SVG. The UI only calls the API and renders — no algorithm logic (Principle II).
Client types mirror the backend Pydantic contracts.

**Rationale**: Lightweight, well-understood SPA stack; Zustand is minimal global
state for the slice/config/preview; canvas suits pixel previews while SVG suits
crisp printable overlays.

**Alternatives considered**: Redux (rejected — heavier than needed); server-rendered
UI (rejected — the preview is highly interactive/local).

## 14. Deterministic scatter (Poisson-disk)

**Decision**: Bridson's algorithm driven by the run's seeded `Generator`, producing
blue-noise points for seed/scatter and french-knot fields.

**Rationale**: Even, non-clumping distribution that looks hand-placed, and fully
deterministic under the seed.

**Alternatives considered**: Uniform random points (rejected — clumps); fixed grid
(rejected — looks mechanical).

## 15. Optional ML enrich — models, licenses, runtime matrix (Principle III & IV)

**Decision (models, all safetensors)**:
- Subject matte: **BiRefNet (Apache-2.0)** as the default (open-source-friendly).
  RMBG-2.0 is higher quality but **source-available / non-commercial** — supported
  but license-flagged, not default.
- Click/auto region select: **SAM2** (tap-to-segment; supports per-region restyle UX).
- Semantic labels (sky/water/sand/foam/foliage): **SegFormer** or
  **Mask2Former/OneFormer** (ADE20k).
- Form-following direction: **Depth Anything V2** (depth gradient → stage 5 constraint).

**Decision (runtime by tier, chosen at startup by capability detection)**:
- Apple Silicon: PyTorch `device="mps"` (or Core ML / MLX). Full/HR models.
- Linux + ROCm (gfx1100 / RX 7900 XTX): PyTorch-ROCm (ROCm 7.x, Linux only). **Do not**
  use ONNX Runtime's ROCm EP (removed in ORT 1.23) — use torch-ROCm.
- Intel N150 / CPU-only: OpenVINO on CPU/iGPU with SMALL variants (SegFormer-B0,
  SAM2-tiny, BiRefNet-lite, Depth-Anything-V2-small) at reduced resolution, OR ML
  disabled → manual matte + geometry default styles + 2D flow.
- One device-selection helper resolves `hip/cuda → mps → openvino(cpu/igpu) → cpu`.
  safetensors is backend-agnostic; only the runtime differs.

**Rationale**: Enrichment only. Every model output is frozen to disk and hashed into
the cache (Principle IV), so the deterministic planner and reproduction never depend
on re-running a model. The classical core must pass all tests with no torch installed.

**Alternatives considered**: RMBG-2.0 as default (rejected for licensing);
ONNX-Runtime everywhere (rejected — ROCm EP removed; torch-ROCm is the supported
path); bundling models in the base install (rejected — violates "ml is an optional
extra").

## 16. Project persistence & regeneration (Principle V)

**Decision**: A project file (JSON) stores the source image reference (path + content
hash), the full `RunConfig` (including seed), per-cluster and per-region overrides,
and references to any frozen enrich artifacts. Reopening + regenerating replays the
pipeline against the same cache/artifacts to reproduce a byte-identical plan.

**Rationale**: Freezing enrich artifacts and pinning the seed is what lets a saved
project regenerate exactly, even though a model may be internally non-deterministic.

**Alternatives considered**: Storing the finished StitchPlan only (kept as an export,
but the project stores inputs+overrides so any downstream setting can still be
re-tuned and re-sliced).
