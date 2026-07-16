import type { Lang } from "../store";
import { useSlice } from "../store";

const LANGS: { id: Lang; label: string }[] = [
  { id: "en", label: "EN" },
  { id: "ru", label: "RU" },
];

export function LangToggle() {
  const lang = useSlice((s) => s.lang);
  const setLang = useSlice((s) => s.setLang);
  return (
    <div className="flex overflow-hidden rounded-md border border-neutral-300 text-xs">
      {LANGS.map((l) => (
        <button
          key={l.id}
          onClick={() => setLang(l.id)}
          className={`px-2 py-1 transition ${
            lang === l.id ? "bg-rose-600 text-white" : "bg-white text-neutral-600 hover:bg-neutral-100"
          }`}
          aria-pressed={lang === l.id}
        >
          {l.label}
        </button>
      ))}
    </div>
  );
}
