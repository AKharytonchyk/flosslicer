import { useT } from "../i18n";
import { useSlice } from "../store";

function Field({
  label,
  suffix,
  value,
  min,
  max,
  onChange,
}: {
  label: string;
  suffix?: string;
  value: number;
  min: number;
  max: number;
  onChange: (n: number) => void;
}) {
  return (
    <label className="flex flex-col gap-1 text-sm">
      <span className="text-neutral-600">{label}</span>
      <div className="flex items-center gap-2">
        <input
          type="number"
          min={min}
          max={max}
          value={value}
          onChange={(e) => onChange(Number(e.target.value))}
          className="w-24 rounded-md border border-neutral-300 px-2 py-1 focus:border-rose-400 focus:outline-none"
        />
        {suffix && <span className="text-neutral-400">{suffix}</span>}
      </div>
    </label>
  );
}

export function SizeThreadControls() {
  const t = useT();
  const config = useSlice((s) => s.config);
  const setSize = useSlice((s) => s.setSize);
  const setStrands = useSlice((s) => s.setStrands);

  const w = config.size.width_mm ?? 150;
  const h = config.size.height_mm ?? 150;
  const mm = t("controls.mm");

  return (
    <div className="grid grid-cols-3 gap-4">
      <Field label={t("controls.width")} suffix={mm} value={w} min={10} max={2000} onChange={(v) => setSize(v, h)} />
      <Field label={t("controls.height")} suffix={mm} value={h} min={10} max={2000} onChange={(v) => setSize(w, v)} />
      <Field label={t("controls.strands")} value={config.thread.strands} min={1} max={6} onChange={setStrands} />
    </div>
  );
}
