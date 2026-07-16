import { useT } from "../i18n";
import { useSlice } from "../store";

// Preview with layer tabs: flat quantized (live-drag) vs thread simulation (full).
export function Preview() {
  const t = useT();
  const layer = useSlice((s) => s.previewLayer);
  const setLayer = useSlice((s) => s.setPreviewLayer);
  const previewUrl = useSlice((s) => s.previewUrl);
  const simUrl = useSlice((s) => s.simUrl);
  const url = layer === "simulation" ? simUrl : previewUrl;

  const Tab = ({ id, label, disabled }: { id: "flat" | "simulation"; label: string; disabled?: boolean }) => (
    <button
      onClick={() => setLayer(id)}
      disabled={disabled}
      className={`rounded-md px-3 py-1 text-sm transition ${
        layer === id ? "bg-rose-600 text-white" : "bg-neutral-100 text-neutral-600"
      } disabled:opacity-40`}
    >
      {label}
    </button>
  );

  return (
    <div className="flex flex-col gap-2">
      <div className="flex gap-2">
        <Tab id="flat" label={t("preview.flat")} />
        <Tab id="simulation" label={t("preview.sim")} disabled={!simUrl} />
      </div>
      <div className="flex aspect-square w-full items-center justify-center overflow-hidden rounded-xl border border-neutral-200 bg-neutral-100">
        {url ? (
          <img
            src={url}
            alt={`${layer} preview`}
            className="h-full w-full object-contain [image-rendering:pixelated]"
          />
        ) : (
          <span className="text-sm text-neutral-400">
            {layer === "simulation" ? t("preview.buildToSee") : t("preview.sliceToSee")}
          </span>
        )}
      </div>
      <p className="text-center text-xs text-neutral-400">
        {layer === "simulation" ? t("preview.simCaption") : t("preview.flatCaption")}
      </p>
    </div>
  );
}
