// 財務工程教室：Blender 預先算好的教室畫面（assets/scene/*.mp4）＋貼在白板和投影幕上的內容
import { quadMatrix } from "./warp.js";
import { tex, md, esc } from "./content.js";

const $ = (s) => document.querySelector(s);
const params = new URLSearchParams(location.search);
const REC = !!params.get("rec");                       // 錄影模式：不顯示控制，自動播放
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const stage = $("#stage");
const state = { phase: "loading", view: "door", data: null, scene: null, voice: { chapters: [] }, lesson: null };
window.__app = state;

const SURF = {                                          // 設計尺寸（要和 style.css 一致）
  boards: { el: $("#boards"), w: 1000, h: 460 },
  screen: { el: $("#screen"), w: 440, h: 380 },   // 選章節時，投影幕上的章節說明
};

// ---------- 舞台尺寸和貼合 ----------
function layout() {
  const W = stage.clientWidth, H = stage.clientHeight;
  stage.style.setProperty("--s", W / 1600);
  state.W = W; state.H = H;
  placeSurfaces();
}
function placeSurface(key, view) {
  const S = SURF[key];
  // 講課時白板右邊留給老師，字只放左邊那一塊（scene.json 的 "lesson" 四邊形）；選單用整塊白板
  const qk = key === "boards" && view === "board" ? "lesson" : key;
  const q = state.scene && state.scene.views[view] && state.scene.views[view][qk];
  if (!q) return;
  if (key === "boards") { S.w = 1000; S.h = view === "board" ? 583 : 460; $("#boards-in").style.height = S.h + "px"; }
  const px = (c) => [c[0] * state.W, c[1] * state.H];
  // scene.json 的四個角：左下、右下、右上、左上
  const quad = [px(q[3]), px(q[2]), px(q[1]), px(q[0])];
  S.el.style.width = S.w + "px";
  S.el.style.height = S.h + "px";
  if (key === "screen") { const a = $("#screen-in"); a.style.width = S.w + "px"; a.style.height = S.h + "px"; }
  S.el.style.transform = quadMatrix(S.w, S.h, quad);
}
function placeSurfaces() {
  if (!state.scene) return;
  const v = state.view;
  if (v === "seat" || v === "board") placeSurface("boards", v);
  if (v === "seat") placeSurface("screen", v);
}
function setView(v) {
  state.view = v;
  SURF.boards.el.hidden = !(v === "seat" || v === "board");
  SURF.screen.el.hidden = v !== "seat";
  placeSurfaces();
}
window.addEventListener("resize", layout);

// ---------- 背景影片（兩個 video 輪流，換片時不會閃黑） ----------
const vids = [$("#vA"), $("#vB")];
const still = $("#still");
let cur = 0;
function clipUrl(name) { return `assets/scene/${name}.mp4`; }
function showStill(name) {
  still.src = `assets/scene/${name}.png`;
  still.classList.add("on");
}
// 播放一段背景影片。loop=false 時，播完才 resolve；影片缺檔就直接 resolve，介面照常運作
function playClip(name, { loop = false, onStart = null } = {}) {
  return new Promise((resolve) => {
    const nxt = vids[1 - cur], old = vids[cur];
    let done = false;
    const finish = () => { if (!done) { done = true; resolve(); } };
    nxt.onerror = () => { console.warn("缺少影片", name); finish(); };
    nxt.onended = loop ? null : finish;
    nxt.loop = loop;
    nxt.src = clipUrl(name);
    nxt.onloadeddata = () => {
      nxt.currentTime = 0;
      nxt.play().then(() => {
        nxt.classList.add("on");
        still.classList.remove("on");
        old.classList.remove("on");
        old.pause();
        cur = 1 - cur;
        if (onStart) onStart();
        if (loop) finish();
      }).catch(finish);
    };
    nxt.load();
  });
}
// 播一段影片，但「推近／拉遠」的鏡頭很快就到位：early 在影片開始播之後 earlyMs 毫秒 resolve，這時內容就可以出來，
// 影片繼續播完（老師照自己的步調走），done 在影片播完時 resolve
function playTimed(name, earlyMs) {
  let go;
  const early = new Promise((r) => { go = r; });
  const done = playClip(name, { onStart: () => setTimeout(go, earlyMs) });
  return { early, done };
}
function skipClip() {
  const v = vids[cur];
  if (v.duration && !v.loop) v.currentTime = Math.max(0, v.duration - 0.05);
}

// ---------- 載入 ----------
async function load() {
  const j = (u) => fetch(u).then((r) => (r.ok ? r.json() : null));
  const [data, scene, voice] = await Promise.all([j("data/content.json"), j("assets/scene/scene.json"), j("assets/voice/index.json")]);
  state.data = data; state.scene = scene; state.voice = voice || { chapters: [] };
  showStill("door_still");
  layout();
  $("#loading").hidden = true;
  state.phase = "intro";
}

// ---------- 開場：門口 → 亮暗轉場 → 老師走進來 ----------
async function enterClassroom() {
  state.phase = "transition";
  const intro = $("#intro"), fade = $("#fade");
  intro.style.opacity = 0;
  fade.style.transition = "none";
  fade.style.background = "#fff";
  fade.style.opacity = 0;
  void fade.offsetWidth;
  fade.style.transition = "opacity .5s ease-out";
  fade.style.opacity = 1;
  await sleep(550);
  fade.style.transition = "background .45s linear";
  fade.style.background = "#000";
  await sleep(500);
  intro.hidden = true;
  setView("seat");
  $("#boards").hidden = true;
  $("#screen").hidden = true;          // 老師走進來的時候，白板和投影幕上先不放字
  const walk = playClip("walkin");
  fade.style.transition = "opacity .7s ease-in";
  fade.style.opacity = 0;
  state.phase = "walkin";
  await walk;
  await playClip("idle_seat", { loop: true });
  state.phase = "menu";
  showMenu();
}
function startKey() {
  if (state.phase === "intro") enterClassroom();
  else if (state.phase === "walkin") skipClip();
}
window.addEventListener("keydown", (e) => { if (state.phase === "intro" || state.phase === "walkin") startKey(); });
window.addEventListener("pointerdown", () => { if (state.phase === "intro" || state.phase === "walkin") startKey(); });

// ---------- 白板上的選單 ----------
function showMenu() {
  state.phase = "menu";
  if (state.lesson) stopLesson();
  setView("seat");
  hideHud();
  caption("");
  const b = $("#boards-in");
  b.innerHTML = `<div class="menu"><h2>選章節</h2><div class="sub">財務工程與金融創新（一）</div><div class="grid">${state.data.chapters.map((c, i) => {
    const n = c.id.replace("ch", "").replace(/^0/, "");
    const meta = [c.lecture ? "課程講解" : "", c.exercises.length ? `習題 ${c.exercises.length} 題` : ""].filter(Boolean).join("　");
    return `<button class="mbtn" data-ch="${c.id}">第 ${n} 章　${esc(c.title)}<small>${meta}</small></button>`;
  }).join("")}</div></div>`;
  b.querySelectorAll("[data-ch]").forEach((x) => {
    x.addEventListener("click", () => openChapter(x.dataset.ch));
    x.addEventListener("mouseenter", () => previewChapter(x.dataset.ch));
    x.addEventListener("mouseleave", () => previewChapter(null));
    x.addEventListener("focus", () => previewChapter(x.dataset.ch));
  });
  previewChapter(null);
  placeSurfaces();
}

// 點了章節：鏡頭很快推近到整塊白板，白板上列出這一章的課程講解和習題（旁邊投影幕的說明只在選章節時顯示）
async function openChapter(chId) {
  if (state.phase !== "menu") return;
  state.phase = "transition";
  SURF.boards.el.hidden = true;
  SURF.screen.el.hidden = true;
  setView("transition");
  const t = playTimed("push_board", 1000);
  state.boardClip = t.done.then(() => playClip("idle_board", { loop: true }));
  await t.early;
  showChapter(chId);
}
function showChapter(chId) {
  state.phase = "menu";
  state.chapterId = chId;
  if (state.lesson) stopLesson();
  setView("board");
  hideHud();
  caption("");
  const c = state.data.chapters.find((x) => x.id === chId);
  const b = $("#boards-in");
  b.innerHTML = `<div class="menu"><button class="mback" data-back>← 換一章</button><h2>${esc(c.title)}</h2><div class="grid">
    ${c.lecture ? `<button class="mbtn" data-lec>課程講解<small>照簡報的順序，把每一步講清楚</small></button>` : ""}
    ${c.exercises.map((e) => `<button class="mbtn" data-ex="${e.id}">習題：${esc(e.title)}<small>${esc((e.source || "").replace(/^.*pdf\s*/i, ""))}</small></button>`).join("")}</div></div>`;
  b.querySelector("[data-back]").onclick = () => leaveChapter();
  b.querySelector("[data-lec]")?.addEventListener("click", () => startLesson(c, "lecture"));
  b.querySelectorAll("[data-ex]").forEach((x) => x.addEventListener("click", () => startLesson(c, "exercise", x.dataset.ex)));
  placeSurfaces();
}
// 換一章：鏡頭很快拉回座位，老師走出畫面再走回他在選單時站的位置
async function leaveChapter() {
  if (state.phase !== "menu") return;
  state.phase = "transition";
  SURF.boards.el.hidden = true;
  setView("transition");
  const t = playTimed("pull_seat", 1000);
  state.boardClip = t.done.then(() => playClip("idle_seat", { loop: true }));
  await t.early;
  showMenu();
}

// 投影幕上的章節說明：滑鼠移到哪一章，就列出那一章的小節和習題
function previewChapter(chId) {
  const a = $("#screen-in");
  if (state.view !== "seat") return;
  if (!chId) { a.innerHTML = ""; fitScreen(); return; }
  const c = state.data.chapters.find((x) => x.id === chId);
  const L = c.lecture, secs = !L ? [] : (L.handout && L.handout.length ? L.handout : L.sections || []).map((s) => s.title);   // 新版簡報用 handout 的節
  const more = (arr, n) => arr.slice(0, n).map((t) => `<li>${esc(t)}</li>`).join("") + (arr.length > n ? `<li>⋯⋯還有 ${arr.length - n} 項</li>` : "");
  a.innerHTML = `<h3>${esc(c.title)}</h3>
    ${secs.length ? `<h4>簡報（${secs.length} 節）</h4><ul>${more(secs, 5)}</ul>` : ""}
    ${c.exercises.length ? `<h4>習題（${c.exercises.length} 題）</h4><ul>${more(c.exercises.map((e) => e.title), 3)}</ul>` : ""}`;
  fitScreen();
}
// 投影幕上的字太多時縮小字體，直到放得進去
function fitScreen() {
  const a = $("#screen-in");
  a.style.fontSize = "";
  let px = parseFloat(getComputedStyle(a).fontSize) || 25;
  while (a.scrollHeight > a.clientHeight + 1 && px > 12) { px -= 1; a.style.fontSize = px + "px"; }
  a.querySelectorAll("h3,h4").forEach((h) => { h.style.fontSize = ""; });
}

// ---------- 講解 ----------
function buildPages(doc, kind) {
  const pages = [];
  if (kind === "exercise") {
    pages.push({ type: "problem", doc });
    doc.steps.forEach((s) => pages.push({ type: "step", s, sec: "" }));
    pages.push({ type: "answer", doc });
  } else {
    doc.sections.forEach((sec) => sec.steps.forEach((s) => pages.push({ type: "step", s, sec: sec.title })));
  }
  return pages;
}
// 新版課程講解（content 的 lecture.yaml 有 overview 和 handout 時）：白板是簡報，自己翻頁，不自動播放
function isSlides(doc, kind) { return kind === "lecture" && !!(doc.overview && doc.handout); }
function buildSlides(doc) {
  const pages = [{ type: "overview" }];
  doc.overview.questions.forEach((q) => q.sections.forEach((ref) => {
    const sec = doc.handout.find((h) => h.id === ref.id) || { id: ref.id, title: ref.title };
    const slides = sec.slides && sec.slides.length ? sec.slides : [{ id: "todo", title: sec.title, body: "這一節還沒寫。" }];
    slides.forEach((sl) => pages.push({ type: "slide", sl, sec }));
  }));
  return pages;
}
// 習題第一頁的「回簡報」：找出簡報裡放了這題按鈕的那一頁
function lectureSlideFor(L) {
  const lec = L.chapter.lecture;
  if (!lec || !isSlides(lec, "lecture")) return null;
  const pages = buildSlides(lec);
  const index = pages.findIndex((pg) => pg.type === "slide" && (pg.sl.exercises || []).some((e) => e.id === L.doc.id));
  return index < 0 ? null : { index, title: pages[index].sl.title || pages[index].sec.title || "" };
}
function lectureSlideById(L, id) {
  const lec = L.chapter.lecture;
  if (!lec || !isSlides(lec, "lecture")) return null;
  const pages = buildSlides(lec);
  const index = pages.findIndex((pg) => pg.type === "slide" && pg.sl.id === id);
  return index < 0 ? null : { index, title: pages[index].sl.title || pages[index].sec.title || "" };
}
function page_slides(b, L) {
  b.querySelectorAll("[data-slide]").forEach((x) => x.addEventListener("click", () => openLectureAt(L.chapter, +x.dataset.slide)));
}
async function openLectureAt(chapter, index) {
  stopLesson();
  await startLesson(chapter, "lecture");
  goPage(index);
}
function voiceUrl(L, key) { return `assets/voice/${L.chapter.id}/${key}.mp3`; }
// index.json 的 chapters 是整章有語音，exercises 是只有這幾題有語音
function hasVoice(L) { return (state.voice.chapters.includes(L.chapter.id) || (state.voice.exercises || []).includes(L.doc.id)) && !params.get("mute"); }

async function startLesson(chapter, kind, exId) {
  const doc = kind === "lecture" ? chapter.lecture : chapter.exercises.find((e) => e.id === exId) || chapter.exercises[0];
  state.phase = "lesson";
  SURF.boards.el.hidden = true;
  if (state.view !== "board") {            // 直接開講解（網址帶 ?s=）時，才需要在這裡推近
    setView("transition");
    const t = playTimed("push_board", 1000);
    state.boardClip = t.done.then(() => playClip("idle_board", { loop: true }));
    await t.early;
  }
  const manual = isSlides(doc, kind);
  const L = state.lesson = { chapter, kind, doc, pages: manual ? buildSlides(doc) : buildPages(doc, kind), i: 0, playing: !manual, manual, audio: new Audio(), dur: {}, segt: {}, tick: 0, token: 0, concepts: [], path: [] };
  $("#h-play").hidden = manual;
  if (hasVoice(L)) {
    try { L.dur = await fetch(`assets/voice/${chapter.id}/durations.json`).then((r) => r.json()); } catch (e) { L.dur = {}; }
    try { L.segt = await fetch(`assets/voice/${chapter.id}/segments.json`).then((r) => r.json()); } catch (e) { L.segt = {}; }
  }
  setView("board");
  showHud();
  goPage(0);
}
function stopLesson() {
  const L = state.lesson;
  if (!L) return;
  L.token++;
  L.audio.pause();
  cancelAnimationFrame(L.tick);
  clearTimeout(L.next);
  state.lesson = null;
}
function pageKey(L, p) {
  if (p.type === "step") return `${L.doc.id}.${p.s.id}`;
  if (p.type === "problem" && p.doc.intro) return `${L.doc.id}.intro`;
  if (p.type === "answer" && p.doc.outro) return `${L.doc.id}.outro`;
  return "";
}
function pageSeconds(L, p) {
  const k = pageKey(L, p);
  if (k && L.dur[k]) return L.dur[k];
  const segs = pageSegs(p);
  if (segs.length) return Math.max(3, segs.reduce((n, g) => n + g.text.length, 0) * 0.3 + 1.5);
  if (p.type === "problem") return Math.max(5, p.doc.problem.length * 0.12);
  return 5;
}
// 一頁的口白分成幾段：開場（不標項目），接著每一項的 say（講到哪一項就標哪一項、字幕換成那一段）
function pageSegs(p) {
  if (p.type === "problem") return p.doc.intro ? [{ text: p.doc.intro, mark: null }] : [];
  if (p.type === "answer") return p.doc.outro ? [{ text: p.doc.outro, mark: null }] : [];
  if (p.type !== "step") return [];
  const terms = p.s.terms || [];
  if (!terms.some((t) => t.say)) return p.s.narration ? [{ text: p.s.narration, mark: null, old: true }] : [];
  const segs = p.s.narration ? [{ text: p.s.narration, mark: null }] : [];
  terms.forEach((t, k) => { if (t.say) segs.push({ text: t.say, mark: k }); });
  return segs;
}
// 依時間比例找現在講到哪一段（每段時間按字數分配）
function segAt(segs, u) {
  const total = segs.reduce((n, g) => n + g.text.length, 0) || 1;
  let acc = 0;
  for (let i = 0; i < segs.length; i++) { acc += segs[i].text.length / total; if (u < acc) return i; }
  return segs.length - 1;
}
// 每一格畫面：標哪一項、字幕顯示哪一段
function playFrame(L, p, u) {
  const segs = pageSegs(p);
  const terms = p.type === "step" ? p.s.terms || [] : [];
  if (segs.length && !segs[0].old) {
    const st = L.segt[pageKey(L, p)];
    let i;
    if (st && st.length === segs.length && L.dur[pageKey(L, p)]) {   // 有每段開始時間：照實際口白換字幕
      const t = u * L.clock.dur;
      i = 0; while (i + 1 < st.length && t >= st[i + 1]) i++;
    } else i = segAt(segs, u);
    if (L.seg !== i) { L.seg = i; caption(segs[i].text); setMark(segs[i].mark); }
    return;
  }
  if (terms.length) {
    const f = (u - 0.12) / 0.8;                          // 舊格式：前 12% 先看整頁，之後每一項平均分到時間
    setMark(f < 0 || f > 1 ? (f > 1 ? terms.length - 1 : null) : Math.min(terms.length - 1, Math.floor(f * terms.length)));
  }
}

function renderPage(L) {
  const p = L.pages[L.i];
  const b = $("#boards-in");
  if (L.manual) { renderSlide(L, p, b); renderSteps(L); $("#h-count").textContent = `第 ${L.i + 1} 頁，共 ${L.pages.length} 頁`; return; }
  if (p.type === "problem") {
    const back = lectureSlideFor(L);
    b.innerHTML = `<div class="prob"><span class="tag">題目</span>${md(p.doc.problem)}${back ? `<div class="sexs"><button class="sex" data-back>${esc(back.title)}<span>›</span></button></div>` : ""}</div>`;
    if (back) b.querySelector("[data-back]").onclick = () => openLectureAt(L.chapter, back.index);
    fitPage(b.querySelector(".prob"));
  } else if (p.type === "answer") {
    b.innerHTML = `<div class="prob"><span class="tag">答案</span><div class="fm" data-fit><div>${tex(p.doc.answer, true)}</div></div></div>`;
    fitPage(b.querySelector(".prob"));
  } else {
    const s = p.s;
    const labeled = (s.terms || []).some((t) => t.label);
    const nlab = (s.terms || []).filter((t) => t.label).length;   // 只有一個箭頭說明時不編號
    // 底部「用到的工具」：這一步所有項目用到的概念（why 和短句裡的連結），不重複
    const tools = [...new Set([...(s.see || []), ...(s.terms || []).flatMap((t) => [t.why, ...[...(t.label || "").matchAll(/\[\[([\w-]+)/g)].map((m) => m[1])])])].filter((w) => state.data.concepts[w]);
    // 底部「簡報：…」：連回講義簡報裡的那一頁（step 的 slides: [簡報頁 id]）
    const slides = (s.slides || []).map((id) => lectureSlideById(L, id)).filter(Boolean);
    b.innerHTML = `<div class="page${L.kind === "exercise" ? " ex" : ""}">
      <div class="tit"><span>${esc(s.title)}${s.added ? '<span class="added">補充說明</span>' : ""}</span><span class="sec">${esc(p.sec)}</span></div>
      <div class="fm" data-fit><div>${tex(s.from, true)}</div></div>
      ${labeled ? `<div class="arow"><span class="arrow">⇓</span><div class="alabs">${(s.terms || []).map((t, k) => (t.label ? `<span class="alab" data-k="${k}">${nlab > 1 ? `<b>${circ(k + 1)}</b>` : ""}${termLabel(t)}</span>` : "")).join("")}</div></div>` : `<div class="arrow">⇓</div>`}
      <div class="fm" data-fit><div>${tex(s.to, true)}</div></div>
      ${tools.length || slides.length ? `<div class="tools">${slides.map((x) => `<a class="slink" data-slide="${x.index}">簡報：${esc(x.title)}</a>`).join("")}${tools.map((w) => `<a class="slink" data-tool="${w}">${esc(state.data.concepts[w].title)}</a>`).join("")}</div>` : ""}
    </div>`;
    page_slides(b, L);
    const page = b.querySelector(".page");
    (s.terms || []).forEach((t, k) => {
      (t.from || []).forEach((n) => page.querySelectorAll(".fa-" + n).forEach((e) => markTerm(e, k)));
      (t.to || []).forEach((n) => page.querySelectorAll(".fb-" + n).forEach((e) => markTerm(e, k)));
    });
    page.querySelectorAll(".term").forEach((e) => {
      e.addEventListener("mouseenter", () => lightTerm(page, e, true));
      e.addEventListener("mouseleave", () => lightTerm(page, e, false));
      e.addEventListener("click", () => { const k = +e.dataset.k.split(",")[0]; openConcept(s.terms[k].why, { s, k }); });
    });
    // 箭頭旁的說明：每個詞連到它用到的概念頁，彈出時先顯示這一項的說明
    page.querySelectorAll(".alab").forEach((lab) => {
      const k = +lab.dataset.k;
      lab.querySelectorAll("[data-concept]").forEach((x) => x.addEventListener("click", () => openConcept(x.dataset.concept, { s, k })));
      lab.addEventListener("mouseenter", () => setMark(k));
    });
    page.querySelectorAll("[data-tool]").forEach((x) => x.addEventListener("click", () => {
      const id = x.dataset.tool;
      const k = (s.terms || []).findIndex((t) => t.why === id || (t.label || "").includes(`[[${id}`));
      openConcept(id, { s, k: k < 0 ? null : k });
    }));
    page.querySelectorAll(".chip").forEach((c) => c.addEventListener("click", () => { const k = (s.terms || []).findIndex((t) => t.why === c.dataset.why); openConcept(c.dataset.why, { s, k }); }));
    fitPage(page);
  }
  renderSteps(L);
}
// 左下角的進度：一個點一步，已走過的淺藍，目前這步拉長，點小點跳到那一步；兩側箭頭在頭尾停用
function renderSteps(L) {
  const box = $("#h-dots");
  if (box.childElementCount !== L.pages.length) {
    box.textContent = "";
    L.pages.forEach((_, k) => {
      const b = document.createElement("button");
      b.setAttribute("aria-label", `跳到第 ${k + 1} 步`);
      b.onclick = () => goPage(k);
      box.appendChild(b);
    });
  }
  [...box.children].forEach((b, k) => { b.className = k === L.i ? "on" : k < L.i ? "done" : ""; });
  $("#h-count").textContent = `第 ${L.i + 1} 步，共 ${L.pages.length} 步`;
  $("#h-prev").disabled = L.i === 0;
  $("#h-next").disabled = L.i === L.pages.length - 1;
}
// ---------- 簡報（新版課程講解） ----------
const circ = (n) => "①②③④⑤⑥⑦⑧⑨"[n - 1] || n;
// [[概念頁 id|詞]] → 概念頁（彈出視窗）；[[@補充網頁 id|詞]] → 補充網頁（彈出視窗裡的講義頁）
function slideLinks(html) {
  const C = state.data.concepts;
  return html.replace(/\[\[(@?)([\w-]+)(?:\|([^\]]+))?\]\]/g, (m, at, id, text) => {
    const label = text || (at ? id : C[id] ? esc(C[id].title) : id);
    return `<a class="slink" ${at ? "data-note" : "data-concept"}="${id}">${label}</a>`;
  });
}
function renderSlide(L, p, b) {
  const doc = L.doc;
  if (p.type === "overview") {
    const ov = doc.overview, d = ov.diagram;
    const ask = (n) => (n ? `<span class="qmark">?${circ(n)}</span>` : "");
    const box = (x) => `<div class="obox"><div class="osym">${tex(x.symbol, false)}</div><div class="olab">${esc(x.label)}</div>${ask(x.ask)}</div>`;
    let n = 0;
    const qs = ov.questions.map((q) => `<div class="oq"><div class="oqt"><span class="qmark">${circ(q.n)}</span>${esc(q.text)}</div>${q.sections.map((r) => {
      n++;
      const sec = (doc.handout || []).find((h) => h.id === r.id);
      return `<button class="sbtn" data-sec="${r.id}">${n}. ${esc((sec && sec.title) || r.title)}</button>`;
    }).join("")}</div>`).join("");
    b.innerHTML = `<div class="page slide ov"><div class="tit"><span>${esc(L.chapter.title)}</span></div>
      <div class="oflow">${box(d.left)}<div class="oarr"><div class="oover">${ask(d.arrow.ask)}</div><div class="oshaft"></div></div>${box(d.right)}</div>
      <div class="oqs">${qs}</div></div>`;
  } else if (p.sl.flow) {
    // 首頁那張圖，部分問號換成答案（例如第 2 節最後：左框填上 dS_t）
    const d = doc.overview.diagram, f = p.sl.flow;
    const ask = (n) => (n ? `<span class="qmark">?${circ(n)}</span>` : "");
    const box = (x, sym, eq) => `<div class="obox"><div class="osym">${tex(sym || x.symbol, false)}</div><div class="olab">${esc(x.label)}</div>${eq ? `<div class="oeq">${tex(eq, false)}</div>` : ask(x.ask)}</div>`;
    b.innerHTML = `<div class="page slide ov flowonly${p.sl.title ? " has-tit" : ""}">${p.sl.title ? `<div class="tit"><span>${esc(p.sl.title).replace(/[①-⑨]/g, (m) => `<span class="qmark">${m}</span>`)}</span></div>` : ""}
      <div class="oflow">${box(d.left, f.left_symbol, f.left)}<div class="oarr"><div class="oover">${f.arrow ? esc(f.arrow) : ask(d.arrow.ask)}</div><div class="oshaft"></div></div>${box(d.right, f.right_symbol, f.right)}</div></div>`;
  } else {
    const sl = p.sl;
    b.innerHTML = `<div class="page slide${sl.tight ? " tight" : ""}">${sl.title ? `<div class="tit"><span>${esc(sl.title)}${sl.added ? '<span class="added">補充說明</span>' : ""}</span></div>` : ""}
      ${sl.pre ? `<div class="spre">${slideLinks(md(sl.pre))}</div>` : ""}
      ${sl.lead ? `<div class="slead">${slideLinks(md(sl.lead)).replace(/[①-⑨]/g, (m) => `<span class="qmark">${m}</span>`)}</div>` : ""}
      ${sl.figure ? figureHtml(sl.figure) : ""}
      ${sl.math ? `<div class="fm" data-fit><div${sl.math_size ? ` style="font-size:${sl.math_size}px"` : ""}>${tex(sl.math, true)}</div></div>` : ""}
      <div class="sbody">${slideLinks(md(sl.body || ""))}</div>
      ${(sl.exercises || []).length ? `<div class="sexs">${sl.exercises.map((e) => `<button class="sex" ${e.note ? `data-note="${esc(e.note)}"` : `data-ex="${esc(e.id)}"`}>${esc(e.label)}<span>›</span></button>`).join("")}</div>` : ""}</div>`;
  }
  const page = b.querySelector(".page");
  page.querySelectorAll("[data-sec]").forEach((x) => (x.onclick = () => goPage(L.pages.findIndex((q) => q.type === "slide" && q.sec.id === x.dataset.sec))));
  page.querySelectorAll("[data-concept]").forEach((x) => (x.onclick = () => openConcept(x.dataset.concept)));
  page.querySelectorAll("[data-note]").forEach((x) => (x.onclick = () => openNote(L, x.dataset.note)));
  page.querySelectorAll("[data-ex]").forEach((x) => (x.onclick = () => startLesson(L.chapter, "exercise", x.dataset.ex)));
  fitPage(page);
}
// 簡報上的圖。sequence：一排格子，past 灰色、底下一個括號加說明；now → next 畫箭頭
function figureHtml(f) {
  if (f.type !== "sequence") return "";
  const cell = (x) => `<div class="fcell ${x.role || ""}"><div class="fbox">${x.text ? esc(x.text) : tex(x.tex, false)}${x.ask ? '<span class="qmark">?</span>' : ""}</div>${x.role === "past" ? "" : `<div class="flab">${esc(x.label || "")}</div>`}</div>`;
  const past = f.items.filter((x) => x.role === "past"), rest = f.items.filter((x) => x.role !== "past");
  const pastHtml = past.length ? `<div class="fpast"><div class="frow">${past.map(cell).join("")}</div><div class="fbrace"></div><div class="fplab">${md(f.past_label || "")}</div></div>` : "";
  const restHtml = rest.map((x, k) => (k ? '<div class="farr"><div></div></div>' : "") + cell(x)).join("");
  return `${f.caption ? `<div class="fcap">${esc(f.caption)}</div>` : ""}<div class="fig">${pastHtml}${restHtml}</div>`;
}
function openNote(L, pageId) {
  let sec = null, i = -1;
  for (const s of L.doc.handout || []) { const k = (s.pages || []).findIndex((pg) => pg.id === pageId); if (k >= 0) { sec = s; i = k; break; } }
  if (!sec) return;
  L.path = [];
  modal.hidden = false;
  const src = "lecture.html?" + new URLSearchParams({ ch: L.chapter.id, sec: sec.id, p: i, embed: 1 });
  mIn.innerHTML = `<div class="mtop"><div class="crumbs"><span class="cur">補充說明</span></div><button class="mxbtn" data-close>關閉　Esc</button></div><iframe class="note" src="${src}"></iframe>`;
  mIn.querySelector("[data-close]").onclick = closeModal;
}

function fitPage(page) {
  // 每條公式太寬就縮小，整頁太高也縮小，讓一頁剛好放得進白板
  page.querySelectorAll("[data-fit]").forEach((box) => {
    const inner = box.firstElementChild;
    inner.style.transform = "";
    const k = Math.min(1, (box.clientWidth - 20) / inner.scrollWidth);
    if (k < 1) inner.style.transform = `scale(${k})`;
    box.style.height = inner.getBoundingClientRect().height ? "" : "";
  });
  page.style.transform = "";
  const k = Math.min(1, (SURF.boards.h - 8) / page.scrollHeight);
  if (k < 1) page.style.transform = `scale(${k})`;
}
// 習題箭頭旁的短句：有 [[概念|詞]] 就照寫，沒有就整句連到這一項的 why
function termLabel(t) {
  const C = state.data.concepts;
  const text = /\[\[/.test(t.label) ? t.label : `[[${t.why}|${t.label}]]`;
  const re = /\[\[([\w-]+)(?:\|((?:(?!\]\]).)+))?\]\]/g;
  let out = "", last = 0, m;
  while ((m = re.exec(text))) {
    out += esc(text.slice(last, m.index)) + `<a class="slink" data-concept="${m[1]}">${esc(m[2] || (C[m[1]] ? C[m[1]].title : m[1]))}</a>`;
    last = re.lastIndex;
  }
  return out + esc(text.slice(last));
}
function markTerm(e, k) {
  e.classList.add("term");
  e.dataset.k = e.dataset.k ? e.dataset.k + "," + k : String(k);
}
function lightTerm(page, e, on) {
  const ks = e.dataset.k.split(",");
  page.querySelectorAll(".term").forEach((t) => {
    const mine = t.dataset.k.split(",");
    const hit = ks.find((k) => mine.includes(k));
    t.classList.toggle("hl", on && hit !== undefined);
    for (let c = 1; c < 4; c++) t.classList.remove("hl-" + c);
    if (on && hit !== undefined) t.classList.add("hl-" + (+hit % 4));
  });
}
function setMark(k) {
  const page = $("#boards-in .page");
  if (!page) return;
  page.querySelectorAll(".term").forEach((t) => {
    const mine = t.dataset.k.split(",");
    const on = k !== null && mine.includes(String(k));
    t.classList.toggle("mark", on);
    for (let c = 1; c < 4; c++) t.classList.remove("hl-" + c);
    if (on) t.classList.add("hl-" + (k % 4));
  });
  page.querySelectorAll(".alab").forEach((lab) => {
    const on = k !== null && lab.dataset.k === String(k);
    lab.classList.toggle("on", on);
    for (let c = 0; c < 4; c++) lab.classList.remove("hl-" + c);
    if (on) lab.classList.add("hl-" + (k % 4));
  });
}

function caption(text) {
  const c = $("#caption");
  c.textContent = text || "";
  c.hidden = !text;
}

// 播放一頁：口白 → 講到哪一項就標哪一項 → 講完換下一頁
function goPage(i) {
  const L = state.lesson;
  if (!L) return;
  L.i = Math.max(0, Math.min(L.pages.length - 1, i));
  L.token++;
  const token = L.token;
  cancelAnimationFrame(L.tick);
  clearTimeout(L.next);
  L.audio.pause();
  renderPage(L);
  if (L.manual) { caption(""); return; }
  const p = L.pages[L.i];
  L.seg = -1;
  const segs0 = pageSegs(p);
  caption(segs0.length ? segs0[0].text : "");
  const dur = pageSeconds(L, p);
  const key = pageKey(L, p);
  const useAudio = key && L.dur[key];
  L.clock = { t: 0, dur, start: performance.now(), base: 0 };
  if (useAudio) {
    L.audio.src = voiceUrl(L, key);
    L.audio.currentTime = 0;
    L.audio.muted = !!params.get("mute");
    // 瀏覽器不准自動播放聲音（還沒點過頁面）時，先停在這一頁，等按「播放」再開始
    if (L.playing) L.audio.play().catch((e) => { if (e && e.name === "NotAllowedError") pauseLesson(); });
  }
  const loop = () => {
    if (token !== L.token) return;
    let t;
    if (useAudio) t = L.audio.currentTime;
    else { t = L.clock.base + (L.playing ? (performance.now() - L.clock.start) / 1000 : 0); }
    L.clock.t = t;
    playFrame(L, p, t / dur);
    const finished = useAudio ? L.audio.ended : t >= dur;
    if (finished && L.playing) {
      L.next = setTimeout(() => { if (token === L.token && L.playing) { if (L.i < L.pages.length - 1) goPage(L.i + 1); else endOfLesson(); } }, 800);
      return;
    }
    L.tick = requestAnimationFrame(loop);
  };
  L.tick = requestAnimationFrame(loop);
}
function endOfLesson() {
  caption("這一段講完了。想看別的，按「目錄」。");
}
function pauseLesson() {
  const L = state.lesson;
  if (!L || !L.playing || L.manual) return;
  L.playing = false;
  L.audio.pause();
  L.clock.base = L.clock.t;
  $("#h-play").textContent = "播放";
}
function resumeLesson() {
  const L = state.lesson;
  if (!L || L.playing || L.manual) return;
  L.playing = true;
  const p = L.pages[L.i], key = pageKey(L, p);
  if (key && L.dur[key]) L.audio.play().catch(() => {});
  $("#h-play").textContent = "暫停";
  goPageContinue(L, L.clock.t);        // 從目前進度接著播，不重畫頁面、不重播口白
}
function goPageContinue(L, t0) {
  // 從目前進度接著播（不重畫頁面、不重新播口白）
  const token = ++L.token;
  const p = L.pages[L.i], dur = pageSeconds(L, p);
  const key = pageKey(L, p), useAudio = key && L.dur[key];
  L.clock.base = t0; L.clock.start = performance.now();
  const loop = () => {
    if (token !== L.token) return;
    const t = useAudio ? L.audio.currentTime : L.clock.base + (L.playing ? (performance.now() - L.clock.start) / 1000 : 0);
    L.clock.t = t;
    playFrame(L, p, t / dur);
    const finished = useAudio ? L.audio.ended : t >= dur;
    if (finished && L.playing) {
      L.next = setTimeout(() => { if (token === L.token && L.playing) { if (L.i < L.pages.length - 1) goPage(L.i + 1); else endOfLesson(); } }, 800);
      return;
    }
    L.tick = requestAnimationFrame(loop);
  };
  L.tick = requestAnimationFrame(loop);
}

// ---------- 控制 ----------
function showHud() { $("#hud").hidden = REC; }
function hideHud() { $("#hud").hidden = true; }
$("#h-play").onclick = () => { const L = state.lesson; if (!L) return; L.playing ? pauseLesson() : resumeLesson(); };
$("#h-prev").onclick = () => state.lesson && goPage(state.lesson.i - 1);
$("#h-next").onclick = () => state.lesson && goPage(state.lesson.i + 1);
$("#h-menu").onclick = () => {
  const L = state.lesson;
  if (!L) return;
  const chId = L.chapter.id;
  modal.hidden = true;
  stopLesson();
  showChapter(chId);
};
window.addEventListener("keydown", (e) => {
  if (state.phase !== "lesson" || !state.lesson || !modal.hidden) return;
  if (e.key === " ") { e.preventDefault(); $("#h-play").click(); }
  else if (e.key === "ArrowRight") $("#h-next").click();
  else if (e.key === "ArrowLeft") $("#h-prev").click();
  else if (e.key === "Escape") $("#h-menu").click();
});

// ---------- 彈出視窗：這一步怎麼套、概念頁 ----------
const modal = $("#modal"), mIn = $("#modal-in");
function closeModal() {
  const L = state.lesson;
  if (modal.hidden) return;
  modal.hidden = true;
  if (L) {
    L.path = [];
    if (L.wasPlaying) resumeLesson();
  }
}
modal.addEventListener("pointerdown", (e) => { if (e.target === modal) closeModal(); });
window.addEventListener("keydown", (e) => { if (e.key === "Escape" && !modal.hidden) { e.stopPropagation(); closeModal(); } }, true);

// ctx = { s: 步驟, k: 被點的 term 編號 }：第一層顯示「這一步怎麼從 A 式變成 B 式」
async function openConcept(id, ctx) {
  const L = state.lesson;
  if (!L) return;
  if (modal.hidden) { L.wasPlaying = L.playing; pauseLesson(); }
  L.path = [id];
  L.ctx = ctx || null;
  modal.hidden = false;
  renderModal();
}
function stepBlock(L) {
  const c = L.ctx;
  if (!c) return "";
  const s = c.s, t = c.k !== null && c.k !== undefined ? (s.terms || [])[c.k] : null;
  const mark = t ? `<div class="mformula">${tex(s.from, true)}</div><div class="arrow">⇓</div><div class="mformula">${tex(s.to, true)}</div>` : "";
  const plain = (x) => x.replace(/\[\[[\w-]+\|([^\]]+)\]\]/g, "$1").replace(/\[\[([\w-]+)\]\]/g, "$1");
  const ask = t && t.label ? `<div class="ask">${(c.s.terms || []).filter((x) => x.label).length > 1 ? circ(c.k + 1) + " " : ""}${esc(plain(t.label))}</div>` : "";
  const apply = t && t.apply ? `<div class="apply">${md(t.apply)}</div>` : "";
  const auto = t && !t.apply ? `<div class="apply">這一項在原式的第 ${(t.from || []).join("、") || "—"} 項，變成新式的第 ${(t.to || []).join("、") || "—"} 項，用到下面的概念。</div>` : "";
  return `<section class="stepbox"><h4>這一步：${esc(s.title)}</h4>${mark}${ask}${apply}${auto}</section>`;
}
function renderModal() {
  const L = state.lesson, a = mIn;
  const C = state.data.concepts;
  const id = L.path[L.path.length - 1], c = C[id];
  const first = L.path.length === 1;
  const crumbs = [`<button data-pop="-1">回這一步</button>`].concat(L.path.map((q, i) => (i === L.path.length - 1
    ? `<span class="cur">${esc(C[q].title)}</span>` : `<button data-pop="${i}">${esc(C[q].title)}</button>`)));
  const en = (c.keywords || []).find((k) => /[A-Za-z]/.test(k)) || c.title;
  const prompt = `請用高中生看得懂的方式解釋：${c.title}（${en}），並給一個簡單的例子。`;
  const rel = (c.backlinks || []).filter((b) => b.kind === "concept").map((b) => `<button data-go="${b.id}">${esc(C[b.id].title)}</button>`).join("");
  a.innerHTML = `<div class="mtop"><div class="crumbs">${crumbs.join('<span>›</span>')}</div><button class="mxbtn" data-close>關閉　Esc</button></div>
    ${first ? stepBlock(L) : ""}
    <h3>${first ? "用到的概念：" : ""}${esc(c.title)}</h3><p class="summary">${esc(c.summary || "")}</p><div>${md(c.body)}</div>
    ${(c.links || []).length ? `<h4>往下看（這一頁用到的概念）</h4><div class="crel">${c.links.map((l) => `<button data-go="${l}">${esc(C[l].title)}</button>`).join("")}</div>` : ""}
    <div class="cbox"><h4 style="margin-top:0">還是看不懂？</h4>
      <div class="kw">${(c.keywords || []).map((k) => `<a href="https://www.google.com/search?q=${encodeURIComponent(k)}" target="_blank" rel="noopener noreferrer">${esc(k)}</a>`).join("")}</div>
      <button class="cbtn" data-copy>複製成問 AI 的句子</button></div>
    ${rel ? `<h4>哪些概念會用到這一頁</h4><div class="crel">${rel}</div>` : ""}`;
  if (first && L.ctx) {
    const box = a.querySelector(".stepbox"), s = L.ctx.s, k = L.ctx.k;
    const t = k !== null && k !== undefined ? (s.terms || [])[k] : null;
    if (t) {
      (t.from || []).forEach((n) => box.querySelectorAll(".fa-" + n).forEach((e) => e.classList.add("term", "mark", "hl-" + (k % 4))));
      (t.to || []).forEach((n) => box.querySelectorAll(".fb-" + n).forEach((e) => e.classList.add("term", "mark", "hl-" + (k % 4))));
    }
  }
  a.querySelector("[data-close]").onclick = closeModal;
  a.querySelector("[data-copy]").addEventListener("click", async (ev) => {
    const btn = ev.currentTarget;
    try { await navigator.clipboard.writeText(prompt); btn.textContent = "已複製"; } catch { window.prompt("複製這句話去問 AI：", prompt); }
    setTimeout(() => (btn.textContent = "複製成問 AI 的句子"), 1600);
  });
  a.querySelectorAll("[data-pop]").forEach((b) => b.addEventListener("click", () => {
    const i = +b.dataset.pop;
    if (i < 0) { L.path = [L.path[0]]; } else L.path = L.path.slice(0, i + 1);
    renderModal();
  }));
  a.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => { L.path.push(b.dataset.go); renderModal(); }));
  modal.scrollTop = 0; $("#modal-box").scrollTop = 0;
}

// ---------- 啟動 ----------
load().then(async () => {
  // 測試和錄影用：?s=menu 直接到選單，?s=lec / ?s=ex 直接開講解（&ch= &id=）
  const s = params.get("s");
  if (!s) return;
  $("#intro").hidden = true;
  setView("seat");
  await playClip("idle_seat", { loop: true });
  if (s === "menu") { showMenu(); return; }
  const ch = state.data.chapters.find((c) => c.id === (params.get("ch") || "ch02")) || state.data.chapters[0];
  startLesson(ch, s === "lec" ? "lecture" : "exercise", params.get("id") || undefined);
}).catch((e) => { $("#loading").textContent = "載入失敗：" + e.message; console.error(e); });
