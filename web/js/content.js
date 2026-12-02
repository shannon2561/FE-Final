// KaTeX 和簡易 markdown：白板的推導頁和投影幕的概念頁共用
const MACROS = { "\\fa": "\\htmlClass{fa-#1}{#2}", "\\fb": "\\htmlClass{fb-#1}{#2}" };

export function esc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
export function tex(src, display) {
  try {
    return katex.renderToString(src, { displayMode: !!display, trust: true, strict: false, macros: { ...MACROS }, throwOnError: false });
  } catch (e) {
    return `<code>${esc(src)}</code>`;
  }
}
function inline(s) {
  return s.split("$").map((part, i) => (i % 2 ? tex(part, false) : esc(part))).join("");
}
// 段落、「- 」清單、$..$ 行內公式、單獨成段的 $$..$$ 顯示公式
export function md(src) {
  return String(src || "").trim().split(/\n\s*\n/).map((b) => {
    b = b.trim();
    if (/^\$\$[\s\S]*\$\$$/.test(b)) return `<div class="m-disp">${tex(b.slice(2, -2), true)}</div>`;
    const lines = b.split("\n");
    if (lines.every((l) => /^\s*-\s/.test(l))) return "<ul>" + lines.map((l) => "<li>" + inline(l.replace(/^\s*-\s/, "")) + "</li>").join("") + "</ul>";
    return "<p>" + inline(lines.join(" ")) + "</p>";
  }).join("");
}
