// 解題面板：講解 / 習題、KaTeX、項對應、wiki 式概念頁、跟著口白捲動
const MACROS = { "\\fa": "\\htmlClass{fa-#1}{#2}", "\\fb": "\\htmlClass{fb-#1}{#2}" };

function esc(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function tex(src, display) {
  try {
    return katex.renderToString(src, { displayMode: !!display, trust: true, strict: false, macros: { ...MACROS }, throwOnError: false });
  } catch (e) {
    return `<code>${esc(src)}</code>`;
  }
}
function inline(s) {
  return s.split("$").map((part, i) => (i % 2 ? tex(part, false) : esc(part))).join("");
}
// 概念頁和題目用的簡易 markdown：段落、「- 」清單、$..$ 行內公式、單獨成段的 $$..$$ 顯示公式
function md(src) {
  return String(src || "").trim().split(/\n\s*\n/).map((b) => {
    b = b.trim();
    if (/^\$\$[\s\S]*\$\$$/.test(b)) return `<div class="m-disp">${tex(b.slice(2, -2), true)}</div>`;
    const lines = b.split("\n");
    if (lines.every((l) => /^\s*-\s/.test(l))) return "<ul>" + lines.map((l) => "<li>" + inline(l.replace(/^\s*-\s/, "")) + "</li>").join("") + "</ul>";
    return "<p>" + inline(lines.join(" ")) + "</p>";
  }).join("");
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export class Solver {
  constructor(data, { onBack }) {
    this.data = data;
    this.onBack = onBack;
    this.root = document.getElementById("solver");
    this.stream = document.getElementById("sv-stream");
    this.scroller = document.getElementById("sv-scroll");
    this.aside = document.getElementById("sv-concept");
    this.caption = document.getElementById("sv-caption");
    this.playBtn = document.getElementById("sv-play");
    this.followBtn = document.getElementById("sv-follow");
    this.doc = null;
    this.path = [];          // 點進去的概念頁路徑
    this.steps = [];
    this.playing = false;
    this.manual = false;
    this.t = 0;              // 目前播放到第幾秒
    this.raf = 0;

    document.getElementById("sv-back").onclick = () => { this.close(); this.onBack(); };
    this.playBtn.onclick = () => (this.playing ? this.pause() : this.play());
    this.followBtn.onclick = () => { this.manual = false; this.followBtn.hidden = true; this.scrollToTime(true); };
    const grab = () => { if (this.playing) { this.manual = true; this.followBtn.hidden = false; } };
    this.scroller.addEventListener("wheel", grab, { passive: true });
    this.scroller.addEventListener("touchmove", grab, { passive: true });
  }

  // ---------- open / close ----------
  open(chapter, kind, exId) {
    const doc = kind === "lecture" ? chapter.lecture : chapter.exercises.find((e) => e.id === exId) || chapter.exercises[0];
    this.chapter = chapter;
    this.kind = kind;
    this.doc = doc;
    this.rootLabel = kind === "lecture" ? "課程講解" : "習題";
    document.getElementById("sv-title").textContent = `${chapter.title}｜${kind === "lecture" ? "課程講解" : doc.title}`;
    this.path = [];
    this.aside.hidden = true;
    this.voice = null;
    this.render();
    this.loadVoice(chapter.id);
    this.root.hidden = false;
    this.scroller.scrollTop = 0;
    this.t = 0;
    this.setPlaying(false);
    this.caption.textContent = "按「播放講解」跟著老師走，或自己滾動。滑過公式裡有底線的項會亮起對應的項，點下去看為什麼。";
  }
  // 有配音就用配音：assets/voice/<章>/durations.json 記每個步驟的秒數，<doc id>.<step id>.wav 是音檔。沒有就退回用字數估時間。
  async loadVoice(chId) {
    try {
      const idx = await fetch("assets/voice/index.json").then((x) => (x.ok ? x.json() : { chapters: [] }));
      if (!idx.chapters.includes(chId)) return;                 // 清單裡沒有這章就不請求，避免主控台出現 404
      const r = await fetch(`assets/voice/${chId}/durations.json`);
      if (!r.ok) return;
      this.voice = { dir: `assets/voice/${chId}/`, dur: await r.json() };
      this.computeTimeline();
    } catch (e) { /* 沒有配音，維持估時 */ }
  }
  voiceKey(s) { return `${this.doc.id}.${s.id}`; }
  narrationSeconds(s) {
    const d = this.voice && this.voice.dur[this.voiceKey(s)];
    return d ? d + 0.6 : Math.max(3, (s.narration || "").length * 0.3 + 1.5);
  }
  playVoiceFor(i, offset) {
    this.stopVoice();
    if (!this.voice || window.__app?.muted) return;
    const s = this.steps[i];
    if (!this.voice.dur[this.voiceKey(s)]) return;
    const a = new Audio(this.voice.dir + this.voiceKey(s) + ".wav");
    a.currentTime = Math.max(0, offset || 0);
    a.play().catch(() => {});
    this.audioEl = a;
    this.audioIdx = i;
  }
  stopVoice() {
    if (this.audioEl) { this.audioEl.pause(); this.audioEl = null; }
    this.audioIdx = -1;
  }
  close() {
    this.stopVoice();
    this.pause();
    this.root.hidden = true;
  }

  // ---------- render doc ----------
  render() {
    const d = this.doc;
    const parts = [];
    this.steps = [];
    if (this.kind === "exercise") {
      parts.push(`<div class="problem"><div class="tag">題目</div>${md(d.problem)}</div>`);
      d.steps.forEach((s) => this.steps.push(s));
    } else {
      d.sections.forEach((sec) => {
        parts.push(`<h3 class="sec-title" data-sec="${sec.id}">${esc(sec.title)}</h3>`);
        sec.steps.forEach((s) => this.steps.push({ ...s, _after: parts.length }));
      });
    }
    // steps are placed in order after their section titles
    this.stream.innerHTML = "";
    if (this.kind === "exercise") {
      this.stream.innerHTML = parts.join("");
      this.steps.forEach((s, i) => this.stream.appendChild(this.stepEl(s, i)));
      const ans = document.createElement("div");
      ans.className = "problem";
      ans.innerHTML = `<div class="tag">答案</div><div class="m-disp">${tex(d.answer, true)}</div>`;
      this.stream.appendChild(ans);
    } else {
      let i = 0;
      d.sections.forEach((sec) => {
        const h = document.createElement("h3");
        h.className = "sec-title";
        h.textContent = sec.title;
        this.stream.appendChild(h);
        sec.steps.forEach((s) => this.stream.appendChild(this.stepEl(s, i++)));
      });
    }
    this.stepEls = [...this.stream.querySelectorAll(".step")];
    this.computeTimeline();
  }

  stepEl(s, i) {
    const el = document.createElement("section");
    el.className = "step";
    el.dataset.i = i;
    el.dataset.id = s.id;
    const whys = [...new Set((s.terms || []).map((t) => t.why))];
    el.innerHTML = `
      <h3>${esc(s.title)}${s.added ? '<span class="added">補充說明</span>' : ""}</h3>
      <div class="f-from">${tex(s.from, true)}</div>
      <div class="arrow">⇓</div>
      <div class="f-to">${tex(s.to, true)}</div>
      <div class="narr">${esc(s.narration || "")}</div>
      <div class="whys">${whys.map((w) => `<button class="chip" data-why="${w}"><b>為什麼</b> ${esc(this.data.concepts[w].title)}</button>`).join("")}</div>`;
    // 項對應
    (s.terms || []).forEach((t, k) => {
      (t.from || []).forEach((n) => el.querySelectorAll(".fa-" + n).forEach((e) => this.mark(e, k)));
      (t.to || []).forEach((n) => el.querySelectorAll(".fb-" + n).forEach((e) => this.mark(e, k)));
    });
    el.querySelectorAll(".term").forEach((e) => {
      e.addEventListener("mouseenter", () => this.light(el, e, true));
      e.addEventListener("mouseleave", () => this.light(el, e, false));
      e.addEventListener("click", () => {
        const k = +e.dataset.k.split(",")[0];
        this.pause();
        this.openConcept(s.terms[k].why, true);
      });
    });
    el.querySelectorAll(".chip").forEach((c) => c.addEventListener("click", () => { this.pause(); this.openConcept(c.dataset.why, true); }));
    el._step = s;
    return el;
  }
  mark(e, k) {
    e.classList.add("term");
    e.dataset.k = e.dataset.k ? e.dataset.k + "," + k : String(k);
  }
  light(stepEl, e, on) {
    const ks = e.dataset.k.split(",");
    stepEl.querySelectorAll(".term").forEach((t) => {
      const mine = t.dataset.k.split(",");
      const hit = ks.find((k) => mine.includes(k));
      t.classList.toggle("hl", on && hit !== undefined);
      for (let c = 0; c < 4; c++) t.classList.remove("hl-" + c);
      if (on && hit !== undefined) t.classList.add("hl-" + (+hit % 4));
    });
  }

  // ---------- concepts (wiki) ----------
  openConcept(id, reset) {
    if (reset) this.path = [];
    if (this.path[this.path.length - 1] !== id) this.path.push(id);
    this.renderConcept();
  }
  renderConcept() {
    const a = this.aside;
    const id = this.path[this.path.length - 1];
    const c = this.data.concepts[id];
    a.hidden = false;
    const crumbs = [`<button data-pop="-1">${esc(this.rootLabel)}</button>`]
      .concat(this.path.map((p, i) => (i === this.path.length - 1
        ? `<span class="cur">${esc(this.data.concepts[p].title)}</span>`
        : `<button data-pop="${i}">${esc(this.data.concepts[p].title)}</button>`)));
    const en = (c.keywords || []).find((k) => /[A-Za-z]/.test(k)) || c.title;
    const prompt = `請用高中生看得懂的方式解釋：${c.title}（${en}），並給一個簡單的例子。`;
    const rel = (c.backlinks || []).map((b) => {
      if (b.kind === "concept") return `<button data-go="${b.id}">${esc(this.data.concepts[b.id].title)}</button>`;
      const here = b.id === this.doc.id;
      const label = (b.kind === "exercise" ? "習題：" : "課程：") + b.title;
      return here ? `<button data-step="${b.step}">${esc(label)}</button>` : `<div class="plain">${esc(label)}</div>`;
    }).join("");
    a.innerHTML = `
      <div class="crumbs">${crumbs.join('<span class="sep">›</span>')}</div>
      <h3>${esc(c.title)}</h3>
      <p class="summary">${esc(c.summary || "")}</p>
      <div class="body">${md(c.body)}</div>
      ${(c.links || []).length ? `<div class="rel"><h4>往下看（這一頁用到的概念）</h4>${c.links.map((l) => `<button data-go="${l}">${esc(this.data.concepts[l].title)}</button>`).join("")}</div>` : ""}
      <div class="box">
        <h4>還是看不懂？</h4>
        <div class="kw">${(c.keywords || []).map((k) => `<a href="https://www.google.com/search?q=${encodeURIComponent(k)}" target="_blank" rel="noopener noreferrer">${esc(k)}</a>`).join("")}</div>
        <button class="btn" data-copy>複製成問 AI 的句子</button>
      </div>
      <div class="rel"><h4>哪些地方用到這個概念</h4>${rel || '<div class="plain">（目前沒有）</div>'}</div>`;
    a.querySelectorAll("[data-pop]").forEach((b) => b.addEventListener("click", () => {
      const i = +b.dataset.pop;
      if (i < 0) { this.path = []; a.hidden = true; return; }
      this.path = this.path.slice(0, i + 1);
      this.renderConcept();
    }));
    a.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => this.openConcept(b.dataset.go)));
    a.querySelectorAll("[data-step]").forEach((b) => b.addEventListener("click", () => this.focusStep(b.dataset.step)));
    a.querySelector("[data-copy]").addEventListener("click", async (ev) => {
      const btn = ev.currentTarget;
      try { await navigator.clipboard.writeText(prompt); btn.textContent = "已複製"; }
      catch { window.prompt("複製這句話去問 AI：", prompt); }
      setTimeout(() => (btn.textContent = "複製成問 AI 的句子"), 1600);
    });
    a.scrollTop = 0;
  }
  focusStep(id) {
    const el = this.stepEls.find((e) => e.dataset.id === id);
    if (!el) return;
    this.scroller.scrollTop = el.offsetTop - this.scroller.clientHeight * 0.3;
    el.classList.add("active");
    setTimeout(() => el.classList.remove("active"), 1600);
  }

  // ---------- follow-along scroll ----------
  // 沒有口白音檔的時候先用字數估時間；音檔放好後用 narrationSeconds 取代
  computeTimeline() {
    let t = 0;
    this.timeline = this.steps.map((s, i) => {
      const d = this.narrationSeconds ? this.narrationSeconds(s) : Math.max(3, (s.narration || "").length * 0.3 + 1.5);
      const row = { start: t, dur: d };
      t += d;
      return row;
    });
    this.total = t;
  }
  centerOf(i) {
    const e = this.stepEls[Math.min(i, this.stepEls.length - 1)];
    return e.offsetTop + e.offsetHeight / 2;
  }
  currentIndex() {
    let i = this.timeline.findIndex((r) => this.t < r.start + r.dur);
    return i < 0 ? this.timeline.length - 1 : i;
  }
  scrollToTime(snap) {
    if (!this.stepEls.length) return;
    const i = this.currentIndex();
    const r = this.timeline[i];
    const p = Math.min(1, Math.max(0, (this.t - r.start) / r.dur));
    const a = this.centerOf(i);
    const b = i + 1 < this.stepEls.length ? this.centerOf(i + 1) : a;
    const y = a + (b - a) * p * 0.85;                      // 在這一步停留，接近尾聲才慢慢往下一步移
    const target = y - this.scroller.clientHeight * 0.42;
    this.scroller.scrollTop = snap ? target : this.scroller.scrollTop + (target - this.scroller.scrollTop) * 0.12;
    this.stepEls.forEach((e, k) => e.classList.toggle("active", k === i));
    this.caption.textContent = this.steps[i].narration || "";
  }
  setPlaying(on) {
    this.playing = on;
    this.playBtn.textContent = on ? "⏸ 暫停" : (this.t > 0 ? "▶ 繼續" : "▶ 播放講解");
  }
  play() {
    if (this.t >= this.total) this.t = 0;
    this.manual = false;
    this.followBtn.hidden = true;
    this.setPlaying(true);
    this.audioIdx = -1;
    let last = performance.now();
    const tick = (now) => {
      if (!this.playing) return;
      this.t += (now - last) / 1000;
      last = now;
      if (this.t >= this.total) { this.t = this.total; this.setPlaying(false); this.playBtn.textContent = "↻ 重播"; return; }
      if (!this.manual) this.scrollToTime(false);
      const ci = this.currentIndex();
      if (ci !== this.audioIdx) this.playVoiceFor(ci, this.t - this.timeline[ci].start);
      this.raf = requestAnimationFrame(tick);
    };
    this.raf = requestAnimationFrame(tick);
  }
  pause() {
    this.stopVoice();
    cancelAnimationFrame(this.raf);
    if (this.playing) this.setPlaying(false);
  }
}
