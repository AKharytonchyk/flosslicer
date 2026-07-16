import { useT } from "../i18n";
import { useSlice } from "../store";

export function SliceButton() {
  const t = useT();
  const projectId = useSlice((s) => s.projectId);
  const slicing = useSlice((s) => s.slicing);
  const draft = useSlice((s) => s.draft);

  return (
    <button
      onClick={() => void draft()}
      disabled={!projectId || slicing}
      className="rounded-lg bg-rose-600 px-5 py-2 font-medium text-white shadow-sm transition
        hover:bg-rose-500 disabled:cursor-not-allowed disabled:bg-neutral-300"
    >
      {slicing ? t("slice.slicing") : t("slice.slice")}
    </button>
  );
}
