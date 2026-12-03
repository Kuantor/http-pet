// HTTP Pet console: build a request, guess its status code, read the raw exchange.
// LANG and T come from index.html: the page's language and its texts (i18n.py, "js." keys).
"use strict";

const $ = (id) => document.getElementById(id);
const FACES = { cat: "(=^.^=)", dog: "U・ᴥ・U", dragon: "<(°∀°)>~~", axolotl: "~(°o°)~", hamster: "(•ㅅ•)" };
const PH = /\{(token|pet|toy|egg|etag|n)\}/g;

// ------------------------------------------------------------- saved state
function load(key, fallback) {
  try { const v = localStorage.getItem("httppet." + key); return v === null ? fallback : JSON.parse(v); }
  catch (e) { return fallback; }
}
function save(key, value) {
  try { localStorage.setItem("httppet." + key, JSON.stringify(value)); } catch (e) { /* private window */ }
}

const state = load("state", {});          // token, pet, toy, egg, etag
const score = load("score", { points: 0, hits: 0, tries: 0 });
let quest = load("quest", null);          // {code, hint}
let level = load("level", "everyday");    // codex.LEVELS: which codes the Codex and the quest ask for
if (!["everyday", "all"].includes(level)) level = "everyday";
let codex = [];
let lastXray = 0;
let lastResponse = null;

// --------------------------------------------------------------- helpers
function tr(key, values) {
  return T[key].replace(/\{(\w+)\}/g, (m, k) => (values && values[k] !== undefined ? values[k] : m));
}

function fill(text) {
  return text.replace(PH, (m, k) => (k === "n" ? String(state.n || 0) : (state[k] !== undefined ? state[k] : m)));
}

function capture(status, headers, body) {
  const h = Object.fromEntries(headers.map(([k, v]) => [k.toLowerCase(), v]));
  const loc = h["location"] || "";
  let m = loc.match(/\/pets\/(\d+)(?:\/toys\/(\d+))?/);
  if (m) { state.pet = m[1]; if (m[2]) state.toy = m[2]; }
  m = loc.match(/\/eggs\/(\w+)/);
  if (m) state.egg = m[1];
  if (h["etag"]) state.etag = h["etag"];
  try {
    const data = JSON.parse(body);
    if (data && typeof data.token === "string") state.token = data.token;
  } catch (e) { /* not JSON */ }
  save("state", state);
  showState();
}

function family(code) { return Math.floor(code / 100); }

function parseHeaders(text) {
  const out = {};
  text.split("\n").forEach((line) => {
    const i = line.indexOf(":");
    if (i > 0) out[line.slice(0, i).trim()] = line.slice(i + 1).trim();
  });
  return out;
}

function setHeader(name, value) {
  const lines = $("headers").value.split("\n").filter((l) => l.trim() && !l.toLowerCase().startsWith(name.toLowerCase() + ":"));
  lines.push(`${name}: ${value}`);
  $("headers").value = lines.join("\n");
}

function esc(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

function pretty(body, type) {
  if (type && type.includes("json")) {
    try { return JSON.stringify(JSON.parse(body), null, 2); } catch (e) { /* fall through */ }
  }
  return body;
}

// ---------------------------------------------------------------- sending
async function rawSend(spec) {
  // The game answers in the language the request names. Unless the form names one, the
  // console names its own, so the X-ray shows Accept-Language like any other header.
  const named = Object.keys(spec.headers || {}).some((k) => k.toLowerCase() === "accept-language");
  const sent = named ? spec : { ...spec, headers: { ...spec.headers, "Accept-Language": LANG } };
  const r = await fetch("/console/send", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(sent),
  });
  const res = await r.json();
  capture(res.status, res.headers, res.body);
  return res;
}

function showResponse(spec, res) {
  lastResponse = { spec, res };
  const line = $("status-line");
  line.textContent = res.status_line;
  line.className = "status-line f" + family(res.status);
  $("resp-headers").textContent = res.headers.map(([k, v]) => `${k}: ${v}`).join("\n");
  $("resp-body").textContent = pretty(res.body, res.content_type) || tr("empty_body");
  showFollow(spec, res);
  showPet(res);
  checkQuest(res.status);
  refreshCodex();
}

async function send() {
  const spec = {
    method: $("method").value,
    path: fill($("path").value.trim() || "/"),
    headers: Object.fromEntries(Object.entries(parseHeaders($("headers").value)).map(([k, v]) => [k, fill(v)])),
    body: $("body").value ? fill($("body").value) : null,
  };
  const guess = parseInt($("guess").value, 10);
  const res = await rawSend(spec);
  showResponse(spec, res);
  if (!isNaN(guess)) judge(guess, res.status);
  else $("verdict").hidden = true;
}

function judge(guess, actual) {
  score.tries += 1;
  let text, cls;
  if (guess === actual) { score.points += 3; score.hits += 1; text = tr("hit", { actual }); cls = "hit"; }
  else if (family(guess) === family(actual)) { score.points += 1; text = tr("near", { actual, guess }); cls = "near"; }
  else { text = tr("miss", { actual, guess }); cls = "miss"; }
  save("score", score);
  showScore();
  const v = $("verdict");
  v.textContent = text;
  v.className = "verdict " + cls;
  v.hidden = false;
  $("guess").value = "";
}

// ------------------------------------------------------- follow Location
function nextRequest(spec, res) {
  const h = Object.fromEntries(res.headers.map(([k, v]) => [k.toLowerCase(), v]));
  const loc = h["location"];
  if (!loc) return null;
  const path = loc.replace(/^https?:\/\/[^/]+/, "");
  const keep = res.status === 307 || res.status === 308;
  // 301 and 302: browsers turn POST into GET (the history the 307/308 pair was made to fix).
  const toGet = res.status === 303 || res.status === 201 || res.status === 202 ||
    ((res.status === 301 || res.status === 302) && spec.method === "POST");
  const method = keep ? spec.method : (toGet ? "GET" : spec.method);
  const headers = { ...spec.headers };
  if (method === "GET") { delete headers["Content-Type"]; }
  return { method, path, headers, body: keep ? spec.body : null, why: keep
    ? tr("follow_same", { status: res.status, method })
    : `${res.status}: ${method}${method === "GET" && spec.method !== "GET" ? tr("no_body") : ""}` };
}

function showFollow(spec, res) {
  const next = nextRequest(spec, res);
  $("follow").hidden = !next;
  $("follow-hint").textContent = next ? next.why + " → " + next.path : "";
  $("follow").onclick = async () => {
    const r = await rawSend(next);
    showResponse(next, r);
    loadForm(next);
  };
}

function loadForm(s) {
  $("method").value = s.method;
  $("path").value = s.path;
  $("headers").value = Object.entries(s.headers || {}).map(([k, v]) => `${k}: ${v}`).join("\n");
  $("body").value = s.body || "";
}

// ------------------------------------------------------------- pet card
function showPet(res) {
  let d;
  try { d = JSON.parse(res.body); } catch (e) { return; }
  if (!d || d.hunger === undefined || !d.species) return;
  const card = $("pet-card");
  card.hidden = false;
  $("brand-face").textContent = FACES[d.species] || "(?)";
  card.innerHTML = `<div class="face big">${esc(FACES[d.species] || "?")}</div>
    <div><b>${esc(d.name)}</b> · ${esc(d.species)} · ${esc(d.mood)}${d.place === "grandma" ? tr("at_grandma") : ""}
      <div class="bar"><span style="width:${d.hunger}%"></span></div>
      <small>${esc(tr("pet_line", { hunger: d.hunger, happiness: d.happiness, toys: d.toys.length }))}</small></div>`;
}

// ------------------------------------------------------------- state bar
function showState() {
  const bits = ["token", "pet", "toy", "egg", "etag"].filter((k) => state[k]).map(
    (k) => `<span title="${esc(tr("placeholder", { name: "{" + k + "}" }))}"><b>{${k}}</b> ${esc(k === "token" ? state[k].slice(0, 6) + "…" : state[k])}</span>`);
  $("state").innerHTML = bits.length ? esc(tr("remembered")) + " " + bits.join(" ") + ` <button class="ghost" id="forget">${esc(tr("forget"))}</button>`
    : `<span class="muted">${esc(tr("start"))}</span>`;
  const f = $("forget");
  if (f) f.onclick = () => { Object.keys(state).forEach((k) => { if (k !== "world") delete state[k]; }); save("state", state); showState(); };
}

function showScore() {
  $("score").textContent = score.points;
  $("hits").textContent = score.hits;
  $("tries").textContent = score.tries;
}

// ----------------------------------------------------------------- codex
async function refreshCodex() {
  const r = await fetch("/codex?level=" + encodeURIComponent(level), { headers: { "Accept-Language": LANG } });
  const data = await r.json();
  if (state.world !== data.world) {        // the server restarted: old tokens and ids are dead
    Object.keys(state).forEach((k) => delete state[k]);
    state.world = data.world;
    save("state", state);
    showState();
  }
  codex = data.codes;
  document.querySelectorAll("[data-level]").forEach((b) => b.classList.toggle("on", b.dataset.level === data.level));
  // A quest from the other level is not this level's business: drop it if it is still open.
  if (quest && !quest.done && !codex.some((e) => e.code === quest.code)) { quest = null; save("quest", quest); }
  $("seen").textContent = data.seen;
  $("total").textContent = data.total;
  const groups = {};
  codex.forEach((e) => { (groups[e.family] = groups[e.family] || []).push(e); });
  $("codex").innerHTML = Object.entries(groups).map(([fam, list]) => `
    <div class="family"><h3>${esc(fam)}</h3><div class="codes">${list.map((e) =>
      `<button class="code-chip f${family(e.code)}${e.seen ? " seen" : ""}" data-code="${e.code}" title="${esc(e.reason)}">
        <b>${e.code}</b><span>${esc(e.reason)}</span></button>`).join("")}</div></div>`).join("");
  document.querySelectorAll(".code-chip").forEach((b) => { b.onclick = () => showEntry(parseInt(b.dataset.code, 10)); });
}

function showEntry(code) {
  const e = codex.find((x) => x.code === code);
  const box = $("entry");
  box.hidden = false;
  const steps = e.steps.map((s, i) => `<li><code>${esc(s.method)} ${esc(s.path.length > 60 ? s.path.slice(0, 60) + "…" : s.path)}</code>
      <button class="ghost load" data-i="${i}">${esc(tr("to_console"))}</button></li>`).join("");
  box.innerHTML = `<h3><span class="f${family(e.code)}">${e.code}</span> ${esc(e.reason)} ${e.seen ? "✓" : ""}</h3>
    <p><b>${esc(tr("how"))}</b> ${esc(e.how)}</p>
    <p><b>${esc(tr("why"))}</b> ${esc(e.why)}</p>
    ${e.warn ? `<p class="warn">⚠ ${esc(e.warn)}</p>` : ""}
    ${steps ? `<ol class="steps">${steps}</ol><button class="primary" id="run-recipe">${esc(tr("run"))}</button>
      <div id="recipe-log" class="small"></div>` : ""}
    <p class="small"><a href="/codes/${e.code}">${esc(tr("page"))}</a></p>
    <details><summary>curl (Git Bash)</summary><pre class="code">${esc(e.manual || [tr("curl_vars")].concat(e.curl).join("\n"))}</pre></details>`;
  box.querySelectorAll(".load").forEach((b) => {
    b.onclick = () => { state.n = state.n || rand(); loadForm(e.steps[parseInt(b.dataset.i, 10)]); window.scrollTo({ top: 0, behavior: "smooth" }); };
  });
  const run = $("run-recipe");
  if (run) run.onclick = () => runRecipe(e);
}

// A code page links here as /#code=404: open that code's card, on the level that has it.
async function openFromHash() {
  const m = location.hash.match(/^#code=(\d{3})$/);
  if (!m) return;
  const code = parseInt(m[1], 10);
  if (!codex.some((e) => e.code === code) && level !== "all") {
    level = "all";
    save("level", level);
    await refreshCodex();
  }
  if (!codex.some((e) => e.code === code)) return;
  document.querySelector('.tab[data-tab="codex"]').click();
  showEntry(code);
  $("entry").scrollIntoView({ behavior: "smooth" });
}

function rand() { return 100 + Math.floor(Math.random() * 900); }

async function runRecipe(e) {
  state.n = rand();
  const log = $("recipe-log");
  log.innerHTML = "";
  let spec, res;
  for (const s of e.steps) {
    spec = {
      method: s.method, path: fill(s.path),
      headers: Object.fromEntries(Object.entries(s.headers).map(([k, v]) => [k, fill(v)])),
      body: s.body === null ? null : fill(s.body),
    };
    res = await rawSend(spec);
    log.innerHTML += `<div><span class="f${family(res.status)}">${res.status}</span> ${esc(spec.method)} ${esc(spec.path.slice(0, 60))}</div>`;
  }
  showResponse(spec, res);
  loadForm(spec);
}

// ----------------------------------------------------------------- x-ray
async function pollXray() {
  try {
    const r = await fetch("/xray?after=" + lastXray);
    const data = await r.json();
    const list = $("xray");
    data.entries.forEach((x) => {
      lastXray = Math.max(lastXray, x.id);
      const li = document.createElement("li");
      li.innerHTML = `<details><summary><span class="t">${esc(x.time)}</span>
        <span class="f${family(x.status)} st">${x.status}</span> <b>${esc(x.method)}</b> ${esc(x.path.slice(0, 80))}
        <span class="src">${esc(tr(x.source === "console" ? "source_console" : "source_other"))}</span></summary>
        <div class="raw"><div><h4>${esc(tr("xray_request"))}</h4><pre class="code">${esc(x.request)}</pre></div>
        <div><h4>${esc(tr("xray_response"))}</h4><pre class="code">${esc(x.response)}</pre></div></div></details>`;
      list.prepend(li);
    });
    while (list.children.length > 100) list.lastChild.remove();
  } catch (e) { /* server restarting */ }
}

// ----------------------------------------------------------------- quest
function showQuest() {
  const box = $("quest");
  if (!quest) { box.innerHTML = `<span class="muted">${esc(tr("press_new_quest"))}</span>`; return; }
  const e = codex.find((x) => x.code === quest.code);
  box.innerHTML = `<div class="big-code f${family(quest.code)}">${quest.code}</div>
    <div><b>${esc(e ? e.reason : "")}</b>${quest.hint && e ? `<p>${esc(e.how)}</p>` : ""}
    ${quest.done ? `<p class="hit">${esc(tr("done"))}</p>` : ""}</div>`;
}

function newQuest() {
  const open = codex.filter((e) => !e.seen && !e.manual);
  const pool = open.length ? open : codex.filter((e) => !e.manual);
  const e = pool[Math.floor(Math.random() * pool.length)];
  quest = { code: e.code, hint: false, done: false };
  save("quest", quest);
  showQuest();
}

function checkQuest(status) {
  if (!quest || quest.done || status !== quest.code) return;
  quest.done = true;
  score.points += quest.hint ? 3 : 6;
  save("quest", quest);
  save("score", score);
  showScore();
  showQuest();
}

// ------------------------------------------------------------------ wiring
document.querySelectorAll(".tab").forEach((t) => {
  t.onclick = () => {
    document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("active", x === t));
    document.querySelectorAll(".tab-body").forEach((b) => { b.hidden = b.id !== "tab-" + t.dataset.tab; });
    if (t.dataset.tab === "quest") showQuest();
  };
});
document.querySelectorAll("[data-ct]").forEach((b) => { b.onclick = () => setHeader("Content-Type", b.dataset.ct); });
$("add-auth").onclick = () => setHeader("Authorization", "Bearer {token}");
$("add-ifmatch").onclick = () => setHeader("If-Match", "{etag}");
$("add-inm").onclick = () => setHeader("If-None-Match", "{etag}");
$("clear").onclick = () => { $("headers").value = ""; $("body").value = ""; };
$("send").onclick = send;
document.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && (ev.ctrlKey || ev.target.id === "guess" || ev.target.id === "path")) { ev.preventDefault(); send(); } });
$("reset-score").onclick = () => { score.points = score.hits = score.tries = 0; save("score", score); showScore(); };
$("xray-clear").onclick = () => { $("xray").innerHTML = ""; };
$("new-quest").onclick = newQuest;
document.querySelectorAll("[data-level]").forEach((b) => {
  b.onclick = () => { level = b.dataset.level; save("level", level); refreshCodex().then(showQuest); };
});
$("quest-hint").onclick = () => { if (quest) { quest.hint = true; save("quest", quest); showQuest(); } };

showState();
showScore();
refreshCodex().then(openFromHash).then(showQuest);
pollXray();
setInterval(pollXray, 2000);
