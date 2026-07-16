import { useRef } from "react";
import { useT } from "../i18n";
import { useSlice } from "../store";

const PRESETS = [4, 8, 16];

// US2: pick any whole N (2..64) by slider/number/preset; live-reslice (debounced)
// reuses the cached hierarchy on the backend, so it feels instant.
export function ColorPanel() {
  const t = useT();
  const n = useSlice((s) => s.config.target_colors);
  const projectId = useSlice((s) => s.projectId);
  const slicing = useSlice((s) => s.slicing);
  const setTargetColors = useSlice((s) => s.setTargetColors);
  const draft = useSlice((s) => s.draft);
  const timer = useRef<ReturnType<typeof setTimeout>>();

  const change = (value: number) => {
    const v = Math.max(2, Math.min(64, Math.round(value)));
    setTargetColors(v);
    if (!projectId) return;
    clearTimeout(timer.current);
    timer.current = setTimeout(() => void draft(), 250);
  };

  return (
    <div className="rounded-xl border border-neutral-200 bg-white p-4">
      <div className="mb-2 flex items-center justify-between">
        <label className="text-sm text-neutral-600" htmlFor="n">
          {t("color.title")}
        </label>
        <div className="flex items-center gap-2">
          <input
            id="n"
            type="number"
            min={2}
            max={64}
            value={n}
            onChange={(e) => change(Number(e.target.value))}
            className="w-16 rounded-md border border-neutral-300 px-2 py-1 text-right"
          />
          {slicing && <span className="text-xs text-rose-500">{t("color.reslicing")}</span>}
        </div>
      </div>
      <input
        type="range"
        min={2}
        max={64}
        value={n}
        onChange={(e) => change(Number(e.target.value))}
        disabled={!projectId}
        className="w-full accent-rose-600"
      />
      <div className="mt-2 flex gap-2">
        {PRESETS.map((p) => (
          <button
            key={p}
            onClick={() => change(p)}
            className={`rounded-md px-3 py-1 text-sm transition ${
              n === p
                ? "bg-rose-600 text-white"
                : "bg-neutral-100 text-neutral-700 hover:bg-neutral-200"
            }`}
          >
            {p}
          </button>
        ))}
        <span className="ml-auto self-center text-xs text-neutral-400">{t("color.hint")}</span>
      </div>
    </div>
  );
}
