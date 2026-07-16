// Minimal i18n: a flat string dictionary per language + a `t(key, params)` helper.
// No dependency — the UI is small and this keeps it that way.
import { useSlice } from "./store";

export type Lang = "en" | "ru";

type Dict = Record<string, string>;

const en: Dict = {
  "app.tagline": "a slicer for hand embroidery",
  "app.uploadToStart": "upload an image to start",

  "header.save": "Save project",
  "header.open": "Open project",

  "uploader.drop": "Drop an image here, or click to choose one",
  "uploader.replace": "{name} — drop another to replace",

  "controls.width": "Width",
  "controls.height": "Height",
  "controls.strands": "Strands",
  "controls.mm": "mm",

  "color.title": "Colors (N)",
  "color.hint": "or type / drag any value",
  "color.reslicing": "re-slicing…",

  "slice.slice": "Slice",
  "slice.slicing": "Slicing…",

  "threads.title": "Threads",
  "threads.distinct": "{distinct} distinct / {requested} requested",
  "threads.collision": "{n} clusters share a thread — lower N or override to separate them.",
  "threads.fabricRow": "leave unstitched",
  "threads.fabric": "fabric",
  "threads.code": "code",

  "assists.title": "Assists",
  "assists.mlOn": "ML on {device}",
  "assists.mlOff": "ML off — classical fallbacks",
  "assists.flow": "Flow direction",
  "assists.flowHint": "(stitches follow the subject)",
  "assists.matte": "Auto cut-out",
  "assists.matteHint": "(subject matte)",
  "assists.semantic": "Auto-label areas",
  "assists.semanticHint": "(seeds fill styles)",
  "assists.depth": "Depth (3D form)",
  "assists.depthHint": "(stitches wrap the shape)",
  "assists.background": "Remove background",
  "assists.backgroundHint": "(leave the flat surround as fabric)",

  "plan.build": "Build stitch plan",
  "plan.rebuild": "Rebuild stitch plan",
  "plan.building": "Building stitch plan…",

  "dl.chart": "Chart PDF",
  "dl.legend": "Legend CSV",
  "dl.plan": "Plan JSON",
  "dl.machine": "Machine (PES)",

  "regions.title": "Regions ({n})",
  "regions.dir": "dir",
  "regions.units": "{st} st · {area} mm²",

  "preview.flat": "Flat",
  "preview.sim": "Thread simulation",
  "preview.sliceToSee": "Slice to see the preview",
  "preview.buildToSee": "Build the stitch plan to see the simulation",
  "preview.flatCaption": "flat quantized preview — the photo repainted in your chosen threads",
  "preview.simCaption": "thread simulation — directional, textured stitches",

  "footer.mlAvailable": "available",
  "footer.mlOff": "off",
  "footer.offline": "backend offline — start it with scripts/dev.sh",

  "fill.satin": "satin",
  "fill.long_and_short": "long & short",
  "fill.open_mesh": "open mesh",
  "fill.seed_scatter": "seed / scatter",
  "fill.french_knots": "French knots",
  "fill.stroke_only": "stroke only",

  "quality.excellent": "excellent",
  "quality.very_good": "very good",
  "quality.good": "good",
  "quality.fair": "fair",
  "quality.approx": "approx",
  "quality.na": "n/a",
};

const ru: Dict = {
  "app.tagline": "слайсер для вышивки гладью",
  "app.uploadToStart": "загрузите изображение, чтобы начать",

  "header.save": "Сохранить проект",
  "header.open": "Открыть проект",

  "uploader.drop": "Перетащите изображение сюда или нажмите, чтобы выбрать",
  "uploader.replace": "{name} — перетащите другое, чтобы заменить",

  "controls.width": "Ширина",
  "controls.height": "Высота",
  "controls.strands": "Нитей",
  "controls.mm": "мм",

  "color.title": "Цвета (N)",
  "color.hint": "или введите / потяните любое значение",
  "color.reslicing": "пересчёт…",

  "slice.slice": "Нарезать",
  "slice.slicing": "Нарезаю…",

  "threads.title": "Нити",
  "threads.distinct": "{distinct} уникальных / запрошено {requested}",
  "threads.collision": "{n} кластеров делят одну нить — уменьшите N или задайте вручную.",
  "threads.fabricRow": "оставить без вышивки",
  "threads.fabric": "фон",
  "threads.code": "код",

  "assists.title": "Помощники",
  "assists.mlOn": "ИИ на {device}",
  "assists.mlOff": "ИИ выкл — классические методы",
  "assists.flow": "Направление потока",
  "assists.flowHint": "(стежки следуют форме)",
  "assists.matte": "Автовырезание",
  "assists.matteHint": "(маска объекта)",
  "assists.semantic": "Разметка областей",
  "assists.semanticHint": "(подбирает тип заливки)",
  "assists.depth": "Глубина (объём)",
  "assists.depthHint": "(стежки огибают форму)",
  "assists.background": "Убрать фон",
  "assists.backgroundHint": "(ровный фон оставить тканью)",

  "plan.build": "Построить план стежков",
  "plan.rebuild": "Перестроить план",
  "plan.building": "Строю план…",

  "dl.chart": "Схема PDF",
  "dl.legend": "Легенда CSV",
  "dl.plan": "План JSON",
  "dl.machine": "Машинный (PES)",

  "regions.title": "Области ({n})",
  "regions.dir": "напр",
  "regions.units": "{st} ст · {area} мм²",

  "preview.flat": "Плоский",
  "preview.sim": "Имитация нитей",
  "preview.sliceToSee": "Нарежьте, чтобы увидеть превью",
  "preview.buildToSee": "Постройте план, чтобы увидеть имитацию",
  "preview.flatCaption": "плоское превью — фото, перекрашенное в выбранные нити",
  "preview.simCaption": "имитация нитей — направленные текстурные стежки",

  "footer.mlAvailable": "доступен",
  "footer.mlOff": "выкл",
  "footer.offline": "бэкенд не запущен — запустите scripts/dev.sh",

  "fill.satin": "гладь-колонна",
  "fill.long_and_short": "длинно-короткая",
  "fill.open_mesh": "сетка / штрих",
  "fill.seed_scatter": "россыпь",
  "fill.french_knots": "французские узелки",
  "fill.stroke_only": "только контур",

  "quality.excellent": "отлично",
  "quality.very_good": "очень хорошо",
  "quality.good": "хорошо",
  "quality.fair": "сносно",
  "quality.approx": "приблизительно",
  "quality.na": "—",
};

const dicts: Record<Lang, Dict> = { en, ru };

export function translate(
  lang: Lang,
  key: string,
  params?: Record<string, string | number>,
): string {
  let s = dicts[lang][key] ?? dicts.en[key] ?? key;
  if (params) {
    for (const [k, v] of Object.entries(params)) s = s.split(`{${k}}`).join(String(v));
  }
  return s;
}

export function useT() {
  const lang = useSlice((s) => s.lang);
  return (key: string, params?: Record<string, string | number>) => translate(lang, key, params);
}
