# Feature Specification: Image-to-Embroidery Pattern Slicer

**Feature Branch**: `001-embroidery-pattern-slicer`

**Created**: 2026-07-15

**Status**: Draft

**Input**: User description: "Build flosslicer, a tool that turns a photograph or drawing into a stitchable satin-stitch / needle-painting pattern (вышивка гладью) — a slicer for hand embroidery."

## User Scenarios & Testing *(mandatory)*

The maker is a single hobby embroiderer working on their own machine with their own
images. Every scenario below is framed from that maker's point of view. The
guiding metaphor is a 3D slicer: the maker adjusts declarative settings and
re-slices; they never place or drag individual stitches.

### User Story 1 - Slice an image into a color plan (Priority: P1)

The maker uploads an image, sets the finished size (width × height in mm, or a hoop
diameter), picks the thread size (number of strands), chooses a palette size N, and
presses Slice. They see the image repainted in N real threads (flat quantized
preview) alongside a palette strip that doubles as a shopping list: each thread's
code and name, its percent coverage, a match-quality indicator, and an estimated
amount to buy.

**Why this priority**: This is the product's spine and the minimum that delivers
standalone value. Even with nothing else, the maker learns "what will my image look
like in thread, and what do I buy?" — the hardest planning decision in the craft.

**Independent Test**: Upload a flower photo, set 150 × 150 mm and 2 strands, set
N = 12, press Slice. Confirm a repainted preview appears and a palette strip lists
up to 12 real threads with codes, names, coverage %, match quality, and buy
estimates.

**Acceptance Scenarios**:

1. **Given** a supported image, a finished size, and a thread size, **When** the
   maker sets N = 12 and presses Slice, **Then** the image is reduced to at most 12
   colors, each mapped to the closest real thread, and a flat quantized preview is
   shown.
2. **Given** a completed slice, **When** the maker views the palette strip, **Then**
   each thread shows its catalog code, name, percent coverage, a match-quality
   indicator, and an estimated amount to buy.
3. **Given** two requested color clusters that snap to the same real thread,
   **When** the slice completes, **Then** the tool reports the true distinct thread
   count next to the requested target N (e.g., "10 distinct / 12 requested") rather
   than fabricating 12.
4. **Given** the finished size and thread size, **When** the slice runs, **Then**
   the working resolution and smallest resolvable feature are derived from thread
   width, and no detail finer than a single stitch is produced.

---

### User Story 2 - Tune the palette interactively (Priority: P2)

The maker drags the palette size N up and down and watches the flat preview update
live. Reducing N visibly merges similar colors into one another (rather than
reshuffling the whole palette), so the maker can see which colors collapse into
which. The maker can override any cluster's auto-picked thread with one they own,
and mark any cluster as "leave as fabric" (unstitched background).

**Why this priority**: Choosing how few threads can carry the image is the core
creative dial. It must feel immediate and coherent, or the maker cannot iterate.

**Independent Test**: With a completed slice at N = 16, drag N to 8 and confirm the
preview updates within a live-drag budget, that colors merge coherently, that a
manual thread swap takes effect on re-slice, and that a cluster marked
leave-as-fabric appears unstitched.

**Acceptance Scenarios**:

1. **Given** a slice at N = 16, **When** the maker drags N to 8, **Then** the flat
   quantized preview updates live and similar colors merge (a color present at N = 8
   is a merge of colors that existed at N = 16, not an unrelated new selection).
2. **Given** any whole-number N in the supported range (roughly 2–64), **When** the
   maker types or drags to that value, **Then** the tool accepts it exactly; the
   4 / 8 / 16 shortcuts are conveniences, not the only allowed values.
3. **Given** an auto-picked thread on a cluster, **When** the maker overrides it with
   a different thread, **Then** the re-slice uses the override and the preview,
   coverage, and match quality update accordingly.
4. **Given** a cluster marked "leave as fabric", **When** the maker re-slices,
   **Then** that region is shown as unstitched background and is excluded from the
   shopping list.
5. **Given** a change to N, **When** the maker re-slices, **Then** only work from the
   palette step onward recomputes; upstream results are reused.

---

### User Story 3 - Region stitch plan: styles, direction, and thread simulation (Priority: P3)

After color is settled, the maker sees the image broken into stitchable regions.
Each region is auto-assigned a fill style from its shape and size (thin shapes →
satin column; broad shapes → long-and-short) and a stitch direction (a single angle
for simple shapes, or a flowing field that follows organic shapes). The maker can
override the fill style or nudge the direction per region, then view the
full-quality thread simulation — a directional, textured stitch render. The maker
can inspect any region's color, style, direction, and stitch count before
committing.

**Why this priority**: This turns a flat color plan into an actual stitch plan and
the realistic preview the maker judges. It is richer and slower than color tuning,
so it follows the interactive color loop.

**Independent Test**: On a settled color plan, confirm regions receive sensible
default styles and directions, that overriding a broad region to French knots and
nudging a petal's direction both take effect on re-slice, that the thread simulation
renders, and that clicking a region reports its color/style/direction/stitch count.

**Acceptance Scenarios**:

1. **Given** a settled color plan, **When** the region plan is generated, **Then**
   each region is assigned a default fill style consistent with its shape (thin →
   satin column, broad → long-and-short) and a default stitch direction.
2. **Given** a region, **When** the maker chooses a different fill style (satin
   column, long-and-short, open-mesh/scribble, seed/scatter, French knots, or
   stroke-only) or marks it filled, stroked, or both, **Then** the re-slice honors
   the choice.
3. **Given** a region, **When** the maker nudges its direction handle, **Then** the
   simulated stitches follow the new angle or flow.
4. **Given** a completed plan, **When** the maker opens the thread simulation,
   **Then** a directional, textured render is shown as the full-quality (not
   live-drag) view.
5. **Given** any region, **When** the maker inspects it, **Then** the tool reports
   its thread color, fill style, direction, and stitch count before the maker
   commits.
6. **Given** a region below the minimum stitchable area, **When** the plan is
   generated, **Then** the tool flags or merges it rather than emitting an
   unstitchable region.

---

### User Story 4 - Produce the deliverables (Priority: P4)

The maker exports what they need to stitch away from the screen: a printable chart
of numbered regions with direction arrows (paint-by-numbers style), a thread legend
/ shopping list, and — optionally, for makers who own a machine — a
machine-embroidery file.

**Why this priority**: The deliverables are the payoff, but they depend on a
completed plan, so they come after the plan exists.

**Independent Test**: From a completed plan, generate a printable chart and confirm
regions are numbered with visible direction arrows; export the thread legend and
confirm it matches the palette strip; on capable setups, export a machine file and
confirm it is produced.

**Acceptance Scenarios**:

1. **Given** a completed plan, **When** the maker generates the printable chart,
   **Then** it shows numbered regions with per-region direction arrows, readable at
   the chosen finished size.
2. **Given** a completed plan, **When** the maker exports the thread legend / shopping
   list, **Then** it lists every thread with code, name, coverage, and buy estimate,
   consistent with the on-screen palette strip.
3. **Given** a completed plan, **When** the maker requests a machine-embroidery file,
   **Then** the tool either produces it or clearly states it is unavailable — machine
   output is optional and never required for the core deliverables.

---

### User Story 5 - Save, reopen, and regenerate identically (Priority: P5)

The maker saves a project, closes the tool, reopens the saved project later, and
regenerates a byte-for-byte identical pattern from the same image, settings, and
seed.

**Why this priority**: Reproducibility protects the maker's tuning work and is the
foundation for trusting a result, but it is only meaningful once there is a plan to
save.

**Independent Test**: Slice and tune a project, save it, reopen it, regenerate, and
confirm the regenerated plan (threads, regions, stitch counts, preview) is identical
to the saved one.

**Acceptance Scenarios**:

1. **Given** a tuned project, **When** the maker saves it, **Then** the image
   reference, all settings, per-region overrides, and the seed are persisted.
2. **Given** a saved project, **When** the maker reopens and regenerates it with no
   changes, **Then** the result is identical to the original (same distinct threads,
   region count, stitch count, and preview).
3. **Given** a saved project, **When** any optional assist was used, **Then** the
   assist's output was frozen at save time so regeneration does not depend on
   re-running a model.

---

### User Story 6 - Optional smart assists with fallbacks (Priority: P6)

On capable hardware the maker can enable assists: auto-cut the subject from the
background, auto-label areas (sky / water / foliage / foam / sand) to pick better
default fill styles, and use estimated 3D form so stitches wrap the shape. With
assists off — on weak hardware or by choice — the tool still works via manual
cutout, geometry-based default styles, and 2D-flow direction.

**Why this priority**: Assists reduce manual work but are explicitly optional; the
whole product must be fully usable without them, so they come last.

**Independent Test**: On a capable machine, enable auto-cutout and auto-labeling and
confirm they seed better defaults; disable them (or run on a low-power machine) and
confirm the full slice-to-deliverable flow still completes with manual/geometric
fallbacks.

**Acceptance Scenarios**:

1. **Given** a capable machine, **When** the maker enables auto-cutout, **Then** the
   subject is separated from the background without hand-masking, and the maker can
   still adjust the result declaratively.
2. **Given** auto-labeling enabled, **When** the plan is generated, **Then** labeled
   areas seed better default fill styles (e.g., foam → French knots), which the maker
   may override.
3. **Given** a low-power machine or assists turned off, **When** the maker runs the
   full flow, **Then** it completes using manual cutout, geometry-based default
   styles, and 2D-flow direction, with no feature hard-requiring a GPU or a
   downloaded model.
4. **Given** any assist is enabled, **When** the slice runs, **Then** the assist's
   output is captured as a frozen artifact so the resulting plan stays reproducible.

---

### Edge Cases

- **Impossible detail for the thread**: the finished size is small and the thread is
  thick, so fine detail cannot be resolved. The tool derives the coarser working
  resolution from thread width and does not emit sub-stitch detail; it may surface
  that detail was lost.
- **N larger than the image can support**: the maker requests more colors than the
  image meaningfully contains; the tool reports the true distinct count, which may be
  lower than N.
- **All clusters snap onto few threads**: many requested clusters collapse to a small
  set of real threads; distinct-count reporting makes this visible.
- **Tiny or sliver regions**: regions below the minimum stitchable area are merged or
  flagged rather than emitted.
- **Whole image marked leave-as-fabric**: results in an empty (nothing-to-stitch)
  plan; the tool reports this rather than producing an empty export silently.
- **Unsupported or corrupt image file**: rejected with a clear message before slicing.
- **Machine-file export requested but unsupported for the setup**: clearly reported as
  unavailable without blocking the other deliverables.
- **Assist requested on hardware that cannot run it**: the tool falls back to the
  manual/geometric path and informs the maker rather than failing.
- **Interrupted long slice**: a long full-quality run can report progress and does not
  corrupt a previously saved project if interrupted.

## Requirements *(mandatory)*

### Functional Requirements

**Input & setup**

- **FR-001**: The tool MUST accept a single raster image (photograph or drawing) from
  the maker's own machine as the source for one project.
- **FR-002**: The tool MUST let the maker set the finished size as width × height in
  millimeters, or as a hoop diameter.
- **FR-003**: The tool MUST let the maker set the thread size as a number of strands,
  and MUST derive the working resolution, fill density, and minimum stitchable
  feature from the resulting thread width.
- **FR-004**: The tool MUST track physical dimensions in millimeters end to end;
  pixels are an internal detail and MUST NOT be presented as the unit of finished
  size.

**Color & palette**

- **FR-005**: The tool MUST let the maker choose a palette size N as any whole number
  in a supported range (approximately 2–64), entered by typing or dragging, with
  4 / 8 / 16 offered only as shortcuts and never as the only allowed values.
- **FR-006**: The tool MUST reduce the image to at most N colors and map each to the
  closest thread in a real thread catalog (DMC floss by default).
- **FR-007**: The tool MUST report the true count of DISTINCT threads alongside the
  requested target N, and MUST NOT invent threads to reach N when clusters snap
  together.
- **FR-008**: When the maker decreases N, the tool MUST merge similar colors
  coherently (a lower-N color corresponds to a merge of higher-N colors) rather than
  reshuffling the palette.
- **FR-009**: The tool MUST let the maker override any cluster's auto-picked thread
  with a different thread.
- **FR-010**: The tool MUST let the maker mark any cluster as "leave as fabric",
  excluding it from stitching and from the shopping list.

**Preview**

- **FR-011**: The tool MUST provide a flat quantized preview (the image repainted in
  the chosen threads) that updates live as N changes.
- **FR-012**: The tool MUST provide a palette strip that serves as a shopping list,
  showing for each thread its code, name, percent coverage, a match-quality
  indicator, and an estimated amount to buy.
- **FR-013**: The tool MUST provide a full-quality thread simulation (a directional,
  textured stitch render) as a distinct, richer view that is not the live-drag view.

**Regions, styles & direction**

- **FR-014**: The tool MUST segment the image into stitchable regions and assign each
  region a default fill style based on its shape and size (thin → satin column, broad
  → long-and-short).
- **FR-015**: The tool MUST support a library of fill styles: satin column,
  long-and-short, open-mesh/scribble, seed/scatter, French knots, and stroke-only.
- **FR-016**: The tool MUST allow each region to be filled, stroked, or both (stroked
  outline with an open interior).
- **FR-017**: The tool MUST assign each region a stitch direction — a single angle for
  simple shapes or a flowing field that follows organic shapes.
- **FR-018**: The tool MUST let the maker override a region's fill style and adjust its
  direction by declarative settings only (e.g., nudging a direction handle).
- **FR-019**: The tool MUST NOT provide a freeform, stitch-level editor; the maker
  never places or drags individual stitches.
- **FR-020**: The tool MUST ensure every stitch obeys its length and density limits and
  that no emitted region is below the minimum stitchable area (merging or flagging
  regions that would be).
- **FR-021**: The tool MUST let the maker inspect any region's thread color, fill
  style, direction, and stitch count before committing.

**Re-slice behavior**

- **FR-022**: The tool MUST re-slice incrementally: changing a setting recomputes only
  the affected stage and everything downstream, reusing unchanged upstream results.
- **FR-023**: Changing palette size or a color-level setting MUST recompute only from
  the palette step down; changing thread size or finished size MAY trigger a heavier
  re-slice, and the tool MUST communicate when a change is the heavier kind.
- **FR-024**: The tool MUST offer a fast draft slice for tuning and a full-quality
  slice for the final pattern, and long full-quality runs MUST be able to report
  progress.

**Deliverables**

- **FR-025**: The tool MUST produce an on-screen preview of the pattern.
- **FR-026**: The tool MUST produce a printable chart of numbered regions with
  per-region direction arrows (paint-by-numbers style).
- **FR-027**: The tool MUST produce an exportable thread legend / shopping list
  consistent with the on-screen palette strip.
- **FR-028**: The tool SHOULD optionally produce a machine-embroidery file for makers
  who own a machine; this is a nice-to-have and MUST NOT be required for the core
  deliverables.

**Reproducibility & projects**

- **FR-029**: The tool MUST let the maker save a project capturing the image
  reference, all settings, per-region overrides, and the seed.
- **FR-030**: The tool MUST regenerate a byte-for-byte identical pattern from a saved
  project with unchanged inputs, settings, and seed.
- **FR-031**: All randomness (e.g., stitch stagger/jitter, scatter, clustering
  initialization, tie-breaks) MUST derive from a single explicit seed so results are
  reproducible.

**Optional assists & hardware scaling**

- **FR-032**: The tool MUST run its full core flow (slice → tune → plan →
  deliverables) with no assist, no GPU, and no downloaded model.
- **FR-033**: The tool MAY offer optional assists — auto-cutout, auto-labeling of
  areas, and estimated 3D form for stitch wrapping — that improve defaults on capable
  hardware.
- **FR-034**: Each assist MUST have a classical or manual fallback (manual cutout,
  geometry-based default styles, 2D-flow direction) so no user-facing feature
  hard-requires a GPU or a model.
- **FR-035**: When an assist is used, its output MUST be captured as a frozen artifact
  and fed into the deterministic plan, so regeneration does not depend on re-running a
  model.
- **FR-036**: The tool MUST detect the machine's capability and scale features
  accordingly (heavier assists switch off on weak hardware) from a single install.

**Scope guards**

- **FR-037**: The tool MUST target satin stitch / гладь only, with hand embroidery as
  the primary output.
- **FR-038**: The tool MUST operate for a single maker on a single machine with the
  maker's own images, with no accounts, sharing, multi-user, server, or cloud
  behavior.

### Key Entities

- **Project**: A single maker's working unit — references one source image, holds all
  settings, per-region overrides, the seed, and any frozen assist artifacts; can be
  saved and reopened.
- **Source Image**: The uploaded photograph or drawing being converted.
- **Slice Settings**: Finished size (mm or hoop diameter), thread size (strand count),
  target palette size N, thread catalog choice, seed, and draft/full mode.
- **Thread Catalog / Thread**: A set of real, named threads (DMC by default); each
  thread has a code, name, and color.
- **Palette Cluster**: One reduced color, its mapped thread (auto or overridden), its
  coverage, match quality, buy estimate, and an optional "leave as fabric" flag.
- **Region**: A contiguous stitchable area with a thread color, a fill style, a
  fill/stroke mode, a direction (angle or flow field), a stitch count, and an area.
- **Fill Style**: One of the library styles (satin column, long-and-short,
  open-mesh/scribble, seed/scatter, French knots, stroke-only).
- **Direction Field**: The per-region stitch orientation, either a single angle or a
  flowing field following the subject.
- **Stitch Plan**: The complete, ordered set of regions, styles, directions, and
  stitches derived deterministically from the image, settings, seed, and frozen
  artifacts.
- **Deliverables**: The on-screen preview, printable numbered chart with direction
  arrows, thread legend / shopping list, and optional machine-embroidery file.
- **Assist Artifact**: A frozen output of an optional model (subject cutout, area
  labels, estimated 3D form) captured for reproducibility.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A maker can go from uploading a flower photo to a preview they like, a
  printable chart, and a DMC shopping list in under a few minutes of tuning, having
  hand-placed no stitches.
- **SC-002**: Adjusting the palette size and re-slicing the color preview feels
  instant — the flat quantized preview updates within about one second on the maker's
  machine.
- **SC-003**: Decreasing the palette size produces coherent merges: in at least 9 of
  10 typical images, every color at the lower N is a merge of colors that existed at
  the higher N (no unrelated reshuffling).
- **SC-004**: The reported distinct-thread count always matches the true number of
  distinct threads in the plan (never overstated to hit the requested N).
- **SC-005**: Regenerating a saved project with unchanged inputs produces a
  byte-for-byte identical pattern 100% of the time.
- **SC-006**: The full core flow (slice → tune → plan → chart + shopping list)
  completes successfully on a low-power CPU-only mini-PC with no GPU and no downloaded
  model.
- **SC-007**: Every thread in a shopping list corresponds to a real, named catalog
  thread, and every emitted region is at or above the minimum stitchable area with
  stitches within length/density limits.
- **SC-008**: A maker can inspect any region's color, fill style, direction, and stitch
  count before committing to a final slice.
- **SC-009**: Every capability is reachable without any optional assist; turning all
  assists off never removes access to a deliverable.
- **SC-010**: Numbers derived from estimates (match quality, buy amount, and any
  assist-derived result) are clearly labeled as estimates in the maker-facing output.

## Assumptions

- **Image formats**: Common raster formats (e.g., JPEG, PNG) are supported; vector and
  raw camera formats are out of scope for the first version.
- **Default thread catalog**: DMC six-strand cotton floss is the default catalog;
  other catalogs may be added later but DMC is assumed present.
- **Buy-amount units**: The estimated amount to buy is expressed in the catalog's
  common purchasing unit (e.g., skeins), derived from coverage and thread size, and is
  labeled an estimate.
- **Palette range**: The supported palette size range is approximately 2–64 distinct
  target colors; exact bounds may be tuned but small values (2) and large values (64)
  are both allowed.
- **Machine-file format**: If produced, the machine-embroidery output targets a
  widely-used hand-off format; the specific format set is deferred to planning and is a
  nice-to-have, not a gating requirement.
- **Single project at a time**: The maker works on one image/project per slice; batch
  and multi-image compositing are out of scope.
- **Hardware tiers**: The three target tiers are a capable Apple Silicon Mac, a
  Linux + GPU machine, and a low-power CPU-only mini-PC; the classical core is the
  guaranteed baseline on all three.
- **Finished-size vs. detail trade-off**: When thread width cannot resolve requested
  detail, the tool coarsens to the thread's limit rather than refusing to slice.

## Out of Scope

- A stitch-level / freeform editor (dragging or hand-placing individual stitches).
- Cross-stitch, bead, or other non-satin pattern styles.
- Auto-ordering thread, checkout, or any purchasing integration.
- Live camera capture and compositing multiple images.
- Any multi-user, account, sharing, server, or cloud feature.
- Any hard dependency on a GPU or a downloaded model for the core pattern.
