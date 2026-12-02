import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { Solver } from "./solver.js";

const $ = (s) => document.querySelector(s);
const params = new URLSearchParams(location.search);
const W = 480, H = 270;                       // 3D 畫面算這麼小，再用 CSS 整數放大不平滑（像素風）
const b2t = (p) => [p[0], p[2], -p[1]];       // Blender (x, y, z 向上) -> Three (x, y 向上, -z)
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const ROLL = new THREE.Quaternion();
const AXIS_Z = new THREE.Vector3(0, 0, 1);

const renderer = new THREE.WebGLRenderer({ canvas: $("#view"), antialias: false });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0d0d10);
scene.add(new THREE.AmbientLight(0xffffff, Math.PI * 0.62));
const sun = new THREE.DirectionalLight(0xfff4e6, Math.PI * 0.42);
sun.position.set(-2, 6, -3);
scene.add(sun);

const state = { phase: "loading", data: null, layout: null, cams: {}, cam: null, teacher: null, t0: performance.now() };
window.__app = state;                         // 方便測試腳本讀狀態

// ---------- load ----------
async function load() {
  const [layout, mats, data] = await Promise.all([
    fetch("assets/classroom_layout.json").then((r) => r.json()),
    fetch("assets/classroom_materials.json").then((r) => r.json()),
    fetch("data/content.json").then((r) => r.json()),
  ]);
  state.layout = layout;
  state.data = data;
  const gltf = await new GLTFLoader().loadAsync("assets/classroom.glb");
  const cache = {};
  const recolor = (m) => {
    const info = mats[m.name];
    if (!info) return m;
    const key = m.name;
    if (!cache[key]) {
      cache[key] = info.emissive
        ? new THREE.MeshBasicMaterial({ color: new THREE.Color(info.color) })
        : new THREE.MeshLambertMaterial({ color: new THREE.Color(info.color) });
    }
    return cache[key];
  };
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    o.material = Array.isArray(o.material) ? o.material.map(recolor) : recolor(o.material);
  });
  scene.add(gltf.scene);
  for (const [k, c] of Object.entries(layout.cameras)) {
    const cam = new THREE.PerspectiveCamera((2 * Math.atan(10.125 / c.mm) * 180) / Math.PI, W / H, 0.05, 60);
    cam.position.set(...b2t(c.loc));
    cam.lookAt(...b2t(c.target));
    state.cams[k] = cam;
  }
  state.cam = state.cams.door;
  state.teacher = await makeTeacher();
  scene.add(state.teacher.group);
  state.teacher.group.visible = false;
  state.solver = new Solver(data, { onBack: () => showMenu() });
  $("#loading").hidden = true;
  state.phase = "intro";
}

// ---------- the teacher: skinned MakeHuman body, walk cycle from CMU motion capture (assets/teacher.glb) ----------
async function makeTeacher() {
  const gltf = await new GLTFLoader().loadAsync("assets/teacher.glb");
  const g = new THREE.Group();
  g.add(gltf.scene);
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    o.frustumCulled = false;
    const re = (m) => new THREE.MeshLambertMaterial({ color: m.color.clone() });
    o.material = Array.isArray(o.material) ? o.material.map(re) : re(o.material);
  });
  const mixer = new THREE.AnimationMixer(gltf.scene);
  const clip = gltf.animations.find((a) => a.name === "walk") || gltf.animations[0];
  const walk = mixer.clipAction(clip);
  const bones = {};
  gltf.scene.traverse((o) => { if (o.isBone) bones[o.name] = o; });
  return { group: g, mixer, walk, bones, walking: false };
}
// （three.js 會把骨頭名字裡的「.」拿掉：upperarm01.L 變 upperarm01L）
// 站著講課：手臂自然下垂、右手握筆在身前、一點呼吸。骨頭的休息方向和世界座標對齊，所以直接轉世界軸就好。
const _q = new THREE.Quaternion();
const AX = new THREE.Vector3(1, 0, 0), AZ = new THREE.Vector3(0, 0, 1);
function applyIdle(t) {
  const B = state.teacher.bones;
  const set = (name, axis, ang) => { if (B[name]) B[name].quaternion.setFromAxisAngle(axis, ang); };
  const breath = Math.sin(t * 1.7) * 0.012;
  set("upperarm01L", AZ, -0.62);                // 左臂從斜伸改成垂在身側
  set("upperarm01R", AZ, 0.62);
  set("lowerarm01L", AX, -0.35 + breath);
  set("lowerarm01R", AX, -1.05 + Math.sin(t * 0.8) * 0.05);   // 握筆的右手抬在身前
  set("spine03", AX, breath * 0.6);
  set("neck01", AX, -breath * 0.5);
}
function setWalking(on) {
  const T = state.teacher;
  if (!T || T.walking === on) return;
  T.walking = on;
  if (on) T.walk.reset().play();
  else { T.walk.stop(); T.mixer.update(0); }
}

// ---------- phases ----------
function setCam(name) { state.cam = state.cams[name]; }

async function enterClassroom() {
  state.phase = "transition";
  const intro = $("#intro"), fade = $("#fade");
  intro.style.opacity = 0;
  // 先亮起來，再暗下去，暗的時候直接換到座位的第一人稱視角
  fade.style.transition = "opacity .5s ease-out";
  fade.style.background = "#fff";
  fade.style.opacity = 1;
  await sleep(550);
  fade.style.transition = "background .45s linear";
  fade.style.background = "#000";
  await sleep(500);
  intro.hidden = true;
  setCam("seat");
  fade.style.transition = "opacity .7s ease-in";
  fade.style.opacity = 0;
  await sleep(800);
  await teacherEnters();
}

async function teacherEnters() {
  state.phase = "teacher";
  const T = state.teacher, g = T.group;
  const lay = state.layout.teacher;
  const from = b2t([lay.walk_in_from[0], lay.walk_in_from[1], 0]);
  const to = b2t([lay.stand[0], lay.stand[1], 0]);
  g.visible = true;
  g.position.set(...from);
  const dir = new THREE.Vector3(to[0] - from[0], 0, to[2] - from[2]);
  g.rotation.y = Math.atan2(dir.x, dir.z);
  const dur = params.get("fast") ? 300 : 5200;
  const t0 = performance.now();
  await new Promise((res) => {
    const step = () => {
      const u = Math.min(1, (performance.now() - t0) / dur);
      g.position.set(from[0] + (to[0] - from[0]) * u, 0, from[2] + (to[2] - from[2]) * u);
      setWalking(u < 1);
      u < 1 ? requestAnimationFrame(step) : res();
    };
    step();
  });
  g.rotation.y = Math.PI;                           // 轉過來面對同學
  setWalking(false);
  showCaption("同學好。今天想看哪一章？");
  showMenu();
}

function showCaption(text) {
  const c = $("#caption");
  c.textContent = text;
  c.hidden = !text;
}

function showMenu() {
  state.phase = "menu";
  const board = $("#board");
  const chapters = state.data.chapters;
  showCaption("今天想看哪一章？");
  board.hidden = false;
  board.innerHTML = `<h1>選章節</h1><div class="sub">財務工程與金融創新（一）</div>` +
    chapters.map((c) => `<button class="opt" data-ch="${c.id}">${c.title}
      <small>${c.lecture ? "課程講解" : ""}${c.lecture && c.exercises.length ? "　" : ""}${c.exercises.length ? `習題 ${c.exercises.length} 題` : ""}</small></button>`).join("");
  board.querySelectorAll("[data-ch]").forEach((b) => b.addEventListener("click", () => showModes(b.dataset.ch)));
  if (params.get("rec")) board.hidden = true;               // 錄影模式不顯示選單
}

function showModes(chId) {
  const ch = state.data.chapters.find((c) => c.id === chId);
  const board = $("#board");
  showCaption("想聽課程講解，還是看習題？");
  board.innerHTML = `<button class="linkback" data-back>← 換一章</button><h1>${ch.title}</h1><div class="sub">選一種看法</div>` +
    (ch.lecture ? `<button class="opt" data-lec>課程講解<small>照簡報的順序，把每一步講清楚</small></button>` : "") +
    ch.exercises.map((e) => `<button class="opt" data-ex="${e.id}">習題講解：${e.title}<small>${e.source || ""}</small></button>`).join("");
  board.querySelector("[data-back]").onclick = showMenu;
  const go = (kind, ex) => { board.hidden = true; showCaption(""); state.phase = "solver"; state.solver.open(ch, kind, ex); };
  board.querySelector("[data-lec]")?.addEventListener("click", () => go("lecture"));
  board.querySelectorAll("[data-ex]").forEach((b) => b.addEventListener("click", () => go("exercise", b.dataset.ex)));
}

// ---------- main loop ----------
let lastNow = 0;
function frame(now) {
  requestAnimationFrame(frame);
  if (!state.cam) return;
  const t = (now - state.t0) / 1000;
  const dt = Math.min(0.1, (now - lastNow) / 1000);
  lastNow = now;
  if (state.teacher) { if (state.teacher.walking) state.teacher.mixer.update(dt); else applyIdle(t); }
  const cam = state.cam;
  if (cam === state.cams.seat) {                    // 坐著呼吸的微動：在 lookAt 的朝向上疊一個很小的翻滾
    if (!cam.userData.base) cam.userData.base = cam.quaternion.clone();
    cam.quaternion.copy(cam.userData.base).multiply(ROLL.setFromAxisAngle(AXIS_Z, Math.sin(t * 0.9) * 0.0025));
  }
  renderer.render(scene, cam);
}

function startKey() {
  if (state.phase !== "intro") return;
  enterClassroom();
}
window.addEventListener("keydown", startKey);
window.addEventListener("pointerdown", startKey);

load().then(async () => {
  requestAnimationFrame(frame);
  // 測試用：?s=seat 直接到選單，?s=lec / ?s=ex 直接開講解
  const s = params.get("s");
  if (s) {
    $("#intro").hidden = true;
    setCam("seat");
    state.teacher.group.visible = true;
    const lay = state.layout.teacher;
    state.teacher.group.position.set(...b2t([lay.stand[0], lay.stand[1], 0]));
    state.teacher.group.rotation.y = Math.PI;
    showMenu();
    if (s === "lec" || s === "ex") {
      const ch = state.data.chapters.find((c) => c.id === (params.get("ch") || "ch02")) || state.data.chapters[0];
      $("#board").hidden = true;
      if (params.get("rec")) document.body.classList.add("rec");     // 錄影模式：藏掉按鈕，只留內容和字幕
      state.solver.open(ch, s === "lec" ? "lecture" : "exercise", params.get("id") || undefined);
      if (params.get("play")) state.solver.play();
    }
  }
}).catch((e) => { $("#loading").textContent = "載入失敗：" + e.message; console.error(e); });
