import { beforeEach, describe, expect, it } from "vitest";
import { useSlice } from "../src/store";

const fresh = {
  projectId: null,
  sourceName: null,
  previewUrl: null,
  palette: null,
  slicing: false,
  error: null,
  config: {
    size: { mode: "wh" as const, width_mm: 150, height_mm: 150 },
    thread: { catalog: "dmc", strands: 2 },
    target_colors: 12,
    seed: 0,
    mode: "draft" as const,
  },
};

describe("slice store", () => {
  beforeEach(() => useSlice.setState(fresh));

  it("updates target colors", () => {
    useSlice.getState().setTargetColors(8);
    expect(useSlice.getState().config.target_colors).toBe(8);
  });

  it("updates strands while preserving the catalog", () => {
    useSlice.getState().setStrands(4);
    expect(useSlice.getState().config.thread).toEqual({ catalog: "dmc", strands: 4 });
  });

  it("sets width and height", () => {
    useSlice.getState().setSize(200, 100);
    expect(useSlice.getState().config.size).toEqual({
      mode: "wh",
      width_mm: 200,
      height_mm: 100,
    });
  });

  it("tracks the active project", () => {
    useSlice.getState().setProject("abc123", "flower.png");
    expect(useSlice.getState().projectId).toBe("abc123");
    expect(useSlice.getState().sourceName).toBe("flower.png");
  });
});
