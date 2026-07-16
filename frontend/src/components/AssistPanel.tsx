import type { Capabilities } from "../api/client";
import { useT } from "../i18n";
import { useSlice } from "../store";

// Optional smart assists (US6) + the classical background removal. Matte/semantic/
// depth appear only when the host can run ML; flow direction and background removal
// are classical and always available. Changes apply on the next "Build stitch plan".
export function AssistPanel({ caps }: { caps: Capabilities | null }) {
  const t = useT();
  const config = useSlice((s) => s.config);
  const setDirectionMode = useSlice((s) => s.setDirectionMode);
  const setAutoBackground = useSlice((s) => s.setAutoBackground);
  const setEnrich = useSlice((s) => s.setEnrich);
  const enrich = config.enrich ?? { matte: "off", semantic: false, depth: false };
  const ml = !!caps?.ml_available;

  const Row = ({
    checked,
    onChange,
    label,
    hint,
    disabled,
  }: {
    checked: boolean;
    onChange: (v: boolean) => void;
    label: string;
    hint: string;
    disabled?: boolean;
  }) => (
    <label className={`flex items-center gap-2 ${disabled ? "opacity-40" : ""}`}>
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.target.checked)}
        className="accent-rose-600"
      />
      {label} <span className="text-xs text-neutral-400">{hint}</span>
    </label>
  );

  return (
    <div className="rounded-xl border border-neutral-200 bg-white p-4">
      <div className="mb-2 flex items-baseline justify-between">
        <h2 className="font-medium text-neutral-900">{t("assists.title")}</h2>
        <span className="text-xs text-neutral-400">
          {ml ? t("assists.mlOn", { device: caps?.device ?? "" }) : t("assists.mlOff")}
        </span>
      </div>
      <div className="flex flex-col gap-1.5 text-sm text-neutral-700">
        <Row
          checked={config.auto_background !== false}
          onChange={setAutoBackground}
          label={t("assists.background")}
          hint={t("assists.backgroundHint")}
        />
        <Row
          checked={config.direction_mode === "flow"}
          onChange={(v) => setDirectionMode(v ? "flow" : "simple")}
          label={t("assists.flow")}
          hint={t("assists.flowHint")}
        />
        <Row
          checked={enrich.matte === "auto"}
          onChange={(v) => setEnrich({ matte: v ? "auto" : "off" })}
          label={t("assists.matte")}
          hint={t("assists.matteHint")}
          disabled={!ml}
        />
        <Row
          checked={enrich.semantic}
          onChange={(v) => setEnrich({ semantic: v })}
          label={t("assists.semantic")}
          hint={t("assists.semanticHint")}
          disabled={!ml}
        />
        <Row
          checked={enrich.depth}
          onChange={(v) => setEnrich({ depth: v })}
          label={t("assists.depth")}
          hint={t("assists.depthHint")}
          disabled={!ml}
        />
      </div>
    </div>
  );
}
