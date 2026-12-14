// 課程講解閱讀版
//   lecture.html?ch=ch02                     章節首頁
//   lecture.html?ch=ch02&sec=brownian&p=0    某一節的第幾頁
//   lecture.html?ch=ch02&end=1               章末那張填好答案的圖
//   lecture.html?ch=ch02&concept=variance     概念頁（從講義點連結過去）
import { tex, esc, md } from "./content.js";

const $ = (s) => document.querySelector(s);
const params = new URLSearchParams(location.search);
const circled = (n) => "①②③④⑤⑥⑦⑧⑨"[n - 1] || n;
const ask = (n) => `<span class="ask">?${circled(n)}</span>`;
const num = (n) => `<span class="ask">${circled(n)}</span>`; // 標題本身已是問句，只放編號
const EMBED = params.get("embed"); // 從白板簡報點進來，放在彈出視窗裡：不顯示回目錄和跨節的翻頁
const url = (o) => "lecture.html?" + new URLSearchParams(EMBED ? { ...o, embed: 1 } : o).toString();
let D, CH, OV;

const chName = () => `第 ${+CH.id.slice(2)} 章　${esc(CH.title)}`;
const crumb = (...xs) => EMBED ? "" : `<div class="crumb"><a href="${url({ ch: CH.id })}">${chName()}</a>${xs.map((x) => `<span> › </span>${x}`).join("")}</div>`;
const added = (b) => (b && b.added ? `<span class="added">補充</span>` : "");

// [[概念頁 id|顯示文字]] → 連到概念頁
function links(html) {
  return html.replace(/\[\[(@?)([\w-]+)(?:\|([^\]]+))?\]\]/g, (m, at, id, text) => {
    if (at) {
      // [[@補充網頁 id|詞]] → 同一章的另一頁補充網頁
      for (const s of CH.lecture.handout || []) {
        const i = (s.pages || []).findIndex((pg) => pg.id === id);
        if (i >= 0) return `<a class="clink" href="${url({ ch: CH.id, sec: s.id, p: i })}">${text || esc(s.pages[i].title)}</a>`;
      }
      return text || id;
    }
    const c = D.concepts[id];
    return `<a class="clink" href="${url({ ch: CH.id, concept: id, back: location.search })}">${text || (c ? esc(c.title) : id)}</a>`;
  });
}
const rich = (s) => links(md(s));

// 所有小節，照首頁問題的順序；講義裡有寫的用講義的標題
function sections() {
  const H = CH.lecture.handout || [];
  return OV.questions.flatMap((q) => q.sections.map((s) => H.find((h) => h.id === s.id) || { ...s, pages: [] }));
}

function flow(d, filled) {
  const box = (b, eq) => `<div class="box">
      <div class="sym">${tex(b.symbol, false)}</div>
      <div class="lab">${esc(b.label)}</div>
      ${filled ? `<div class="eq">${tex(eq, false)}</div>` : b.ask ? ask(b.ask) : ""}
    </div>`;
  const over = filled ? esc(filled.arrow) : d.arrow.ask ? ask(d.arrow.ask) : "";
  return `<div class="flow">${box(d.left, filled && filled.left)}
    <div class="arrow"><div class="over">${over}</div><div class="shaft"></div></div>
    ${box(d.right, filled && filled.right)}</div>`;
}

function home() {
  let n = 0;
  const S = sections();
  const qs = OV.questions.map((q) => `<section class="q">
      <h2>${num(q.n)}${esc(q.text)}</h2>
      <ol start="${n + 1}">${q.sections.map((s) => { const sec = S[n++]; return `<li><a href="${url({ ch: CH.id, sec: s.id, p: 0 })}">${esc(sec.title || s.title)}</a>${sec.pages.length ? "" : `<span class="soon">（還沒寫）</span>`}</li>`; }).join("")}</ol>
    </section>`).join("");
  return `<h1>${chName()}</h1>${flow(OV.diagram)}${qs}`;
}

function end() {
  return crumb("這章的結果") + `<div class="end"><h2>這章的結果</h2>${flow(OV.diagram, OV.summary)}</div>`;
}

function step(s) {
  const whys = (s.terms || []).map((t) => `<details class="why">
      <summary>${esc(t.ask || "為什麼？")}</summary>
      <div>${rich(t.apply || "")}</div>
      <div class="more">相關說明：[[${t.why}]]</div>
    </details>`).join("");
  return `<div class="step">
    <div class="stit">${esc(s.title || "")}${added(s)}</div>
    <div class="fm">${tex(s.from, true)}</div>
    <div class="fm">${tex(s.to, true)}</div>
    ${links(whys)}
  </div>`;
}

function block(b) {
  if (b.step) return step(b.step);
  if (b.image) return `<figure class="pfig"><img src="${esc(b.image)}" alt="${esc(b.caption || "")}">${b.caption ? `<figcaption>${rich(b.caption)}</figcaption>` : ""}</figure>`;
  if (b.math) return `<div class="math">${b.label ? `<span class="mlab">${esc(b.label)}</span>` : ""}${tex(b.math, true)}</div>`;
  return `<div class="text${b.added ? " is-added" : ""}">${added(b)}${rich(b.text || "")}</div>`;
}

function page() {
  const S = sections();
  const si = S.findIndex((s) => s.id === params.get("sec"));
  const sec = S[si];
  if (!sec) return crumb() + `<p class="todo">找不到這一節。</p>`;
  if (!sec.pages.length) return crumb(esc(sec.title)) + `<h1>${esc(sec.title)}</h1><p class="todo">這一節還沒寫。</p>`;
  const pi = Math.min(+(params.get("p") || 0), sec.pages.length - 1);
  const pg = sec.pages[pi];
  // 上一頁、下一頁可以跨節；最後一頁之後是章末
  const flat = (EMBED ? [sec] : S).flatMap((s) => s.pages.map((x, i) => ({ sec: s, i, pg: x })));
  const k = flat.findIndex((f) => f.sec.id === sec.id && f.i === pi);
  const go = (f) => url({ ch: CH.id, sec: f.sec.id, p: f.i });
  const prev = k > 0 ? `<a href="${go(flat[k - 1])}">← ${esc(flat[k - 1].pg.title)}</a>` : EMBED ? "" : `<a href="${url({ ch: CH.id })}">← 回目錄</a>`;
  const next = k < flat.length - 1 ? `<a href="${go(flat[k + 1])}">${esc(flat[k + 1].pg.title)} →</a>` : EMBED ? "" : `<a href="${url({ ch: CH.id, end: 1 })}">這章的結果 →</a>`;
  return crumb(`<a href="${url({ ch: CH.id, sec: sec.id, p: 0 })}">${si + 1}. ${esc(sec.title)}</a>`) +
    `<div class="phead"><h1>${esc(pg.title)}${added(pg)}</h1><span class="pmeta">${pi + 1} / ${sec.pages.length}</span></div>
     ${pg.blocks.map(block).join("")}
     <nav class="pnav"><span>${prev}</span><span>${next}</span></nav>`;
}

// 概念頁：哪些地方連到它，從講義和其他概念頁裡找
function concept(id) {
  const c = D.concepts[id];
  if (!c) return crumb() + `<p class="todo">找不到這個概念頁。</p>`;
  const back = params.get("back");
  const used = [];
  for (const s of CH.lecture.handout || []) s.pages.forEach((pg, i) => {
    if (JSON.stringify(pg.blocks).includes(id)) used.push(`<a href="${url({ ch: CH.id, sec: s.id, p: i })}">${esc(s.title)} › ${esc(pg.title)}</a>`);
  });
  (c.backlinks || []).filter((b) => b.kind === "concept" && D.concepts[b.id]).forEach((b) => used.push(`<a href="${url({ ch: CH.id, concept: b.id })}">${esc(D.concepts[b.id].title)}</a>`));
  const down = (c.links || []).filter((x) => D.concepts[x]).map((x) => `<a href="${url({ ch: CH.id, concept: x, back: location.search })}">${esc(D.concepts[x].title)}</a>`);
  return `<div class="crumb">${back ? `<a href="lecture.html${esc(back)}">← 回到剛才那頁</a>` : `<a href="${url({ ch: CH.id })}">${chName()}</a>`}</div>
    <article class="concept">
      <h1>${esc(c.title)}</h1>
      <p class="summary">${esc(c.summary || "")}</p>
      <div class="cbody">${rich(c.body || "")}</div>
      ${down.length ? `<h3>先要懂的</h3><div class="chips">${down.join("")}</div>` : ""}
      <h3>還是看不懂？</h3>
      <div class="chips">${(c.keywords || []).map((k) => `<a href="https://www.google.com/search?q=${encodeURIComponent(k)}" target="_blank" rel="noopener noreferrer">${esc(k)}</a>`).join("")}</div>
      ${used.length ? `<h3>用到這個的地方</h3><div class="chips">${used.join("")}</div>` : ""}
    </article>`;
}

async function main() {
  await new Promise((r) => (window.katex ? r() : addEventListener("load", r)));
  D = await fetch("data/content.json").then((r) => r.json());
  CH = D.chapters.find((c) => c.id === (params.get("ch") || "ch02"));
  OV = CH && CH.lecture && CH.lecture.overview;
  if (!OV) { $("#doc").textContent = "這一章還沒有講義首頁。"; return; }
  document.title = `${CH.title}｜課程講解`;
  if (EMBED) document.body.classList.add("embed");
  $("#doc").innerHTML = params.get("concept") ? concept(params.get("concept"))
    : params.get("end") ? end()
    : params.get("sec") ? page()
    : home();
  scrollTo(0, 0);
}
main();
