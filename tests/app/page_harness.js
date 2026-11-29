// Runs app/static/app.js under Node with a small fake DOM, fetch and uPlot; no browser.
// Usage: node page_harness.js <static dir> <scenario.json>; prints what the page ended on as JSON.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const [staticDir, scenarioPath] = process.argv.slice(2);
const sc = JSON.parse(fs.readFileSync(scenarioPath, "utf8"));
const log = [];
const t0 = Date.now();
const note = (m) => log.push(Date.now() - t0 + "ms " + m);

class Node_ {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase(); this.children = []; this.className = ""; this.attrs = {};
    this.listeners = {}; this._text = ""; this.style = {}; this.value = ""; this.clientWidth = 900;
  }
  get textContent() { return this._text + this.children.map((c) => c.textContent).join(""); }
  set textContent(v) { this._text = String(v); this.children = []; }
  get firstChild() { return this.children[0] || null; }
  appendChild(c) { if (this.tagName === "MAIN" && c.tagName === "H2") note("paint " + c.textContent); this.children.push(c); return c; }
  insertBefore(c, ref) { const i = this.children.indexOf(ref); this.children.splice(i < 0 ? 0 : i, 0, c); return c; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  addEventListener(k, f) { (this.listeners[k] = this.listeners[k] || []).push(f); }
  fire(k) { (this.listeners[k] || []).forEach((f) => f({ preventDefault() {}, target: this })); }
  all(pred, out = []) { this.children.forEach((c) => { if (pred(c)) out.push(c); c.all(pred, out); }); return out; }
}

const main = new Node_("main"), mode = new Node_("p"), body = new Node_("body");
const document = {
  body, getElementById: (id) => ({ main, mode }[id] || null), createElement: (t) => new Node_(t)
};
const win = { listeners: {} };
let hash = sc.hash || "";
const location = {
  get hash() { return hash; },
  set hash(v) {
    const next = String(v).startsWith("#") ? String(v) : "#" + v;
    if (next === hash) return;
    note("hash " + hash + " -> " + next); hash = next;
    setTimeout(() => (win.listeners.hashchange || []).forEach((f) => f({})), 0);
  }
};
win.addEventListener = (k, f) => (win.listeners[k] = win.listeners[k] || []).push(f);

// Each answer: {"match": prefix, "delay_ms": n, "status": 200, "body": {...}}; the first matching prefix wins.
const fetched = [];
function fetch(u) {
  const key = String(u).replace(/^api\//, "");
  fetched.push(key); note("fetch " + key);
  const a = (sc.api || []).find((x) => key === x.match || key.startsWith(x.match + "?"));
  return new Promise((resolve) => setTimeout(() => {
    if (!a) return resolve({ ok: false, status: 503, json: () => Promise.resolve({ detail: "not stubbed" }) });
    const status = a.status || 200;
    resolve({ ok: status < 400, status, json: () => Promise.resolve(a.body) });
  }, (a && a.delay_ms) || 0));
}

const charts = [];
function uPlot(opts, data, box) {
  this.opts = opts; this.data = data; this.series = opts.series; this.hooks = opts.hooks || {};
  this.scales = { x: { min: data[0][0], max: data[0][data[0].length - 1] } };
  this.select = { left: 0, width: 0 };
  this.root = new Node_("div"); box.appendChild(this.root); charts.push(this);
}
uPlot.prototype.setScale = function (k, r) { this.scales[k] = r; };
uPlot.prototype.valToPos = function (v) { return v / 86400; };
uPlot.prototype.posToVal = function (p) { return p; };
uPlot.prototype.destroy = function () { this.destroyed = true; };

const ctx = {
  console, setTimeout, clearTimeout, Promise, Date, JSON, Math, Object, Array, Number, String, RegExp, Error,
  RangeError, isFinite, encodeURIComponent, decodeURIComponent, URLSearchParams,
  document, location, fetch, getComputedStyle: () => ({ color: "rgb(0, 0, 0)" })
};
ctx.window = Object.assign(ctx, { uPlot, WS_NOW: sc.now || "2026-11-18T12:20:00Z" });
ctx.addEventListener = win.addEventListener;
ctx.globalThis = ctx;
vm.createContext(ctx);
for (const f of ["integrity.js", "app.js"]) {
  vm.runInContext(fs.readFileSync(path.join(staticDir, f), "utf8"), ctx, { filename: f });
}

// Steps: {"at": ms, "hash": "#/history"} sets the hash as a click on a link does.
(sc.steps || []).forEach((s) => setTimeout(() => { note("click " + s.hash); location.hash = s.hash; }, s.at));
setTimeout(() => {
  const h2 = main.all((n) => n.tagName === "H2").map((n) => n.textContent);
  const live = (ctx.WS_CHARTS || []).filter((u) => !u.destroyed);
  process.stdout.write(JSON.stringify({
    hash, h2, text: main.textContent, fetched, log,
    charts: live.map((u) => ({ n: u.data[0].length, hasSelect: !!(u.hooks.setSelect || []).length }))
  }));
}, sc.settle_ms || 400);
