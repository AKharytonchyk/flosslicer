# Test fixtures

Tiny synthetic inputs and reference images for the pipeline tests.

- **Synthetic** (unit tests): small, deterministic shapes (a couple of solid color
  blobs, a thin stroke, a gradient) — cheap inputs that exercise each stage in
  isolation. Prefer generating these in-test over committing binaries.
- **Reference photos** (golden regression, added with US3+): a few real photos
  (e.g. a flower, a portrait) whose blessed outputs record distinct-thread count,
  region count, stitch count, and a preview-diff tolerance.

## Golden bless policy (Constitution Principle VII)

Golden outputs are the source of truth for "did this change break the pattern?".
A change that moves a golden past tolerance **fails** until it is deliberately
re-blessed by the maker with an explicit, recorded action (never silently). Store
blessed values alongside the reference image and note the reason for each re-bless.
