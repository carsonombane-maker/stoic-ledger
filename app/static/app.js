const $ = (id) => document.getElementById(id);
const TOKEN_KEY = "stoic_ledger_token";
let token = localStorage.getItem(TOKEN_KEY);

async function api(path, { method = "GET", body } = {}) {
  const res = await fetch(path, {
    method,
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 401 && token) { logout(); throw new Error("Session expired. Log in again."); }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join(", ") : data.detail;
    throw new Error(detail || "Request failed");
  }
  return data;
}

const fmt = (n, d = 2) => (n === null || n === undefined ? "n/a" : Number(n).toLocaleString(undefined, { maximumFractionDigits: d }));
const pct = (n) => `${fmt(n * 100, 1)}%`;
const signClass = (n) => (n > 0 ? "pos" : n < 0 ? "neg" : "");

function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}

/* ---------- auth ---------- */
document.querySelectorAll("#auth-form button").forEach((btn) =>
  btn.addEventListener("click", (ev) => { ev.currentTarget.form.dataset.mode = ev.currentTarget.dataset.mode; })
);
$("auth-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = new FormData(ev.target);
  const mode = ev.target.dataset.mode || "login";
  $("auth-error").textContent = "";
  try {
    const data = await api(`/api/auth/${mode}`, { method: "POST", body: { email: f.get("email"), password: f.get("password") } });
    token = data.token;
    localStorage.setItem(TOKEN_KEY, token);
    start();
  } catch (e) { $("auth-error").textContent = e.message; }
});

function logout() {
  token = null;
  localStorage.removeItem(TOKEN_KEY);
  $("app").hidden = true;
  $("auth").hidden = false;
}
$("logout").addEventListener("click", logout);

/* ---------- rendering ---------- */
function drawCurve(curve, maxDd) {
  const svg = $("curve");
  svg.replaceChildren();
  $("curve-empty").hidden = curve.length > 0;
  if (!curve.length) return;
  const pts = [0, ...curve];
  const lo = Math.min(...pts), hi = Math.max(...pts);
  const span = hi - lo || 1;
  const x = (i) => 20 + (i / Math.max(pts.length - 1, 1)) * 760;
  const y = (v) => 235 - ((v - lo) / span) * 210;
  const ns = "http://www.w3.org/2000/svg";
  const mk = (name, attrs) => { const n = document.createElementNS(ns, name); for (const k in attrs) n.setAttribute(k, attrs[k]); return n; };
  const style = getComputedStyle(document.documentElement);
  svg.append(mk("line", { x1: 20, x2: 780, y1: y(0), y2: y(0), stroke: style.getPropertyValue("--rule"), "stroke-dasharray": "4 4" }));
  const d = pts.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const up = pts[pts.length - 1] >= 0;
  svg.append(mk("path", { d, fill: "none", stroke: style.getPropertyValue(up ? "--gain" : "--loss"), "stroke-width": 2.2, "vector-effect": "non-scaling-stroke" }));
  $("curve-sub").textContent = `Max drawdown ${fmt(maxDd)}`;
}

function renderAdherence(pa) {
  const box = $("adherence");
  box.replaceChildren();
  const mk = (cls, big, label) => { const d = el("div", undefined, cls); d.append(el("strong", big), el("span", label)); return d; };
  box.append(
    mk("followed", `${fmt(pa.followed.expectancy_r)}R`, `per trade when you followed the plan (${pa.followed.count} trades)`),
    mk("broken", `${fmt(pa.broken.expectancy_r)}R`, `per trade when you did not (${pa.broken.count} trades)`)
  );
  const v = el("p", undefined, "verdict");
  v.textContent = pa.cost_per_trade_r === null
    ? "Log trades on both sides of the rule to see what discipline is worth."
    : pa.cost_per_trade_r > 0
      ? `Each broken rule costs you ${fmt(pa.cost_per_trade_r)}R. The market did not do that; you did.`
      : "Your off-plan trades are not costing you yet. Keep the sample growing before you trust that.";
  box.append(v);
}

function renderEmotions(rows) {
  const tb = document.querySelector("#emotions tbody");
  tb.replaceChildren();
  rows.forEach((r) => {
    const tr = document.createElement("tr");
    tr.append(el("td", r.emotion), el("td", r.count), el("td", pct(r.win_rate)), el("td", `${fmt(r.expectancy_r)}R`, signClass(r.expectancy_r)));
    tb.append(tr);
  });
}

function renderEdge(a) {
  const o = a.overall, dl = $("edge");
  dl.replaceChildren();
  [
    ["Trades", o.count], ["Win rate", pct(o.win_rate)], ["Expectancy", `${fmt(o.expectancy_r)}R`],
    ["Profit factor", fmt(o.profit_factor)], ["Average win / loss", `${fmt(o.avg_win_r)}R / ${fmt(o.avg_loss_r)}R`],
    ["Total P/L", fmt(a.total_pnl)], ["Longest win / loss streak", `${a.longest_win_streak} / ${a.longest_loss_streak}`],
  ].forEach(([k, v]) => dl.append(el("dt", k), el("dd", v)));
}

function renderSim(a, risk, limit) {
  const p = a.drawdown_breach_probability;
  $("sim-result").textContent = p === null
    ? "Log at least 20 trades to simulate."
    : `Resampling your own results: a ${pct(p)} chance of a ${limit}% drawdown within 100 trades at ${risk}% risk per trade.`;
}

async function loadAnalytics() {
  const f = new FormData($("sim-form"));
  const risk = f.get("risk_pct"), limit = f.get("dd_limit_pct");
  const a = await api(`/api/analytics?risk_pct=${risk}&dd_limit_pct=${limit}`);
  drawCurve(a.equity_curve, a.max_drawdown);
  renderAdherence(a.plan_adherence);
  renderEmotions(a.by_emotion);
  renderEdge(a);
  renderSim(a, risk, limit);
  $("warning").hidden = !a.last_emotion_warning;
  $("warning").textContent = a.last_emotion_warning || "";
}

async function loadTrades() {
  const trades = await api("/api/trades");
  const tb = document.querySelector("#trades tbody");
  tb.replaceChildren();
  trades.forEach((t) => {
    const tr = document.createElement("tr");
    const r = t.pnl / t.risk;
    const del = el("button", "Delete", "quiet");
    del.addEventListener("click", async () => { await api(`/api/trades/${t.id}`, { method: "DELETE" }); refresh(); });
    const td = document.createElement("td");
    td.append(del);
    tr.append(
      el("td", new Date(t.closed_at).toLocaleDateString()), el("td", t.symbol), el("td", t.side),
      el("td", fmt(t.pnl), signClass(t.pnl)), el("td", `${fmt(r)}R`, signClass(r)),
      el("td", t.followed_plan ? "followed" : "broken"), el("td", t.emotion), td
    );
    tb.append(tr);
  });
}

async function loadMe() {
  const me = await api("/api/me");
  $("plan-line").textContent = me.trade_limit
    ? `${me.email} · Free plan, ${me.trades_used} of ${me.trade_limit} trades`
    : `${me.email} · Pro plan`;
}

async function refresh() { await Promise.all([loadAnalytics(), loadTrades(), loadMe()]); }

$("sim-form").addEventListener("submit", (ev) => { ev.preventDefault(); loadAnalytics(); });

$("trade-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = new FormData(ev.target);
  $("trade-error").textContent = "";
  try {
    await api("/api/trades", { method: "POST", body: {
      symbol: f.get("symbol").toUpperCase(), side: f.get("side"), pnl: Number(f.get("pnl")), risk: Number(f.get("risk")),
      emotion: f.get("emotion"), followed_plan: f.get("followed_plan") === "on", note: f.get("note") || "",
    } });
    ev.target.pnl.value = ""; ev.target.note.value = "";
    refresh();
  } catch (e) { $("trade-error").textContent = e.message; }
});

async function start() {
  $("auth").hidden = true;
  $("app").hidden = false;
  const m = await api("/api/maxim");
  $("maxim-text").textContent = m.text;
  $("maxim-author").textContent = m.author;
  try { await refresh(); } catch (e) { /* logout handled in api() */ }
}

token ? start() : ($("auth").hidden = false);
