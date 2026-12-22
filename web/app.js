"use strict";
// ValoScope Frontend – reines JS, keine Abhängigkeiten. Alle Texte laufen über t() und web/i18n.js.

// ================================================================== Sprache
let LANG = "de";
const LOCALES = { de: "de-DE", en: "en-US", fr: "fr-FR", ru: "ru-RU" };
function t(key, vars) {
  let s = key;
  if (LANG !== "de") {
    const row = I18N[key];
    if (row) s = row[{ en: 0, fr: 1, ru: 2 }[LANG]] || key;
    else if (!t.missing.has(key)) { t.missing.add(key); console.warn("i18n fehlt:", key); }
  }
  return vars ? s.replace(/\{(\w+)\}/g, (m, k) => (vars[k] !== undefined ? vars[k] : m)) : s;
}
t.missing = new Set();
const locale = () => LOCALES[LANG] || "de-DE";

// ================================================================== Helfer
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const api = (p, opt) => fetch("/api/" + p, opt).then((r) => r.json());
const post = (p, body) => api(p, { method: "POST", headers: { "Content-Type": "application/json", "X-ValoScope": "1" }, body: JSON.stringify(body || {}) });
const fmt = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v) ? "–" : LANG === "en" ? Number(v).toFixed(d) : Number(v).toFixed(d).replace(".", ","));
const pct = (v, d = 0) => (v === null || v === undefined ? "–" : fmt(v, d) + "%");
const avg = (arr) => { const a = arr.filter((v) => v !== null && v !== undefined && !Number.isNaN(v)); return a.length ? a.reduce((x, y) => x + y, 0) / a.length : null; };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const dateTime = (ms) => new Date(ms).toLocaleString(locale());
const dateShort = (ms) => new Date(ms).toLocaleDateString(locale());
const dateOnly = (ms) => new Date(ms).toLocaleDateString(locale());
const PARTY_COLORS = ["var(--party-0)", "var(--party-1)", "var(--party-2)", "var(--party-3)", "var(--party-4)"];
const RANK_BASES = ["Iron", "Bronze", "Silver", "Gold", "Platinum", "Diamond", "Ascendant", "Immortal"];
const tierName = (i) => {
  i = Math.round(i);
  if (i <= 2) return t("Unranked");
  if (i >= 27) return t("Radiant");
  return `${t(RANK_BASES[Math.floor((i - 3) / 3)])} ${((i - 3) % 3) + 1}`;
};
const RETICLE = `<svg class="reticle" viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="1.2"><circle cx="50" cy="50" r="34"/><circle cx="50" cy="50" r="20"/><circle cx="50" cy="50" r="2" fill="currentColor"/><path d="M50 4v24M50 72v24M4 50h24M72 50h24"/></svg>`;
const EMPTY_ICON = `<svg width="56" height="56" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/><path d="M12 1v5M12 18v5M1 12h5M18 12h5"/></svg>`;

const SECTIONS = {
  live: {},
  matches: {},      // Liste; mit geöffnetem Match stehen hier dessen Reiter (MATCH_TABS)
  analysis: { subs: [["coach", "Tipps"], ["deaths", "Tode"], ["utility", "Utility"], ["ask", "Fragen"]] },
  profile: { subs: [["overview", "Übersicht"], ["mates", "Mitspieler"], ["fame", "Ruhmeshalle"], ["predictions", "Siegchance"]] },
  settings: {},
};
const MATCH_TABS = [["summary", "Übersicht"], ["play", "Abspielen"], ["deaths", "Tode"], ["utility", "Utility"]];
const S = {
  section: "live", sub: { profile: "overview", analysis: "coach", matches: "summary" }, match: "", matchFrom: null, matchData: {}, playRound: 0, animate: true,
  status: null, liveVersion: -1, syncing: false,
  queue: "competitive", limit: 50, queues: [], statsCache: null,
  liveKey: null, liveSeen: new Set(),
  deathMatch: "", deathMap: null, deathMode: "deaths", deathChart: "dist",
  asks: [],
  coachAgent: "", breakdown: "map", rrScope: "act", fameScope: "me", devMetric: "hs", side: "",
  utilAgent: "", utilMatch: "", utilMap: null, utilRound: 0, utilEnemy: false,
  utilHide: new Set(["move"]), utilKills: true,
};
const view = () => $("#view");
const inMatchPage = () => S.section === "matches" && !!S.match;
const subsOf = (sec) => (sec === "matches" ? (S.match ? MATCH_TABS : null) : SECTIONS[sec].subs);
const pageKey = () => (inMatchPage() ? "m-" + S.sub.matches : SECTIONS[S.section].subs ? S.sub[S.section] : S.section);
const won = (w) => (w ? t("Sieg") : t("Niederlage"));

// ================================================================== Animationen
function countUps(root) {
  $$("[data-count]", root).forEach((el) => {
    const target = parseFloat(el.dataset.count), dec = +(el.dataset.dec || 0), suf = el.dataset.suffix || "";
    if (Number.isNaN(target)) return;
    const t0 = performance.now(), dur = 750;
    const step = (now) => {
      const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      el.textContent = fmt(target * e, dec) + suf;
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
}
function finishRender() {
  const v = view();
  glossify(v);
  glossInline(v);
  if (S.animate && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    v.classList.remove("anim");
    void v.offsetWidth;
    $$("[data-a]", v).forEach((el, i) => el.style.setProperty("--i", Math.min(i, 14)));
    $$(".grow, .grow-y, .pop-in, .tl-life", v).forEach((el, i) => { if (!el.style.getPropertyValue("--i")) el.style.setProperty("--i", Math.min(i, 30)); });
    v.classList.add("anim");
    countUps(v);
  } else {
    v.classList.remove("anim");
  }
  S.animate = false;
  bindTips(v);
}
const num = (value, dec = 0, suffix = "") => (value === null || value === undefined ? "–" : `<span data-count="${value}" data-dec="${dec}" data-suffix="${esc(suffix)}">${fmt(value, dec)}${esc(suffix)}</span>`);

// ================================================================== Vergleich zum Durchschnitt (dezent)
function cv(value, base, text, opts = {}) {
  text = text ?? fmt(value);
  if (value === null || value === undefined || base === null || base === undefined || (base === 0 && !opts.abs)) return `<span class="cv">${text}</span>`;
  let diff = opts.abs ? value - base : (value - base) / Math.abs(base);
  if (opts.lower) diff = -diff;
  const k = Math.max(-1, Math.min(1, diff / (opts.scale || 0.25)));
  const title = `${opts.label || "Ø"}: ${opts.baseText ?? fmt(base, opts.digits ?? 1)}`;
  if (Math.abs(k) < 0.2) return `<span class="cv" title="${esc(title)}">${text}</span>`;
  const arrow = Math.abs(k) >= 0.4 ? `<i>${k > 0 ? "▲" : "▼"}</i>` : "";
  return `<span class="cv ${k > 0 ? "up" : "down"} ${Math.abs(k) >= 0.6 ? "strong" : ""}" title="${esc(title)}">${text}${arrow}</span>`;
}
const legend = (txt) => `<span class="scale-legend"><span class="up">▲ ${t("besser")}</span><span class="down">▼ ${t("schlechter")}</span><span>${t("als {x}", { x: esc(txt) })}</span></span>`;

// ================================================================== Bausteine
function agentIcon(agent, cls = "") {
  agent = agent || { name: "?", color: "#555" };
  const ini = esc((agent.name || "?").slice(0, 2).toUpperCase());
  const img = agent.icon ? `<img src="${esc(agent.icon)}" alt="" onerror="this.remove()">` : "";
  return `<div class="agent-ico ${cls}" style="background:${esc(agent.color)}" title="${esc(agent.name)}">${img || ini}</div>`;
}
const rankShort = (r) => (r.tier <= 2 ? "–" : r.name.split(" ").map((w) => w[0]).join(""));
function rankIcon(r, large = false) {
  const src = large ? r.icon_large || r.icon : r.icon;
  const pill = `<div class="${large ? "big-rank" : "rank-pill"}" style="background:${r.color}">${esc(rankShort(r))}</div>`;
  if (!src) return pill;
  return `<img class="rank-ico" src="${esc(src)}" alt="${esc(r.name)}" onerror="this.outerHTML=this.dataset.fb" data-fb="${esc(pill)}">`;
}
function rankBadge(r, extra = "") {
  if (!r) return `<span class="skel"></span>`;
  return `<div class="rank">${rankIcon(r)}<div><div class="rname">${esc(r.name)}</div>${extra}</div></div>`;
}
function nameCell(p) {
  if (p.hidden) return `<span class="hidden-name" title="${t("Name verborgen")}">${t("Streamer-Modus")}</span>`;
  if (!p.name) return `<span class="skel" style="width:110px"></span>`;
  const [n, tag] = p.name.split("#");
  const dot = p.party !== null && p.party !== undefined ? `<span class="party-dot ${p.party_guess ? "guess" : ""}" style="background:${PARTY_COLORS[p.party % 5]}" title="${p.party === 0 ? t("Deine Party") : t("Party {n}", { n: p.party })}${p.party_guess ? " – " + t("abgeleitet: haben ihr letztes Match zusammen in einer Party gespielt") : ""}"></span>` : "";
  return `${dot}<span class="pname">${esc(n)}<span class="tag">#${esc(tag || "")}</span></span>`;
}
function formSpark(rr) {
  if (!rr || !rr.length) return `<span class="faint">–</span>`;
  const vals = rr.slice(0, 10).reverse();
  const w = 6, gap = 2, h = 26, max = Math.max(25, ...vals.map(Math.abs));
  const bars = vals.map((v, i) => {
    const bh = Math.max(2, (Math.abs(v) / max) * (h / 2 - 1));
    return `<rect x="${i * (w + gap)}" y="${v >= 0 ? h / 2 - bh : h / 2}" width="${w}" height="${bh}" rx="1" fill="${v >= 0 ? "var(--win)" : "var(--loss)"}"><title>${v > 0 ? "+" : ""}${v} RR</title></rect>`;
  }).join("");
  const sum = vals.reduce((a, b) => a + b, 0);
  return `<div class="form"><svg width="${vals.length * (w + gap)}" height="${h}"><line x1="0" x2="${vals.length * (w + gap)}" y1="${h / 2}" y2="${h / 2}" stroke="var(--slate-3)"/>${bars}</svg>
    <span class="delta ${sum >= 0 ? "pos" : "neg"} num">${sum > 0 ? "+" : ""}${sum}</span></div>`;
}
function timeAgo(ms) {
  if (!ms) return "";
  const s = (Date.now() - ms) / 1000;
  if (s < 3600) return t("vor {n} Min.", { n: Math.max(1, Math.round(s / 60)) });
  if (s < 86400) return t("vor {n} Std.", { n: Math.round(s / 3600) });
  const d = Math.round(s / 86400);
  return d === 1 ? t("gestern") : t("vor {n} Tagen", { n: d });
}
function tooltip(html, ev) {
  const tt = $("#tooltip");
  if (!html) return tt.classList.add("hidden");
  tt.innerHTML = html;
  tt.classList.remove("hidden");
  tt.style.left = Math.min(ev.clientX + 14, innerWidth - tt.offsetWidth - 8) + "px";
  tt.style.top = Math.min(ev.clientY + 14, innerHeight - tt.offsetHeight - 8) + "px";
}
function bindTips(root) {
  $$("[data-tip]", root).forEach((n) => {
    if (n._tip) return;
    n._tip = true;
    n.addEventListener("mousemove", (ev) => tooltip(n.dataset.tip, ev));
    n.addEventListener("mouseleave", () => tooltip(null));
  });
}
// ---------------------------------------------------------------- Glossar für Abkürzungen
// Beschriftung (deutscher Schlüssel, angezeigt wird die Übersetzung) -> Erklärung beim Hovern
const GLOSSARY = {
  "K/D": "Kills pro Tod. Über 1 heißt: mehr Kills als Tode.",
  "K/D/A": "Kills, Tode und Assists in diesem Match.",
  "ACS": "Average Combat Score: Punkte pro Runde für Kills, Schaden, Assists und Multi-Kills. Valorants Maß für den Einfluss pro Runde.",
  "ADR": "Average Damage per Round: durchschnittlicher Schaden pro Runde.",
  "HS%": "Headshot-Quote: Anteil deiner Treffer, die den Kopf trafen.",
  "HS %": "Headshot-Quote: Anteil deiner Treffer, die den Kopf trafen.",
  "KAST": "Anteil der Runden, in denen du einen Kill, einen Assist, überlebt oder einen getradeten Tod hattest.",
  "FK": "First Kills: Runden, in denen du den ersten Kill der Runde gemacht hast.",
  "FD": "First Deaths: Runden, in denen du als Erster gestorben bist.",
  "First Kills": "Runden, in denen du den ersten Kill der Runde gemacht hast.",
  "First Deaths": "Runden, in denen du als Erster gestorben bist.",
  "3K+": "Runden mit drei oder mehr Kills.",
  "Multi-Kills": "Runden mit drei oder mehr Kills.",
  "Clutches": "Runden, in denen du als Letzter deines Teams übrig warst: gewonnen / erreicht.",
  "Aces": "Runden, in denen du alle fünf Gegner getötet hast.",
  "RR": "Rank Rating: Punkte innerhalb deines Rangs. Bei 100 RR steigst du auf.",
  "WR": "Winrate: Anteil gewonnener Matches.",
  "Act-WR": "Winrate im aktuellen Act.",
  "Act": "Abschnitt einer Valorant-Season von etwa zwei Monaten. Ränge werden pro Act gewertet.",
  "Peak": "Höchster Rang, den der Spieler je erreicht hat.",
};
const GLOSS_SEL = "th, .kpi .label, .lbl, .stat-line > span, .rc-row .lbl";
function glossify(root) {
  if (!root) return;
  const shown = {};
  for (const [k, v] of Object.entries(GLOSSARY)) shown[t(k)] = v;
  $$(GLOSS_SEL, root).forEach((el) => {
    if (el.dataset.tip || el._gloss) return;
    const first = el.firstChild;
    const label = (first && first.nodeType === 3 ? first.textContent : el.textContent).trim().replace(/:$/, "");
    const key = Object.keys(shown).find((k) => k === label) || (label.startsWith("Ø ") ? "Ø" : null);
    if (!key) return;
    el._gloss = true;
    el.dataset.tip = key === "Ø" ? esc(t("Ø steht für Durchschnitt.")) : `<b>${esc(label)}</b><br>${esc(t(shown[key]))}`;
    el.classList.add("abbr");
  });
  bindTips(root);
}

// Abkürzungen mitten im Text (Coach-Hinweise, Vergleichstabellen, Untertitel) einzeln markieren
const GLOSS_INLINE_SEL = ".i-title, .i-text, .coach-head .muted, .card-head .hint, table.data td:first-child, .rc-tip, .idle-note, .ch-focus";
const GLOSS_TOKEN = /(^|[^\w/])(K\/D\/A|K\/D|ACS|ADR|KAST|HS ?%|RR|FK|FD|3K\+)(?![\w/])/g;
function glossInline(root) {
  $$(GLOSS_INLINE_SEL, root).forEach((el) => {
    if (el._glossIn || el.closest("[data-tip]")) return;
    el._glossIn = true;
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((n) => {
      const text = n.textContent;
      GLOSS_TOKEN.lastIndex = 0;
      if (!GLOSS_TOKEN.test(text) || n.parentElement.closest(".abbr, [data-tip], svg")) return;
      const frag = document.createDocumentFragment();
      let last = 0;
      GLOSS_TOKEN.lastIndex = 0;
      for (let m; (m = GLOSS_TOKEN.exec(text));) {
        const start = m.index + m[1].length, tok = m[2];
        frag.append(text.slice(last, start));
        const sp = document.createElement("span");
        sp.className = "abbr";
        sp.textContent = tok;
        const key = tok === "HS %" ? "HS%" : tok;
        sp.dataset.tip = `<b>${esc(tok)}</b><br>${esc(t(GLOSSARY[key]))}`;
        frag.append(sp);
        last = start + tok.length;
      }
      frag.append(text.slice(last));
      n.replaceWith(frag);
    });
  });
}

function openModal(html) { $("#modal-body").innerHTML = html; $("#modal").classList.remove("hidden"); glossify($("#modal-body")); glossInline($("#modal-body")); bindTips($("#modal-body")); }
function closeModal() { $("#modal").classList.add("hidden"); }

// Hinweis vor Live-Funktionen mit Risiko (Gegner-Scouting, Gegner-Partys, Overlay); einmal bestätigen reicht
function riskConfirm() {
  if (S.config?.risk_ack) return Promise.resolve(true);
  return new Promise((done) => {
    const d = document.createElement("div");
    d.className = "confirm";
    d.innerHTML = `<div class="confirm-box" role="dialog" aria-modal="true" aria-labelledby="risk-h">
      <h3 id="risk-h">${t("Auf eigenes Risiko")}</h3>
      <p>${t("Diese Funktion zeigt dir live Infos über andere Spieler. Riots Regeln erlauben das Drittanbieter-Tools offiziell nicht. Ähnliche Tools wie VRY duldet Riot bisher, eine Garantie gegen eine Sperre gibt es aber nicht.")}</p>
      <div class="confirm-actions"><button class="btn ghost" data-v="0">${t("Abbrechen")}</button><button class="btn primary" data-v="1">${t("Einschalten")}</button></div></div>`;
    const finish = async (ok) => {
      d.remove();
      document.removeEventListener("keydown", onKey);
      if (ok) {
        try { await post("config", { risk_ack: true }); } catch (e) { /* trotzdem fortfahren */ }
        if (S.config) S.config.risk_ack = true;
      }
      done(ok);
    };
    const onKey = (e) => { if (e.key === "Escape") finish(false); };
    d.addEventListener("click", (e) => { if (e.target === d) finish(false); const b = e.target.closest("[data-v]"); if (b) finish(b.dataset.v === "1"); });
    document.addEventListener("keydown", onKey);
    document.body.appendChild(d);
    d.querySelector("[data-v='0']").focus();
  });
}
const RISKY = new Set(["scout_enemies", "infer_enemy_parties"]);
const kpi = (label, value, hint = "", trend = "") => `<div class="kpi" data-a><div class="label">${label}</div><div class="value num">${value}</div>${hint ? `<div class="hint">${hint}</div>` : ""}${trend ? `<div class="trend">${trend}</div>` : ""}</div>`;
const cardHead = (title, hint = "", end = "") => `<div class="card-head"><h3>${title}</h3>${hint ? `<span class="hint">${hint}</span>` : ""}${end ? `<div class="end">${end}</div>` : ""}</div>`;
const seg = (id, options, active) => `<div class="seg" id="${id}">${options.map(([k, l]) => `<button data-v="${k}" class="${k === active ? "active" : ""}">${l}</button>`).join("")}</div>`;
// Angriff / Verteidigung: gilt für Tode und Utility gemeinsam
const sideSeg = () => seg("side-seg", [["", t("Beide Seiten")], ["attack", t("Angriff")], ["defense", t("Verteidigung")]], S.side);
const bindSide = (v, render) => $$("#side-seg button", v).forEach((b) => b.addEventListener("click", () => { S.side = b.dataset.v; S.animate = false; render(); }));
const sideChip = (s) => (s ? `<span class="chip side-${s}">${s === "attack" ? t("Angriff") : t("Verteidigung")}</span>` : "");
const empty = (title, text) => `<div class="empty" data-a>${EMPTY_ICON}<div class="big">${title}</div>${text}</div>`;

// ================================================================== Navigation
function moveInk() {
  const a = $(`#nav button[data-section="${S.section}"]`), ink = $("#nav-ink");
  if (!a) { ink.style.width = "0"; return; }
  ink.style.left = a.offsetLeft + 10 + "px";
  ink.style.width = a.offsetWidth - 20 + "px";
}
function buildSubnav() {
  const subs = subsOf(S.section), one = inMatchPage(), bar = $("#subbar");
  S.navKey = S.section + "|" + S.match;
  bar.classList.toggle("hidden", !subs && S.section !== "matches");
  $("#subnav").classList.toggle("hidden", !subs);
  $("#gfilters").classList.toggle("hidden", one);
  $("#m-back").classList.toggle("hidden", !one);
  $("#minfo").classList.toggle("hidden", !one);
  $("#m-back").textContent = "‹ " + (S.matchFrom ? t("Zurück") : t("Alle Matches"));
  if (one) matchInfo();
  if (!subs) return;
  $("#subnav").innerHTML = `<span class="pill" id="sub-pill"></span>` + subs.map(([k, l]) => `<button data-sub="${k}" class="${k === S.sub[S.section] ? "active" : ""}">${t(l)}</button>`).join("");
  $$("#subnav button").forEach((b) => b.addEventListener("click", () => go(S.section, b.dataset.sub)));
  requestAnimationFrame(movePill);
}
// ---------------------------------------------------------------- Seite eines Matches
async function matchData(id) {
  if (!S.matchData[id]) {
    const d = await api("match/" + id);
    if (d.error) return d;
    S.matchData[id] = d;
  }
  return S.matchData[id];
}
function matchScore(m) { return m.my_team === "Red" ? [m.score_red, m.score_blue] : [m.score_blue, m.score_red]; }
async function matchInfo() {
  const id = S.match, box = $("#minfo");
  if (box.dataset.id !== id) { box.innerHTML = ""; box.dataset.id = id; }
  const [d, st] = await Promise.all([matchData(id), loadStats()]);
  if (S.match !== id || d.error) return;
  const m = d.match, me = d.players.find((p) => p.me), [a, b] = matchScore(m);
  const ids = (st.recent || []).map((x) => x.match_id), i = ids.indexOf(id);
  box.innerHTML = `${agentIcon(me?.agent, "sm")}<b>${esc(m.map.name)}</b><b class="num ${a > b ? "res-w" : a < b ? "res-l" : ""}">${a}:${b}</b><span class="faint">${timeAgo(m.start_ms)}</span>
    <button class="icon-btn" id="m-newer" title="${t("Neueres Match")}" aria-label="${t("Neueres Match")}" ${i > 0 ? "" : "disabled"}>‹</button><button class="icon-btn" id="m-older" title="${t("Älteres Match")}" aria-label="${t("Älteres Match")}" ${i >= 0 && i < ids.length - 1 ? "" : "disabled"}>›</button>`;
  $("#m-newer").onclick = () => openMatch(ids[i - 1], S.sub.matches);
  $("#m-older").onclick = () => openMatch(ids[i + 1], S.sub.matches);
}
function openMatch(id, tab = "summary", round = 0) {
  closeModal();
  if (S.section !== "matches") S.matchFrom = S.section === "settings" ? null : { section: S.section, sub: S.sub[S.section] };
  else if (!S.match) S.matchFrom = null;
  if (S.match !== id) S.utilRound = 0;
  S.match = id;
  S.playRound = round;
  return go("matches", tab);
}
const showMatch = (id) => openMatch(id);
const showPlayback = (id, round) => openMatch(id, "play", round);
function leaveMatch() {
  const f = S.matchFrom;
  S.matchFrom = null;
  return f ? go(f.section, f.sub) : go("matches");
}
function movePill() {
  const a = $("#subnav button.active"), pill = $("#sub-pill");
  if (!a || !pill) return;
  pill.style.left = a.offsetLeft + "px";
  pill.style.width = a.offsetWidth + "px";
}
async function go(section, sub) {
  if (section === "matches" && !sub) { S.match = ""; S.matchFrom = null; }      // Klick oben führt immer zur Liste
  S.section = section;
  if (sub) S.sub[section] = sub;
  $$("#nav button").forEach((b) => b.classList.toggle("active", b.dataset.section === section));
  $("#settings-btn").classList.toggle("active", section === "settings");
  moveInk();
  if (S.navKey !== S.section + "|" + S.match) buildSubnav();
  else {
    $$("#subnav button").forEach((b) => b.classList.toggle("active", b.dataset.sub === S.sub[section]));
    movePill();
  }
  view().classList.add("leaving");
  await sleep(60);
  S.animate = true;
  await render();
  $("#main").scrollTop = 0;
  view().classList.remove("leaving");
}
async function render() {
  if (!S.animate) view().classList.remove("anim");
  S.deathMatch = S.utilMatch = inMatchPage() ? S.match : "";
  const fn = { "m-summary": renderMatch, "m-play": renderPlay, "m-deaths": renderDeaths, "m-utility": renderUtility, live: renderLive, overview: renderOverview, matches: renderMatches, mates: renderMates, fame: renderFame, coach: renderCoach, deaths: renderDeaths, utility: renderUtility, ask: renderAsk, predictions: renderPredictions, settings: renderSettings }[pageKey()];
  await fn();
}

// ================================================================== Statische Texte + globale Filter
function applyStaticTexts() {
  document.documentElement.lang = LANG;
  $$("[data-i18n]").forEach((el) => { el.dataset.i18nKey = el.dataset.i18nKey || el.textContent.trim(); el.textContent = t(el.dataset.i18nKey); });
  $$("[data-i18n-title]").forEach((el) => { el.title = t(el.dataset.i18nTitle); el.setAttribute("aria-label", el.title); });
  $("#f-limit").innerHTML = [[20, t("Letzte {n}", { n: 20 })], [50, t("Letzte {n}", { n: 50 })], [100, t("Letzte {n}", { n: 100 })], [500, t("Alle")]]
    .map(([n, l]) => `<option value="${n}" ${n === S.limit ? "selected" : ""}>${l}</option>`).join("");
  fillQueues();
  buildSubnav();
  requestAnimationFrame(() => { moveInk(); movePill(); });
}
function fillQueues() {
  const sel = $("#f-queue");
  const opts = [{ id: "all", name: t("Alle Modi") }, ...S.queues];
  if (!opts.some((q) => q.id === S.queue)) opts.push({ id: S.queue, name: S.queue === "competitive" ? "Competitive" : S.queue });
  sel.innerHTML = opts.map((q) => `<option value="${esc(q.id)}" ${q.id === S.queue ? "selected" : ""}>${esc(q.name)}${q.n ? ` (${q.n})` : ""}</option>`).join("");
}
async function loadStats() {
  if (!S.statsCache) {
    S.statsCache = await api(`stats?queue=${encodeURIComponent(S.queue)}&limit=${S.limit}`);
    if (S.statsCache.queues) { S.queues = S.statsCache.queues; fillQueues(); }
  }
  return S.statsCache;
}
$("#f-queue").addEventListener("change", (e) => { S.queue = e.target.value; S.statsCache = null; S.animate = true; render(); });
$("#f-limit").addEventListener("change", (e) => { S.limit = +e.target.value; S.statsCache = null; S.animate = true; render(); });
$("#f-sync").addEventListener("click", () => { $("#f-sync").classList.add("spin"); S.syncing = true; post("sync").then(pollStatus); });

// ================================================================== Status-Polling
// ================================================================== Startanimation
// Läuft, während im Hintergrund Status und erste Seite geladen werden; Klick überspringt.
function runSplash() {
  const el = $("#splash"), t0 = Date.now();
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let loaded = false, greeted = false, done = false;
  const greet = (name) => {
    if (greeted) return; greeted = true;
    const [n, tag] = (name || "").split("#");
    $("#splash-greet").textContent = name ? t("Willkommen zurück,") + " " : t("Willkommen");
    $("#splash-name").textContent = n || "";
    $("#splash-tag").textContent = tag ? "#" + tag : "";
    $(".splash-hello").classList.add("show");
  };
  const finish = () => {
    if (done) return; done = true;
    el.classList.add("ready");
    setTimeout(() => { el.classList.add("out"); setTimeout(() => el.remove(), 700); }, reduced ? 150 : 650);
  };
  el.addEventListener("click", () => { greet(S.status && S.status.me_name); finish(); });
  $("#splash-step").textContent = t("Verbinde mit dem Riot Client …");
  const tick = async () => {
    if (done) return;
    const st = S.status;
    const el2 = Date.now() - t0;
    if (st) {
      $("#splash-step").textContent = st.state === "OFFLINE" && !st.demo ? st.message : loaded ? t("Bereit") : t("Lade Daten …");
      // Begrüßung, sobald der Name da ist – ohne Riot Client oder nach 3 s ohne Namen
      if (st.me_name || (st.state === "OFFLINE" && !st.demo) || el2 > 3000) greet(st.me_name);
    }
    if (greeted && loaded && el2 > (reduced ? 300 : 2200)) return finish();
    if (el2 > 8000) { greet(st && st.me_name); return finish(); }   // nie länger als 8 s
    if (st && !st.me_name && el2 < 3000) { try { S.status = await api("status"); } catch (e) { /* weiter warten */ } }
    setTimeout(tick, 250);
  };
  setTimeout(tick, reduced ? 0 : 900);
  return { loaded: () => { loaded = true; } };
}

async function pollStatus() {
  try {
    const st = await api("status");
    S.status = st;
    const c = $("#conn");
    c.className = "conn " + (st.demo ? "demo" : st.state !== "OFFLINE" ? "ok" : "");
    const label = { MENUS: t("Im Menü"), PREGAME: t("Agentenauswahl"), INGAME: t("Im Spiel"), OFFLINE: st.message }[st.state] || st.state;
    $("#conn-text").innerHTML = (st.demo ? `<span class="badge-demo">${t("Demo")}</span> ` : "") + esc(label);
    $("#f-sync").classList.toggle("spin", st.sync.running || S.syncing);
    if (!st.sync.running) S.syncing = false;
    if (st.live_version !== S.liveVersion) { S.liveVersion = st.live_version; if (S.section === "live") render(); }
    // Neue Matches, RR oder Replays: die offene Seite lädt sich von selbst neu
    const inMatch = st.state === "PREGAME" || st.state === "INGAME";
    const progress = `${st.after_match}|${st.replays ? st.replays.total - st.replays.pending : ""}`;
    if (S.dataVersion !== undefined) {
      if (st.data_version !== S.dataVersion) {
        S.statsCache = null;
        if (["profile", "analysis"].includes(S.section) || pageKey() === "matches" || (S.section === "live" && !inMatch)) render();
      } else if (st.util_version !== S.utilVersion && ["utility", "m-utility"].includes(pageKey())) { S.animate = false; render(); }
      else if (progress !== S.progress && S.section === "live" && !inMatch) idleNote();
    }
    S.dataVersion = st.data_version; S.utilVersion = st.util_version; S.progress = progress;
  } catch (e) {
    $("#conn").className = "conn"; $("#conn-text").textContent = t("Backend nicht erreichbar");
  }
}

// ================================================================== Live
function teamAvgTier(players) {
  const r = players.filter((p) => p.rank && p.rank.tier > 2);
  return r.length ? r.reduce((a, p) => a + p.rank.tier + (p.rank.rr || 0) / 100, 0) / r.length : null;
}
function fresh(puuid, key, has) {
  if (!has) return "";
  const k = puuid + ":" + key;
  if (S.liveSeen.has(k)) return "";
  S.liveSeen.add(k);
  return S.animate ? "" : "fresh";
}

// Eigene Aufgaben im Live-Match: einmal pro Match laden, dann aus dem Speicher
async function liveTasks(key) {
  if (S.config?.show_live_tasks === false) return [];
  if (S.liveTasks && S.liveTasks.key === key) return S.liveTasks.list;
  const r = await api("tasks").catch(() => ({ tasks: [] }));
  S.liveTasks = { key, list: r.tasks || [] };
  return S.liveTasks.list;
}
function taskPips(tk) {
  return `<span class="pips">${Array.from({ length: tk.need }, (_, i) => { const g = tk.games[i]; return `<span class="pip ${g ? (g.hit ? "hit" : "miss") : ""}"></span>`; }).join("")}</span>`;
}
function liveTaskStrip(list) {
  if (!list.length) return "";
  return `<div class="live-tasks" data-a><span class="lt-head">${t("Aufgaben")}</span>
    ${list.map((tk) => `<span class="lt-item" data-tip="${esc(tk.tip)}"><b>${esc(tk.title)}</b><span class="num">${esc(tk.metric_name)} ${esc(tk.target_fmt)}</span>${taskPips(tk)}<span class="faint num">${tk.games.length ? t("Ø {v}", { v: esc(tk.current_fmt) }) : t("startet jetzt")}</span></span>`).join("")}</div>`;
}
// Agentenauswahl: eigene Werte je Agent auf dieser Map, einmal pro Match geladen
async function agentHelp(d) {
  if (d.state !== "PREGAME") return "";
  if (!S.agentHelp || S.agentHelp.key !== d.match_id) S.agentHelp = { key: d.match_id, data: await api("agent_help").catch(() => ({ agents: [] })) };
  const h = S.agentHelp.data;
  if (!h.agents.length) return "";
  const taken = new Set(d.players.filter((p) => p.side === "ally" && !p.me && p.locked).map((p) => p.agent?.name));
  const cell = (a) => {
    const b = a.here || a.all, gone = taken.has(a.agent.name);
    return `<div class="ah ${gone ? "gone" : ""}" ${gone ? `data-tip="${t("Schon von einem Mitspieler gewählt")}"` : ""}>${agentIcon(a.agent, "sm")}<div><div><b>${esc(a.agent.name)}</b> <span class="num ${a.here && a.here.n >= 3 ? (b.wr >= 55 ? "res-w" : b.wr < 45 ? "res-l" : "") : ""}">${b.wr}%</span></div>
      <div class="sub num">${a.here ? t("{n} Spiele", { n: b.n }) : t("nie hier, sonst {n}", { n: b.n })}, K/D ${fmt(b.kd, 2)}</div></div></div>`;
  };
  return `<div class="agent-help" data-a><div class="ah-head"><b>${t("Deine Agenten auf {map}", { map: esc(h.map) })}</b><span class="faint">${t("Siegquote und K/D aus vollen Matches")}</span></div><div class="ah-list">${h.agents.map(cell).join("")}</div></div>`;
}
// Bilanz des heutigen Tages, über dem Rückblick
function todayStrip(d) {
  if (!d || d.empty) return "";
  const cmp = (v, avg, dec) => (avg === null ? "" : ` <span class="faint">Ø ${fmt(avg, dec)}</span>`);
  return `<div class="today" data-a><div class="td-main"><b class="td-head">${t("Heute")}</b>
      <span class="td-res">${d.results.map((r) => `<i class="${r.draw ? "d" : r.won ? "w" : "l"}" data-tip="${r.draw ? t("Unentschieden") : won(r.won)}${r.rr !== null && r.rr !== undefined ? `, ${r.rr > 0 ? "+" : ""}${r.rr} RR` : ""}"></i>`).join("")}</span>
      <span><b class="num">${d.wins}</b> ${t("Siege")}, <b class="num">${d.losses}</b> ${t("Niederlagen")}</span>
      ${d.rr !== null ? `<span class="num delta ${d.rr >= 0 ? "pos" : "neg"}">${d.rr > 0 ? "+" : ""}${d.rr} RR</span>` : ""}
      <span class="num">K/D ${fmt(d.kd, 2)}${cmp(d.kd, d.kd_avg, 2)}</span><span class="num">${d.acs} ACS${cmp(d.acs, d.acs_avg, 0)}</span></div>
    ${d.hint ? `<div class="td-hint">${esc(d.hint)}</div>` : ""}</div>`;
}

function noteText(state) {
  const st = S.status || {};
  if (st.after_match === "wait") return [t("Match vorbei"), t("Dein letztes Match wird geladen und ausgewertet …"), true];
  if (st.replays) return [t("Replays werden ausgewertet: {a} von {b}", { a: st.replays.total - st.replays.pending, b: st.replays.total }), "", true];
  return state === "OFFLINE"
    ? [t("Valorant läuft nicht"), t("Starte Valorant, ValoScope verbindet sich dann automatisch.")]
    : [t("Gerade kein Match"), t("Sobald du in die Agentenauswahl kommst, erscheinen hier alle Spieler.")];
}
const noteHtml = (n) => `${n[2] ? '<span class="spin-dot"></span> ' : ""}<b>${n[0]}</b> ${n[1]}`;
function idleNote() { const el = $("#idle-note"); if (el) el.innerHTML = noteHtml(noteText(S.status?.state)); }
async function renderLive() {
  const d = await api("live");
  const v = view();
  if (d.state !== "PREGAME" && d.state !== "INGAME") {
    const [rc, day] = await Promise.all([api("recap").catch(() => ({ empty: true })), api("today").catch(() => null)]);
    if (S.section !== "live") return;
    const note = noteText(d.state);
    v.innerHTML = rc.empty ? empty(note[0], note[1])
      : `<div class="idle-note" id="idle-note" data-a>${noteHtml(note)}</div>${todayStrip(day)}${recapView(rc)}`;
    bindTips(v);
    if (!rc.empty) bindRecap(v, rc);
    return finishRender();
  }
  if (S.liveKey !== d.match_id) { S.liveKey = d.match_id; S.liveSeen = new Set(); }
  const myTasks = await liveTasks(d.match_id);
  const help = await agentHelp(d);
  if (S.section !== "live") return;
  const pr = S.config?.show_prediction === false ? null : d.prediction;
  const tiers = {};
  d.players.forEach((p) => { if (p.rank) tiers[p.rank.tier] = p.rank; });
  const tierObj = (x) => tiers[Math.round(x)] || (d.tiers || {})[Math.round(x)] || { tier: Math.round(x), name: tierName(x), color: "#888" };
  const allies = d.players.filter((p) => p.side === "ally"), enemies = d.players.filter((p) => p.side === "enemy");
  const lobby = { acs: avg(d.players.map((p) => p.form?.matches?.[0]?.acs)) };
  const aT = teamAvgTier(allies), eT = teamAvgTier(enemies);
  let tug = "";
  if (aT && (eT || d.state === "PREGAME")) {
    const share = eT ? Math.max(12, Math.min(88, 50 + (aT - eT) * 6)) : 100;
    const diff = eT ? aT - eT : 0;
    const verdict = !eT ? t("Gegner noch unbekannt") : Math.abs(diff) < 0.5 ? t("Ausgeglichene Lobby")
      : diff > 0 ? t("Dein Team liegt {n} Stufen vorn", { n: fmt(Math.abs(diff), 1) }) : t("Gegner liegen {n} Stufen vorn", { n: fmt(Math.abs(diff), 1) });
    tug = `<div class="tug">
      <div class="sides">
        <div class="side ally">${rankIcon(tierObj(aT))}<div><div class="lbl">${t("Ø dein Team")}</div><div class="val" style="color:var(--ally)">${esc(tierName(aT))}</div></div></div>
        <div class="verdict">${pr ? `<b>${t("Siegchance")}</b>${pr.confidence === "low" ? `<span>${t("unsicher, wenig Daten")}</span>` : ""}` : ""}<span>${verdict}</span></div>
        ${eT ? `<div class="side enemy">${rankIcon(tierObj(eT))}<div><div class="lbl">${t("Ø Gegner")}</div><div class="val" style="color:var(--enemy)">${esc(tierName(eT))}</div></div></div>` : ""}
      </div>
      ${pr ? predictionBar(pr) : `<div class="bar"><div class="a grow" style="width:${share}%"></div>${eT ? `<div class="e" style="flex:1"></div>` : ""}</div>`}</div>`;
  }
  const splash = d.map && d.map.splash ? `background-image:linear-gradient(100deg,rgba(24,32,51,.97) 35%,rgba(24,32,51,.6)),url('${esc(d.map.splash)}')` : "";
  v.innerHTML = `
    <div class="match-head hero slim" style="${splash}" data-a>${RETICLE}
      <div><div class="kicker">${d.state === "INGAME" ? `<span class="live-dot"></span>${t("Live-Match")}` : t("Agentenauswahl")}</div>
        <div class="map">${esc(d.map?.name || "")}</div>
        <div class="meta"><span>${t("Modus")} <b>${esc(d.queue)}</b></span>${d.server ? `<span>${t("Server")} <b>${esc(d.server)}</b></span>` : ""}${d.act ? `<span>${t("Act")} <b>${esc(d.act)}</b></span>` : ""}</div></div>
      ${tug}
    </div>
    ${liveTaskStrip(myTasks)}
    ${help}
    ${teamTable(t("Dein Team"), allies, "ally", d, lobby)}
    ${enemies.length ? teamTable(t("Gegner"), enemies, "enemy", d, lobby) : ""}
    <div class="foot" data-a><span>${t("Klicke auf einen Spieler für Details. Spieler im Streamer-Modus bleiben anonym.")}</span>${legend(t("der Lobby-Schnitt"))}</div>`;
  $$("tr[data-puuid]", v).forEach((tr) => tr.addEventListener("click", () => showPlayer(tr.dataset.puuid, d)));
  bindTips(v);
  finishRender();
}

function teamTable(title, players, side, d, lobby) {
  const aT = teamAvgTier(players), state = d.state, sc = scoutInfo(d, players, side);
  const rows = players.map((p) => {
    const last = p.form && p.form.matches && p.form.matches[0];
    const lastCell = last
      ? `<div class="num">${cv(last.acs, lobby.acs, `${last.acs} ACS`, { scale: 0.3, label: t("Ø Lobby"), digits: 0 })} <span class="faint">${last.kills}/${last.deaths}/${last.assists}</span></div>
         <div class="sub">${t("{agent} auf {map}", { agent: esc(last.agent.name), map: esc(last.map) })}, <span class="${last.won ? "res-w" : "res-l"}">${won(last.won)}</span></div>`
      : p.hidden ? `<span class="faint">${t("verborgen")}</span>` : p.loading ? `<span class="skel"></span>` : `<span class="faint">–</span>`;
    const enc = encounterChip(p.encounters);
    const rr = p.rank ? (p.rank.tier > 2 ? `<div class="sub num">${p.rank.rr} RR${p.rank.leaderboard ? ` · #${p.rank.leaderboard}` : ""}</div>` : "") : "";
    const afk = p.form && p.form.afk ? `<span class="chip warn" title="${t("AFK-Strafen in den letzten Matches")}">AFK ${p.form.afk}</span>` : "";
    const wr = p.act ? (p.act.wr !== null ? `${cv(p.act.wr, 50, p.act.wr + "%", { abs: true, scale: 12, label: t("Neutral"), baseText: "50%" })}<div class="sub">${t("{n} Spiele", { n: p.act.games })}</div>` : "–") : p.hidden ? "–" : `<span class="skel" style="width:30px"></span>`;
    return `<tr class="${p.me ? "me" : ""} ${p.hidden ? "" : "clickable"}" ${p.hidden ? "" : `data-puuid="${esc(p.puuid)}" tabindex="0"`} data-a>
      <td><div class="agent">${agentIcon(p.agent, state === "PREGAME" && !p.locked ? "pending" : "")}<div style="min-width:0"><div class="${fresh(p.puuid, "n", p.name)}">${nameCell(p)}</div><div class="sub who"><span>${esc(p.agent.name)}${state === "PREGAME" ? (p.locked ? ", " + t("gelockt") : ", " + t("wählt noch")) : ""}</span>${scoutTags(p)}</div></div></div></td>
      <td class="${fresh(p.puuid, "r", p.rank)}">${rankBadge(p.rank, rr)}</td>
      <td class="${fresh(p.puuid, "p", p.peak)}">${p.peak ? rankBadge(p.peak, `<div class="sub">${esc(p.peak.act || "")}</div>`) : p.hidden ? `<span class="faint">–</span>` : `<span class="skel"></span>`}</td>
      <td class="num">${wr}</td>
      <td class="${fresh(p.puuid, "f", p.form)}">${p.form ? formSpark(p.form.rr) : p.hidden ? `<span class="faint">–</span>` : `<span class="skel" style="width:70px"></span>`} ${afk}</td>
      <td class="${fresh(p.puuid, "l", last)}">${lastCell}</td>
      <td class="num">${p.level ?? `<span class="faint">–</span>`}</td>
      <td class="${fresh(p.puuid, "s", p.skin)}">${p.skin ? `<div class="skin" title="${esc(p.skin.name)}">${p.skin.icon ? `<img src="${esc(p.skin.icon)}" alt="" onerror="this.remove()">` : ""}${esc(p.skin.name)}</div>` : `<span class="faint">–</span>`}</td>
      <td>${enc}</td></tr>`;
  }).join("");
  return `<div class="team"><div class="team-title ${side}" data-a><span class="name">${title}</span>${sc.head}<span class="avg">${aT ? t("Ø Rang {rank}", { rank: esc(tierName(aT)) }) : ""}</span></div>${sc.body}
    <table class="players ${side}"><colgroup><col style="width:24%"><col style="width:11%"><col style="width:12%"><col style="width:6%"><col style="width:11%"><col style="width:16%"><col style="width:5%"><col style="width:9%"><col style="width:132px"></colgroup>
    <thead><tr><th>${t("Spieler")}</th><th>${t("Rang")}</th><th>${t("Peak")}</th><th>${t("Act-WR")}</th><th>${t("Form, letzte 10")}</th><th>${t("Letztes Match")}</th><th>${t("Level")}</th><th>${t("Skin")}</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>`;
}


function encounterChip(e) {
  if (!e) return "";
  const sh = e.shared;
  if (!sh) return `<span class="chip seen" title="${t("{a}× im Team, {e}× als Gegner, zuletzt {when}", { a: e.ally || 0, e: e.enemy || 0, when: timeAgo(e.last) })}">${t("{n}× gesehen", { n: e.n })}</span>`;
  const games = sh.with_w + sh.with_l + sh.vs_w + sh.vs_l;
  const parts = [];
  if (sh.with_w + sh.with_l) parts.push(t("zusammen: {w} Siege, {l} Niederlagen", { w: sh.with_w, l: sh.with_l }));
  if (sh.vs_w + sh.vs_l) parts.push(t("gegeneinander: du {w} Siege, {l} Niederlagen", { w: sh.vs_w, l: sh.vs_l }));
  const last = t("Zuletzt {when} {rel}, {res}, K/D {kd}", { when: timeAgo(sh.last_ms), rel: sh.last_same ? t("im selben Team") : t("als Gegner"), res: sh.last_won ? t("gewonnen") : t("verloren"), kd: esc(sh.last_kd) });
  const vs = sh.vs_w + sh.vs_l, cls = vs ? (sh.vs_w > sh.vs_l ? "good" : sh.vs_w < sh.vs_l ? "warn" : "") : "";
  const label = vs ? t("{w}:{l} als Gegner", { w: sh.vs_w, l: sh.vs_l }) : t("{n}× zusammen", { n: games });
  return `<span class="chip seen ${cls}" data-tip="${esc(`<b>${t("{n} gemeinsame Matches", { n: games })}</b><br>${parts.join("<br>")}<br><span class='faint'>${last}</span>`)}">${label}</span>`;
}

// ---------------------------------------------------------------- Gegner-Scouting
function scoutTip(x) { return `<b>${esc(x.title)}</b><br>${esc(x.text)}${x.hint ? `<br><span class='tip-hint'>${esc(x.hint)}</span>` : ""}`; }
function scoutTags(p) {
  if (!p.scout) return "";
  if (p.scout.loading) return `<div class="scout-tags"><span class="skel" style="width:90px;height:16px"></span></div>`;
  const tips = p.scout.tips || [];
  if (!tips.length) return p.scout.n ? `<div class="scout-tags"><span class="stag none" data-tip="${esc(t("Keine deutlichen Auffälligkeiten in den letzten {n} Matches.", { n: p.scout.n }))}">${t("unauffällig")}</span></div>` : "";
  // Gegner: Schwäche grün (ausnutzen), Stärke rot (aufpassen). Eigenes Team: Stärke grün, Schwachstelle orange.
  const cls = (k) => p.side === "ally" ? ({ strong: "good", weak: "warn" }[k] || k) : k;
  const shown = tips.slice(0, 2).map((x) => `<span class="stag ${cls(x.kind)}" data-tip="${esc(scoutTip(x))}">${esc(x.tag)}</span>`).join("");
  const more = tips.length > 2 ? `<span class="stag more" data-tip="${esc(tips.slice(2).map(scoutTip).join("<br><br>"))}">+${tips.length - 2}</span>` : "";
  return `<div class="scout-tags">${shown}${more}</div>`;
}
// Scouting fürs ganze Team: steht nur da, wenn es etwas zu sagen gibt
function scoutInfo(d, team, side) {
  const scouted = team.filter((p) => p.scout);
  if (!scouted.length) return { head: "", body: "" };
  const ally = side === "ally";
  const lines = ((ally ? d.scout_allies : d.scout_team) || []).map((l) => `<li>${esc(l)}</li>`).join("");
  const loading = scouted.some((p) => p.scout.loading);
  const leg = (c, l) => `<span><i style="background:${c}"></i>${l}</span>`;
  const head = loading ? `<span class="scout-load">${t("Scouting läuft …")}</span>`
    : scouted.some((p) => p.scout.tags?.length || p.scout.tips?.length)
      ? `<span class="legend">${ally ? leg("var(--better)", t("Stärke")) + leg("var(--worse)", t("Schwachstelle")) : leg("var(--better)", t("Schwäche")) + leg("var(--enemy)", t("Stärke"))}${leg("#8592b0", t("Spielweise"))}</span>` : "";
  return { head, body: !loading && lines ? `<ul class="scout-sum compact" data-a>${lines}</ul>` : "" };
}
// Siegchance steht im Kopf des Live-Matches; die Aufschlüsselung beim Drüberfahren mit der Maus
function predictionBar(pr) {
  const tip = pr.factors.map((f) => `${esc(f.label)}: <b>${f.pp > 0 ? "+" : ""}${fmt(f.pp, 1)} %</b>`).join("<br>");
  return `<div class="pred-bar" data-tip="${esc(tip)}"><div class="a" style="width:${pr.ally}%"><b class="num">${pr.ally}%</b></div><div class="e" style="width:${pr.enemy}%"><b class="num">${pr.enemy}%</b></div></div>`;
}
function scoutMap(m, evs) {
  if (!m || m.xm === undefined || m.xm === null || !evs.length) return "";
  const pos = (x, y) => [(y * m.xm + m.xa) * 100, (x * m.ym + m.ya) * 100];
  const img = m.minimap ? `<image href="${esc(m.minimap)}" x="0" y="0" width="100" height="100" opacity=".55"/>` : "";
  const dots = evs.map((e) => {
    const [x, y] = pos(e.x, e.y);
    const tip = `${e.t === "k" ? t("Kill") : t("Tod")} · ${e.side === "attack" ? t("Angriff") : t("Verteidigung")} · ${fmt(e.s, 0)} s`;
    return e.t === "k"
      ? `<circle cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r=".9" class="sm-k ${e.side}" data-tip="${esc(tip)}"/>`
      : `<path d="M${x - 0.8} ${y - 0.8}L${x + 0.8} ${y + 0.8}M${x + 0.8} ${y - 0.8}L${x - 0.8} ${y + 0.8}" class="sm-d ${e.side}" data-tip="${esc(tip)}"/>`;
  }).join("");
  return `<svg viewBox="0 0 100 100" class="dmap scout-map">${img}${dots}</svg>`;
}
function scoutSection(p, live) {
  const sc = p && p.scout;
  if (!sc || sc.loading || !sc.n) return "";
  const tips = (sc.tips || []).map((x) => `<div class="insight ${x.kind === "weak" ? "strong" : x.kind === "strong" ? "threat" : "info"}"><div class="i-title">${esc(x.title)}</div><div class="i-text">${esc(x.text)}</div>${x.hint ? `<div class="i-text i-hint">${esc(x.hint)}</div>` : ""}</div>`).join("")
    || `<div class="muted">${t("Keine deutlichen Auffälligkeiten in den letzten {n} Matches.", { n: sc.n })}</div>`;
  const map = sc.map_events?.length ? `<div class="card">${cardHead(t("Auf {map}", { map: esc(live.map?.name || "") }), t("{n} Matches auf dieser Map", { n: sc.map_matches }))}${scoutMap(live.map, sc.map_events)}
      <div class="foot"><span class="legend"><span><i style="background:var(--signal)"></i>${t("Angriff")}</span><span><i style="background:var(--ally)"></i>${t("Verteidigung")}</span><span>● ${t("Kill")}</span><span>✕ ${t("Tod")}</span></span></div></div>` : "";
  return `<div class="grid ${map ? "g3" : ""}" style="margin-bottom:16px">
    <div class="card">${cardHead(t("Scouting"), t("{n} Matches, {r} Runden – verglichen mit allen Spielern dieser Matches", { n: sc.n, r: sc.rounds }))}
      <div class="stat-line tight" style="margin:0 0 12px"><span>K/D <b>${fmt(sc.kd, 2)}</b></span><span>HS <b>${sc.hs ?? "–"}%</b></span><span>${t("Erster Kill")} <b>${sc.fk}%</b></span><span>${t("Erster Tod")} <b>${sc.fd}%</b></span></div>
      <div class="ins-list">${tips}</div></div>${map}</div>`;
}

async function showPlayer(puuid, live) {
  const p = live.players.find((x) => x.puuid === puuid);
  openModal(`<h2>${esc(p?.name || t("Spieler"))}</h2><div class="muted">${t("Lade Details…")}</div>`);
  const d = await api("player/" + puuid);
  if (d.error) return openModal(`<h2>${esc(p?.name || "")}</h2><p class="muted">${esc(d.error)}</p>`);
  const ms = d.form.matches || [];
  const base = { kd: avg(ms.map((m) => m.kd)), acs: avg(ms.map((m) => m.acs)), adr: avg(ms.map((m) => m.adr)), hs: avg(ms.map((m) => m.hs_pct)), kast: avg(ms.map((m) => m.kast_pct)) };
  const acts = (d.act_history || []).slice().reverse().map((a) => `<tr><td>${esc(a.act)}</td><td>${rankBadge(a.final)}</td><td>${rankBadge(a.peak)}</td><td class="r num">${a.games}</td><td class="r num">${a.games ? Math.round((100 * a.wins) / a.games) + "%" : "–"}</td></tr>`).join("");
  const rows = ms.map((m) => `<tr><td><div class="agent">${agentIcon(m.agent, "sm")} ${esc(m.agent.name)}</div></td><td>${esc(m.map)}</td>
    <td class="num ${m.won ? "res-w" : m.draw ? "" : "res-l"}">${m.score}</td><td class="r num">${m.kills}/${m.deaths}/${m.assists}</td>
    <td class="r num">${cv(m.kd, base.kd, fmt(m.kd, 2), { scale: 0.35 })}</td><td class="r num">${cv(m.acs, base.acs, m.acs, { digits: 0 })}</td><td class="r num">${cv(m.adr, base.adr, fmt(m.adr, 0), { digits: 0 })}</td>
    <td class="r num">${cv(m.hs_pct, base.hs, pct(m.hs_pct), { abs: true, scale: 8 })}</td><td class="r num">${cv(m.kast_pct, base.kast, m.kast_pct + "%", { abs: true, scale: 12 })}</td>
    <td class="r num delta ${m.rr > 0 ? "pos" : "neg"}">${m.rr > 0 ? "+" : ""}${m.rr ?? ""}</td></tr>`).join("");
  openModal(`
    <div style="display:flex;align-items:center;gap:16px;margin-bottom:20px">${agentIcon(p?.agent)}<div><h2>${esc(d.name || p?.name || "")}</h2><div class="muted">${esc(p?.agent?.name || "")}${p?.level ? `, ${t("Level")} ${p.level}` : ""}</div></div>
      <div style="margin-left:auto;display:flex;gap:28px">${rankBadge(d.rank, `<div class="sub">${t("{rr} RR, aktuell", { rr: d.rank.rr })}</div>`)}${d.peak ? rankBadge(d.peak, `<div class="sub">${t("Peak in {act}", { act: esc(d.peak.act || "") })}</div>`) : ""}</div></div>
    <div class="rc-actions" style="margin:-8px 0 16px"><button class="btn" id="pl-share">${t("Als Bild kopieren")}</button><span class="sync-msg" id="pl-msg"></span></div>
    ${scoutSection(p, live)}
    <div class="grid g3">
      <div class="card">${cardHead(t("Letzte Matches"), t("gegen den eigenen Schnitt"))}${rows ? `<table class="data"><thead><tr><th>${t("Agent")}</th><th>${t("Map")}</th><th>${t("Ergebnis")}</th><th class="r">K/D/A</th><th class="r">K/D</th><th class="r">ACS</th><th class="r">ADR</th><th class="r">HS%</th><th class="r">KAST</th><th class="r">RR</th></tr></thead><tbody>${rows}</tbody></table>` : `<div class="muted">${t("Keine Competitive-Matches gefunden.")}</div>`}
        <div style="margin-top:14px">${formSpark(d.form.rr)}</div></div>
      <div class="card">${cardHead(t("Rang pro Act"))}<table class="data"><thead><tr><th>${t("Act")}</th><th>${t("Ende")}</th><th>${t("Peak")}</th><th class="r">${t("Spiele")}</th><th class="r">${t("WR")}</th></tr></thead><tbody>${acts}</tbody></table></div>
    </div>`);
  $("#pl-share")?.addEventListener("click", async (e) => {
    const name = d.name || p?.name || "";
    const stats = [];
    if (d.act && d.act.games) stats.push([t("Act-WR"), d.act.wr + "%"], [t("Spiele"), String(d.act.games)]);
    if (ms.length) stats.push(["K/D", fmt(base.kd, 2)], ["ACS", String(Math.round(base.acs))], ["HS %", Math.round(base.hs) + "%"]);
    const c = await shareCard({
      kicker: t("Spielerkarte"), title: name.split("#")[0] || t("Spieler"), accent: p?.side === "enemy" ? "#ff5d73" : "#45d6c4",
      sub: [p?.agent?.name, d.peak ? (d.peak.act ? t("Peak {rank} in {act}", { rank: d.peak.name, act: d.peak.act }) : `${t("Peak")} ${d.peak.name}`) : ""].filter(Boolean).join(", "),
      icon: p?.agent?.icon, badge: d.rank ? { icon: d.rank.icon, text: `${d.rank.name}${d.rank.tier > 2 ? `, ${d.rank.rr} RR` : ""}` } : null,
      stats: stats.length ? stats : [[t("Rang"), d.rank?.name || "–"]],
      lines: ms.length ? [t("Schnitt aus den letzten {n} Matches", { n: ms.length })] : [],
    });
    await deliverImage(c, "valoscope-spieler.png", $("#pl-msg"), e.currentTarget);
  });
}

// ================================================================== Rückblick nach dem Match
function recapView(rc) {
  const m = rc.match, mi = rc.map_info || {};
  const splash = mi.splash ? `background-image:linear-gradient(100deg,rgba(24,32,51,.97) 40%,rgba(24,32,51,.65)),url('${esc(mi.splash)}')` : "";
  const res = m.draw ? t("Unentschieden") : won(m.won);
  const rr = m.rr !== null && m.rr !== undefined ? `<span class="recap-rr delta ${m.rr >= 0 ? "pos" : "neg"}">${m.rr > 0 ? "+" : ""}${m.rr} RR</span>` : "";
  const rank = rc.rank_after ? `<div class="recap-rank">${rankIcon(rc.rank_after)}<div><div>${esc(rc.rank_after.name)}</div><div class="sub num">${rc.rr_after} RR</div></div></div>` : "";
  const pred = rc.prediction !== null && rc.prediction !== undefined
    ? `<span>${t("Siegchance vorher")} <b>${rc.prediction} %</b>${m.draw ? "" : ` <span class="${(rc.prediction > 50) === m.won ? "res-w" : "res-l"}">${rc.prediction === 50 ? "" : (rc.prediction > 50) === m.won ? t("lag richtig") : t("lag daneben")}</span>`}</span>` : "";
  const cmp = rc.compare.map((c) => {
    const better = c.value > c.avg, same = Math.abs(c.value - c.avg) < (c.key === "kd" ? 0.05 : 1);
    const maxv = Math.max(c.value, c.avg) * 1.15 || 1;
    const fmtv = (v) => (c.key === "kd" ? fmt(v, 2) : c.key.endsWith("pct") ? Math.round(v) + "%" : Math.round(v));
    return `<div class="rc-row"><span class="lbl">${c.label}</span>
      <div class="rc-bars"><div class="rc-bar me ${same ? "" : better ? "up" : "down"}" style="width:${(100 * c.value) / maxv}%"></div><div class="rc-avg" style="left:${(100 * c.avg) / maxv}%" title="${t("dein Schnitt")}"></div></div>
      <span class="num val">${fmtv(c.value)}</span><span class="num faint avg">${t("Ø {v}", { v: fmtv(c.avg) })}</span></div>`;
  }).join("");
  const hl = rc.highlights.length ? `<ul class="rc-hl">${rc.highlights.map((h) => `<li>${esc(h)}</li>`).join("")}</ul>` : "";
  const tasks = recapTasks(rc.tasks);
  return `<div class="recap" id="recap">
    <div class="match-head hero recap-head" style="${splash}" data-a>${RETICLE}
      <div><div class="kicker">${t("Rückblick")}, ${esc(timeAgo(m.start_ms))}</div>
        <div class="recap-result ${m.draw ? "" : m.won ? "res-w" : "res-l"}">${res} <span class="num">${esc(m.score)}</span> ${rr}</div>
        <div class="meta"><span>${agentIcon(m.agent, "sm")} <b>${esc(m.agent.name)}</b></span><span>${t("Map")} <b>${esc(m.map)}</b></span><span>${t("Modus")} <b>${esc(m.queue)}</b></span>
          <span><b class="num">${m.kills}/${m.deaths}/${m.assists}</b></span>${rc.place ? `<span>${t("Platz {p} von {n} nach ACS", { p: rc.place, n: rc.lobby_size })}</span>` : ""}${rc.clutches && rc.clutches.n ? `<span>${t("Clutches")} <b class="num">${rc.clutches.won}/${rc.clutches.n}</b></span>` : ""}${pred}</div></div>
      ${rank}
    </div>
    <div class="grid ${tasks ? "g3e" : "g2"} recap-grid">
      <div class="card" data-a>${cardHead(t("Gegen deinen Schnitt"), rc.history_n ? t("letzte {n} Matches im selben Modus", { n: rc.history_n }) : "")}
        ${cmp || `<div class="muted">${t("Für einen Vergleich fehlen noch frühere Matches in diesem Modus.")}</div>`}</div>
      ${tasks ? `<div class="card" data-a>${cardHead(t("Aufgaben"))}${tasks}</div>` : ""}
      <div class="card" data-a>${cardHead(hl ? t("Highlights") : t("Fürs nächste Match"))}${hl}
        <div class="rc-tip">${hl ? `<div class="lbl">${t("Fürs nächste Match")}</div>` : ""}${esc(rc.tip)}</div>
        ${recapFame(rc.fame)}
        <div class="rc-actions"><button class="btn" id="rc-share">${t("Als Bild kopieren")}</button><button class="btn" id="rc-play">${t("Match abspielen")}</button><button class="btn ghost" id="rc-detail">${t("Match-Details")}</button><span class="sync-msg" id="rc-msg"></span></div></div>
    </div></div>`;
}
function bindRecap(root, rc) {
  $("#rc-play", root)?.addEventListener("click", () => showPlayback(rc.match.match_id, 1));
  $("#rc-detail", root)?.addEventListener("click", () => showMatch(rc.match.match_id));
  $("#rc-fame-go", root)?.addEventListener("click", () => go("profile", "fame"));
  $("#rc-tasks-go", root)?.addEventListener("click", () => go("analysis", "coach"));
  $("#rc-share", root)?.addEventListener("click", async (e) => {
    const m = rc.match;
    const c = await shareCard({
      kicker: t("Match-Rückblick"), title: `${m.draw ? t("Unentschieden") : won(m.won)} ${m.score}`, accent: m.draw ? "#9ba6c0" : m.won ? "#45d6c4" : "#ff5d73",
      sub: `${m.agent.name}, ${m.map}${m.rr !== null && m.rr !== undefined ? `, ${m.rr > 0 ? "+" : ""}${m.rr} RR` : ""}`,
      icon: m.agent.icon, badge: rc.rank_after ? { icon: rc.rank_after.icon, text: rc.rank_after.name } : null, bg: (rc.map_info || {}).splash,
      stats: [["K/D/A", `${m.kills}/${m.deaths}/${m.assists}`], ...rc.compare.map((x) => [x.label, x.key === "kd" ? fmt(x.value, 2) : x.key.endsWith("pct") ? Math.round(x.value) + "%" : String(Math.round(x.value)), x.value >= x.avg])],
      lines: rc.highlights.slice(0, 3),
    });
    await deliverImage(c, "valoscope-rueckblick.png", $("#rc-msg", root), e.currentTarget);
  });
}

// ================================================================== Bild teilen
const loadImg = (src) => new Promise((ok) => { if (!src) return ok(null); const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });
async function shareCard(o) {
  await document.fonts?.ready;
  const W = 1000, H = 520, c = document.createElement("canvas");
  c.width = W * 2; c.height = H * 2;
  const g = c.getContext("2d");
  g.scale(2, 2);
  g.fillStyle = "#121826"; g.fillRect(0, 0, W, H);
  const bg = await loadImg(o.bg);
  if (bg) {
    const sc = Math.max(W / bg.width, H / bg.height);
    g.globalAlpha = 0.35; g.drawImage(bg, (W - bg.width * sc) / 2, (H - bg.height * sc) / 2, bg.width * sc, bg.height * sc); g.globalAlpha = 1;
    const gr = g.createLinearGradient(0, 0, W, 0); gr.addColorStop(0.3, "rgba(18,24,38,.97)"); gr.addColorStop(1, "rgba(18,24,38,.55)");
    g.fillStyle = gr; g.fillRect(0, 0, W, H);
  }
  g.fillStyle = o.accent; g.fillRect(0, 0, 6, H);
  const font = (w, sz, fam = "Chakra Petch") => `${w} ${sz}px "${fam}", "Segoe UI", sans-serif`;
  const icon = await loadImg(o.icon);
  let x0 = 56;
  if (icon) { g.drawImage(icon, 56, 52, 96, 96); x0 = 176; }
  g.fillStyle = "#9ba6c0"; g.font = font(600, 18, "Barlow Semi Condensed"); g.fillText(o.kicker, x0, 72);
  g.fillStyle = o.accent; g.font = font(700, 48); g.fillText(o.title, x0, 124);
  g.fillStyle = "#e8ecf5"; g.font = font(500, 22, "Barlow"); g.fillText(o.sub || "", x0, 158);
  if (o.badge) {
    const bi = await loadImg(o.badge.icon);
    g.font = font(600, 22); const tw = g.measureText(o.badge.text).width;
    const bx = W - 56 - tw - (bi ? 72 : 0);
    if (bi) g.drawImage(bi, bx, 70, 60, 60);
    g.fillStyle = "#e8ecf5"; g.fillText(o.badge.text, bx + (bi ? 72 : 0), 108);
  }
  const cols = o.stats.slice(0, 6), cw = (W - 112) / cols.length;
  cols.forEach(([label, value, up], i) => {
    const x = 56 + i * cw;
    g.fillStyle = "rgba(255,255,255,.04)"; g.fillRect(x, 210, cw - 12, 104);
    g.fillStyle = "#67728e"; g.font = font(600, 16, "Barlow Semi Condensed"); g.fillText(label, x + 16, 240);
    g.fillStyle = up === undefined ? "#e8ecf5" : up ? "#5be49b" : "#ff9a5c";
    let sz = 34; g.font = font(700, sz);
    while (sz > 16 && g.measureText(value).width > cw - 44) { sz -= 2; g.font = font(700, sz); }
    g.fillText(value, x + 16, 290);
  });
  g.font = font(500, 20, "Barlow"); g.fillStyle = "#e8ecf5";
  (o.lines || []).forEach((l, i) => { g.fillStyle = o.accent; g.fillRect(56, 360 + i * 36, 4, 22); g.fillStyle = "#e8ecf5"; g.fillText(l, 72, 378 + i * 36); });
  g.fillStyle = "#67728e"; g.font = font(700, 16); g.fillText("VALOSCOPE", W - 56 - g.measureText("VALOSCOPE").width, H - 32);
  const mark = await loadImg("/logo.png");
  if (mark) g.drawImage(mark, W - 56 - g.measureText("VALOSCOPE").width - 34, H - 50, 26, 26);
  return c;
}
async function deliverImage(canvas, filename, msgEl, btn) {
  if (btn) btn.disabled = true;
  let blob = null;
  try { blob = await new Promise((ok) => canvas.toBlob(ok, "image/png")); } catch (e) { blob = null; }
  if (!blob) {
    if (btn) btn.disabled = false;
    if (msgEl) { msgEl.className = "sync-msg show warn"; msgEl.textContent = t("Das Bild konnte nicht erstellt werden."); }
    return;
  }
  let text = t("Bild kopiert. Du kannst es jetzt z. B. in Discord einfügen."), cls = "ok";
  try {
    await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
  } catch (e) {
    // Zwischenablage nicht erlaubt: als Datei speichern
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = filename; document.body.appendChild(a); a.click(); a.remove();
    text = t("Bild als {f} gespeichert.", { f: filename }); cls = "info";
  }
  if (btn) btn.disabled = false;
  if (msgEl) { msgEl.className = "sync-msg show " + cls; msgEl.textContent = text; setTimeout(() => msgEl.classList.remove("show"), 5000); }
}

// ================================================================== Analyse: Siegchance prüfen
async function renderPredictions() {
  const d = await api("predictions");
  const v = view();
  if (!d.n) {
    v.innerHTML = empty(t("Noch keine ausgewerteten Matches"), t("ValoScope merkt sich ab jetzt die Siegchance jedes Matches und vergleicht sie später mit dem Ergebnis. Nach einigen Matches siehst du hier, wie gut sie stimmt.")
      + (d.pending ? `<br>${t("{n} Matches warten noch auf das Ergebnis.", { n: d.pending })}` : ""));
    return finishRender();
  }
  const few = d.n < 30;
  const bucketRows = d.buckets.map((b) => `<div class="cal-row"><span class="lbl">${esc(b.label)}</span>
      <div class="cal-bars"><div class="cal-bar pred" style="width:${b.pred}%"><span>${t("erwartet {v} %", { v: b.pred })}</span></div><div class="cal-bar real" style="width:${Math.max(b.wr, 2)}%"><span>${t("gewonnen {v} %", { v: b.wr })}</span></div></div>
      <span class="num faint">${t("{n} Matches", { n: b.n })}</span></div>`).join("");
  const facRows = d.factors.map((f) => `<tr><td>${esc(f.label)}</td><td class="r num">${f.n}</td><td class="r num">${cv(f.right, 50, f.right + "%", { abs: true, scale: 10, label: t("Münzwurf"), baseText: "50%" })}</td></tr>`).join("");
  const recent = d.recent.map((r) => {
    const hit = r.ally === 50 ? "" : (r.ally > 50) === r.won;
    return `<tr><td>${esc(r.map)}</td><td class="num ${r.won ? "res-w" : "res-l"}">${esc(r.score)}</td><td class="r num">${r.ally} %</td><td class="r">${hit === "" ? "–" : hit ? `<span class="res-w">${t("richtig")}</span>` : `<span class="res-l">${t("daneben")}</span>`}</td><td class="r faint">${esc(timeAgo(r.start_ms))}</td></tr>`;
  }).join("");
  v.innerHTML = `
    ${few ? `<div class="idle-note" data-a>${t("Noch wenig Daten: Aussagekräftig wird das ab etwa 30 Matches. Bisher {n}.", { n: d.n })}</div>` : ""}
    <div class="kpi-grid g4">
      ${kpi(t("Ausgewertete Matches"), num(d.n), d.pending ? t("{n} warten noch auf das Ergebnis", { n: d.pending }) : "")}
      ${kpi(t("Favorit gewann"), d.hit_rate === null ? "–" : num(d.hit_rate, 0, "%"), t("in {n} Matches mit klarem Favoriten", { n: d.decided }))}
      ${kpi(t("Ø Siegchance"), num(d.avg_pred, 0, "%"), t("tatsächlich gewonnen: {wr} %", { wr: d.win_rate }))}
      ${kpi(t("Genauigkeit"), d.better_than_coin ? t("besser als Raten") : t("nicht besser als Raten"), t("Brier-Score {b}, Raten wäre 0,25", { b: fmt(d.brier, 3) }))}
    </div>
    <div class="grid g2 mt">
      <div class="card" data-a>${cardHead(t("Stimmen die Prozente?"), t("erwartet gegen tatsächlich gewonnen"))}${bucketRows}
        <div class="faint" style="font-size:13px;margin-top:10px">${t("Liegen beide Balken ähnlich lang, ist die Siegchance gut eingestellt. Ist der gewonnene Balken kürzer, ist sie zu optimistisch.")}</div></div>
      <div class="card" data-a>${cardHead(t("Welche Faktoren treffen?"), t("wenn ein Faktor deutlich für eine Seite sprach"))}
        ${facRows ? `<table class="data"><thead><tr><th>${t("Faktor")}</th><th class="r">${t("Matches")}</th><th class="r">${t("lag richtig")}</th></tr></thead><tbody>${facRows}</tbody></table>` : `<div class="muted">${t("Noch zu wenige Matches mit deutlichen Faktoren.")}</div>`}</div>
    </div>
    <div class="card mt" data-a>${cardHead(t("Letzte Vorhersagen"))}<table class="data"><thead><tr><th>${t("Map")}</th><th>${t("Ergebnis")}</th><th class="r">${t("Siegchance")}</th><th class="r">${t("Vorhersage")}</th><th class="r"></th></tr></thead><tbody>${recent}</tbody></table></div>`;
  finishRender();
}

// ================================================================== Profil: Übersicht
async function renderOverview() {
  const d = await loadStats();
  const v = view();
  if (d.empty) { v.innerHTML = empty(t("Noch keine Matches gespeichert"), t("Starte Valorant. ValoScope lädt deine letzten Matches dann automatisch.")); return finishRender(); }
  const s = d.summary, r = d.current_rank, l = d.last10;
  const trend = (key, text, opts) => (l ? `${t("Letzte 10:")} ${cv(l[key], s[key], text, Object.assign({ label: t("Ø gesamt") }, opts))}` : "");
  const streak = d.recent.slice(0, 20).reverse().map((m) => `<span class="${m.draw ? "d" : m.won ? "w" : "l"} grow-y" data-tip="${esc(m.map)} ${m.score}, ${won(m.won)}"></span>`).join("");
  const rows = (S.breakdown === "map" ? d.by_map : d.by_agent).map((m) => statRow(S.breakdown === "map" ? `<b>${esc(m.name)}</b>` : `<div class="agent">${agentIcon(m.agent, "sm")} ${esc(m.agent.name)}</div>`, m, s)).join("");
  v.innerHTML = `
    <div class="overview-top">
      <div class="hero rankcard" data-a>
        <div class="rtop">${rankIcon(r.rank, true)}<div><div class="rtitle">${esc(r.rank.name)}</div>
          <div class="muted num">${r.rank.rr} RR${r.rank.leaderboard ? `, ${t("Leaderboard #{n}", { n: r.rank.leaderboard })}` : ""}</div>
          <div class="rrbar"><div class="grow" style="width:${Math.min(100, r.rank.rr)}%"></div></div></div></div>
        <div class="faint" style="margin-top:14px;font-size:14px">${r.peak ? t("Peak {rank} in {act}", { rank: esc(r.peak.name), act: esc(r.peak.act || "") }) : ""}${r.act && r.act.games ? `<br>${t("Dieser Act: {n} Spiele, {wr}% gewonnen", { n: r.act.games, wr: r.act.wr })}` : ""}</div>
        <div class="streak" title="${t("Letzte 20 Matches")}">${streak}</div>
      </div>
      <div class="kpi-grid">
        ${kpi(t("Winrate"), num(s.wr, 0, "%"), t("{w} von {n} Matches", { w: s.wins, n: s.matches }), trend("wr", l ? l.wr + "%" : "", { abs: true, scale: 15, digits: 0 }))}
        ${kpi("K/D", num(s.kd, 2), `${s.kills} / ${s.deaths} / ${s.assists}`, trend("kd", l ? fmt(l.kd, 2) : "", { scale: 0.2, digits: 2 }))}
        ${kpi("ACS", num(s.acs), t("Kampfpunkte pro Runde"), trend("acs", l ? l.acs : "", { scale: 0.15, digits: 0 }))}
        ${kpi(t("Headshots"), num(s.hs_pct, 1, "%"), t("aller Treffer"), trend("hs_pct", l ? pct(l.hs_pct, 1) : "", { abs: true, scale: 5 }))}
      </div>
    </div>
    <div class="stat-line" data-a><span>ADR <b>${fmt(s.adr, 0)}</b></span><span>KAST <b>${s.kast_pct}%</b></span><span>${t("First Kills")} <b>${s.fk}</b></span><span>${t("First Deaths")} <b>${s.fd}</b></span><span>${t("Multi-Kills")} <b>${s.multi3}</b></span>${s.aces ? `<span>${t("Aces")} <b>${s.aces}</b></span>` : ""}</div>
    ${clutchCard(d.clutches)}
    <div class="card" data-a>${cardHead(t("RR-Verlauf"), t("Competitive, jeder Punkt ist ein Match"), seg("rr-seg", [["act", t("Aktueller Act")], ["all", t("Alle")]], S.rrScope))}<div class="rr-sum" id="rrsum"></div><div class="chart-wrap" id="rrchart"></div></div>
    <div class="card mt" data-a>${cardHead(t("Aufschlüsselung"), "", seg("bd-seg", [["map", t("Maps")], ["agent", t("Agenten")]], S.breakdown) + legend(t("dein Schnitt")))}
      <table class="data"><thead><tr><th>${S.breakdown === "map" ? t("Map") : t("Agent")}</th><th class="r">${t("Spiele")}</th><th style="width:22%">${t("Winrate")}</th><th class="r">K/D</th><th class="r">ACS</th><th class="r">ADR</th><th class="r">HS%</th><th class="r">KAST</th></tr></thead><tbody>${rows}</tbody></table></div>`;
  $$("#bd-seg button", v).forEach((b) => b.addEventListener("click", () => { S.breakdown = b.dataset.v; S.animate = false; renderOverview(); }));
  $$("#rr-seg button", v).forEach((b) => b.addEventListener("click", () => {
    S.rrScope = b.dataset.v; $$("#rr-seg button", v).forEach((x) => x.classList.toggle("active", x === b)); drawRRScoped(d);
  }));
  $$("[data-clutch]", v).forEach((b) => b.addEventListener("click", () => showMatch(b.dataset.clutch)));
  drawRRScoped(d);
  finishRender();
}
function clutchCard(c) {
  if (!c || !c.matches) return "";
  const hint = t("Du warst als Letzter deines Teams übrig, gezählt nach lebenden Gegnern");
  if (!c.n) return `<div class="card clutch" data-a>${cardHead(t("Clutches"), hint)}<div class="muted">${t("In diesen Matches gab es noch keine Clutch-Situation.")}</div></div>`;
  const cell = (b) => `<div class="cl-cell ${b.n ? "" : "none"}"><div class="cl-vs num">1v${b.vs}</div>
      <div class="cl-val num"><b>${b.won}</b> / ${b.n}</div><div class="cl-bar"><div class="grow" style="width:${b.n ? (100 * b.won) / b.n : 0}%"></div></div>
      <div class="sub num">${b.n ? Math.round((100 * b.won) / b.n) + "%" : "–"}</div></div>`;
  return `<div class="card clutch" data-a>${cardHead(t("Clutches"), hint)}
    <div class="cl-row"><div class="cl-total"><div class="cl-big num">${c.won} <span class="faint">/ ${c.n}</span></div>
      <div>${t("{p} % gewonnen", { p: c.rate })}</div><div class="faint">${t("{n} erreicht in {m} Matches", { n: c.n, m: c.matches })}</div></div>
      ${c.by.map(cell).join("")}</div>
    ${c.recent.length ? `<div class="cl-recent"><span class="faint">${t("Zuletzt gewonnen:")}</span>${c.recent.map((x) => `<button class="link-btn" data-clutch="${esc(x.match_id)}">1v${x.vs}, ${esc(x.map)}, ${t("Runde {n}", { n: x.round })}</button>`).join("")}</div>` : ""}</div>`;
}
function statRow(label, m, s) {
  const few = m.matches < 3;
  const c = (val, b, txt, o) => (few ? `<span class="cv">${txt}</span>` : cv(val, b, txt, o));
  const col = m.wr >= s.wr + 5 ? "var(--better)" : m.wr <= s.wr - 5 ? "var(--worse)" : "var(--text-muted)";
  return `<tr><td>${label}</td><td class="r num">${m.matches}</td>
    <td><div class="wrbar"><span class="num" style="width:38px">${m.wr}%</span><div class="track"><div class="fill grow" style="width:${m.wr}%;background:${col}"></div><div class="mid"></div></div></div></td>
    <td class="r num">${c(m.kd, s.kd, fmt(m.kd, 2), { scale: 0.25, digits: 2 })}</td><td class="r num">${c(m.acs, s.acs, m.acs, { scale: 0.2, digits: 0 })}</td>
    <td class="r num">${c(m.adr, s.adr, fmt(m.adr, 0), { scale: 0.2, digits: 0 })}</td><td class="r num">${c(m.hs_pct, s.hs_pct, pct(m.hs_pct), { abs: true, scale: 6 })}</td>
    <td class="r num">${c(m.kast_pct, s.kast_pct, m.kast_pct + "%", { abs: true, scale: 10, digits: 0 })}</td></tr>`;
}
function rrScoped(d) {
  const act = d.rr_series.filter((s) => s.season && s.season === d.current_act);
  return S.rrScope === "act" && act.length ? act : d.rr_series.slice(-60);
}
function drawRRScoped(d) {
  const series = rrScoped(d);
  drawRR($("#rrchart"), series);
  const sum = $("#rrsum");
  if (!sum) return;
  if (series.length < 2) { sum.innerHTML = ""; return; }
  const first = series[0], lastP = series[series.length - 1];
  const delta = lastP.value - (first.value - first.earned);
  const peak = series.reduce((a, b) => (b.value > a.value ? b : a));
  const wins = series.filter((x) => x.earned > 0).length;
  const st = streaks(series).sort((a, b) => b.len - a.len)[0];
  sum.innerHTML = `<span>${S.rrScope === "act" && series.some((x) => x.season === d.current_act) ? t("Im Act") : t("Im Zeitraum")} <b class="delta ${delta >= 0 ? "pos" : "neg"}">${delta > 0 ? "+" : ""}${delta} RR</b></span>
    <span>${t("Bester Stand")} <b>${esc(peak.tier.name)}, ${peak.rr} RR</b></span>
    <span>${t("{w} von {n} gewonnen", { w: wins, n: series.length })}</span>
    ${st ? `<span>${t("Längste Serie")} <b class="${st.win ? "res-w" : "res-l"}">${st.win ? t("{n} Siege", { n: st.len }) : t("{n} Niederlagen", { n: st.len })}</b></span>` : ""}`;
}
// Serien von mindestens 3 Siegen oder Niederlagen am Stück
function streaks(series) {
  const out = [];
  let i = 0;
  while (i < series.length) {
    const win = series[i].earned > 0;
    let j = i;
    while (j + 1 < series.length && (series[j + 1].earned > 0) === win && series[j + 1].earned !== 0) j++;
    if (j - i + 1 >= 3 && series[i].earned !== 0) out.push({ from: i, to: j, len: j - i + 1, win });
    i = j + 1;
  }
  return out;
}
function drawRR(el, series) {
  if (!series.length) { el.innerHTML = `<div class="muted">${t("Noch keine Competitive-Matches mit RR-Daten.")}</div>`; return; }
  const W = el.clientWidth || 900, H = 260, pl = 96, pr = 16, pt = 14, pb = 24;
  const vals = series.map((s) => s.value);
  let lo = Math.floor((Math.min(...vals) - 20) / 100) * 100, hi = Math.ceil((Math.max(...vals) + 20) / 100) * 100;
  if (hi - lo < 200) hi = lo + 200;
  const x = (i) => pl + (series.length === 1 ? (W - pl - pr) / 2 : (i * (W - pl - pr)) / (series.length - 1));
  const y = (v) => pt + (1 - (v - lo) / (hi - lo)) * (H - pt - pb);
  let grid = "";
  for (let v = lo; v <= hi; v += 100) {
    grid += `<line class="gridline" x1="${pl}" x2="${W - pr}" y1="${y(v)}" y2="${y(v)}"/>`;
    if (v < hi) grid += `<text x="${pl - 10}" y="${y(v + 50) + 4}" text-anchor="end">${v / 100 >= 0 && v / 100 <= 27 ? tierName(v / 100) : ""}</text>`;
  }
  const pts = series.map((s, i) => [x(i), y(s.value)]);
  const path = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join("");
  const area = `${path}L${pts[pts.length - 1][0]},${H - pb}L${pts[0][0]},${H - pb}Z`;
  const half = series.length > 1 ? (x(1) - x(0)) / 2 : 20;
  const bands = streaks(series).map((b) => `<rect class="streak-band ${b.win ? "w" : "l"}" x="${(x(b.from) - half).toFixed(1)}" y="${pt}" width="${(x(b.to) - x(b.from) + 2 * half).toFixed(1)}" height="${H - pt - pb}"><title>${b.win ? t("{n} Siege am Stück", { n: b.len }) : t("{n} Niederlagen am Stück", { n: b.len })}</title></rect>`).join("");
  const dots = series.length <= 60 ? series.map((s, i) => `<circle class="pop-in" cx="${pts[i][0]}" cy="${pts[i][1]}" r="3.5" fill="${s.earned >= 0 ? "var(--win)" : "var(--loss)"}" stroke="var(--slate-1)" stroke-width="1.5"/>`).join("") : "";
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}">
    <defs><linearGradient id="rrfill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#45d6c4" stop-opacity=".2"/><stop offset="1" stop-color="#45d6c4" stop-opacity="0"/></linearGradient></defs>
    <g class="axis">${grid}</g>${bands}<path d="${area}" fill="url(#rrfill)" class="fresh"/>
    <path d="${path}" fill="none" stroke="var(--series-1)" stroke-width="2" stroke-linejoin="round" pathLength="1" class="draw"/>${dots}
    <line id="xh" y1="${pt}" y2="${H - pb}" stroke="var(--text-muted)" stroke-dasharray="3 3" visibility="hidden"/>
    <circle id="xp" r="6" fill="none" stroke="var(--signal)" stroke-width="2" visibility="hidden"/>
    <rect x="${pl}" y="${pt}" width="${W - pl - pr}" height="${H - pt - pb}" fill="transparent" id="hit"/></svg>`;
  const svg = $("svg", el), hit = $("#hit", el), xh = $("#xh", el), xp = $("#xp", el);
  hit.addEventListener("mousemove", (ev) => {
    const r = svg.getBoundingClientRect(), mx = ((ev.clientX - r.left) / r.width) * W;
    const i = Math.max(0, Math.min(series.length - 1, Math.round(((mx - pl) / (W - pl - pr)) * (series.length - 1))));
    const s = series[i];
    xh.setAttribute("x1", pts[i][0]); xh.setAttribute("x2", pts[i][0]); xh.setAttribute("visibility", "visible");
    xp.setAttribute("cx", pts[i][0]); xp.setAttribute("cy", pts[i][1]); xp.setAttribute("visibility", "visible");
    const sb = streaks(series).find((b) => i >= b.from && i <= b.to);
    const sbText = sb ? `<br><span class="${sb.win ? "res-w" : "res-l"}">${sb.win ? t("{n} Siege am Stück", { n: sb.len }) : t("{n} Niederlagen am Stück", { n: sb.len })}</span>` : "";
    tooltip(`<b>${esc(s.tier.name)}, ${s.rr} RR</b><br><span class="delta ${s.earned >= 0 ? "pos" : "neg"}">${s.earned > 0 ? "+" : ""}${s.earned} RR</span> ${t("auf {map}", { map: esc(s.map) })}${sbText}<br><span class="faint">${dateTime(s.start_ms)}</span>`, ev);
  });
  hit.addEventListener("mouseleave", () => { tooltip(null); xh.setAttribute("visibility", "hidden"); xp.setAttribute("visibility", "hidden"); });
}

// ================================================================== Profil: Matches
async function renderMatches() {
  const d = await loadStats();
  const v = view();
  if (d.empty) { v.innerHTML = empty(t("Noch keine Matches"), t("Sobald ValoScope deine Matches geladen hat, erscheinen sie hier.")); return finishRender(); }
  const s = d.summary;
  v.innerHTML = `<div class="foot" style="margin:0 0 12px" data-a><span>${t("{n} Matches, eingefärbt gegen deinen Schnitt", { n: d.recent.length })}</span>${legend(t("dein Schnitt"))}</div>
    <div class="mlist">${d.recent.map((m) => `
    <div class="mrow" data-mid="${esc(m.match_id)}" tabindex="0" data-a><button class="m-play" data-play="${esc(m.match_id)}" title="${t("Match abspielen")}" aria-label="${t("Match abspielen")}">▶</button>
      <div class="res ${m.draw ? "d" : m.won ? "w" : "l"}"></div>
      <div class="agent">${agentIcon(m.agent)}<div><div style="font-weight:600">${esc(m.map)}${m.replay ? ` <span class="chip replay" title="${t("Replay-Datei vorhanden")}">${t("Replay")}</span>` : ""}</div><div class="sub">${esc(m.agent.name)}, ${esc(m.queue)}</div></div></div>
      <div class="score num ${m.draw ? "" : m.won ? "res-w" : "res-l"}">${m.score}</div>
      <div class="kv num"><span class="cv">${m.kills}/${m.deaths}/${m.assists}</span><small>K/D/A</small></div>
      <div class="kv num">${cv(m.kd, s.kd, fmt(m.kd, 2), { scale: 0.35, digits: 2 })}<small>K/D</small></div>
      <div class="kv num">${cv(m.acs, s.acs, m.acs, { scale: 0.25, digits: 0 })}<small>ACS</small></div>
      <div class="kv num">${cv(m.adr, s.adr, fmt(m.adr, 0), { scale: 0.25, digits: 0 })}<small>ADR</small></div>
      <div class="kv num">${cv(m.hs_pct, s.hs_pct, pct(m.hs_pct), { abs: true, scale: 8 })}<small>HS</small></div>
      <div class="when">${m.rr !== null && m.rr !== undefined ? `<span class="rr ${m.rr >= 0 ? "res-w" : "res-l"} num">${m.rr > 0 ? "+" : ""}${m.rr} RR</span><br>` : ""}${timeAgo(m.start_ms)}</div>
    </div>`).join("")}</div>
    <div class="more"><button class="btn ghost" id="older">${t("Ältere Matches von Riot laden")}</button></div>`;
  $$("[data-mid]", v).forEach((r) => {
    r.addEventListener("click", () => showMatch(r.dataset.mid));
    r.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target === r) showMatch(r.dataset.mid); });
  });
  $$("[data-play]", v).forEach((b) => b.addEventListener("click", (e) => { e.stopPropagation(); showPlayback(b.dataset.play, 1); }));
  $("#older", v).addEventListener("click", (e) => { e.target.textContent = t("Lade…"); S.syncing = true; post("sync", { older: true }).then(pollStatus); });
  finishRender();
}

async function renderMatch() {
  const id = S.match, d = await matchData(id), v = view();
  if (pageKey() !== "m-summary" || S.match !== id) return;
  if (d.error) { v.innerHTML = empty(esc(d.error), ""); return finishRender(); }
  const m = d.match;
  const L = (k) => avg(d.players.map((p) => p[k]));
  const lobby = { acs: L("acs"), kd: L("kd"), adr: L("adr"), hs: L("hs_pct"), kast: L("kast_pct"), fk: L("fk"), fd: L("fd") };
  const rounds = d.rounds.map((r, i) => (i === 12 ? `<span class="half"></span>` : "") + `<button data-round="${r.n}" class="${r.win ? "w" : "l"}" title="${t("Runde {n}", { n: r.n })}: ${esc(r.how)}">${r.n}</button>`).join("");
  const o = { label: t("Ø Lobby") };
  const table = (side, title) => `<div class="team-title ${side}"><span class="name">${title}</span></div>
    <table class="data fixed"><colgroup><col style="width:24%"><col style="width:16%"><col span="10"></colgroup><thead><tr><th>${t("Spieler")}</th><th>${t("Rang")}</th><th class="r">ACS</th><th class="r">K/D/A</th><th class="r">K/D</th><th class="r">ADR</th><th class="r">HS%</th><th class="r">KAST</th><th class="r">FK</th><th class="r">FD</th><th class="r">3K+</th><th class="r">${t("Clutches")}</th></tr></thead><tbody>
    ${d.players.filter((p) => p.side === side).map((p) => `<tr class="${p.me ? "me" : ""}"><td><div class="agent">${agentIcon(p.agent, "sm")}<span>${p.name ? `<b>${esc(p.name.split("#")[0])}</b>` : `<span class="hidden-name">${esc(p.agent.name)}</span>`}${p.party ? ` <span class="chip">${t("Party")}</span>` : ""}</span></div></td>
      <td>${rankBadge(p.tier)}</td>
      <td class="r num">${cv(p.acs, lobby.acs, `<b>${p.acs}</b>`, { ...o, scale: 0.35, digits: 0 })}</td>
      <td class="r num">${p.kills}/${p.deaths}/${p.assists}</td>
      <td class="r num">${cv(p.kd, lobby.kd, fmt(p.kd, 2), { ...o, scale: 0.45, digits: 2 })}</td>
      <td class="r num">${cv(p.adr, lobby.adr, fmt(p.adr, 0), { ...o, scale: 0.35, digits: 0 })}</td>
      <td class="r num">${cv(p.hs_pct, lobby.hs, pct(p.hs_pct), { ...o, abs: true, scale: 8 })}</td>
      <td class="r num">${cv(p.kast_pct, lobby.kast, p.kast_pct + "%", { ...o, abs: true, scale: 12, digits: 0 })}</td>
      <td class="r num">${cv(p.fk, lobby.fk, p.fk, { ...o, abs: true, scale: 3 })}</td>
      <td class="r num">${cv(p.fd, lobby.fd, p.fd, { ...o, abs: true, scale: 3, lower: true })}</td>
      <td class="r num">${p.multi3}</td><td class="r num">${p.clutch_n ? `${p.clutch_won}/${p.clutch_n}` : `<span class="faint">–</span>`}</td></tr>`).join("")}</tbody></table>`;
  const cl = (d.clutches || []).map((c) => `<button class="cl-chip ${c.won ? "w" : "l"}" data-round="${c.round}">${t("Runde {n}", { n: c.round })}: <b>1v${c.vs}</b> ${c.won ? t("gewonnen") : t("verloren")}</button>`).join("");
  v.innerHTML = `<div class="card" data-a><div class="m-line"><b>${esc(m.map.name)}</b><span class="muted">${esc(m.queue_name)}, ${dateTime(m.start_ms)}, ${t("{n} Minuten", { n: Math.round(m.length_ms / 60000) })}</span></div>
      <div class="rounds">${rounds}</div><div class="faint m-hint">${t("Klick auf eine Runde, um sie abzuspielen.")}</div>
      ${cl ? `<div class="cl-chips"><b>${t("Deine Clutches")}</b>${cl}</div>` : ""}</div>
    <div class="card mt m-tables" data-a>${table("ally", t("Dein Team"))}${table("enemy", t("Gegner"))}
      <div class="foot" style="margin-top:16px"><span>${t("Namen siehst du nur für dich, deine Party und Spieler, die ValoScope live ohne Streamer-Modus gesehen hat.")}</span>${legend(t("der Lobby-Schnitt"))}</div></div>`;
  $$("[data-round]", v).forEach((b) => b.addEventListener("click", () => showPlayback(id, +b.dataset.round)));
  finishRender();
}

// ------------------------------------------------------------------ Match abspielen (2D auf der Minimap)
// Positionen kennt Riot nur bei Kills, Plant und Defuse. Dazwischen bleibt ein Spieler blass an der letzten bekannten Stelle.
const PB = { d: null, ri: 0, T: 0, play: false, speed: 2, util: true, last: 0, raf: 0 };
const PB_GLIDE = 0.7;      // so kurz vor der nächsten bekannten Position rutscht der Punkt dorthin
async function renderPlay() {
  const id = S.match, round = S.playRound, v = view();
  cancelAnimationFrame(PB.raf);
  PB.play = false;
  const d = await api("playback/" + id);
  if (pageKey() !== "m-play" || S.match !== id) return;
  if (d.error || !d.rounds?.length) { v.innerHTML = empty(esc(d.error || t("Für dieses Match gibt es keine Rundendaten.")), ""); return finishRender(); }
  if (d.map.xm === null || d.map.xm === undefined) { v.innerHTML = empty(t("Für diese Map fehlen die Koordinaten-Daten."), ""); return finishRender(); }
  PB.d = d;
  const seg = [1, 2, 4].map((s) => `<button data-sp="${s}" class="${PB.speed === s ? "active" : ""}">${s}×</button>`).join("");
  v.innerHTML = `<div class="pb">
    <div class="rounds pb-rounds">${d.rounds.map((r, i) => (i === 12 ? `<span class="half"></span>` : "") + `<button data-r="${i}" class="${r.winner === d.my_team ? "w" : "l"}" aria-label="${t("Runde {n}", { n: r.n })}">${r.n}</button>`).join("")}</div>
    <div class="pb-main"><div class="pb-map" id="pb-map"></div><div class="pb-side"><div id="pb-info"></div><div id="pb-list"></div></div></div>
    <div class="pb-line" id="pb-line"></div>
    <div class="pb-ctl"><button class="btn" id="pb-prev" aria-label="${t("Vorheriges Ereignis")}">⏮</button><button class="btn primary" id="pb-play"></button><button class="btn" id="pb-next" aria-label="${t("Nächstes Ereignis")}">⏭</button>
      <span class="num" id="pb-time"></span><div class="seg" id="pb-speed">${seg}</div>
      ${d.util ? `<label class="pb-util"><input type="checkbox" id="pb-util" ${PB.util ? "checked" : ""}> ${t("Fähigkeiten")}</label>` : ""}
      ${d.file ? `<button class="btn ghost" id="pb-file" title="${t("Öffnet den Ordner und markiert die Datei dieses Matches")}">${t("Replay-Datei zeigen")}</button>` : ""}
      <span class="faint pb-note">${d.util ? t("Blasse Punkte: letzte bekannte Position. Genaue Orte gibt es nur bei Kills, Plant, Defuse und geworfenen Fähigkeiten.") : t("Blasse Punkte: letzte bekannte Position. Genaue Orte gibt es nur bei Kills, Plant und Defuse.")}${d.util ? "" : " " + (d.replay ? t("Fähigkeiten erscheinen, sobald das Replay ausgewertet ist.") : t("Smokes und Fähigkeiten siehst du, wenn du das Replay in Valorant herunterlädst."))}</span></div></div>`;
  $$("#pb-speed button").forEach((b) => b.onclick = () => { PB.speed = +b.dataset.sp; $$("#pb-speed button").forEach((x) => x.classList.toggle("active", x === b)); });
  $("#pb-util")?.addEventListener("change", (e) => { PB.util = e.target.checked; pbDraw(); });
  $$(".pb-rounds button").forEach((b) => b.onclick = () => pbRound(+b.dataset.r, true));
  $("#pb-file")?.addEventListener("click", async (e) => {
    const b = e.currentTarget, r = await post("replay/show", { match_id: id });
    if (!r.ok) { b.textContent = t("Datei nicht gefunden"); b.disabled = true; }
  });
  $("#pb-play").onclick = pbToggle;
  $("#pb-prev").onclick = () => pbStep(-1);
  $("#pb-next").onclick = () => pbStep(1);
  pbRound(Math.max(0, d.rounds.findIndex((r) => r.n === round)), !!round);      // gezielt geöffnete Runde läuft sofort los
  finishRender();
}
const pbPos = (x, y) => { const m = PB.d.map; return [(y * m.xm + m.xa) * 100, (x * m.ym + m.ya) * 100]; };
const pbName = (i) => { const p = PB.d.players[i]; return !p ? "" : p.me ? t("Du") : esc(p.name ? p.name.split("#")[0] : p.agent.name); };
const pbClock = (s) => `${Math.floor(Math.max(0, s) / 60)}:${String(Math.floor(Math.max(0, s) % 60)).padStart(2, "0")}`;
function pbRound(i, play) {
  const d = PB.d, r = d.rounds[i], m = d.map;
  PB.ri = i;
  const firsts = [...r.events.map((e) => e.t), ...r.util.map((u) => u.t)].filter((x) => x > 0);
  PB.T = Math.max(0, Math.min(...firsts, r.end) - 3);
  $$(".pb-rounds button").forEach((b) => b.classList.toggle("on", +b.dataset.r === i));
  const img = m.minimap ? `<image href="${esc(m.minimap)}" width="100" height="100" opacity=".6"/>` : `<rect width="100" height="100" fill="url(#pbgrid)"/>`;
  const util = r.util.map((u, k) => {
    const [x, y] = pbPos(u.x, u.y), col = u.cat === "smoke" ? (u.ally ? "#b9c4e0" : "var(--enemy)") : ucolor(u.cat);
    if (u.cat === "smoke") return `<circle class="pb-smoke" data-u="${k}" cx="${x}" cy="${y}" r="${(u.radius || 420) * Math.abs(m.xm) * 100}" style="--c:${col}"/>`;
    if (u.x1 !== undefined && u.x2 !== undefined) { const [ax, ay] = pbPos(u.x1, u.y1), [bx, by] = pbPos(u.x2, u.y2); return `<line class="pb-wire" data-u="${k}" x1="${ax}" y1="${ay}" x2="${bx}" y2="${by}" style="--c:${col}"/>`; }
    return `<rect class="pb-u ${u.ally ? "" : "enemy"}" data-u="${k}" x="${x - 0.8}" y="${y - 0.8}" width="1.6" height="1.6" rx=".25" fill="${col}" transform="rotate(45 ${x} ${y})"/>`;
  }).join("");
  const marks = r.events.map((e, k) => {
    if (e.k === "kill" && e.at) {
      const [x, y] = pbPos(...e.at), ally = d.players[e.v].ally, f = e.from && pbPos(...e.from);
      return (f ? `<line class="pb-shot ${ally ? "l" : "w"}" data-s="${k}" x1="${f[0]}" y1="${f[1]}" x2="${x}" y2="${y}"/>` : "")
        + `<path class="pb-x ${ally ? "ally" : "enemy"}" data-x="${k}" d="M${x - 1} ${y - 1}l2 2m0-2l-2 2"/>`;
    }
    if (e.k === "plant") { const [x, y] = pbPos(...e.at); return `<g class="pb-spike" data-x="${k}" transform="translate(${x} ${y})"><circle r="2.6"/><path d="M0-1.5L1.2 1.1H-1.2z"/></g>`; }
    return "";
  }).join("");
  const men = d.players.map((p, k) => `<g class="pb-p ${p.ally ? "ally" : "enemy"} ${p.me ? "me" : ""}" data-p="${k}"><path class="look" d="M0-3.5L1.1-2H-1.1z"/>
      <circle r="2.1" style="fill:${esc(p.agent.color)}"/>${p.agent.icon ? `<image href="${esc(p.agent.icon)}" x="-1.85" y="-1.85" width="3.7" height="3.7" clip-path="url(#pbclip)"/>` : `<text y=".7">${esc(p.agent.name.slice(0, 2))}</text>`}<title>${pbName(k)}, ${esc(p.agent.name)}</title></g>`).join("");
  $("#pb-map").innerHTML = `<svg viewBox="0 0 100 100"><defs><clipPath id="pbclip"><circle r="1.85"/></clipPath><pattern id="pbgrid" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0H0V10" fill="none" stroke="#2a3652" stroke-width=".3"/></pattern></defs>${img}<g>${util}</g><g>${marks}</g><g>${men}</g></svg>`;
  const side = r.attack === d.my_team ? t("Angriff") : t("Verteidigung"), won = r.winner === d.my_team;
  $("#pb-info").innerHTML = `<b>${t("Runde {n}", { n: r.n })}</b> <span class="${won ? "res-w" : "res-l"}">${won ? t("gewonnen") : t("verloren")}</span> <span class="faint">${side}</span>`;
  const who = (k) => (k === null || k === undefined ? "" : `<span class="${d.players[k].ally ? "a" : "e"}">${agentIcon(d.players[k].agent, "xs")}${pbName(k)}</span>`);
  $("#pb-list").innerHTML = r.events.map((e, k) => `<button data-e="${k}"><span class="num faint">${pbClock(e.t)}</span>${e.k === "kill" ? `${who(e.by)}<i>${esc(e.w)}</i>${who(e.v)}`
    : e.k === "plant" ? `${who(e.by)}<i>${e.site ? t("plantet auf {s}", { s: esc(e.site) }) : t("plantet den Spike")}</i>` : e.k === "defuse" ? `${who(e.by)}<i>${t("entschärft")}</i>` : `<i>${t("Spike explodiert")}</i>`}</button>`).join("") || `<div class="muted">${t("Keine Kills in dieser Runde.")}</div>`;
  $$("#pb-list button").forEach((b) => b.onclick = () => { PB.T = Math.max(0, r.events[+b.dataset.e].t - 0.9); pbDraw(); });
  const at = (x) => `${Math.min(100, (100 * Math.max(0, x)) / r.end)}%`;
  $("#pb-line").innerHTML = `<input type="range" min="0" max="${r.end}" step="0.05" aria-label="${t("Zeit in der Runde")}"><div class="pb-ticks">${r.events.map((e) => `<i class="${e.k} ${e.k === "kill" ? (d.players[e.v].ally ? "l" : "w") : ""}" style="left:${at(e.t)}"></i>`).join("")}</div>`;
  $("#pb-line input").oninput = (e) => { PB.T = +e.target.value; pbPlay(false); };
  pbPlay(play);
}
function pbToggle() { const r = PB.d.rounds[PB.ri]; if (!PB.play && PB.T >= r.end - 0.05) PB.T = 0; pbPlay(!PB.play); }
function pbPlay(on) {
  PB.play = on;
  const b = $("#pb-play");
  if (b) b.textContent = on ? t("Pause") : t("Abspielen");
  cancelAnimationFrame(PB.raf);
  PB.last = 0;
  if (on) PB.raf = requestAnimationFrame(pbTick);
  pbDraw();
}
function pbTick(now) {
  if (!$("#pb-map")) { PB.play = false; return; }      // Seite verlassen
  if (PB.last) PB.T += Math.min(0.1, (now - PB.last) / 1000) * PB.speed;
  PB.last = now;
  const r = PB.d.rounds[PB.ri];
  if (PB.T >= r.end) {
    if (PB.ri + 1 < PB.d.rounds.length) return pbRound(PB.ri + 1, true);
    PB.T = r.end;
    return pbPlay(false);
  }
  pbDraw();
  PB.raf = requestAnimationFrame(pbTick);
}
function pbStep(dir) {      // zum vorigen oder nächsten Ereignis, kurz davor anhalten
  const r = PB.d.rounds[PB.ri], ts = r.events.map((e) => Math.max(0, e.t - 0.9));
  const next = dir > 0 ? ts.find((x) => x > PB.T + 0.05) : ts.filter((x) => x < PB.T - 0.6).pop();
  if (next !== undefined) { PB.T = next; return pbDraw(); }
  const n = PB.ri + dir;
  if (n >= 0 && n < PB.d.rounds.length) pbRound(n, PB.play);
}
function pbDraw() {
  const box = $("#pb-map");
  if (!box) return;
  const d = PB.d, r = d.rounds[PB.ri], T = PB.T;
  $$("[data-p]", box).forEach((g) => {
    const k = +g.dataset.p, tr = r.tracks[k], dead = r.dead[k].some(([a, b]) => T >= a && (b === null || T < b));
    let i = -1;
    while (i + 1 < tr.length && tr[i + 1][0] <= T) i++;
    const a = tr[i], b = tr[i + 1], glide = b && T > b[0] - PB_GLIDE;
    if (dead || (!a && !glide)) { g.style.display = "none"; return; }
    g.style.display = "";
    const from = a || b, f = glide ? Math.min(1, (T - Math.max(b[0] - PB_GLIDE, a ? a[0] : 0)) / Math.max(0.01, b[0] - Math.max(b[0] - PB_GLIDE, a ? a[0] : 0))) : 0;
    const e = f * f * (3 - 2 * f), to = glide ? b : from;
    const [x, y] = pbPos(from[1] + (to[1] - from[1]) * e, from[2] + (to[2] - from[2]) * e);
    g.setAttribute("transform", `translate(${x.toFixed(2)} ${y.toFixed(2)})`);
    const age = glide ? 0 : T - from[0];
    g.style.opacity = !a ? f : Math.max(0.42, 1 - Math.max(0, age - 1) * 0.12);
    const view = (glide && f > 0.5 ? b : from)[3], look = $(".look", g);
    look.style.display = view === null ? "none" : "";
    if (view !== null) {
      const m = d.map, dx = Math.sin(view) * Math.sign(m.xm), dy = Math.cos(view) * Math.sign(m.ym);
      look.setAttribute("transform", `rotate(${((Math.atan2(dx, -dy) * 180) / Math.PI).toFixed(1)})`);
    }
  });
  $$("[data-u]", box).forEach((el) => { const u = r.util[+el.dataset.u]; el.style.display = PB.util && T >= u.t && T < u.t + Math.max(u.dur, 1.5) ? "" : "none"; });
  $$("[data-s]", box).forEach((el) => { const x = T - r.events[+el.dataset.s].t; el.style.opacity = x >= 0 && x < 1.6 ? 1 - x / 1.6 : 0; });
  $$("[data-x]", box).forEach((el) => { el.style.display = T >= r.events[+el.dataset.x].t ? "" : "none"; });
  const plant = r.events.find((e) => e.k === "plant"), off = r.events.find((e) => e.k === "defuse");
  $(".pb-spike", box)?.classList.toggle("off", !!off && T >= off.t);
  let cur = -1;
  r.events.forEach((e, k) => { if (e.t <= T) cur = k; });
  $$("#pb-list button").forEach((b, k) => { b.classList.toggle("on", k === cur); b.classList.toggle("later", k > cur); });
  if (cur !== PB.cur) {      // Liste mitlaufen lassen, ohne das Fenster zu scrollen
    PB.cur = cur;
    const list = $("#pb-list"), b = $$("#pb-list button")[Math.max(0, cur)];
    if (b) list.scrollTop = b.offsetTop - list.offsetTop - list.clientHeight / 2;
  }
  const spike = plant && T >= plant.t && !(off && T >= off.t) ? `, ${t("Spike noch {s} s", { s: Math.max(0, Math.ceil(plant.t + 45 - T)) })}` : "";
  $("#pb-time").textContent = `${pbClock(T)} / ${pbClock(r.end)}${spike}`;
  const inp = $("#pb-line input");
  if (inp) inp.value = T;
}
document.addEventListener("keydown", (e) => {
  if (!$("#pb-map") || !$("#modal").classList.contains("hidden") || e.target.matches("input[type=checkbox], button") && e.key === " ") return;
  if (e.key === " ") { e.preventDefault(); pbToggle(); }
  if (e.key === "ArrowRight" || e.key === "ArrowLeft") { e.preventDefault(); pbStep(e.key === "ArrowRight" ? 1 : -1); }
});

// ================================================================== Profil: Mitspieler
const deltaTxt = (v) => (v === null || v === undefined ? "" : `<span class="delta ${v >= 0 ? "pos" : "neg"} num">${t("{v} Punkte", { v: (v > 0 ? "+" : "") + v })}</span>`);
// ================================================================== Statistik: Ruhmeshalle
const TROPHY = `<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M7 3h10v2h3v3a4 4 0 0 1-4 4h-.3A5 5 0 0 1 13 14.9V18h3v3H8v-3h3v-3.1A5 5 0 0 1 8.3 12H8a4 4 0 0 1-4-4V5h3V3zm0 4H6v1a2 2 0 0 0 1 1.7V7zm10 0v2.7A2 2 0 0 0 18 8V7h-1z"/></svg>`;
const MEDAL = ["gold", "silver", "bronze"];
function fameWho(e) {
  if (e.me) return t("Du");
  const [n, tag] = (e.name || t("Mitspieler") + "#").split("#");
  return `${esc(n)}${tag ? `<span class="tag">#${esc(tag)}</span>` : ""}`;
}
async function renderFame() {
  await loadStats();
  const d = await api(`fame?queue=${encodeURIComponent(S.queue)}&scope=${S.fameScope}`);
  if (pageKey() !== "fame") return;
  const v = view();
  const head = `<div class="fame-head" data-a>
      <div>${seg("fame-seg", [["me", t("Du")], ["mates", t("Mit Mates")]], S.fameScope)}</div>
      <div class="faint">${t("Es zählen Matches, in denen ein Team mindestens 13 Runden geholt hat, auch Niederlagen und Overtime.")}${d.games ? " " + t("{n} Matches ausgewertet", { n: d.games }) : ""}${S.fameScope === "mates" && d.mates ? ", " + t("{n} Mates aus deiner Party", { n: d.mates }) : ""}</div></div>`;
  if (d.empty) {
    v.innerHTML = head + empty(t("Noch keine Einträge"), S.fameScope === "mates" ? t("Spiel ein volles Match zusammen mit Freunden in deiner Party, dann erscheinen ihre Bestwerte hier.") : t("Nach deinem ersten vollen Match landen deine besten Werte hier."));
  } else {
    v.innerHTML = head + `<div class="fame-grid ${S.fameScope === "me" ? "solo" : ""}">${d.categories.map((c) => {
      const [first, ...rest] = c.entries;
      if (!first) return `<div class="card fame-card" data-a><div class="fame-label">${esc(c.label)}</div><div class="muted">${t("Noch kein Eintrag")}</div></div>`;
      return `<div class="card fame-card" data-a>
        <div class="fame-label">${esc(c.label)}</div>
        <div class="fame-top" data-match="${esc(first.match_id)}" tabindex="0">
          <span class="fame-trophy gold">${TROPHY}</span>
          <span class="fame-val num">${esc(first.value)}</span>
          <div class="fame-meta">${agentIcon(first.agent, "sm")}<div><div class="fame-who ${first.me ? "me" : ""}">${fameWho(first)}</div>
            <div class="faint">${esc(first.map)}, ${esc(first.score)}, ${dateShort(first.start_ms)}</div></div></div>
        </div>
        ${rest.map((e, i) => `<div class="fame-row" data-match="${esc(e.match_id)}" tabindex="0"><span class="medal ${MEDAL[i + 1]}">${i + 2}</span><span class="num fame-rv">${esc(e.value)}</span><span class="fame-who ${e.me ? "me" : ""}">${fameWho(e)}</span><span class="faint fame-rd">${esc(e.map)}, ${dateShort(e.start_ms)}</span></div>`).join("")}
      </div>`;
    }).join("")}</div>`;
  }
  $$("#fame-seg button", v).forEach((b) => b.addEventListener("click", () => { S.fameScope = b.dataset.v; S.animate = true; renderFame(); }));
  $$("[data-match]", v).forEach((el) => {
    el.addEventListener("click", () => showMatch(el.dataset.match));
    el.addEventListener("keydown", (e) => { if (e.key === "Enter") showMatch(el.dataset.match); });
  });
  finishRender();
}

// Ruhmeswerte im Rückblick nach dem Match
function recapFame(f) {
  if (!f) return "";
  if (!f.counts) return `<div class="rc-fame"><div class="lbl">${t("Ruhmeshalle")}</div><div class="faint">${t("Zu kurz für die Ruhmeshalle: Ein Team muss mindestens 13 Runden geholt haben.")}</div></div>`;
  const top = f.items.filter((i) => i.rank <= 3);
  const list = (top.length ? top : f.items.slice(0, 1)).map((i) => {
    const badge = i.record ? `<span class="fame-new">${t("Neuer Rekord")}</span>` : `<span class="medal ${MEDAL[i.rank - 1] || ""}">${i.rank}</span>`;
    const note = i.record ? (i.prev_rounds ? t("wie bisher, aber in {a} statt {b} Runden", { a: f.rounds, b: i.prev_rounds }) : i.prev ? t("bisher {v}", { v: esc(i.prev) }) : t("erster Eintrag")) : t("Platz {r} von {n}", { r: i.rank, n: i.of });
    return `<li>${badge}<span>${esc(i.label)}</span><b class="num">${esc(i.value)}</b><span class="faint">${note}</span></li>`;
  }).join("");
  return `<div class="rc-fame"><div class="lbl">${t("Ruhmeshalle")}${top.length ? "" : `, ${t("bester Wert")}`}</div><ul>${list}</ul>
    <button class="link-btn" id="rc-fame-go">${t("Zur Ruhmeshalle")}</button></div>`;
}

async function renderMates() {
  await loadStats();
  const d = await api(`teammates?queue=${encodeURIComponent(S.queue)}&limit=${Math.max(S.limit, 100)}`);
  const v = view();
  if (d.empty) { v.innerHTML = empty(t("Noch keine Matches"), t("Spiel ein paar Runden mit Freunden, dann erscheinen sie hier.")); return finishRender(); }
  const o = d.overall;
  const cards = d.party.map((m, idx) => {
    const [n, tag] = (m.name || t("Unbekannt") + "#").split("#");
    const wrCol = m.wr_with >= o.wr + 3 ? "var(--better)" : m.wr_with <= o.wr - 3 ? "var(--worse)" : "var(--text-muted)";
    const mo = { label: t("Dein Ø") };
    return `<div class="mate" style="--mc:${PARTY_COLORS[(idx % 4) + 1]}" data-a>
      <div class="mate-head">${agentIcon(m.fav_agent)}<div><div class="pname">${esc(n)}<span class="tag">#${esc(tag || "")}</span></div>
        <div class="sub">${m.fav_agent ? t("Spielt meist {agent}", { agent: esc(m.fav_agent.name) }) + ", " : ""}${t("zuletzt {when}", { when: timeAgo(m.last) })}</div></div>
        <div class="mate-games"><b class="num">${num(m.party_games)}</b><span>${t("Spiele zusammen")}</span></div></div>
      <div class="mate-wr"><div><span class="num big">${num(m.wr_with, 0, "%")}</span> ${t("Winrate zusammen")}, ${deltaTxt(m.wr_delta)} ${t("zu deinem Schnitt")}</div>
        <div class="wrbar"><div class="track"><div class="fill grow" style="width:${m.wr_with}%;background:${wrCol}"></div><div class="mid"></div></div></div></div>
      <table class="data mini"><thead><tr><th></th><th class="r">K/D</th><th class="r">ACS</th><th class="r">ADR</th><th class="r">HS%</th></tr></thead><tbody>
        <tr><td class="muted">${t("Du mit {name}", { name: esc(n) })}</td><td class="r num">${cv(m.my_stats.kd, o.kd, fmt(m.my_stats.kd, 2), { ...mo, scale: 0.2, digits: 2 })}</td><td class="r num">${cv(m.my_stats.acs, o.acs, m.my_stats.acs, { ...mo, scale: 0.15, digits: 0 })}</td><td class="r num">${cv(m.my_stats.adr, o.adr, fmt(m.my_stats.adr, 0), { ...mo, scale: 0.15, digits: 0 })}</td><td class="r num">${cv(m.my_stats.hs_pct, o.hs_pct, pct(m.my_stats.hs_pct), { ...mo, abs: true, scale: 5 })}</td></tr>
        <tr><td class="muted">${esc(n)}</td><td class="r num"><span class="cv">${fmt(m.their_stats.kd, 2)}</span></td><td class="r num"><span class="cv">${m.their_stats.acs}</span></td><td class="r num"><span class="cv">${fmt(m.their_stats.adr, 0)}</span></td><td class="r num"><span class="cv">${pct(m.their_stats.hs_pct)}</span></td></tr>
      </tbody></table>
      ${m.best_map ? `<div class="sub" style="margin-top:10px">${t("Beste gemeinsame Map:")} <b style="color:var(--text-primary)">${esc(m.best_map.name)}</b>, ${t("{wr}% Siege in {n} Spielen", { wr: m.best_map.wr, n: m.best_map.n })}</div>` : ""}
    </div>`;
  }).join("");
  const freq = d.frequent.map((m) => {
    const [n, tag] = (m.name || "#").split("#");
    const fo = { abs: true, scale: 20, label: t("Dein Ø"), digits: 0 };
    return `<tr><td><div class="agent">${agentIcon(m.fav_agent, "sm")}<span class="pname">${esc(n)}<span class="tag">#${esc(tag || "")}</span></span></div></td>
      <td class="r num">${m.together + m.enemy_games}</td><td class="r num">${m.together || "–"}</td><td class="r num">${m.wr_with !== null ? cv(m.wr_with, o.wr, m.wr_with + "%", fo) : "–"}</td>
      <td class="r num">${m.enemy_games || "–"}</td><td class="r num">${m.wr_vs !== null ? cv(m.wr_vs, o.wr, m.wr_vs + "%", fo) : "–"}</td><td class="r faint">${timeAgo(m.last)}</td></tr>`;
  }).join("");
  v.innerHTML = `
    <div class="stat-line" data-a><span>${t("Ausgewertet")} <b>${t("{n} Matches", { n: d.matches })}</b></span><span>${t("Winrate gesamt")} <b>${o.wr}%</b></span>${d.solo ? `<span>${t("Allein gespielt")} <b>${cv(d.solo.wr, o.wr, d.solo.wr + "%", { abs: true, scale: 15, label: t("Dein Ø"), digits: 0 })}</b> ${t("in {n} Spielen", { n: d.solo.n })}</span>` : ""}<span>${t("Feste Mitspieler")} <b>${d.party.length}</b></span></div>
    <div class="section-title" data-a>${t("Mit wem du am meisten spielst")}<span class="hint">${t("deine Werte gegen deinen Schnitt")}</span></div>
    ${cards ? `<div class="mates">${cards}</div>` : `<div class="card muted" data-a>${t("Noch keine Matches mit Party gefunden.")}</div>`}
    <div class="section-title" data-a>${t("Häufig getroffen")}<span class="hint">${t("nur Spieler, die ValoScope live ohne Streamer-Modus gesehen hat")}</span></div>
    <div class="card" data-a>${freq ? `<table class="data"><thead><tr><th>${t("Spieler")}</th><th class="r">${t("Begegnungen")}</th><th class="r">${t("Im Team")}</th><th class="r">${t("Winrate zusammen")}</th><th class="r">${t("Als Gegner")}</th><th class="r">${t("Deine Winrate gegen")}</th><th class="r">${t("Zuletzt")}</th></tr></thead><tbody>${freq}</tbody></table>` : `<div class="muted">${t("Noch niemand mehrfach getroffen. Die Liste wächst, je länger ValoScope beim Spielen läuft.")}</div>`}</div>`;
  finishRender();
}

// ================================================================== Analyse: Tode
const CAT = { ability: "Fähigkeit", spike: "Spike", melee: "Nahkampf", other: "Sonstiges" };
function hitFigure(z, color, title) {
  const a = (v) => (0.15 + 0.85 * Math.min(1, (v || 0) / 70)).toFixed(2);
  const lab = (v) => (v === null || v === undefined ? "–" : fmt(v, 1) + "%");
  return `<div class="hitfig"><svg viewBox="0 0 150 230" width="150" height="230" role="img" aria-label="${esc(title)}">
      <circle cx="75" cy="30" r="22" fill="${color}" fill-opacity="${a(z.headshots)}" data-tip="${t("Kopf")}: ${lab(z.headshots)}"/>
      <path d="M45 60h60l8 22-6 68H43l-6-68z" fill="${color}" fill-opacity="${a(z.bodyshots)}" data-tip="${t("Körper")}: ${lab(z.bodyshots)}"/>
      <path d="M37 64l-16 60 10 4 14-48zM113 64l16 60-10 4-14-48z" fill="${color}" fill-opacity="${a(z.bodyshots)}"/>
      <path d="M45 154h28l-3 72H50zM77 154h28l-5 72H80z" fill="${color}" fill-opacity="${a(z.legshots)}" data-tip="${t("Beine")}: ${lab(z.legshots)}"/>
    </svg>
    <div class="hitlabels">
      <div style="top:18px"><b class="num">${num(z.headshots, 1, "%")}</b><span>${t("Kopf")}</span></div>
      <div style="top:92px"><b class="num">${num(z.bodyshots, 1, "%")}</b><span>${t("Körper")}</span></div>
      <div style="top:178px"><b class="num">${num(z.legshots, 1, "%")}</b><span>${t("Beine")}</span></div>
    </div><div class="hitcap">${esc(title)}</div></div>`;
}
function groupedBars(labels, a, b, names, colors) {
  const sa = a.reduce((x, y) => x + y, 0) || 1, sb = b.reduce((x, y) => x + y, 0) || 1;
  const pa = a.map((v) => (100 * v) / sa), pb = b.map((v) => (100 * v) / sb);
  const W = 720, H = 230, pl = 36, pb_ = 28, pt = 10, max = Math.max(10, ...pa, ...pb) * 1.1;
  const gw = (W - pl) / labels.length, bw = Math.min(28, gw / 3);
  const y = (v) => pt + (1 - v / max) * (H - pt - pb_);
  let g = "";
  for (let k = 0; k <= max; k += max > 40 ? 20 : 10) g += `<line class="gridline" x1="${pl}" x2="${W}" y1="${y(k)}" y2="${y(k)}"/><text x="${pl - 6}" y="${y(k) + 4}" text-anchor="end">${k}%</text>`;
  let bars = "";
  labels.forEach((l, i) => {
    const cx = pl + gw * i + gw / 2;
    [[pa, a, 0], [pb, b, 1]].forEach(([p, raw, k]) => {
      bars += `<rect class="grow-y" x="${cx + (k === 0 ? -bw - 2 : 2)}" y="${y(p[i])}" width="${bw}" height="${Math.max(0, H - pb_ - y(p[i]))}" fill="${colors[k]}" rx="3"
        data-tip="<b>${esc(l)}</b><br>${esc(names[k])}: ${fmt(p[i], 1)}% (${raw[i]})"/>`;
    });
    g += `<text x="${cx}" y="${H - 8}" text-anchor="middle">${esc(l)}</text>`;
  });
  return `<svg viewBox="0 0 ${W} ${H}" class="chart"><g class="axis">${g}</g>${bars}</svg>`;
}
function deathMap(m, mode) {
  if (!m || m.xm === null || m.xm === undefined) return `<div class="muted">${t("Für diese Map fehlen die Koordinaten-Daten.")}</div>`;
  const pos = (p) => [(p[1] * m.xm + m.xa) * 100, (p[0] * m.ym + m.ya) * 100];
  const dots = (pts, cls, label) => pts.map((p, i) => { const [x, y] = pos(p); return `<circle class="${cls} ${p[2] ? "hs" : ""} ${p[3] ? "push" : ""}" style="--i:${Math.min(i, 60)}" cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r="${p[2] ? 0.95 : 0.8}" data-tip="${label}${p[2] ? ", " + t("mit Kopftreffer") : ""}${p[3] ? ", " + t("Vorstoß als Verteidiger") : ""}"/>`; }).join("");
  const img = m.minimap ? `<image href="${esc(m.minimap)}" x="0" y="0" width="100" height="100" opacity=".55"/>` : `<rect width="100" height="100" fill="url(#grid)"/>`;
  return `<svg viewBox="0 0 100 100" class="dmap"><defs><pattern id="grid" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0H0V10" fill="none" stroke="#2a3652" stroke-width=".3"/></pattern></defs>
    ${img}${mode !== "kills" ? dots(m.deaths, "d-death", t("Tod")) : ""}${mode !== "deaths" ? dots(m.kills, "d-kill", t("Kill")) : ""}</svg>`;
}
function eventText(e) {
  const who = e.name ? `<b>${esc(e.name.split("#")[0])}</b> (${esc(e.agent.name)})` : `<b>${esc(e.agent.name)}</b>`;
  const tags = [];
  if (e.dtype === "Weapon" && e.hs > 0) tags.push(e.bs === 0 && e.ls === 0 ? t("One-Tap") : t("{n}× Kopf", { n: e.hs }));
  if (e.dist !== null && e.dist !== undefined) tags.push(`${fmt(e.dist, 0)} m`);
  if (e.first) tags.push(e.kind === "death" ? t("erster Tod der Runde") : t("erster Kill der Runde"));
  if (e.traded) tags.push(t("getradet"));
  return (e.kind === "death" ? t("Gestorben durch {who}", { who }) : t("Kill an {who}", { who })) + `, ${esc(e.weapon)}, ${fmt(e.t, 0)} s` + (tags.length ? `<br><span class="faint">${tags.join(", ")}</span>` : "");
}
function roundTimeline(d) {
  const tl = d.timeline;
  const maxT = Math.max(100, ...tl.flatMap((r) => r.events.map((e) => e.t))) + 5;
  const ticks = [0, 20, 40, 60, 80, 100].filter((k) => k < maxT);
  const rows = tl.map((r) => {
    const death = r.events.find((e) => e.kind === "death");
    const kills = r.events.filter((e) => e.kind === "kill");
    const marks = r.events.map((e) => {
      const x = (100 * e.t) / maxT;
      return e.kind === "kill"
        ? `<span class="tl-kill ${e.hs ? "hs" : ""}" style="left:${x}%" data-tip="${esc(eventText(e))}"></span>`
        : `<span class="tl-death ${e.hs ? "hs" : ""}" style="left:${x}%" data-tip="${esc(eventText(e))}">✕</span>`;
    }).join("");
    const summary = [
      kills.length ? `<span class="res-w">${kills.length === 1 ? t("1 Kill") : t("{n} Kills", { n: kills.length })}</span>` : "",
      death ? `<span class="res-l">${esc(death.weapon)}${death.dtype === "Weapon" && death.hs ? (death.bs === 0 && death.ls === 0 ? ", " + t("One-Tap") : ", " + t("Kopf")) : ""}${death.dist ? `, ${fmt(death.dist, 0)} m` : ""}</span>` : `<span class="faint">${t("überlebt")}</span>`,
    ].filter(Boolean).join(" · ");
    return `<div class="tl-row link ${r.n === 13 ? "half" : ""}" data-round="${r.n}" title="${t("Runde abspielen")}">
      <span class="tl-n num">${r.n}</span><span class="tl-side" title="${r.side === "attack" ? t("Angriff") : t("Verteidigung")}">${r.side === "attack" ? t("ATK") : t("DEF")}</span>
      <span class="tl-res ${r.win ? "w" : "l"}" title="${esc(r.how)}">${r.win ? t("S") : t("N")}</span>
      <div class="tl-track"><div class="tl-life" style="width:${death ? (100 * death.t) / maxT : 100}%"></div>${marks}</div>
      <span class="tl-sum">${summary}</span></div>`;
  }).join("");
  const m = d.match || {};
  return `<div class="card" style="margin-bottom:16px" data-a>${cardHead(t("Runde für Runde"), `${esc(m.map || "")} ${esc(m.score || "")}, ${esc(m.agent || "")}, ${esc(m.kda || "")}`,
    `<span class="legend"><span><i style="background:var(--ally)"></i>${t("Kill")}</span><span><i style="background:var(--enemy)"></i>${t("Tod")}</span><span><i class="ring"></i>${t("Kopftreffer")}</span></span>`)}
    <div class="tl-head"><span></span><span></span><span></span><div class="tl-axis">${ticks.map((k) => `<span style="left:${(100 * k) / maxT}%">${k} s</span>`).join("")}</div><span></span></div>
    <div class="tl">${rows}</div></div>`;
}
async function renderDeaths() {
  const key = pageKey();
  await loadStats();
  const one = S.deathMatch;      // Seite eines Matches: Filter oben gelten nicht
  const d = await api(`deaths?queue=${one ? "all" : encodeURIComponent(S.queue)}&limit=${one ? 500 : S.limit}&side=${S.side}&match=${encodeURIComponent(one)}`);
  if (pageKey() !== key || S.deathMatch !== one) return;
  const v = view();
  const picker = `<div class="match-pick" data-a>${sideSeg()}</div>`;
  if (d.empty) { v.innerHTML = picker + empty(t("Noch keine Tode ausgewertet"), t("Spiel ein paar Matches mit laufendem ValoScope oder lade ältere Matches.")); bindDeaths(v); return finishRender(); }
  const maxCause = Math.max(...d.causes.map((c) => c.n));
  const causes = d.causes.map((c) => `<div class="hbar"><span class="hb-name">${esc(c.name)}${c.cat !== "weapon" ? ` <span class="chip">${t(CAT[c.cat] || "Sonstiges")}</span>` : ""}</span>
      <div class="hb-track"><div class="grow" style="width:${(100 * c.n) / maxCause}%;background:var(--enemy)"></div></div>
      <span class="hb-val num">${c.n}<small>${fmt(c.pct, 0)}%</small></span><span class="hb-hs num">${c.hs_pct !== null ? t("{p}% mit Kopftreffer", { p: fmt(c.hs_pct, 0) }) : ""}</span></div>`).join("");
  const agents = d.agents.map((a) => { const tot = a.deaths + a.kills || 1; return `<div class="duel">${agentIcon(a.agent, "sm")}<span>${esc(a.agent.name)}</span>
      <div class="duel-bar" data-tip="${t("Du tötest {k}×, stirbst {d}×", { k: a.kills, d: a.deaths })}"><div class="k grow" style="width:${(100 * a.kills) / tot}%"></div><div class="d" style="flex:1"></div></div>
      <span class="num duel-val"><span class="res-w">${a.kills}</span> : <span class="res-l">${a.deaths}</span></span></div>`; }).join("");
  const nem = d.nemesis.map((n) => { const [nm, tag] = n.name.split("#"); return `<tr><td><span class="pname">${esc(nm)}<span class="tag">#${esc(tag || "")}</span></span></td><td class="r num res-l">${n.deaths}</td><td class="r num res-w">${n.kills}</td></tr>`; }).join("");
  const sd = d.sides;
  S.deathMap = d.timeline ? d.maps[0]?.id : d.maps.find((m) => m.id === S.deathMap) ? S.deathMap : d.maps[0]?.id;
  const names = [t("Deine Tode"), t("Deine Kills")], cols = ["var(--enemy)", "var(--ally)"];
  const chart = S.deathChart === "dist" ? groupedBars(d.dist_labels, d.dist_deaths, d.dist_kills, names, cols) : groupedBars(d.time_labels, d.time_deaths, d.time_kills, names, cols);
  const sideName = { attack: t("Angriff"), defense: t("Verteidigung") };
  v.innerHTML = picker + `
    <div class="kpis">
      ${kpi(d.timeline ? t("Tode in diesem Match") : t("Tode ausgewertet"), num(d.deaths), d.timeline ? t("{k} eigene Kills", { k: d.kills }) : t("aus {m} Matches, {k} eigene Kills", { m: d.matches, k: d.kills }))}
      ${kpi(t("Tode mit Kopftreffer"), num(d.hs_death_pct, 0, "%"), t("Gegner traf mindestens einmal den Kopf"), `${t("Deine Kills:")} ${cv(d.my_hs_kill_pct, d.hs_death_pct, pct(d.my_hs_kill_pct), { abs: true, scale: 10, label: t("Deine Tode") })}`)}
      ${kpi(t("One-Tap-Tode"), num(d.one_tap_pct, 0, "%"), t("nur ein Kopftreffer, sonst nichts"), `${t("Deine One-Taps:")} ${cv(d.my_one_tap_pct, d.one_tap_pct, pct(d.my_one_tap_pct), { abs: true, scale: 8, label: t("Deine Tode") })}`)}
      ${kpi(t("Getradet"), num(d.traded_pct, 0, "%"), t("Mitspieler rächt dich binnen 5 s"))}
    </div>
    <div class="stat-line" data-a>${d.pushes.known && S.side !== "attack" ? `<span data-tip="${t("Als Verteidiger vor dem Plant in der Hälfte der Angreifer. Auf der Karte weiß umrandet.")}">${t("Vorstöße als Verteidiger")} <b class="res-w">${d.pushes.kills}</b> : <b class="res-l">${d.pushes.deaths}</b></span>` : ""}<span>${t("Erster Tod der Runde")} <b>${pct(d.first_death_pct)}</b></span><span>${t("Ø Todeszeitpunkt")} <b>${d.avg_death_time !== null ? fmt(d.avg_death_time, 0) + " s" : "–"}</b></span><span>${t("Ø Distanz beim Tod")} <b>${d.avg_death_dist !== null ? fmt(d.avg_death_dist, 0) + " m" : "–"}</b>${d.avg_kill_dist ? ", " + t("bei deinen Kills {n} m", { n: fmt(d.avg_kill_dist, 0) }) : ""}</span><span>${t("Durch Fähigkeiten")} <b>${pct(d.ability_death_pct)}</b></span></div>
    ${d.timeline ? roundTimeline(d) : ""}
    <div class="grid deaths-top">
      <div class="card" data-a>${cardHead(t("Trefferbild"), t("Anteil der Treffer nach Körperzone"))}
        <div class="hitfigs">${hitFigure(d.hits_received, "var(--enemy)", t("So treffen dich Gegner"))}${hitFigure(d.hits_dealt, "var(--ally)", t("So triffst du"))}</div>
        <div class="faint" style="font-size:13px;margin-top:10px">${d.hits_dealt.headshots >= d.hits_received.headshots ? t("Du triffst {n} Prozentpunkte öfter den Kopf als deine Gegner.", { n: fmt(d.hits_dealt.headshots - d.hits_received.headshots, 1) }) : t("Deine Gegner treffen {n} Prozentpunkte öfter den Kopf als du.", { n: fmt(d.hits_received.headshots - d.hits_dealt.headshots, 1) })}</div></div>
      <div class="card" data-a>${cardHead(t("Womit du stirbst"))}<div class="hbars">${causes}</div></div>
    </div>
    <div class="grid g2 mt">
      <div class="card" data-a>${cardHead(S.deathChart === "dist" ? t("Distanz beim Duell") : t("Zeitpunkt in der Runde"), "", seg("dc-seg", [["dist", t("Distanz")], ["time", t("Zeitpunkt")]], S.deathChart))}
        <div class="legend" style="margin-bottom:6px"><span><i style="background:var(--enemy)"></i>${names[0]}</span><span><i style="background:var(--ally)"></i>${names[1]}</span></div>${chart}</div>
      <div class="card" data-a>${cardHead(t("Angriff und Verteidigung"))}
        <div class="sides">${["attack", "defense"].filter((s) => !S.side || s === S.side).map((s) => `<div class="sidebox"><div class="label">${sideName[s]}</div><div class="value num">${S.side ? fmt(sd[s].kd, 2) : cv(sd[s].kd, (sd.attack.kd + sd.defense.kd) / 2, fmt(sd[s].kd, 2), { scale: 0.15, label: t("Ø beider Seiten"), digits: 2 })}</div><div class="sub">${t("K/D, {k} Kills, {d} Tode", { k: sd[s].kills, d: sd[s].deaths })}</div></div>`).join("")}</div>
        <div class="card-head" style="margin-top:20px"><h3>${t("Gegen welche Agenten")}</h3><span class="hint">${t("deine Kills : deine Tode")}</span></div><div class="duels">${agents}</div></div>
    </div>
    <div class="grid g3 mt">
      <div class="card" data-a>${cardHead(t("Todes-Karte"), "", `<label class="select"><span>${t("Map")}</span><select id="dm-map">${d.maps.map((m) => `<option value="${esc(m.id)}" ${m.id === S.deathMap ? "selected" : ""}>${esc(m.name)} (${m.deaths.length})</option>`).join("")}</select></label>` + seg("dm-seg", [["deaths", t("Tode")], ["kills", t("Kills")], ["both", t("Beides")]], S.deathMode))}
        <div id="dm-wrap"></div>
        <div class="foot"><span class="legend"><span><i style="background:var(--enemy)"></i>${t("Tod")}</span><span><i style="background:var(--ally)"></i>${t("Kill")}</span><span><i class="ring"></i>${t("Kopftreffer")}</span>${d.pushes.known && S.side !== "attack" ? `<span><i class="ring push"></i>${t("Vorstoß als Verteidiger")}</span>` : ""}</span><span>${t("Tode: wo du gestorben bist. Kills: wo du beim Schuss standest.")}</span></div></div>
      <div class="card" data-a>${cardHead(t("Erzfeinde"), t("nur ohne Streamer-Modus"))}${nem ? `<table class="data"><thead><tr><th>${t("Spieler")}</th><th class="r">${t("Tötet dich")}</th><th class="r">${t("Du tötest")}</th></tr></thead><tbody>${nem}</tbody></table>` : `<div class="muted">${t("Noch niemand hat dich mehrfach erwischt, den ValoScope ohne Streamer-Modus gesehen hat.")}</div>`}</div>
    </div>`;
  const drawMap = () => { $("#dm-wrap").innerHTML = deathMap(d.maps.find((m) => m.id === S.deathMap), S.deathMode); bindTips($("#dm-wrap")); };
  drawMap();
  $("#dm-map", v).addEventListener("change", (e) => { S.deathMap = e.target.value; drawMap(); });
  $$("#dm-seg button", v).forEach((b) => b.addEventListener("click", () => { S.deathMode = b.dataset.v; $$("#dm-seg button", v).forEach((x) => x.classList.toggle("active", x === b)); drawMap(); }));
  $$("#dc-seg button", v).forEach((b) => b.addEventListener("click", () => { S.deathChart = b.dataset.v; S.animate = false; renderDeaths(); }));
  bindDeaths(v);
  finishRender();
}
function bindDeaths(v) {
  bindSide(v, renderDeaths);
  $$(".tl-row[data-round]", v).forEach((el) => el.addEventListener("click", () => showPlayback(S.deathMatch, +el.dataset.round)));
}


// ================================================================== Analyse: Utility (Replays)
const UCAT_COLOR = { smoke: "#b9c4e0", flash: "var(--signal)", recon: "var(--ally)", damage: "var(--enemy)", trap: "#b48cff",
  heal: "var(--better)", ult: "#ff9a5c" };
const ucolor = (cat) => UCAT_COLOR[cat] || "#8592b0";
const UCAT_ORDER = ["smoke", "wall", "flash", "recon", "damage", "slow", "trap", "heal", "move", "ult", "other"];
const VERDICT = {
  between: ["zwischen den Teams", "var(--better)"], own: ["zu nah am eigenen Team", "var(--worse)"],
  deep: ["tief beim Gegner", "var(--signal)"], nocontact: ["kein Gefecht", "#6b7794"],
};
function utilTip(it, d) {
  const who = d && d.people[it.owner] ? (d.people[it.owner].me ? t("Du") : esc(d.people[it.owner].name || d.people[it.owner].agent.name)) : "";
  const lines = [`<b>${esc(it.name)}</b>${who ? ", " + who : ""}`, t("Runde {n}, {s} s", { n: it.round + 1, s: fmt(it.rt, 0) }) + ` · ${it.side === "attack" ? t("Angriff") : t("Verteidigung")}`];
  if (it.cat === "smoke") {
    lines.push(t("Standzeit {s} s", { s: fmt(it.dur, 0) }) + (it.verdict ? `, ${t(VERDICT[it.verdict][0])}` : ""));
    if (it.won || it.lost) lines.push(t("Duelle in der Nähe: {w} gewonnen, {l} verloren", { w: it.won, l: it.lost }));
    if (it.thru_death) lines.push(t("{n}× wurde ein Mitspieler durch diesen Smoke getötet", { n: it.thru_death }));
    if (it.edge === "flush") lines.push(`<span class='res-w'>${t("schließt bündig mit dem Durchgang ab")}</span>`);
    if (it.edge === "bulge") lines.push(`<span class='res-l'>${t("ragt auf deiner Seite heraus, besser rund {m} m weiter zum Gegner", { m: fmt(it.shift / 100, 1) })}</span>`);
    if (it.blocked) lines.push(t("{n} Sichtlinien blockiert", { n: it.blocked }));
  } else if (it.conv !== undefined) {
    lines.push(it.conv ? t("Danach {n} Kill(s) deines Teams in der Nähe", { n: it.conv }) : t("Kein Kill deines Teams danach"));
  }
  if (it.gone) lines.push(`<span class='res-l'>${t("{s} s nach dem Verschwinden wurde hier gekämpft", { s: fmt(it.gone, 0) })}</span>`);
  if (it.hit) lines.push(`<span class='res-w'>${t("hat ausgelöst oder wurde zerstört")}</span>`);
  if (it.post_plant) lines.push(t("nach dem Plant"));
  if (it.buy) lines.push(t("in der Kaufphase gesetzt"));
  if (it.cast) lines.push(`<span class='tip-hint'>${t("Position = Ort des Einsatzes, nicht wo die Fähigkeit wirkt")}</span>`);
  return lines.join("<br>");
}
function utilMap(m, items, kills, d) {
  if (!m || m.xm === null || m.xm === undefined) return `<div class="muted">${t("Für diese Map fehlen die Koordinaten-Daten.")}</div>`;
  const pos = (x, y) => [(y * m.xm + m.xa) * 100, (x * m.ym + m.ya) * 100];
  const scale = Math.abs(m.xm) * 100;
  const img = m.minimap ? `<image href="${esc(m.minimap)}" x="0" y="0" width="100" height="100" opacity=".55"/>` : `<rect width="100" height="100" fill="url(#ugrid)"/>`;
  const order = (a, b) => (a.cat === "smoke") - (b.cat === "smoke");
  const shapes = [...items].sort(order).reverse().map((it, i) => {
    const [x, y] = pos(it.x, it.y);
    if (it.cat === "smoke") {
      const col = it.mine && it.verdict ? VERDICT[it.verdict][1] : it.ally ? "#b9c4e0" : "var(--enemy)";
      const rad = ((it.radius || 420) * scale).toFixed(2);
      const circle = `<circle class="u-smoke ${it.mine ? "mine" : ""}" style="--i:${Math.min(i, 50)};--c:${col}" cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r="${rad}" data-tip="${esc(utilTip(it, d))}"/>`;
      if (!it.mine || !it.fix) return circle;
      const [fx, fy] = pos(it.fix[0], it.fix[1]);      // bessere Lage: bei einer einzelnen Runde immer, sonst beim Hovern
      return `<g class="u-fix ${d && S.utilRound ? "on" : ""}">${circle}<g class="ghost"><circle cx="${fx.toFixed(2)}" cy="${fy.toFixed(2)}" r="${rad}"/><line x1="${x.toFixed(2)}" y1="${y.toFixed(2)}" x2="${fx.toFixed(2)}" y2="${fy.toFixed(2)}"/></g></g>`;
    }
    if (it.x2 !== undefined && it.x1 !== undefined) {   // Stolperdraht: Linie zwischen beiden Ankern
      const [ax, ay] = pos(it.x1, it.y1), [bx, by] = pos(it.x2, it.y2);
      return `<g class="u-wire ${it.mine ? "mine" : ""} ${it.ally ? "" : "enemy"}" style="--i:${Math.min(i, 50)};--c:${ucolor(it.cat)}" data-tip="${esc(utilTip(it, d))}">
        <line x1="${ax.toFixed(2)}" y1="${ay.toFixed(2)}" x2="${bx.toFixed(2)}" y2="${by.toFixed(2)}" class="hit"/>
        <line x1="${ax.toFixed(2)}" y1="${ay.toFixed(2)}" x2="${bx.toFixed(2)}" y2="${by.toFixed(2)}"/>
        <circle cx="${ax.toFixed(2)}" cy="${ay.toFixed(2)}" r=".55"/><circle cx="${bx.toFixed(2)}" cy="${by.toFixed(2)}" r=".55"/></g>`;
    }
    const r = it.mine ? 1.05 : 0.8;
    return `<rect class="u-dot ${it.mine ? "mine" : ""} ${it.ally ? "" : "enemy"}" style="--i:${Math.min(i, 50)}" x="${(x - r).toFixed(2)}" y="${(y - r).toFixed(2)}" width="${2 * r}" height="${2 * r}" rx="${it.cat === "recon" ? r : 0.25}" fill="${ucolor(it.cat)}" transform="rotate(45 ${x.toFixed(2)} ${y.toFixed(2)})" data-tip="${esc(utilTip(it, d))}"/>`;
  }).join("");
  const kmarks = (kills || []).map((k) => {
    const [x, y] = pos(k.v[0], k.v[1]);
    const vic = d.people[k.victim] || {}, kil = d.people[k.killer] || {};
    const tip = `${k.ally_died ? t("Mitspieler gestorben") : t("Gegner gestorben")}: <b>${esc(vic.me ? t("Du") : vic.agent?.name || "")}</b><br>${t("durch {a}", { a: esc(kil.me ? t("Du") : kil.agent?.name || "") })}, ${t("Runde {n}, {s} s", { n: k.round + 1, s: fmt(k.rt, 0) })}`;
    const line = k.k ? (() => { const [kx, ky] = pos(k.k[0], k.k[1]); return `<line class="u-shot ${k.ally_died ? "l" : "w"}" x1="${kx.toFixed(2)}" y1="${ky.toFixed(2)}" x2="${x.toFixed(2)}" y2="${y.toFixed(2)}"/>`; })() : "";
    return line + (k.ally_died
      ? `<path class="u-kill l" d="M${x - 0.9} ${y - 0.9}L${x + 0.9} ${y + 0.9}M${x + 0.9} ${y - 0.9}L${x - 0.9} ${y + 0.9}" data-tip="${esc(tip)}"/>`
      : `<circle class="u-kill w" cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r=".75" data-tip="${esc(tip)}"/>`);
  }).join("");
  return `<svg viewBox="0 0 100 100" class="dmap umap"><defs><pattern id="ugrid" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0H0V10" fill="none" stroke="#2a3652" stroke-width=".3"/></pattern></defs>${img}<g>${shapes}</g><g>${kmarks}</g></svg>`;
}
function utilLegend(withKills, hasSmokes = true) {
  const v = !hasSmokes ? "" : Object.entries(VERDICT).map(([k, [l, c]]) => `<span><i class="ring-c" style="border-color:${c}"></i>${t(l)}</span>`).join("");
  const c = "";  // Farben der Fähigkeiten stehen an den Filter-Chips über der Karte
  const k = withKills ? `<span><i style="background:var(--ally)"></i>${t("Gegner gestorben")}</span><span><i class="x"></i>${t("Mitspieler gestorben")}</span>` : "";
  const mate = `<span><i class="ring-c dash"></i>${t("Smoke eines Mitspielers")}</span>`;
  return `<span class="legend u-leg">${v}${withKills && hasSmokes ? mate : ""}${c}${k}</span>`;
}
function utilRoundStrip(d) {
  const mine = d.items.filter((i) => i.mine);
  const maxT = Math.max(100, ...mine.map((i) => i.rt + (i.cat === "smoke" ? i.dur : 0))) + 5;
  const ticks = [0, 20, 40, 60, 80, 100].filter((k) => k < maxT);
  const rows = d.rounds.map((r) => {
    const its = mine.filter((i) => i.round === r.n - 1);
    const fk = d.first_kill_rt[r.n - 1];
    const marks = its.map((i) => {
      const x = (100 * Math.max(0, i.rt)) / maxT;
      if (i.cat === "smoke") return `<span class="ut-smoke" style="left:${x}%;width:${(100 * i.dur) / maxT}%;--c:${i.verdict ? VERDICT[i.verdict][1] : "#b9c4e0"}" data-tip="${esc(utilTip(i, d))}"></span>`;
      return `<span class="ut-dot" style="left:${x}%;background:${ucolor(i.cat)}" data-tip="${esc(utilTip(i, d))}"></span>`;
    }).join("");
    const fkm = fk !== undefined ? `<span class="ut-fk" style="left:${(100 * fk) / maxT}%" data-tip="${t("Erster Kill der Runde nach {s} s", { s: fmt(fk, 0) })}"></span>` : "";
    return `<div class="tl-row ${r.n === S.utilRound ? "sel" : ""}" data-round="${r.n}">
      <span class="tl-n num">${r.n}</span><span class="tl-side">${r.side === "attack" ? t("ATK") : t("DEF")}</span>
      <span class="tl-res ${r.win ? "w" : "l"}">${r.win ? t("S") : t("N")}</span>
      <div class="tl-track">${fkm}${marks}</div><span class="tl-sum">${its.length ? t("{n} eingesetzt", { n: its.length }) : `<span class="faint">${t("nichts eingesetzt")}</span>`}</span></div>`;
  }).join("");
  return `<div class="tl-head"><span></span><span></span><span></span><div class="tl-axis">${ticks.map((k) => `<span style="left:${(100 * k) / maxT}%">${k} s</span>`).join("")}</div><span></span></div><div class="tl ut">${rows}</div>`;
}
function utilEmpty(d) {
  const how = t("Lade nach einem Match in Valorant unter Karriere → Match das Replay herunter. ValoScope liest den Replay-Ordner automatisch und wertet jede Datei einmal aus (ein paar Sekunden pro Match).");
  if (S.utilMatch && d.reason !== "pending") return empty((d.options || []).some((o) => o.failed) ? t("Replay nicht lesbar") : t("Kein Replay für dieses Match"), how);
  if (d.reason === "noreplays") return empty(t("Noch keine Replays gefunden"), `${how}<div class="faint mt-s">${t("Ordner: {f}", { f: esc(d.folder || t("Standard (Valorant\\Saved\\Demos)")) })}</div>`);
  if (d.reason === "pending") return empty(t("Replays werden ausgewertet"), t("Das dauert ein paar Sekunden pro Match. Die Seite aktualisiert sich von selbst."));
  return empty(t("Keine Replays für diese Auswahl"), t("Für die gewählten Filter gibt es kein Match mit Replay. Wähle einen anderen Agenten oder Modus.") + `<div class="faint mt-s">${how}</div>`);
}
async function renderUtility() {
  const key = pageKey(), one = S.utilMatch;
  const d = await api(`utility?queue=${one ? "all" : encodeURIComponent(S.queue)}&limit=${one ? 500 : Math.max(S.limit, 100)}&agent=${encodeURIComponent(S.utilAgent || "")}&match=${encodeURIComponent(S.utilMatch || "")}&side=${S.side}`);
  if (pageKey() !== key || S.utilMatch !== one) return;
  S.utilCats = d.cat_names || {};
  const v = view();
  const progress = d.pending ? `<div class="u-progress" data-a><div class="bar"><div style="width:${(100 * (d.total - d.pending)) / Math.max(1, d.total)}%"></div></div>${t("Replays werden ausgewertet: {a} von {b}", { a: d.total - d.pending, b: d.total })}</div>` : "";
  const picker = !one && (d.agents || []).length ? `<div class="agent-pick" data-a>${d.agents.map((a) => `<button class="apick ${a.id === d.agent_id ? "active" : ""}" data-agent="${esc(a.id)}" title="${esc(a.agent.name)}: ${t("{n} Matches mit Replay", { n: a.n })}">${agentIcon(a.agent, "sm")}<span>${esc(a.agent.name)}</span><small>${a.n}</small></button>`).join("")}</div>` : "";
  const mpick = `<div class="match-pick" data-a>${sideSeg()}</div>`;
  if (d.empty || !d.summary) { v.innerHTML = progress + picker + (one ? "" : mpick) + utilEmpty(d); bindUtility(v, d); return finishRender(); }
  const s = d.summary, sm = s.smoke;
  const catRows = Object.entries(s.per_round).sort((a, b) => b[1] - a[1]);
  const maxC = Math.max(...catRows.map((c) => c[1]), 0.01);
  const cats = catRows.map(([k, val]) => `<div class="hbar"><span class="hb-name">${esc(d.cat_names[k] || k)}</span><div class="hb-track"><div class="grow" style="width:${(100 * val) / maxC}%;background:${ucolor(k)}"></div></div><span class="hb-val num">${fmt(val, 2)}<small>${t("pro Runde")}</small></span><span class="hb-hs num">${t("{n} gesamt", { n: s.by_cat[k] })}</span></div>`).join("");
  const verdictBar = sm ? (() => {
    const parts = [["between", sm.between], ["own", sm.own], ["deep", sm.deep]];
    return `<div class="vbar">${parts.map(([k, p]) => p ? `<div class="grow" style="width:${p}%;background:${VERDICT[k][1]}" data-tip="${t(VERDICT[k][0])}: ${p}%"><span>${p >= 12 ? p + "%" : ""}</span></div>` : "").join("")}</div>
      <div class="legend" style="margin-top:8px">${parts.map(([k]) => `<span><i style="background:${VERDICT[k][1]}"></i>${t(VERDICT[k][0])}</span>`).join("")}</div>
      <div class="faint" style="font-size:13px;margin-top:10px">${t("Bezogen auf Smokes mit Gegnerkontakt. {p} % deiner Smokes hatten keinen Kill in ihrer Standzeit.", { p: sm.nocontact })}</div>`;
  })() : "";
  const tips = s.tips || [];
  const kindOf = { bad: "weak", good: "strong", neutral: "info" };
  const tipCards = tips.length ? `<div class="grid g-ins">${["bad", "good", "neutral"].map((tone) => {
    const list = tips.filter((x) => x.tone === tone);
    return list.length ? insightCards(list, kindOf[tone], tone === "bad" ? t("Daran kannst du arbeiten") : tone === "good" ? t("Das klappt gut") : t("Was sonst auffällt"), "") : "";
  }).join("")}</div>` : "";
  // Karte: Match-Detail oder Übersicht je Map
  let mapCard = "", strip = "";
  if (d.detail) {
    const dt = d.detail;
    const rsel = `<div class="rpick">${[0, ...dt.rounds.map((r) => r.n)].map((n) => `<button data-r="${n}" class="${n === S.utilRound ? "active" : ""}">${n === 0 ? t("Alle") : n}</button>`).join("")}</div>`;
    mapCard = `<div class="card" data-a>${cardHead(t("Utility-Karte"), esc(dt.map.name), `<label class="switch-l"><input type="checkbox" id="u-enemy" ${S.utilEnemy ? "checked" : ""}><span>${t("Gegner-Utility")}</span></label>`)}
      ${rsel}${utilFilterChips(UCAT_ORDER.filter((c) => dt.items.some((i) => i.cat === c && i.ally)), true)}<div id="u-map-wrap"></div><div class="foot">${utilLegend(true, dt.items.some((i) => i.cat === "smoke"))}</div></div>`;
    strip = `<div class="card mt" data-a>${cardHead(t("Runde für Runde"), t("deine Utility, Balken = Standzeit der Smokes"), `<span class="legend"><span><i class="fk"></i>${t("erster Kill der Runde")}</span></span>`)}${utilRoundStrip(dt)}</div>`;
  } else if (d.overview && d.overview.maps.length) {
    const maps = d.overview.maps;
    if (!maps.some((m) => m.id === S.utilMap)) S.utilMap = maps[0].id;
    mapCard = `<div class="card" data-a>${cardHead(t("Deine Utility auf der Karte"), t("alle Matches mit Replay"), `<label class="select"><span>${t("Map")}</span><select id="u-mapsel">${maps.map((m) => `<option value="${esc(m.id)}" ${m.id === S.utilMap ? "selected" : ""}>${esc(m.name)} (${m.matches})</option>`).join("")}</select></label>`)}
      ${utilFilterChips(UCAT_ORDER.filter((c) => maps.some((m) => m.items.some((i) => i.cat === c))), false)}<div id="u-map-wrap"></div><div class="foot">${utilLegend(false, !!sm)}<span>${t("Kills und einzelne Runden siehst du, wenn du unter Matches ein Match öffnest.")}</span></div></div>`;
  }
  const imp = s.impact || {};
  const impCats = Object.keys(imp).sort((a, b) => imp[b].n - imp[a].n);
  const smokeK = sm ? [
    kpi(t("Smokes pro Runde"), num(sm.per_round, 2), t("{n} Smokes, {m}", { n: sm.n, m: esc(s.median_text) })),
    kpi(t("Zwischen den Teams"), num(sm.between, 0, "%"), t("Smokes, die Gegner und dein Team trennen")),
    kpi(t("Duelle an deinen Smokes"), sm.fight_rate === null ? "–" : num(sm.fight_rate, 0, "%"), t("{w} gewonnen, {l} verloren", { w: sm.won, l: sm.lost }), sm.fight_rate === null ? "" : cv(sm.fight_rate, 50, pct(sm.fight_rate), { abs: true, scale: 8, label: "50%" })),
  ] : [];
  const impK = impCats.map((c) => kpi(t("{c}: Wirkung", { c: esc(d.cat_names[c] || c) }), num(imp[c].rate, 0, "%"),
    t("{u} von {n} mit Kill deines Teams kurz danach, {p} pro Runde", { u: imp[c].used, n: imp[c].n, p: fmt(imp[c].per_round, 2) })));
  const sn = s.sentinel;
  if (sn && sn.def_rounds) impK.unshift(kpi(t("Fallen haben gewirkt"), num((100 * sn.effect) / sn.def_rounds, 0, "%"), t("{n} von {d} Verteidigungsrunden, solange du gelebt hast", { n: sn.effect, d: sn.def_rounds })));
  const roundsK = kpi(t("Runden ohne Utility"), num(s.rounds ? (100 * s.no_util_rounds) / s.rounds : 0, 0, "%"), t("{n} von {r} Runden", { n: s.no_util_rounds, r: s.rounds }));
  const impactCard = impCats.length ? `<div class="card${sm ? " mt" : ""}" data-a>${cardHead(t("Wirkung deiner Utility"), t("Anteil mit Kill deines Teams kurz danach in der Nähe"))}
    <div class="hbars">${impCats.map((c) => `<div class="hbar"><span class="hb-name">${esc(d.cat_names[c] || c)}</span><div class="hb-track"><div class="grow" style="width:${imp[c].rate}%;background:${ucolor(c)}"></div></div><span class="hb-val num">${imp[c].rate}%</span><span class="hb-hs num">${t("{u} von {n}", { u: imp[c].used, n: imp[c].n })}</span></div>`).join("")}</div>
    <div class="faint" style="font-size:13px;margin-top:10px">${t("Gezählt wird, solange die jeweilige Fähigkeit wirkt. Fallen zählen, solange sie stehen, höchstens 60 s.")}</div></div>` : "";
  const smokeCard = sm ? `<div class="card" data-a>${cardHead(t("Wo deine Smokes liegen"))}${verdictBar}
          <div class="stat-line tight"><span>${t("Sichtlinien blockiert")} <b>${sm.blocked}</b></span><span>${t("Kills durch Smoke")} <b class="res-w">${sm.thru_kill}</b> : <b class="res-l">${sm.thru_death}</b></span><span>${t("zu spät gesetzt")} <b>${sm.late_rounds}/${sm.smoke_rounds}</b></span><span>${t("Post-Plant")} <b>${sm.post_plant}</b></span>${sm.flush + sm.bulge ? `<span data-tip="${t("Smokes in Durchgängen, deren Rand auf deiner Seite mit den Kanten abschließt. Bei den anderen zeigt die Karte gestrichelt die bessere Lage.")}">${t("bündig im Durchgang")} <b>${sm.flush}/${sm.flush + sm.bulge}</b></span>` : ""}</div></div>` : "";
  v.innerHTML = progress + picker + mpick + `
    <div class="kpis">${[...smokeK, ...impK].slice(0, 3).concat(roundsK).join("")}</div>
    ${d.mirror_skipped ? `<div class="coach-note" data-a>${t("Spiegel-Pick: {n} Fähigkeiten konnten keinem der beiden Spieler mit deinem Agenten sicher zugeordnet werden und fehlen in der Auswertung.", { n: d.mirror_skipped })}</div>` : ""}
    ${tipCards}
    <div class="grid g-util mt">
      ${mapCard}
      <div class="col">
        ${smokeCard}${impactCard}
        <div class="card${sm || impCats.length ? " mt" : ""}" data-a>${cardHead(t("Was du einsetzt"), d.scope === "match" ? t("{r} Runden", { r: s.rounds }) : t("{m} Matches, {r} Runden", { m: s.matches, r: s.rounds }))}<div class="hbars">${cats || `<div class="muted">${t("Keine Utility erkannt.")}</div>`}</div></div>
      </div>
    </div>
    ${strip}`;
  drawUtilMap(d);
  bindUtility(v, d);
  finishRender();
}
function utilFilterChips(cats, withKills) {
  const chips = cats.map((c) => `<button class="ufilter ${S.utilHide.has(c) ? "off" : ""}" data-cat="${c}" title="${t("Klick: ein- oder ausblenden, Shift-Klick: nur diese Art zeigen")}"><i style="background:${ucolor(c)}"></i>${esc(S.utilCats?.[c] || c)}</button>`).join("");
  const k = withKills ? `<button class="ufilter ${S.utilKills ? "" : "off"}" data-cat="__kills"><i class="x-ico"></i>${t("Kills")}</button>` : "";
  return `<div class="ufilters" id="u-filters">${chips}${k}</div>`;
}
function drawUtilMap(d) {
  const wrap = $("#u-map-wrap");
  if (!wrap) return;
  const show = (i) => !S.utilHide.has(i.cat);
  if (d.detail) {
    const dt = d.detail, r = S.utilRound;
    const items = dt.items.filter((i) => (i.ally || S.utilEnemy) && (!r || i.round === r - 1) && (r || !S.side || i.side === (i.ally ? S.side : S.side === "attack" ? "defense" : "attack")) && show(i));
    const kills = S.utilKills ? dt.kills.filter((k) => !r || k.round === r - 1) : [];
    wrap.innerHTML = utilMap(dt.map, items, r ? kills : [], dt);
  } else {
    const m = d.overview.maps.find((x) => x.id === S.utilMap);
    wrap.innerHTML = utilMap(m, m.items.filter((i) => show(i) && (!S.side || i.side === S.side)).map((i) => ({ ...i, mine: true, ally: true })), [], { people: {} });
  }
  bindTips(wrap);
}
function bindUtility(v, d) {
  bindSide(v, renderUtility);
  $$("[data-agent]", v).forEach((b) => b.addEventListener("click", () => { S.utilAgent = b.dataset.agent; S.utilRound = 0; S.animate = true; renderUtility(); }));
  $("#u-mapsel", v)?.addEventListener("change", (e) => { S.utilMap = e.target.value; drawUtilMap(d); });
  $("#u-enemy", v)?.addEventListener("change", (e) => { S.utilEnemy = e.target.checked; drawUtilMap(d); });
  $$("#u-filters .ufilter", v).forEach((b) => b.addEventListener("click", (e) => {
    const c = b.dataset.cat;
    if (c === "__kills") S.utilKills = !S.utilKills;
    else if (e.shiftKey || e.ctrlKey) {   // nur diese Art zeigen
      const all = $$("#u-filters .ufilter", v).map((x) => x.dataset.cat).filter((x) => x !== "__kills");
      S.utilHide = new Set(all.filter((x) => x !== c));
    } else S.utilHide.has(c) ? S.utilHide.delete(c) : S.utilHide.add(c);
    $$("#u-filters .ufilter", v).forEach((x) => x.classList.toggle("off", x.dataset.cat === "__kills" ? !S.utilKills : S.utilHide.has(x.dataset.cat)));
    drawUtilMap(d);
  }));
  const pickRound = (n) => {
    S.utilRound = n;
    $$(".rpick button", v).forEach((x) => x.classList.toggle("active", +x.dataset.r === n));
    $$(".tl.ut .tl-row", v).forEach((x) => x.classList.toggle("sel", +x.dataset.round === n));
    drawUtilMap(d);
  };
  $$(".rpick button", v).forEach((b) => b.addEventListener("click", () => pickRound(+b.dataset.r)));
  $$(".tl.ut .tl-row", v).forEach((row) => row.addEventListener("click", () => pickRound(+row.dataset.round === S.utilRound ? 0 : +row.dataset.round)));
}

// ================================================================== Analyse: Coach
// "[[match:runde|Bind Runde 3]]" in einem Hinweis wird zum Knopf, der genau diese Runde abspielt
const roundLinks = (text) => esc(text).replace(/\[\[([\w-]+):(\d+)\|([^\]]+)\]\]/g, (_, id, n, label) => `<button class="link-btn" onclick="showPlayback('${id}', ${n})">${label}</button>`);
function insightCards(list, kind, title, emptyTxt) {
  const items = list.map((i) => `<div class="insight ${kind}"><div class="i-title">${esc(i.title)} ${sideChip(i.side)}</div><div class="i-text">${roundLinks(i.text)}</div></div>`).join("");
  return `<div class="card insights ${kind}" data-a>${cardHead(title)}${items || `<div class="muted">${emptyTxt}</div>`}</div>`;
}
const fv = (val, c) => (val === null || val === undefined ? "–" : fmt(val, c.dec) + c.unit);
function compareRow(c, showOther) {
  const s = c.score === null || c.score === undefined ? null : Math.max(-3, Math.min(3, c.score));
  const w = s === null ? 0 : (Math.abs(s) / 3) * 50;
  const bar = s === null ? "" : `<div class="cbar"><div class="cmid"></div><div class="cfill grow ${s >= 0 ? "up" : "down"}" style="${s >= 0 ? "left:50%" : `left:${50 - w}%`};width:${w}%"></div></div>`;
  return `<tr><td>${esc(c.name)}${c.higher_better ? "" : ` <span class="faint">(${t("weniger ist besser")})</span>`}</td>
    <td class="r num"><b>${fv(c.me, c)}</b></td><td class="r num muted">${fv(c.ref, c)}</td>
    ${showOther ? `<td class="r num faint">${fv(c.other, c)}</td>` : ""}<td style="width:32%">${bar}</td></tr>`;
}
function trendChart(trend) {
  if (trend.length < 2) return `<div class="muted">${t("Zu wenige Matches für einen Verlauf.")}</div>`;
  const W = 640, H = 170, pl = 36, pr = 10, pt = 10, pb = 20;
  const vals = trend.map((x) => x.acs), lo = Math.min(...vals) * 0.85, hi = Math.max(...vals) * 1.08;
  const x = (i) => pl + (i * (W - pl - pr)) / (trend.length - 1), y = (v) => pt + (1 - (v - lo) / (hi - lo)) * (H - pt - pb);
  const ma = vals.map((_, i) => { const w = vals.slice(Math.max(0, i - 4), i + 1); return w.reduce((a, b) => a + b, 0) / w.length; });
  const mean = vals.reduce((a, b) => a + b, 0) / vals.length;
  let g = "";
  for (const k of [Math.round(lo / 50) * 50 + 50, Math.round(mean / 10) * 10, Math.round(hi / 50) * 50 - 50]) if (k > lo && k < hi) g += `<line class="gridline" x1="${pl}" x2="${W - pr}" y1="${y(k)}" y2="${y(k)}"/><text x="${pl - 6}" y="${y(k) + 4}" text-anchor="end">${k}</text>`;
  const path = ma.map((val, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(val).toFixed(1)}`).join("");
  const dots = trend.map((p, i) => `<circle class="pop-in" cx="${x(i)}" cy="${y(p.acs)}" r="4" fill="${p.won ? "var(--win)" : "var(--loss)"}" stroke="var(--slate-1)" stroke-width="1.5" data-tip="<b>${p.acs} ACS</b>, K/D ${fmt(p.kd, 2)}<br>${won(p.won)}, ${dateOnly(p.start_ms)}"/>`).join("");
  return `<div class="legend" style="margin-bottom:6px"><span><i style="background:var(--win)"></i>${t("Sieg")}</span><span><i style="background:var(--loss)"></i>${t("Niederlage")}</span><span><i style="background:var(--signal);height:3px"></i>${t("Schnitt der letzten 5")}</span></div>
    <svg viewBox="0 0 ${W} ${H}" class="chart"><g class="axis">${g}</g><path d="${path}" fill="none" stroke="var(--signal)" stroke-width="2" pathLength="1" class="draw"/>${dots}</svg>`;
}
// ================================================================== Analyse: Entwicklung & Aufgaben
const devVal = (m, v) => (v === null || v === undefined ? "–" : fmt(v, m.dec) + m.unit);
function taskCard(tk) {
  const pips = Array.from({ length: tk.need }, (_, i) => {
    const g = tk.games[i];
    return g ? `<span class="pip ${g.hit ? "hit" : "miss"}" data-tip="${esc(`${g.map}, ${dateShort(g.start_ms)}: ${g.v}`)}"></span>` : `<span class="pip"></span>`;
  }).join("");
  const n = tk.games.length;
  return `<div class="task" data-a>
    <div class="task-top"><h4>${esc(tk.title)}</h4><button class="link-btn task-skip" data-skip="${tk.id}">${t("Überspringen")}</button></div>
    <p class="task-why">${esc(tk.reason)}</p>
    <p class="task-goal">${esc(tk.goal)}</p>
    <p class="task-tip">${esc(tk.tip)}</p>
    <div class="task-prog"><div class="pips">${pips}</div>
      <span class="faint">${n ? t("{k} von {n} Matches, bisher {v}", { k: n, n: tk.need, v: esc(tk.current_fmt) }) : t("Startet mit deinem nächsten Match")}</span>
      ${n ? `<span class="task-state ${tk.on_track ? "ok" : "behind"}">${tk.on_track ? t("auf Kurs") : t("noch unter dem Ziel")}</span>` : ""}</div>
  </div>`;
}
function sparkline(pts, m, target) {
  const W = 200, H = 44, vals = pts.map((p) => p.avg).filter((v) => v !== null);
  if (vals.length < 2) return "";
  let lo = Math.min(...vals), hi = Math.max(...vals);
  if (target !== undefined) { lo = Math.min(lo, target); hi = Math.max(hi, target); }
  if (hi - lo < 1e-6) { hi += 1; lo -= 1; }
  const x = (i) => 2 + (i * (W - 4)) / (pts.length - 1), y = (v) => 4 + (1 - (v - lo) / (hi - lo)) * (H - 8);
  const d = pts.map((p, i) => (p.avg === null ? "" : `${i && pts[i - 1].avg !== null ? "L" : "M"}${x(i).toFixed(1)},${y(p.avg).toFixed(1)}`)).join("");
  const tl = target !== undefined ? `<line x1="2" x2="${W - 2}" y1="${y(target)}" y2="${y(target)}" class="spark-target"/>` : "";
  return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" class="spark">${tl}<path d="${d}" fill="none" stroke="var(--signal)" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`;
}
function devTile(d, k) {
  const m = d.meta[k], s = d.summary[k];
  let delta = "";
  if (s.recent !== null && s.before !== null) {
    const diff = s.recent - s.before, good = m.higher ? diff >= 0 : diff <= 0;
    delta = `<span class="delta ${Math.abs(diff) < Math.pow(10, -m.dec) ? "" : good ? "pos" : "neg"}">${diff > 0 ? "+" : ""}${fmt(diff, m.dec)}${m.unit}</span>`;
  }
  return `<button class="dev-tile ${S.devMetric === k ? "active" : ""}" data-metric="${k}" data-a>
    <span class="lbl">${esc(m.name)}</span>
    <span class="dev-val num">${devVal(m, s.recent)}</span>${delta}
    ${sparkline(d.series[k], m, d.targets[k])}
    <span class="faint dev-ref">${t("Lobby")} ${devVal(m, s.lobby)}</span></button>`;
}
function drawDev(el, d, k) {
  const m = d.meta[k], pts = d.series[k], ms = d.matches;
  const W = el.clientWidth || 900, H = 280, pl = 52, pr = 70, pt = 14, pb = 28;
  const lobby = d.summary[k].lobby, target = d.targets[k];
  const all = pts.flatMap((p) => [p.v, p.avg]).concat([lobby, target]).filter((v) => v !== null && v !== undefined);
  let lo = Math.min(...all), hi = Math.max(...all);
  const pad = (hi - lo) * 0.08 || 1; lo -= pad; hi += pad;
  if (m.unit === " %" || k !== "kd") lo = Math.max(0, lo);
  const x = (i) => pl + (ms.length === 1 ? (W - pl - pr) / 2 : (i * (W - pl - pr)) / (ms.length - 1));
  const y = (v) => pt + (1 - (v - lo) / (hi - lo)) * (H - pt - pb);
  const step = niceStep((hi - lo) / 4);
  let grid = "";
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) grid += `<line class="gridline" x1="${pl}" x2="${W - pr}" y1="${y(v)}" y2="${y(v)}"/><text x="${pl - 8}" y="${y(v) + 4}" text-anchor="end">${fmt(v, step < 1 ? (step < 0.1 ? 2 : 1) : 0)}</text>`;
  const every = Math.max(1, Math.ceil(ms.length / 7));
  const xl = ms.map((mm, i) => (i % every === 0 || i === ms.length - 1 ? `<text x="${x(i)}" y="${H - 8}" text-anchor="middle">${new Date(mm.start_ms).toLocaleDateString(locale(), { day: "2-digit", month: "2-digit" })}</text>` : "")).join("");
  const line = pts.map((p, i) => (p.avg === null ? "" : `${i && pts[i - 1].avg !== null ? "L" : "M"}${x(i).toFixed(1)},${y(p.avg).toFixed(1)}`)).join("");
  const dots = pts.map((p, i) => (p.v === null ? "" : `<circle cx="${x(i).toFixed(1)}" cy="${y(p.v).toFixed(1)}" r="4" class="dev-dot ${ms[i].won ? "w" : "l"}"/>`)).join("");
  const ref = (v, cls, label) => (v === null || v === undefined ? "" : `<line x1="${pl}" x2="${W - pr}" y1="${y(v)}" y2="${y(v)}" class="${cls}"/><text x="${W - pr + 6}" y="${y(v) + 4}" class="${cls}-lbl">${label}</text>`);
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}">
    <g class="axis">${grid}${xl}</g>${ref(lobby, "dev-lobby", t("Lobby"))}${ref(target, "dev-target", t("Ziel"))}${dots}
    <path d="${line}" fill="none" stroke="var(--signal)" stroke-width="2.5" stroke-linejoin="round" pathLength="1" class="draw"/>
    <line id="dxh" y1="${pt}" y2="${H - pb}" stroke="var(--text-muted)" stroke-dasharray="3 3" visibility="hidden"/>
    <circle id="dxp" r="6" fill="none" stroke="var(--signal)" stroke-width="2" visibility="hidden"/>
    <rect x="${pl}" y="${pt}" width="${W - pl - pr}" height="${H - pt - pb}" fill="transparent" id="dhit" style="cursor:pointer"/></svg>`;
  const svg = $("svg", el), hit = $("#dhit", el), xh = $("#dxh", el), xp = $("#dxp", el);
  const idx = (ev) => { const r = svg.getBoundingClientRect(), mx = ((ev.clientX - r.left) / r.width) * W; return Math.max(0, Math.min(ms.length - 1, Math.round(((mx - pl) / (W - pl - pr)) * (ms.length - 1)))); };
  hit.addEventListener("mousemove", (ev) => {
    const i = idx(ev), mm = ms[i], p = pts[i];
    xh.setAttribute("x1", x(i)); xh.setAttribute("x2", x(i)); xh.setAttribute("visibility", "visible");
    if (p.avg !== null) { xp.setAttribute("cx", x(i)); xp.setAttribute("cy", y(p.avg)); xp.setAttribute("visibility", "visible"); }
    tooltip(`<b>${esc(m.name)}: ${devVal(m, p.v)}</b><br>${t("Schnitt der letzten 5")}: ${devVal(m, p.avg)}<br><span class="${mm.won ? "res-w" : "res-l"}">${mm.score}</span> ${esc(mm.agent?.name || "")} ${t("auf {map}", { map: esc(mm.map) })}<br><span class="faint">${dateTime(mm.start_ms)}</span>`, ev);
  });
  hit.addEventListener("mouseleave", () => { tooltip(null); xh.setAttribute("visibility", "hidden"); xp.setAttribute("visibility", "hidden"); });
  hit.addEventListener("click", (ev) => showMatch(ms[idx(ev)].match_id));
}
function niceStep(raw) {
  const p = Math.pow(10, Math.floor(Math.log10(raw || 1))), f = raw / p;
  return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * p;
}
// Bausteine der Coach-Seite: Aufgaben (oben) und Entwicklung (unten)
function taskSection(d) {
  const tasks = d.tasks || [], hist = d.history || [];
  return `<div class="card" data-a>
      <div class="card-head"><h3>${t("Deine Aufgaben")}</h3><span class="hint">${t("Aus deinen letzten Matches abgeleitet, jeweils für die nächsten 5 vollen Matches")}</span>
      ${d.finished ? `<span class="end faint">${t("{d} von {n} geschafft", { d: d.done, n: d.finished })}</span>` : ""}</div>
      ${tasks.length ? `<div class="task-grid">${tasks.map(taskCard).join("")}</div>` : `<div class="muted">${t("Sobald 10 volle Matches gespeichert sind, bekommst du hier Aufgaben.")}</div>`}
      ${hist.length ? `<details class="task-hist"><summary>${t("Bisherige Aufgaben")}</summary><ul>${hist.map((h) => `<li><span class="task-res ${h.status}">${h.status === "done" ? t("Geschafft") : t("Nicht geschafft")}</span><span>${esc(h.title)}</span><span class="faint">${t("Ziel {z}, erreicht {v}", { z: esc(h.target_fmt), v: esc(h.result_fmt || "–") })}</span><span class="faint">${dateShort(h.finished_ms)}</span></li>`).join("")}</ul></details>` : ""}
    </div>`;
}
function devSection(d) {
  if (d.empty) return "";
  return `<h2 class="sec-title" data-a>${t("Deine Entwicklung")}<span>${t("alle Agenten")}</span></h2><div class="dev-tiles">${d.order.map((k) => devTile(d, k)).join("")}</div>
    <div class="card" data-a><div class="card-head"><h3 id="dev-title"></h3>
      <span class="hint">${t("Punkte: einzelne Matches, farbig nach Sieg oder Niederlage. Linie: Schnitt der letzten 5. Lobby: Schnitt der anderen Spieler in deinen Matches.")}</span></div>
      <div id="devchart" class="chart-wrap"></div>
      <div class="faint dev-foot">${t("Vergleich: letzte 10 Matches gegen die 20 davor. Bei der First-Death-Quote (Anteil der Runden, in denen du als Erster stirbst) ist weniger besser.")}</div></div>`;
}
function bindDev(v, d) {
  $$("[data-skip]", v).forEach((b) => b.addEventListener("click", async () => { b.disabled = true; await post("task", { id: +b.dataset.skip, action: "skip" }); S.liveTasks = null; S.animate = false; renderCoach(); }));
  if (d.empty) return;
  const draw = () => {
    const k = d.order.includes(S.devMetric) ? S.devMetric : "hs";
    $("#dev-title", v).textContent = t("Verlauf: {m}", { m: d.meta[k].name });
    $$(".dev-tile", v).forEach((b) => b.classList.toggle("active", b.dataset.metric === k));
    drawDev($("#devchart", v), d, k);
  };
  $$(".dev-tile", v).forEach((b) => b.addEventListener("click", () => { S.devMetric = b.dataset.metric; draw(); }));
  draw();
}

// Aufgaben im Rückblick
function recapTasks(list) {
  if (!list || !list.length) return "";
  return `<div class="rc-fame rc-tasks"><ul>${list.map((x) => {
    const end = x.status === "done" ? `<span class="task-res done">${t("Geschafft")}</span>` : x.status === "failed" ? `<span class="task-res failed">${t("Nicht geschafft")}</span>` : `<span class="faint">${x.k}/${x.need}</span>`;
    const needLine = x.need_text ? `<div class="rc-need ${x.need_state}">${x.status === "active" && x.k < x.need ? `${t("Bisher {v}.", { v: esc(x.current_fmt) })} ` : ""}${esc(x.need_text)}</div>` : "";
    return `<li><span class="pip ${x.hit ? "hit" : "miss"}"></span><span>${esc(x.title)}</span><b class="num">${esc(x.v)}</b><span class="faint">${t("Ziel {z}", { z: esc(x.target_fmt) })}</span>${end}${needLine}</li>`;
  }).join("")}</ul><button class="link-btn" id="rc-tasks-go">${t("Zu deinen Aufgaben")}</button></div>`;
}

async function renderCoach() {
  await loadStats();
  const [d, dev] = await Promise.all([
    api(`coach?agent=${encodeURIComponent(S.coachAgent || "")}&queue=${encodeURIComponent(S.queue)}&limit=${Math.max(S.limit, 100)}`),
    api(`progress?queue=${encodeURIComponent(S.queue)}&limit=${S.limit}`)]);
  if (pageKey() !== "coach") return;
  const v = view();
  const picker = `<div class="agent-pick" data-a>${(d.agents || []).map((a) => `<button class="apick ${a.id === d.agent_id ? "active" : ""}" data-agent="${esc(a.id)}" title="${esc(a.agent.name)}: ${t("{n} Matches", { n: a.n })}">${agentIcon(a.agent, "sm")}<span>${esc(a.agent.name)}</span><small>${a.n}</small></button>`).join("")}</div>`;
  const top = taskSection(dev) + `<h2 class="sec-title" data-a>${t("Hinweise je Agent")}</h2>` + picker;
  if (d.empty) { v.innerHTML = top + empty(t("Noch keine Matches auf diesem Agenten"), t("Wähle oben einen Agenten, den du gespielt hast.")) + devSection(dev); bindCoach(v); bindDev(v, dev); return finishRender(); }
  const m = d.me, showOther = d.use_bench;
  const mo = { label: t("Dein Ø mit {agent}", { agent: d.agent.name }) };
  v.innerHTML = top + `
    <div class="coach-head hero" data-a>${agentIcon(d.agent)}
      <div><div class="ch-name">${esc(d.agent.name)}</div><div class="muted">${d.role_name ? esc(d.role_name) + ", " : ""}${t("{n} Matches, {wr}% gewonnen, {acs} ACS, K/D {kd}", { n: m.matches, wr: m.wr, acs: m.acs, kd: fmt(m.kd, 2) })}</div>
        ${d.role_focus ? `<div class="ch-focus">${esc(d.role_focus)}</div>` : ""}</div>
      <div class="ch-ref"><div class="faint">${t("Verglichen mit")}</div><div>${esc(d.ref_label)}</div><div class="faint">${showOther ? t("{n} Matches in deiner Datenbank", { n: d.bench_matches }) : ""}</div></div>
    </div>
    ${d.note ? `<div class="coach-note" data-a>${esc(d.note)}</div>` : ""}
    <div class="grid g-ins">
      ${insightCards(d.weaknesses, "weak", t("Daran kannst du arbeiten"), t("Keine deutlichen Schwächen. Weiter so."))}
      ${insightCards(d.strengths, "strong", t("Deine Stärken"), t("Noch keine deutlichen Stärken erkennbar."))}
      ${insightCards(d.notes, "info", t("Was sonst auffällt"), t("Nichts Besonderes aufgefallen."))}
    </div>
    <div class="grid g3 mt">
      <div class="card" data-a>${cardHead(t("Du im Vergleich"), "", legend(d.ref_label))}
        <table class="data"><thead><tr><th>${t("Kennzahl")}</th><th class="r">${t("Du")}</th><th class="r">${t("Vergleich")}</th>${showOther ? `<th class="r">${t("Du, andere Agenten")}</th>` : ""}<th></th></tr></thead>
        <tbody>${d.comparison.map((c) => compareRow(c, showOther)).join("")}</tbody></table></div>
      <div class="card" data-a>${cardHead(t("Maps mit {agent}", { agent: esc(d.agent.name) }))}
        <table class="data"><thead><tr><th>${t("Map")}</th><th class="r">${t("Spiele")}</th><th class="r">${t("Siege")}</th><th class="r">ACS</th><th class="r">K/D</th></tr></thead><tbody>
        ${d.maps.map((x) => `<tr><td>${esc(x.name)}</td><td class="r num">${x.matches}</td><td class="r num">${x.matches >= 2 ? cv(x.wr, m.wr, x.wr + "%", { ...mo, abs: true, scale: 20, digits: 0 }) : x.wr + "%"}</td><td class="r num">${x.matches >= 2 ? cv(x.acs, m.acs, x.acs, { ...mo, scale: 0.15, digits: 0 }) : x.acs}</td><td class="r num">${fmt(x.kd, 2)}</td></tr>`).join("")}
        </tbody></table>
        <div class="card-head" style="margin-top:22px"><h3>${t("Verlauf")}</h3><span class="hint">${t("ACS pro Match")}</span></div>${trendChart(d.trend)}</div>
    </div>
    <div class="faint" style="font-size:12px;margin-top:14px" data-a>${t("Die Hinweise entstehen automatisch aus deinen gespeicherten Matches und zeigen, wo die Daten deutlich abweichen. Ob das an dir, deinem Team oder an Zufall liegt, kann die Auswertung nicht wissen.")}</div>` + devSection(dev);
  bindCoach(v);
  bindDev(v, dev);
  finishRender();
}
function bindCoach(v) {
  $$("[data-agent]", v).forEach((b) => b.addEventListener("click", () => { S.coachAgent = b.dataset.agent; S.animate = false; renderCoach(); }));
}

// ================================================================== Coach: Fragen (ohne KI, siehe valoscope/ask.py)
const askExamples = () => [t("Warum sterbe ich so oft?"), t("Auf welcher Map bin ich am schlechtesten?"), t("Mit wem gewinne ich am meisten?"), t("Werde ich besser?"), t("Wann steige ich auf?"),
  t("Was soll ich üben?"), t("Welche Waffe tötet mich am häufigsten?"), t("Soll ich nach zwei Niederlagen eine Pause machen?")];
const askChips = (list) => `<div class="ask-chips">${list.map((q) => `<button class="btn ghost" data-ask="${esc(q)}">${esc(q)}</button>`).join("")}</div>`;
function askTable(tb) {
  if (!tb) return "";
  return `<table class="data ask-table"><thead><tr>${tb.cols.map((c, i) => `<th class="${i ? "r" : ""}">${esc(c)}</th>`).join("")}</tr></thead><tbody>${tb.rows.map((r) => `<tr ${r.match_id ? `class="click" data-match="${esc(r.match_id)}"` : ""}>${r.c.map((c, i) => `<td class="${i ? "r num" : ""}">${i || !r.match_id ? esc(c) : `<button class="link-btn">${esc(c)}</button>`}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}
function askCard({ q, d }, i) {
  const head = `<div class="ask-q">${esc(q)}</div>`;
  const other = (list) => (list || []).map((x) => `<button class="link-btn" data-topic="${esc(x.topic)}" data-i="${i}">${esc(x.name)}</button>`).join(", ");
  if (d.state === "empty") return `<div class="card ask-card" data-a>${head}<div class="ask-title">${t("Noch keine Matches")}</div></div>`;
  if (d.state !== "ok") return `<div class="card ask-card" data-a>${head}<div class="ask-title">${t("Das habe ich nicht verstanden")}</div>
    ${d.suggest?.length ? `<p class="ask-line">${t("Meintest du")}: ${other(d.suggest)}</p>` : ""}<p class="ask-line">${t("Frag nach Maps, Agenten, Waffen, Toden, Clutches, Rang, Mitspielern oder deiner Entwicklung. Zum Beispiel:")}</p>${askChips(askExamples().slice(0, 4))}</div>`;
  const page = d.link && SECTIONS[d.link[0]].subs.find(([k]) => k === d.link[1]);
  return `<div class="card ask-card" data-a>${head}
    <div class="ask-seen faint">${t("Verstanden als")}: ${d.seen.map(esc).join(", ")}${d.also?.length ? `. ${t("Meintest du")}: ${other(d.also)}?` : ""}</div>
    <div class="ask-title">${esc(d.title)}</div>
    ${d.gloss && GLOSSARY[d.gloss] ? `<p class="ask-line faint">${esc(t(GLOSSARY[d.gloss]))}</p>` : ""}
    ${d.lines.map((x) => `<p class="ask-line i-text">${roundLinks(x)}</p>`).join("")}
    ${askTable(d.table)}
    <div class="ask-foot"><span class="faint">${esc(d.basis)} ${d.few ? t("Wenige Matches, das kann noch Zufall sein.") : ""}</span>${page ? `<button class="link-btn" data-page="${d.link.join("/")}">${t("Mehr dazu: {name}", { name: t(page[1]) })}</button>` : ""}</div></div>`;
}
async function askNow(q, topic = "", replace = -1) {
  q = q.trim();
  if (!q) return;
  $("#ask-go")?.classList.add("busy");
  let d;
  try { d = await api(`ask?q=${encodeURIComponent(q)}&queue=${encodeURIComponent(S.queue)}&limit=${S.limit}&topic=${topic}`); } catch (e) { d = { error: 1 }; }
  if (d.error) { $("#ask-go")?.classList.remove("busy"); $("#ask-err").textContent = t("Backend nicht erreichbar"); return; }
  if (replace >= 0) S.asks[replace] = { q, d }; else S.asks = [{ q, d }, ...S.asks].slice(0, 10);
  if (pageKey() !== "ask") return;
  S.animate = false;
  await renderAsk();
  if (replace < 0) $("#main").scrollTop = 0;
}
async function renderAsk() {
  await loadStats();
  if (pageKey() !== "ask") return;
  const v = view();
  v.innerHTML = `<div class="ask"><h2 class="page" data-a>${t("Frag deine Matches")}</h2>
    <div class="page-sub" data-a>${t("Stell eine Frage zu deinem Spiel. ValoScope rechnet die Antwort aus deinen gespeicherten Matches aus, ganz ohne KI. Tippfehler stören meistens nicht.")}</div>
    <form class="ask-form" id="ask-form" data-a><input id="ask-in" type="text" maxlength="300" autocomplete="off" spellcheck="false" aria-label="${t("Deine Frage")}" placeholder="${t("Warum verliere ich auf Haven so oft?")}"><button class="btn primary" id="ask-go">${t("Antworten")}</button></form>
    <div class="ask-err" id="ask-err" role="alert"></div>
    ${S.asks.length ? "" : askChips(askExamples())}
    <div aria-live="polite">${S.asks.map(askCard).join("")}</div></div>`;
  $("#ask-form").addEventListener("submit", (e) => { e.preventDefault(); askNow($("#ask-in").value); });
  $$("[data-ask]", v).forEach((b) => b.addEventListener("click", () => askNow(b.dataset.ask)));
  $$("[data-topic]", v).forEach((b) => b.addEventListener("click", () => askNow(S.asks[+b.dataset.i].q, b.dataset.topic, +b.dataset.i)));
  $$("[data-match]", v).forEach((r) => r.addEventListener("click", () => showMatch(r.dataset.match)));
  $$("[data-page]", v).forEach((b) => b.addEventListener("click", () => go(...b.dataset.page.split("/"))));
  finishRender();
  $("#ask-in").focus({ preventScroll: true });
}

// ================================================================== Einstellungen
const LANG_NAMES = { de: "Deutsch", en: "English", fr: "Français", ru: "Русский" };
function updateMsg(u) {
  if (!u.configured) return t("Update-Quelle noch nicht eingerichtet.");
  if (u.error === "network") return t("GitHub ist gerade nicht erreichbar.");
  if (u.available) return `<a href="#" id="s-upd-show">${t("Version {v} ist verfügbar – Was ist neu?", { v: esc(u.latest) })}</a>`;
  if (u.checked) return t("Du hast die neueste Version.");
  return "";
}
async function renderSettings() {
  const c = await api("config");
  S.config = c;
  const u = (await checkUpdate()) || { current: "?", configured: false };
  const st = S.status || {};
  view().innerHTML = `<div class="settings">
    <div data-a><h2 class="page">${t("Einstellungen")}</h2><div class="page-sub">${t("Änderungen werden sofort gespeichert.")}</div></div>
    <div class="card" data-a>${cardHead(t("Allgemein"))}
      <div class="setting"><div><div>${t("Sprache")}</div><div class="desc">${t("Oberfläche, Hinweise sowie Agenten-, Map- und Waffennamen")}</div></div>
        <select data-k="ui_language">${Object.entries(LANG_NAMES).map(([k, n]) => `<option value="${k}" ${k === LANG ? "selected" : ""}>${n}</option>`).join("")}</select></div>
    </div>
    <div class="card" data-a>${cardHead(t("Live-Match"))}
      <div class="setting"><div><div>${t("Angezeigter Skin")}</div><div class="desc">${t("Von welcher Waffe der Skin im Live-Match gezeigt wird")}</div></div>
        <select data-k="skin_weapon">${["Vandal", "Phantom", "Operator", "Sheriff", "Ghost", "Spectre", "Classic", "Melee"].map((w) => `<option ${w === c.skin_weapon ? "selected" : ""}>${w}</option>`).join("")}</select></div>
      <div class="setting"><div><div>${t("Form der Spieler laden")}</div><div class="desc">${t("RR-Verlauf und letztes Match jedes Spielers. Das braucht mehr Anfragen an Riot.")}</div></div>
        <label class="switch"><input type="checkbox" data-k="live_form" ${c.live_form ? "checked" : ""}><span></span></label></div>
      <div class="setting"><div><div>${t("Overlay")}</div><div class="desc">${t("Kleines Fenster, das über anderen Fenstern bleibt: Ränge, Partys und Siegchance auf einen Blick. Über dem Spiel sichtbar, wenn Valorant im Modus „Vollbild im Fenster“ läuft.")}</div></div><button class="btn" id="s-overlay">${t("Overlay öffnen")}</button></div>
      <div class="setting"><div><div>${t("Siegchance anzeigen")}</div><div class="desc">${t("Zeigt im laufenden Match die geschätzte Siegchance deines Teams. Sie ist eine grobe Schätzung aus Rang, Momentum und Form.")}</div></div>
        <label class="switch"><input type="checkbox" data-k="show_prediction" ${c.show_prediction !== false ? "checked" : ""}><span></span></label></div>
      <div class="setting"><div><div>${t("Aufgaben im Live-Match")}</div><div class="desc">${t("Zeigt deine laufenden Aufgaben aus dem Coach im Live-Match und im Overlay, damit du dein Ziel im Blick hast.")}</div></div>
        <label class="switch"><input type="checkbox" data-k="show_live_tasks" ${c.show_live_tasks !== false ? "checked" : ""}><span></span></label></div>
      <div class="setting"><div><div>${t("Gegner-Scouting")}</div><div class="desc">${t("Lädt im laufenden Match die letzten Matches jedes Gegners und zeigt Stärken und Schwächen. Braucht etwa eine Minute und viele Anfragen an Riot. Spieler im Streamer-Modus werden nicht analysiert.")}</div></div>
        <label class="switch"><input type="checkbox" data-k="scout_enemies" ${c.scout_enemies ? "checked" : ""}><span></span></label></div>
      <div class="setting"><div><div>${t("Gegner-Partys ableiten")}</div><div class="desc">${t("Erkennt Gegner-Partys, die der Riot Client nicht anzeigt, über ihr letztes gemeinsames Match. Partys im eigenen Team werden immer erkannt.")}</div></div>
        <label class="switch"><input type="checkbox" data-k="infer_enemy_parties" ${c.infer_enemy_parties ? "checked" : ""}><span></span></label></div>
      <div class="setting"><div><div>${t("Eigenes Team scouten")}</div><div class="desc">${t("Analysiert auch deine Mitspieler, schon in der Agentenauswahl: Stärken, auf die ihr setzen könnt, und Schwachstellen, die ihr abdecken solltet.")}</div></div>
        <label class="switch"><input type="checkbox" data-k="scout_team" ${c.scout_team ? "checked" : ""}><span></span></label></div>
      <div class="setting"><div><div>${t("Matches pro Gegner")}</div><div class="desc">${t("Mehr Matches = verlässlichere Hinweise, aber längere Ladezeit (3 bis 10)")}</div></div>
        <input type="number" min="3" max="10" data-k="scout_matches" value="${c.scout_matches ?? 6}" style="width:70px"></div>
      <div class="setting"><div><div>${t("Match-Details pro Spieler")}</div><div class="desc">${t("Wie viele vergangene Matches pro Spieler live ausgewertet werden (1 bis 3 empfohlen)")}</div></div>
        <input type="number" min="0" max="5" data-k="live_form_matches" value="${c.live_form_matches}" style="width:70px"></div>
    </div>
    <div class="card" data-a>${cardHead(t("Daten"))}
      <div class="setting"><div><div>${t("Match-History synchronisieren")}</div><div class="desc">${t("Lädt deine letzten 50 Matches. Das passiert auch automatisch nach jedem Match.")}</div><div class="sync-msg" id="s-sync-msg"></div></div><button class="btn" id="s-sync">${t("Jetzt synchronisieren")}</button></div>
      <div class="setting"><div><div>${t("Ältere Matches nachladen")}</div><div class="desc">${t("Lädt je Klick 20 weitere. Riot liefert nur eine begrenzte Historie.")}</div><div class="sync-msg" id="s-older-msg"></div></div><button class="btn" id="s-older">${t("20 ältere laden")}</button></div>
      <div class="setting"><div><div>${t("Replay-Ordner")}</div><div class="desc">${t("Für die Utility-Analyse. Leer lassen für den Standardordner von Valorant (…\\VALORANT\\Saved\\Demos).")}</div></div>
        <input type="text" data-k="replay_folder" value="${esc(c.replay_folder || "")}" placeholder="${t("Standardordner")}" style="width:260px"></div>
      <div class="setting"><div><div>${t("Status")}</div><div class="desc">${esc(st.message || "")}${st.act ? `, ${t("aktueller Act: {act}", { act: esc(st.act) })}` : ""}</div></div></div>
    </div>
    <div class="card" data-a>${cardHead(t("Über ValoScope"))}
      <div class="setting"><div><div>${t("Version {v}", { v: esc(u.current) })}</div><div class="desc" id="s-upd-msg">${updateMsg(u)}</div></div>
        <button class="btn" id="s-upd" ${u.configured ? "" : "disabled"}>${t("Nach Updates suchen")}</button></div>
      <div class="setting"><div><div>${t("Diagnose kopieren")}</div><div class="desc">${t("Kopiert Version, Status und die letzten Log-Zeilen in die Zwischenablage, ohne Namen, IDs und Benutzerpfade. Hilft bei der Fehlersuche.")}</div><div class="sync-msg" id="s-diag-msg"></div></div><button class="btn" id="s-diag">${t("Kopieren")}</button></div>
      <div class="setting"><div><div>${t("Automatisch nach Updates suchen")}</div><div class="desc">${t("Fragt beim Start und danach alle 30 Minuten bei GitHub nach. Ist eine neue Version da, öffnet sich ein Fenster, aber nie während eines Matches. Installiert wird nur, wenn du es bestätigst.")}</div></div>
        <label class="switch"><input type="checkbox" data-k="update_check" ${c.update_check !== false ? "checked" : ""}><span></span></label></div>
      <div class="legal">${t("ValoScope nutzt wie VALORANT-rank-yoinker die lokale Riot-Client-API und inoffizielle Riot-Endpunkte. Es liest keinen Spielspeicher und verändert nichts am Spiel. Riot unterstützt das nicht offiziell, die Nutzung erfolgt auf eigenes Risiko. Spieler im Streamer-Modus bleiben anonym.")}</div>
      <div class="legal">${t("Mit KI erstellt: Idee, Tests und Entscheidungen von TeyPay-oss, Code und Texte von einem KI-Assistenten (Claude von Anthropic).")}</div>
      <div class="legal">${t("Nicht von Riot genehmigt. Live-Funktionen nutzt du auf eigenes Risiko.")}</div>
      <div class="legal faint">${t("ValoScope ist nicht von Riot Games unterstützt und gibt nicht die Ansichten von Riot Games oder von an der Produktion oder Verwaltung von Riot-Games-Eigentum beteiligten Personen wieder. Riot Games und alle zugehörigen Eigentumsrechte sind Marken oder eingetragene Marken von Riot Games, Inc.")}</div>
      <div class="legal faint">${t("Freie Software unter der GNU GPL v3.")}${u.repo ? ` <a href="https://github.com/${esc(u.repo)}" target="_blank" rel="noopener">github.com/${esc(u.repo)}</a>` : ""}</div>
    </div>
  </div>`;
  $$("[data-k]").forEach((inp) => inp.addEventListener("change", async () => {
    const val = inp.type === "checkbox" ? inp.checked : inp.type === "number" ? +inp.value : inp.value;
    if (val === true && RISKY.has(inp.dataset.k) && !(await riskConfirm())) { inp.checked = false; return; }
    await post("config", { [inp.dataset.k]: val });
    if (S.config) S.config[inp.dataset.k] = val;
    if (inp.dataset.k === "ui_language") setLanguage(val);
  }));
  $("#s-sync").addEventListener("click", (e) => runSync(e.currentTarget, false, $("#s-sync-msg")));
  const bindShow = () => $("#s-upd-show")?.addEventListener("click", (e) => { e.preventDefault(); showUpdate(); });
  bindShow();
  $("#s-upd").addEventListener("click", async (e) => {
    e.target.disabled = true;
    const nu = await checkUpdate(true);
    e.target.disabled = false;
    if (nu) { $("#s-upd-msg").innerHTML = updateMsg(nu); bindShow(); }
  });
  $("#s-older").addEventListener("click", (e) => runSync(e.currentTarget, true, $("#s-older-msg")));
  $("#s-overlay").addEventListener("click", toggleOverlay);
  $("#s-diag").addEventListener("click", async (e) => {
    const btn = e.currentTarget, msg = $("#s-diag-msg");
    btn.disabled = true;
    let text = "";
    try { text = (await post("diagnose")).text || ""; } catch (err) { text = ""; }
    let ok = false;
    try { await navigator.clipboard.writeText(text); ok = true; } catch (err) {
      const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
      try { ok = document.execCommand("copy"); } catch (err2) { ok = false; }
      ta.remove();
    }
    btn.disabled = false;
    msg.className = "sync-msg show " + (ok && text ? "ok" : "warn");
    msg.textContent = ok && text ? t("Kopiert. Füge es in deine Nachricht ein.") : t("Kopieren hat nicht geklappt.");
  });
  finishRender();
}
// Sync aus den Einstellungen: Knopf zeigt Fortschritt, danach eine Rückmeldung mit dem Ergebnis
async function runSync(btn, older, msg) {
  if (btn.disabled) return;
  const label = btn.innerHTML, before = S.status?.sync?.last;
  btn.disabled = true; btn.classList.add("busy");
  btn.innerHTML = `<span class="spin-dot"></span>${t("Lädt …")}`;
  msg.className = "sync-msg"; msg.textContent = "";
  S.syncing = true;
  try { await post("sync", older ? { older: true } : {}); } catch (e) { /* unten als Fehler gemeldet */ }
  let s = null;
  for (let i = 0; i < 240; i++) {            // höchstens 2 Minuten warten
    await sleep(500);
    try { s = (await api("status")).sync; } catch (e) { s = null; }
    if (s && !s.running && s.last !== before) break;
  }
  await pollStatus();
  btn.disabled = false; btn.classList.remove("busy"); btn.innerHTML = label;
  let text, cls = "ok";
  if (!s || s.running) { text = t("Dauert länger als erwartet, läuft im Hintergrund weiter."); cls = "warn"; }
  else if (s.error === "offline") { text = t("Riot Client nicht verbunden. Starte Valorant und versuche es erneut."); cls = "warn"; }
  else if (s.error) { text = t("Laden fehlgeschlagen. Details stehen im Log."); cls = "warn"; }
  else if (s.new > 0) text = t("{n} neue Matches geladen.", { n: s.new });
  else if (older && !s.found) { text = t("Keine älteren Matches mehr: Riot liefert keine weitere Historie."); cls = "info"; }
  else text = older ? t("Diese 20 Matches waren schon gespeichert. Klick erneut für die nächsten 20.") : t("Alles aktuell, keine neuen Matches.");
  msg.className = "sync-msg show " + cls; msg.textContent = text;
}

async function setLanguage(lang) {
  LANG = lang;
  document.body.classList.toggle("lang-ru", lang === "ru");
  S.statsCache = null; S.queues = [];
  applyStaticTexts();
  await pollStatus();
  view().classList.add("leaving");
  await sleep(60);
  S.animate = true;
  await render();
  view().classList.remove("leaving");
}


// ================================================================== Updates
const UPDATE_ERR = {
  network: "Download fehlgeschlagen. Prüfe die Internetverbindung und versuch es noch einmal.",
  checksum: "Die Prüfsumme der heruntergeladenen Datei stimmt nicht. Das Update wurde abgebrochen.",
  permission: "Kein Schreibrecht im Ordner der ValoScope.exe. Lade die neue Version manuell herunter oder verschiebe ValoScope in einen eigenen Ordner.",
  noasset: "Im Release fehlt die ValoScope.exe oder ihre Prüfsumme.",
};
async function checkUpdate(force = false) {
  let u;
  try { u = await api("update" + (force ? "?force=1" : "")); } catch (e) { return null; }
  S.update = u;
  const pill = $("#update-pill");
  pill.classList.toggle("hidden", !u.available);
  if (u.available) { pill.innerHTML = `<span class="dot"></span>${t("Update {v}", { v: esc(u.latest) })}`; pill.title = t("Was ist neu?"); }
  return u;
}
// Release-Notizen stehen erst auf Englisch, dann unter "### Deutsch". Gezeigt wird nur die eigene Sprache.
function notesInLang(text) {
  const parts = (text || "").split(/^###\s+Deutsch\s*$/m);
  if (parts.length < 2) return text || "";
  return LANG === "de" ? parts[1].split(/^---\s*$/m)[0] : parts[0];
}
const inlineMd = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1");
function notesHtml(text) {
  const out = []; let list = false;
  for (const raw of notesInLang(text).split(/\r?\n/)) {
    const line = raw.trim();
    if (/^-{3,}$/.test(line)) continue;
    const li = line.match(/^[-*]\s+(.*)/);
    if (li) { if (!list) { out.push("<ul>"); list = true; } out.push(`<li>${inlineMd(li[1])}</li>`); continue; }
    if (list) { out.push("</ul>"); list = false; }
    if (!line) continue;
    const h = line.match(/^#{1,4}\s+(.*)/);
    out.push(h ? `<h4>${inlineMd(h[1])}</h4>` : `<p>${inlineMd(line)}</p>`);
  }
  if (list) out.push("</ul>");
  return out.join("") || `<p class="muted">${t("Keine Änderungsnotizen.")}</p>`;
}
function updateActions(u) {
  const later = `<button class="btn ghost" id="upd-later">${t("Später")}</button>`;
  if (!u.can_install) {
    return `<div class="muted" style="font-size:13px">${t("Automatische Updates gibt es nur in der ValoScope.exe.")}</div>
      ${u.url ? `<a class="btn" href="${esc(u.url)}" target="_blank" rel="noopener">${t("Auf GitHub ansehen")}</a>` : ""}${later}`;
  }
  if (u.phase === "download") return `<div class="upd-progress"><div class="bar"><div style="width:${u.progress}%"></div></div><span class="num">${u.progress}%</span></div><div class="muted" style="font-size:13px">${t("Wird heruntergeladen und geprüft …")}</div>`;
  if (u.phase === "ready") return `<div class="muted" style="font-size:13px">${t("Update installiert. Beim Neustart wird die neue Version geöffnet, deine Daten bleiben erhalten.")}</div><button class="btn primary" id="upd-restart">${t("Jetzt neu starten")}</button>${later}`;
  const err = u.phase === "error" && UPDATE_ERR[u.error] ? `<div class="upd-err">${t(UPDATE_ERR[u.error])}</div>` : "";
  return `${err}<button class="btn primary" id="upd-install">${t("Jetzt aktualisieren")}</button>${later}${u.url ? `<a class="btn ghost" href="${esc(u.url)}" target="_blank" rel="noopener">${t("Auf GitHub ansehen")}</a>` : ""}`;
}
function showUpdate() {
  const u = S.update;
  if (!u || !u.available) return;
  openModal(`<div class="upd">
    <h2 class="page">${t("ValoScope {v} ist da", { v: esc(u.latest) })}</h2>
    <div class="page-sub">${t("Du hast Version {c}", { c: esc(u.current) })}${u.published ? ", " + t("veröffentlicht am {d}", { d: new Date(u.published).toLocaleDateString(locale()) }) : ""}</div>
    <div class="upd-notes">${notesHtml(u.notes)}</div>
    <div class="upd-actions" id="upd-actions">${updateActions(u)}</div></div>`);
  bindUpdate();
}
function bindUpdate() {
  $("#upd-later")?.addEventListener("click", closeModal);
  $("#upd-install")?.addEventListener("click", async () => { S.update = await post("update/install"); refreshUpdateBox(); pollUpdate(); });
  $("#upd-restart")?.addEventListener("click", async () => {
    $("#upd-actions").innerHTML = `<div class="muted">${t("ValoScope startet neu …")}</div>`;
    await post("update/restart").catch(() => {});
  });
}
function refreshUpdateBox() { const box = $("#upd-actions"); if (box) { box.innerHTML = updateActions(S.update); bindUpdate(); } }
// Neue Version im laufenden Betrieb: Fenster von selbst öffnen, je Version einmal pro Programmstart.
// Nicht während Agentenauswahl oder Match und nicht über ein offenes Fenster; dann, sobald wieder Platz ist.
function announceUpdate() {
  const u = S.update;
  if (!u || !u.available || !u.announce || u.phase !== "idle" || S.updateShown === u.latest) return;
  if (["PREGAME", "INGAME"].includes(S.status?.state) || $("#splash") || $(".confirm") || !$("#modal").classList.contains("hidden")) return;
  S.updateShown = u.latest;
  showUpdate();
}
async function pollUpdate() {
  while (S.update && S.update.phase === "download") {
    await sleep(500);
    await checkUpdate();
    refreshUpdateBox();
  }
}
$("#update-pill").addEventListener("click", () => { S.updateShown = S.update?.latest; showUpdate(); });

// ================================================================== Start
$$("#nav button").forEach((b) => b.addEventListener("click", () => go(b.dataset.section)));
$("#m-back").addEventListener("click", leaveMatch);
$("#settings-btn").addEventListener("click", () => go(S.section === "settings" ? "live" : "settings"));
$("#modal").addEventListener("click", (e) => { if (e.target.id === "modal" || e.target.classList.contains("modal-close")) closeModal(); });
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") { if (!$("#modal").classList.contains("hidden")) closeModal(); else if (inMatchPage() && !e.target.matches("select, input[type=text]")) leaveMatch(); }
  if (e.key === "Enter" && e.target.matches?.("tr[data-puuid]")) e.target.click();
});
addEventListener("resize", () => {
  moveInk(); movePill();
  if (pageKey() === "overview" && S.statsCache && !S.statsCache.empty) drawRRScoped(S.statsCache);
});
document.fonts?.ready.then(() => { moveInk(); movePill(); });
// ================================================================== Overlay (kleines Fenster)
const IS_OVERLAY = new URLSearchParams(location.search).has("overlay");
async function toggleOverlay() {
  if (!(await riskConfirm())) return;
  let r = null;
  try { r = await post("overlay"); } catch (e) { r = null; }
  if (!r || r.mode === "browser") window.open("/?overlay=1", "valoscope-overlay", "width=460,height=560");
}
function overlayRow(p) {
  const rank = p.rank ? `<span class="ov-rank">${rankIcon(p.rank)}<span class="num">${p.rank.tier > 2 ? p.rank.rr : ""}</span></span>` : p.hidden ? "" : `<span class="skel" style="width:40px"></span>`;
  const party = p.party !== null && p.party !== undefined ? `<span class="party-dot ${p.party_guess ? "guess" : ""}" style="background:${PARTY_COLORS[p.party % 5]}"></span>` : "";
  const tag = p.scout && p.scout.tips && p.scout.tips[0] ? `<span class="stag ${p.side === "ally" ? ({ strong: "good", weak: "warn" }[p.scout.tips[0].kind] || p.scout.tips[0].kind) : p.scout.tips[0].kind}">${esc(p.scout.tips[0].tag)}</span>` : "";
  const wr = p.act && p.act.wr !== null && p.act.wr !== undefined ? `<span class="num faint">${p.act.wr}%</span>` : "";
  const name = p.hidden ? `<span class="faint">${esc(p.agent.name)}</span>` : esc((p.name || p.agent.name || "").split("#")[0]);
  return `<div class="ov-row ${p.me ? "me" : ""}">${agentIcon(p.agent, "sm")}${party}<span class="ov-name">${name}</span>${tag}${wr}${rank}</div>`;
}
async function renderOverlay() {
  const d = await api("live").catch(() => null);
  const v = view();
  if (!d || (d.state !== "PREGAME" && d.state !== "INGAME")) {
    v.innerHTML = `<div class="ov-idle">${EMPTY_ICON}<div>${d && d.state === "OFFLINE" ? t("Valorant läuft nicht") : t("Gerade kein Match")}</div></div>`;
    return;
  }
  const allies = d.players.filter((p) => p.side === "ally"), enemies = d.players.filter((p) => p.side === "enemy");
  const pr = d.prediction && S.config?.show_prediction !== false ? d.prediction : null;
  const myTasks = await liveTasks(d.match_id);
  v.innerHTML = `<div class="ov-head"><b>${esc(d.map?.name || "")}</b><span class="faint">${esc(d.queue)}</span>
      ${pr ? `<span class="ov-pred"><span style="color:var(--ally)">${pr.ally}%</span> : <span style="color:var(--enemy)">${pr.enemy}%</span></span>` : ""}</div>
    ${pr ? `<div class="ov-bar"><div style="width:${pr.ally}%"></div></div>` : ""}
    <div class="ov-team ally"><div class="ov-title">${t("Dein Team")}</div>${allies.map(overlayRow).join("")}</div>
    ${enemies.length ? `<div class="ov-team enemy"><div class="ov-title">${t("Gegner")}</div>${enemies.map(overlayRow).join("")}</div>` : ""}
    ${myTasks.length ? `<div class="ov-tasks"><div class="ov-title">${t("Deine Aufgaben")}</div>${myTasks.map((tk) => `<div class="ov-task"><span class="ov-tt">${esc(tk.title)}</span><span class="num">${esc(tk.metric_name)} ${esc(tk.target_fmt)}</span>${taskPips(tk)}</div>`).join("")}</div>` : ""}`;
}
async function runOverlay() {
  document.body.classList.add("overlay");
  $("#splash")?.remove();
  try { S.config = await api("config"); LANG = S.config.ui_language || "de"; } catch (e) { /* Standard */ }
  document.body.classList.toggle("lang-ru", LANG === "ru");
  document.title = "ValoScope Overlay";
  let lastV = -1, lastCfg = 0;
  const tick = async () => {
    try {
      const st = await api("status");
      if (Date.now() - lastCfg > 10000) { S.config = await api("config"); lastCfg = Date.now(); }
      if (st.live_version !== lastV) { lastV = st.live_version; await renderOverlay(); }
    } catch (e) { /* Backend kurz weg: beim nächsten Mal wieder */ }
  };
  await tick();
  setInterval(tick, 1500);
}

if (IS_OVERLAY) runOverlay(); else (async () => {
  $("#overlay-btn").addEventListener("click", toggleOverlay);
  try { S.config = await api("config"); LANG = S.config.ui_language || "de"; } catch (e) { /* Standard: Deutsch */ }
  document.body.classList.toggle("lang-ru", LANG === "ru");
  applyStaticTexts();
  const splash = runSplash();
  await pollStatus();
  go("live");
  setInterval(pollStatus, 2000);
  splash.loaded();
  // Backend prüft kurz nach dem Start auf GitHub: so lange nachfragen, bis das Ergebnis da ist
  (async () => {
    for (let i = 0; i < 40; i++) {
      await sleep(i ? 3000 : 2500);
      const u = await checkUpdate();
      if (u && u.checked && !u.checking) break;
    }
  })();
  setInterval(() => checkUpdate(), 5 * 60 * 1000);      // fragt nur das eigene Backend, das höchstens alle 30 min GitHub fragt
  setInterval(announceUpdate, 2000);
})();
