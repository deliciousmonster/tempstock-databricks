// The pages, for the App (fetch /api) and the export (window.WS_SNAPSHOT). Classic script, hash routes.
(function () {
  "use strict";
  var SNAP = window.WS_SNAPSHOT || null;
  var main = document.getElementById("main");

  function wsNow() { return window.WS_NOW ? new Date(window.WS_NOW) : new Date(); }
  function isoNow() { return wsNow().toISOString().slice(0, 19) + "Z"; }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = String(text);
    return e;
  }
  function add(parent) { for (var i = 1; i < arguments.length; i++) if (arguments[i]) parent.appendChild(arguments[i]); return parent; }
  function hhmm(iso) { return iso ? String(iso).slice(11, 16) + " UTC" : "unknown"; }

  // One seam: the App reads /api, the export reads the snapshot it was built with.
  function load(path) {
    if (!SNAP) {
      return fetch("api/" + path, { headers: { accept: "application/json" } }).then(function (r) {
        if (!r.ok) throw new Error(path + ": " + r.status);
        return r.json();
      });
    }
    var p = SNAP.payload, env = function (data) { return { data: data, status: p.status, snapshot_built_at: SNAP.built_at, read_at: SNAP.read_at }; };
    var m;
    if (path === "status") return Promise.resolve(env(p.status));
    if (path === "sources") return Promise.resolve(env(p.sources));
    if (path === "outlook") return Promise.resolve(env(p.outlook));
    if (path === "index") return Promise.resolve(env(p.index));
    if (path === "runs") return Promise.resolve(env(p.runs));
    if (path === "calls?horizon=0") {
      var last = {};
      (p.history || []).forEach(function (c) {
        if (c.horizon_days === 0 && (!last[c.target_date] || c.as_of > last[c.target_date].as_of)) last[c.target_date] = c;
      });
      return Promise.resolve(env(Object.keys(last).sort().map(function (k) { return last[k]; })));
    }
    if ((m = path.match(/^calls\/([^/]+)\/(\d{4}-\d{2}-\d{2})$/))) {
      var rows = p.evidence.filter(function (c) { return c.as_of === m[1] && c.target_date === m[2]; });
      rows.forEach(function (c) { c.trace_summary = (p.traces || {})[c.trace_id] || null; });
      return Promise.resolve(env(rows));
    }
    return Promise.reject(new Error("not in this snapshot: " + path));
  }

  function integrityOf(call, status, now) {
    var row = Object.assign({}, call, {
      open_incident: status ? status.open_incident : null,
      post_verified_as_of: status ? status.post_verified_as_of : null,
      guarded_tables: status ? status.guarded_tables : null,
      read_at: status ? status.read_at : null
    });
    return window.integrityState(row, now);
  }

  function badge(call, status) {
    var now = integrityOf(call, status, isoNow());
    var then = integrityOf(call, status, status && status.read_at);
    var b = el("span", "badge " + now, window.integrityLabel(now, status && status.read_at));
    var wrap = el("span");
    add(wrap, b, el("span", "at-read", "at snapshot, " + hhmm(status && status.read_at) + ": " + window.integrityLabel(then, status && status.read_at)));
    return wrap;
  }

  // U3: only the agent's action is a call.
  function callText(c) {
    if (c.shown_action) return { cls: c.shown_action, text: c.shown_action };
    var age = (wsNow() - Date.parse(c.as_of)) / 60e3;
    if (age >= 0 && age < 41) return { cls: "none", text: "awaiting agent (runs at :40)" };
    if (c.run_outcome && c.run_outcome !== "ok") return { cls: "none", text: "no agent call: " + c.run_outcome };
    if (c.run_outcome === "ok") return { cls: "none", text: "no agent call: run ok, no row" };
    return { cls: "none", text: "no agent call: no run recorded" };
  }

  // signal.reasons, the model's codes for a forced hold, as short phrases; an unknown code shows as is.
  var REASONS = {
    horizon_unavailable: "no forecast this far ahead",
    stale_unknown: "inputs missing at call time",
    forecast_quarantined: "forecast quarantined by the guard",
    no_normal: "no climate normal for this date",
    stale_forecast: "forecast not available in time",
    stale_prices: "prices not available in time"
  };
  function holdReason(c) {
    if (c.signal_action !== "hold") return null;
    var rs = c.reasons || [];
    if (!rs.length) return "the model's own call, inputs complete";
    return rs.map(function (r) { return REASONS[r] || r; }).join("; ");
  }

  function sourcesStrip(rows) {
    var s = el("div", "strip");
    (rows || []).forEach(function (r) {
      var t = r.kind === "source" ? r.name + ": " + (r.label || r.state) + (r.at ? " " + String(r.at).slice(0, 16) : "")
        : r.kind === "fresh" ? r.layer + " " + r.name + ": " + (r.label || "") + " " + String(r.at || "none").slice(0, 10)
        : r.kind === "update" ? "pipeline update " + (r.state || "unknown")
        : r.name + ": " + r.n + " rows checked, " + r.n_bad + " violations (" + (r.label || r.state) + ")";
      add(s, el("span", "chip " + (r.state === "stale" || r.n_bad > 0 ? "bad" : ""), t));
    });
    return s;
  }

  function outlook() {
    return Promise.all([load("outlook"), load("sources")]).then(function (res) {
      var o = res[0], status = o.status;
      main.textContent = "";
      add(main, el("h2", null, "Outlook"), sourcesStrip(res[1].data));
      if (!o.data || !o.data.length) { add(main, el("p", null, "No outlook yet.")); return; }
      add(main, el("p", "mode", "As of " + o.data[0].as_of + ". The newest outlook reads awaiting guard check until the next check; open the previous hour's call for a checked one."));
      outlookChart(o.data.slice().sort(function (a, b) { return a.target_date < b.target_date ? -1 : 1; }));
      var cards = el("div", "cards");
      o.data.forEach(function (c) {
        var card = el("div", "card"), a = el("a");
        a.href = "#/call/" + encodeURIComponent(c.as_of) + "/" + c.target_date;
        var ct = callText(c);
        add(a, el("div", "date", c.target_date + "  (h" + c.horizon_days + ")"), el("div", "call " + ct.cls, ct.text),
          el("div", "signal", "model signal: " + c.signal_action + (c.forecast_anomaly_c === null || c.forecast_anomaly_c === undefined ? ", no normal" : ", anomaly " + Number(c.forecast_anomaly_c).toFixed(2) + " C")),
          holdReason(c) ? el("div", "signal reason", "hold reason: " + holdReason(c)) : null,
          c.downgrade_reason ? el("div", "signal", "downgraded: " + c.downgrade_reason) : null);
        add(card, a, badge(c, status));
        cards.appendChild(card);
      });
      main.appendChild(cards);
    });
  }

  function callPage(asOf, date) {
    return load("calls/" + asOf + "/" + date).then(function (r) {
      main.textContent = "";
      add(main, el("h2", null, "Call for " + date + ", made " + asOf));
      if (!r.data || !r.data.length) { add(main, el("p", null, "This call is not in the snapshot.")); return; }
      r.data.forEach(function (c) {
        var dl = el("dl"), ct = callText(c);
        [["call", ct.text], ["integrity", null], ["model signal", c.signal_action], ["hold reason", holdReason(c) || "not a hold"],
         ["confidence", c.signal_confidence],
         ["forecast anomaly (C)", c.forecast_anomaly_c === null ? "no normal" : c.forecast_anomaly_c],
         ["forecast known at", c.forecast_known_at], ["last close", c.last_close], ["5-day return", c.ret_5d],
         ["model", c.model_name + " " + c.model_version], ["downgrade", c.downgrade_reason], ["audit", c.audit_problem || "none"],
         ["written at", c.written_at], ["rationale", c.rationale],
         ["trace", c.trace_summary ? (c.trace_summary.unavailable ? "unavailable: " + c.trace_summary.unavailable
           : c.trace_summary.spans.map(function (s) { return s.name + " " + s.ms + " ms"; }).join(", ")) : "untraced"]
        ].forEach(function (kv) {
          add(dl, el("dt", null, kv[0]), kv[1] === null && kv[0] === "integrity" ? add(el("dd"), badge(c, r.status)) : el("dd", null, kv[1] === undefined || kv[1] === null ? "none" : kv[1]));
        });
        main.appendChild(dl);
      });
    });
  }

  // Owner, 2026-11-18: date on x, temperature anomaly on the left y, CDW price on the right y,
  // trigger points as dots on the price line; each y axis takes its series' colour.
  var COLOR = { temp: "#c2621a", usd: "#3a5f9a", buy: "#1f8a3b", sell: "#c0392b" };
  function day(t) { return new Date(t * 1000).toISOString().slice(0, 10); }
  function usd(v) { return "$" + v.toFixed(v < 100 ? 2 : 0); }
  function degC(v) { return (v > 0 ? "+" : "") + v.toFixed(1) + " °C"; }
  window.WS_CHARTS = [];

  // A trigger is an agent call (solid dot) or, where the agent made none, the model signal (ring); holds are omitted.
  function trigger(c) {
    if (c.shown_action === "buy" || c.shown_action === "sell") return { action: c.shown_action, by: "agent call" };
    if (!c.shown_action && (c.signal_action === "buy" || c.signal_action === "sell")) return { action: c.signal_action, by: "model signal" };
    return null;
  }

  // xs: unix seconds; temp, price: values per x; trig: per x, null or {action, by, confidence, anomaly}.
  function twoAxis(box, o) {
    var font = "12px system-ui, sans-serif", bold = "bold 12px system-ui, sans-serif";
    var kinds = [["buy", "agent call"], ["sell", "agent call"], ["buy", "model signal"], ["sell", "model signal"]];
    var data = [o.xs, o.temp, o.price], series = [
      { label: "Date", value: function (u, v) { return v === null ? "none" : day(v); } },
      { label: o.tempLabel, scale: "temp", stroke: COLOR.temp, width: 2, spanGaps: false, points: { show: false },
        value: function (u, v) { return v === null ? "none" : degC(v); } },
      { label: o.priceLabel, scale: "usd", stroke: COLOR.usd, width: 2, spanGaps: false, dash: o.priceDash, points: { show: false },
        value: function (u, v) { return v === null ? "none" : usd(v); } }
    ];
    kinds.forEach(function (k) {
      data.push(o.trig.map(function (t, i) { return t && t.action === k[0] && t.by === k[1] ? o.price[i] : null; }));
      series.push({ label: k[0] + " (" + k[1] + ")", scale: "usd", stroke: COLOR[k[0]], paths: function () { return null; },
        points: { show: true, size: 10, width: 2, stroke: COLOR[k[0]], fill: k[1] === "agent call" ? COLOR[k[0]] : "#fff" },
        value: function (u, v, si, i) {
          var t = i === null || i === undefined ? null : o.trig[i];
          if (v === null || !t) return "none";
          return t.action + ", confidence " + (t.confidence === null || t.confidence === undefined ? "none" : Number(t.confidence).toFixed(2))
            + ", anomaly " + (t.anomaly === null || t.anomaly === undefined ? "none" : degC(Number(t.anomaly)));
        } });
    });
    var u = new window.uPlot({ width: Math.min(1040, main.clientWidth || 900), height: 300,
      scales: { x: { time: true }, temp: { auto: true }, usd: { auto: true } },
      axes: [
        { label: "Date (UTC)", labelFont: bold, font: font, labelSize: 22, space: 90,
          stroke: getComputedStyle(document.body).color,
          values: function (u, vals) { return vals.map(day); } },
        { scale: "temp", side: 3, label: o.tempAxis, labelFont: bold, font: font, labelSize: 22, size: 70,
          stroke: COLOR.temp, values: function (u, vals) { return vals.map(degC); } },
        { scale: "usd", side: 1, label: "CDW close (USD)", labelFont: bold, font: font, labelSize: 22, size: 70,
          stroke: COLOR.usd, grid: { show: false }, values: function (u, vals) { return vals.map(usd); } }
      ],
      series: series }, data, box);
    window.WS_CHARTS.push(u);
    return u;
  }

  function historyChart(index, calls) {
    // Break the lines across a gap of more than 7 days instead of joining them (review r4).
    var xs = [], temp = [], price = [], trig = [], byDate = {}, prev = null;
    calls.forEach(function (c) { byDate[c.target_date] = c; });
    index.forEach(function (r) {
      var t = Date.parse(r.date + "T00:00:00Z") / 1000;
      if (prev !== null && t - prev > 7 * 86400) { xs.push(prev + 86400); temp.push(null); price.push(null); trig.push(null); }
      var c = byDate[r.date], g = c ? trigger(c) : null;
      xs.push(t); temp.push(r.anomaly_c === undefined ? null : r.anomaly_c); price.push(r.cdw_close === undefined ? null : r.cdw_close);
      trig.push(g && price[price.length - 1] !== null ? { action: g.action, by: g.by, confidence: c.signal_confidence, anomaly: r.anomaly_c } : null);
      prev = t;
    });
    var box = el("div", "chart");
    add(main, el("h3", null, "CDW close and temperature anomaly, with past trigger points"), box);
    if (!xs.length) { add(box, el("p", "mode", "No data in this range.")); return; }
    twoAxis(box, { xs: xs, temp: temp, price: price, trig: trig, tempLabel: "Temperature index anomaly",
      tempAxis: "Temperature anomaly (°C)", priceLabel: "CDW close" });
    if (!temp.some(function (v) { return v !== null; })) add(box, el("p", "mode", "No temperature anomaly in this range yet."));
  }

  function outlookChart(rows) {
    var xs = [], temp = [], price = [], trig = [];
    var close = rows.map(function (c) { return c.last_close; }).filter(function (v) { return v !== null && v !== undefined; })[0];
    close = close === undefined ? null : close;
    rows.forEach(function (c) {
      var g = trigger(c);
      xs.push(Date.parse(c.target_date + "T00:00:00Z") / 1000);
      temp.push(c.forecast_anomaly_c === undefined ? null : c.forecast_anomaly_c);
      price.push(close);
      trig.push(g && close !== null ? { action: g.action, by: g.by, confidence: c.signal_confidence, anomaly: c.forecast_anomaly_c } : null);
    });
    var box = el("div", "chart");
    add(main, el("h3", null, "Next 7 days: forecast anomaly and recommended trigger points"), box);
    twoAxis(box, { xs: xs, temp: temp, price: price, trig: trig, tempLabel: "Forecast anomaly",
      tempAxis: "Forecast anomaly (°C)", priceLabel: "Last close, carried forward (not a forecast)", priceDash: [6, 4] });
    add(box, el("p", "mode", "The price axis shows the last close carried forward; the model gives no price path, so none is drawn."));
  }

  function history() {
    return Promise.all([load("index"), load("calls?horizon=0")]).then(function (res) {
      main.textContent = "";
      add(main, el("h2", null, "History"), el("p", "mode", "The last 400 days of CDW closes and the temperature index anomaly. Dots are the horizon-0 trigger points: filled for an agent call, a ring for a model signal where the agent made none; holds are not drawn. A blank stretch has no data; nothing is joined across it."));
      var rows = (res[0].data || []).slice().sort(function (a, b) { return a.date < b.date ? -1 : 1; });
      historyChart(rows, res[1].data || []);
    });
  }

  function runs() {
    return load("runs").then(function (r) {
      main.textContent = "";
      var t = el("table"), h = el("tr");
      ["as_of", "started_at", "route", "outcome", "duration_s"].forEach(function (k) { h.appendChild(el("th", null, k)); });
      t.appendChild(h);
      (r.data || []).slice().reverse().forEach(function (x) {
        var tr = el("tr");
        ["as_of", "started_at", "route", "outcome", "duration_s"].forEach(function (k) { tr.appendChild(el("td", null, x[k])); });
        t.appendChild(tr);
      });
      add(main, el("h2", null, "Agent runs"), t);
    });
  }

  function route() {
    var h = decodeURIComponent(location.hash || "");
    var m = h.match(/^#\/call\/(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\/(\d{4}-\d{2}-\d{2})$/);
    var p = m ? callPage(m[1], m[2]) : h === "#/history" ? history() : h === "#/runs" ? runs() : null;
    if (!p) { if (h !== "#/outlook") { location.hash = "#/outlook"; return; } p = outlook(); }
    p.catch(function (e) { main.textContent = ""; add(main, el("p", null, "Could not load: " + e.message)); });
  }

  var mode = document.getElementById("mode");
  mode.textContent = SNAP
    ? "Static snapshot built " + SNAP.built_at + ". Integrity is shown as of the snapshot; after 75 minutes the live state is unknown. Live drill-down is not available here. A viewer clock up to 5 minutes behind the snapshot is tolerated."
    : "Live App over the hourly snapshot; integrity is computed as you view it.";
  window.addEventListener("hashchange", route);
  route();
})();
