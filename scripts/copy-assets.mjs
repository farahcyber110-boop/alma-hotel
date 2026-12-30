// Copies pinned front-end files out of node_modules so nothing is loaded from a CDN.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";

const copy = (from, to) => {
  mkdirSync(dirname(to), { recursive: true });
  copyFileSync(join("node_modules", from), to);
};

copy("htmx.org/dist/htmx.min.js", "static/vendor/htmx.min.js");
copy("alpinejs/dist/cdn.min.js", "static/vendor/alpine.min.js");
copy("@alpinejs/focus/dist/cdn.min.js", "static/vendor/alpine-focus.min.js");

// The phone input: its script, styles, flags and, as a plain script, its Arabic wording.
const iti = "intl-tel-input/dist";
for (const file of ["js/intlTelInput.min.js", "css/intlTelInput.min.css", "img/flags.webp", "img/flags@2x.webp"]) {
  copy(`${iti}/${file}`, `static/vendor/intl-tel-input/${file}`);
}
const arabic = readFileSync(join("node_modules", iti, "js/locale/ar.js"), "utf8")
  .replace('"use strict";', "")
  .replace("export default interfaceTranslations;", "window.itiArabic = interfaceTranslations;");
writeFileSync("static/vendor/intl-tel-input/js/ar.js", `(() => {${arabic}})();\n`);

const fonts = {
  "cormorant-garamond": ["latin", [600]],
  inter: ["latin", [400, 500, 600]],
  "el-messiri": ["arabic", [600]],
  tajawal: ["arabic", [400, 500, 700]],
};
for (const [family, [subset, weights]] of Object.entries(fonts)) {
  for (const weight of weights) {
    const file = `${family}-${subset}-${weight}-normal.woff2`;
    copy(`@fontsource/${family}/files/${file}`, `static/fonts/${file}`);
  }
  copy(`@fontsource/${family}/LICENSE`, `static/fonts/LICENSE-${family}.txt`);
}

// Icons are committed with the templates, so Django renders without a Node step.
const icons = [
  "house", "bed-double", "tag", "calendar-check", "user-round", "globe", "arrow-left",
  "wifi", "air-vent", "bath", "building-2", "armchair", "utensils", "flower-2", "mountain",
  "coffee", "chevron-down",
  "x", "chevron-left", "chevron-right", "calendar-days", "users", "ruler", "expand", "check",
  "circle-alert", "pencil", "eye", "phone", "mail", "map-pin", "plus", "banknote", "smartphone", "copy", "share-2",
  "arrow-right", "calendar-x", "circle-check", "circle-help", "credit-card", "file-text",
  "history", "lock", "log-out", "minus", "search-x", "settings", "shield",
];
for (const name of icons) copy(`lucide-static/icons/${name}.svg`, `templates/icons/${name}.svg`);
copy("lucide-static/LICENSE", "templates/icons/LICENSE.txt");
