(() => {
  "use strict";

  // ---------- i18n ----------
  const T = {
    zh: {
      title: "市场情绪仪表盘", updated: "更新于", overview: "市场概览",
      lede: "每个市场综合多项指标，换算成 0–100 分：0 代表极度恐慌，100 代表极度贪婪。每小时更新。",
      trend: "情绪走势", detail: "分项指标与新闻", method: "方法说明",
      showTable: "表格", showChart: "图表",
      disclaimer: "仅供参考，不构成投资建议。数据来自公开来源，可能有延迟或错误。",
      labels: { extreme_fear: "极度恐慌", fear: "恐慌", neutral: "中性", greed: "贪婪", extreme_greed: "极度贪婪" },
      d1: "1日", d7: "1周", d30: "1月", asOf: "数据日期",
      components: "分项指标", news: "新闻情绪", headlines: "条新闻",
      positive: "正面", negative: "负面", neutralN: "中性",
      unavailable: "暂不可用", score: "得分", date: "日期",
      noNews: "暂无新闻", ago: { m: "分钟前", h: "小时前", d: "天前" },
      noteHourly: "7D 为每小时快照；3M / 1Y 为每日值。早于上线日期的部分由价格类指标回填，不含新闻情绪。",
      noteDaily: "每日值。早于上线日期的部分由价格类指标回填，不含新闻情绪。",
      greedZone: "贪婪", fearZone: "恐慌",
      loadError: "数据加载失败，请稍后刷新。",
    },
    en: {
      title: "Market Mood Monitor", updated: "Updated", overview: "Overview",
      lede: "Each market blends several indicators into a 0–100 score: 0 is extreme fear, 100 is extreme greed. Updated hourly.",
      trend: "Sentiment over time", detail: "Indicators & news", method: "Methodology",
      showTable: "Table", showChart: "Chart",
      disclaimer: "For information only, not investment advice. Data comes from public sources and may be delayed or wrong.",
      labels: { extreme_fear: "Extreme fear", fear: "Fear", neutral: "Neutral", greed: "Greed", extreme_greed: "Extreme greed" },
      d1: "1D", d7: "1W", d30: "1M", asOf: "As of",
      components: "Indicators", news: "News sentiment", headlines: "headlines",
      positive: "Positive", negative: "Negative", neutralN: "Neutral",
      unavailable: "Unavailable", score: "Score", date: "Date",
      noNews: "No headlines", ago: { m: "min ago", h: "h ago", d: "d ago" },
      noteHourly: "7D shows hourly snapshots; 3M / 1Y show daily values. Days before launch are backfilled from price-based indicators only (no news).",
      noteDaily: "Daily values. Days before launch are backfilled from price-based indicators only (no news).",
      greedZone: "Greed", fearZone: "Fear",
      loadError: "Could not load data. Please refresh later.",
    },
  };

  const METHOD = {
    zh: `
<p><strong>打分方式。</strong>每个指标先换算成 0–100 分：大多数指标取当前值在过去约 3 年历史中的百分位（例如 VIX 处在历史最高的 10%，就得 10 分恐慌分）；本身就是 0–100 的指标（加密恐惧贪婪指数、RSI、上涨家数占比、涨跌停比）直接采用。市场总分是各分项的等权平均，缺失的分项不参与计算。</p>
<p><strong>区间。</strong>0–24 极度恐慌 · 25–44 恐慌 · 45–54 中性 · 55–74 贪婪 · 75–100 极度贪婪。</p>
<ul>
  <li><strong>美股：</strong>标普500 动量、VIX、VIX 期限结构、股债避险需求、垃圾债利差、行业广度、新闻情绪。</li>
  <li><strong>A股：</strong>沪深300 动量、两市成交活跃度、波动率、融资余额变化、上涨家数占比、涨跌停比、封板率、最高连板、新闻情绪。</li>
  <li><strong>加密货币：</strong>alternative.me 恐惧贪婪指数、比特币动量、永续合约资金费率、比特币隐含波动率 DVOL、新闻情绪。</li>
  <li><strong>黄金：</strong>金价动量、RSI、CFTC 投机资金净多头、黄金波动率 GVZ、新闻情绪。</li>
</ul>
<p><strong>新闻情绪。</strong>每小时抓取过去一天的 Google News 标题（A股用中文，其余用英文），用开源的 FinBERT 金融情绪模型（英文 ProsusAI/finbert，中文 yiyanghkust/finbert-tone-chinese）判断每条标题的正面 / 负面概率，得分 = 正面概率 ÷ (正面 + 负面概率)。</p>
<p><strong>数据来源。</strong>Yahoo Finance、FRED、CBOE（经 Yahoo）、新浪财经、东方财富、alternative.me、Hyperliquid、Deribit、CFTC、Google News。所有数据均为公开数据，部分有 15 分钟以上延迟；CFTC 持仓每周更新，融资余额每日更新。</p>`,
    en: `
<p><strong>Scoring.</strong> Each indicator is turned into a 0–100 score. Most use the percentile of today's value within roughly the past 3 years (if VIX is in its highest 10%, it scores 10 — fearful). Indicators that are already on a 0–100 scale (Crypto Fear &amp; Greed, RSI, advancers share, limit-up ratio) are used as is. A market's score is the equal-weight average of its available indicators.</p>
<p><strong>Bands.</strong> 0–24 extreme fear · 25–44 fear · 45–54 neutral · 55–74 greed · 75–100 extreme greed.</p>
<ul>
  <li><strong>US stocks:</strong> S&amp;P 500 momentum, VIX, VIX term structure, stock-vs-bond safe-haven demand, junk bond spread, sector breadth, news.</li>
  <li><strong>China A-shares:</strong> CSI 300 momentum, turnover, volatility, margin debt change, advancers share, limit-up vs limit-down, limit-up seal rate, highest limit-up streak, news.</li>
  <li><strong>Crypto:</strong> alternative.me Fear &amp; Greed, Bitcoin momentum, perpetual funding rate, Bitcoin implied volatility (DVOL), news.</li>
  <li><strong>Gold:</strong> gold momentum, RSI, CFTC managed-money net long, gold volatility (GVZ), news.</li>
</ul>
<p><strong>News sentiment.</strong> Every hour the past day's Google News headlines are collected (Chinese for A-shares, English otherwise) and scored by the open-source FinBERT financial sentiment model (ProsusAI/finbert for English, yiyanghkust/finbert-tone-chinese for Chinese). Score = positive probability ÷ (positive + negative probability).</p>
<p><strong>Sources.</strong> Yahoo Finance, FRED, CBOE (via Yahoo), Sina Finance, Eastmoney, alternative.me, Hyperliquid, Deribit, CFTC, Google News. All public; some are delayed 15+ minutes; CFTC positioning is weekly and margin debt is daily.</p>`,
  };

  const MARKET_COLOR = { us: "--m-us", cn: "--m-cn", crypto: "--m-crypto", gold: "--m-gold" };
  const BANDS = [
    { from: 0, to: 25, key: "extreme_fear", v: "--fear-2" },
    { from: 25, to: 45, key: "fear", v: "--fear-1" },
    { from: 45, to: 55, key: "neutral", v: "--neutral" },
    { from: 55, to: 75, key: "greed", v: "--greed-1" },
    { from: 75, to: 100, key: "extreme_greed", v: "--greed-2" },
  ];

  const state = {
    lang: localStorage.getItem("lang") || ((navigator.language || "").toLowerCase().startsWith("zh") ? "zh" : "en"),
    range: localStorage.getItem("range") || "3m",
    market: "us",
    table: false,
    latest: null,
    history: null,
  };

  const $ = (s) => document.querySelector(s);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const t = (k) => T[state.lang][k];
  const name = (o) => (o ? o[state.lang] || o.en : "");
  const bandOf = (s) => BANDS.find((b) => s < b.to) || BANDS[BANDS.length - 1];

  // Build DOM safely: strings become text nodes, never HTML.
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === "class") el.className = v;
      else if (k === "style") el.style.cssText = v;
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) {
      if (kid == null || kid === false) continue;
      el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
    }
    return el;
  }
  const SVGNS = "http://www.w3.org/2000/svg";
  function s(tag, attrs, ...kids) {
    const el = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs || {})) if (v != null) el.setAttribute(k, v);
    for (const kid of kids.flat()) {
      if (kid == null) continue;
      el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
    }
    return el;
  }

  // ---------- formatting ----------
  function fmtTime(iso) {
    const d = new Date(iso);
    return d.toLocaleString(state.lang === "zh" ? "zh-CN" : "en-US", {
      month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", timeZoneName: "short",
    });
  }
  function fmtDate(d, withYear) {
    return d.toLocaleDateString(state.lang === "zh" ? "zh-CN" : "en-US",
      withYear ? { year: "numeric", month: "short", day: "numeric" } : { month: "short", day: "numeric" });
  }
  function ago(ts) {
    const m = Math.max(1, Math.round((Date.now() / 1000 - ts) / 60));
    const a = t("ago");
    if (m < 60) return `${m} ${a.m}`;
    if (m < 60 * 48) return `${Math.round(m / 60)} ${a.h}`;
    return `${Math.round(m / 1440)} ${a.d}`;
  }
  function signed(v) {
    if (v == null) return "—";
    const r = Math.round(v);
    return (r > 0 ? "+" : r < 0 ? "−" : "±") + Math.abs(r);
  }

  // ---------- gauge ----------
  function gauge(score) {
    const W = 230, H = 128, cx = W / 2, cy = 116, R = 96, SW = 14;
    const pt = (v, r) => {
      const a = Math.PI * (1 - v / 100);
      return [cx + r * Math.cos(a), cy - r * Math.sin(a)];
    };
    const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, class: "gauge", role: "img",
      "aria-label": `${t("score")} ${score == null ? "—" : Math.round(score)}` });
    const gap = 1.2; // degrees-ish in score units for the 2px surface gap
    for (const b of BANDS) {
      const [x1, y1] = pt(b.from + (b.from ? gap / 2 : 0), R);
      const [x2, y2] = pt(b.to - (b.to < 100 ? gap / 2 : 0), R);
      svg.append(s("path", { d: `M${x1},${y1} A${R},${R} 0 0 1 ${x2},${y2}`, fill: "none",
        stroke: css(b.v), "stroke-width": SW, "stroke-linecap": "butt",
        opacity: score == null || bandOf(score) === b ? 1 : 0.35 }));
    }
    for (const v of [0, 50, 100]) {
      const [x, y] = pt(v, R - SW / 2 - 10);
      svg.append(s("text", { x, y: y + 4, "text-anchor": v === 0 ? "start" : v === 100 ? "end" : "middle",
        "font-size": 10, fill: css("--text-2") }, v));
    }
    if (score != null) {
      const [nx, ny] = pt(score, R - SW / 2 - 4);
      const [bx, by] = pt(score, R + SW / 2 + 2);
      svg.append(s("line", { x1: nx, y1: ny, x2: bx, y2: by, stroke: css("--text"), "stroke-width": 3, "stroke-linecap": "round" }));
    }
    return svg;
  }

  function sparkline(points, colorVar) {
    const W = 240, H = 36, P = 4;
    const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, class: "spark", preserveAspectRatio: "none", "aria-hidden": "true" });
    if (points.length < 2) return svg;
    const x = (i) => P + (i / (points.length - 1)) * (W - 2 * P);
    const y = (v) => H - P - (v / 100) * (H - 2 * P);
    svg.append(s("line", { x1: 0, x2: W, y1: y(50), y2: y(50), stroke: css("--grid"), "stroke-width": 1, "vector-effect": "non-scaling-stroke" }));
    const d = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p[1]).toFixed(1)}`).join("");
    svg.append(s("path", { d, fill: "none", stroke: css(colorVar), "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round", "vector-effect": "non-scaling-stroke" }));
    return svg;
  }

  // ---------- overview ----------
  function renderCards() {
    const box = $("#cards");
    box.replaceChildren();
    for (const m of state.latest.markets) {
      const hist = (state.history.markets[m.key] || {}).daily || [];
      const b = m.score == null ? null : bandOf(m.score);
      const deltas = ["d1", "d7", "d30"].map((k) => {
        const v = m.change ? m.change[k] : null;
        return h("span", null, `${t(k)} `, h("b", null, signed(v)));
      });
      const card = h("button", {
        type: "button", class: "card", "aria-current": state.market === m.key ? "true" : "false",
        onclick: () => { selectMarket(m.key); $("#detail-h").scrollIntoView({ behavior: "smooth", block: "start" }); },
      },
        h("div", { class: "card-head" },
          h("span", { class: "card-name" }, h("i", { class: "swatch", style: `background:var(${MARKET_COLOR[m.key]})` }), name(m.name)),
          h("span", { class: "card-date" }, `${t("asOf")} ${m.as_of || "—"}`)),
        gauge(m.score),
        h("div", { class: "gauge-score" },
          h("div", { class: "num" }, m.score == null ? "—" : Math.round(m.score)),
          b ? h("div", { class: "chip" }, h("i", { style: `background:var(${b.v})` }), t("labels")[b.key]) : null),
        h("div", { class: "deltas" }, deltas),
        sparkline(hist.slice(-90), MARKET_COLOR[m.key]),
      );
      box.append(card);
    }
    const leg = $("#scale-legend");
    leg.replaceChildren(...BANDS.map((b) => h("span", null, h("i", { style: `background:var(${b.v})` }),
      `${t("labels")[b.key]} ${b.from}–${b.to === 100 ? 100 : b.to - 1}`)));
  }

  // ---------- trend chart ----------
  function seriesFor(range) {
    const out = [];
    const now = Date.now();
    for (const m of state.latest.markets) {
      const hm = state.history.markets[m.key] || {};
      let pts;
      if (range === "7d") {
        pts = (hm.hourly || []).map(([iso, v]) => [new Date(iso).getTime(), v]);
      } else {
        const days = range === "3m" ? 92 : 366;
        pts = (hm.daily || []).map(([d, v]) => [Date.parse(d + "T00:00:00Z"), v])
          .filter(([x]) => x >= now - days * 864e5);
      }
      out.push({ key: m.key, name: name(m.name), color: `var(${MARKET_COLOR[m.key]})`, colorVar: MARKET_COLOR[m.key], pts });
    }
    return out;
  }

  function renderTrend() {
    const series = seriesFor(state.range);
    $("#trend-legend").replaceChildren(...series.map((se) =>
      h("span", null, h("i", { style: `background:${se.color}` }), se.name)));
    $("#trend-note").textContent = state.range === "7d" ? t("noteHourly") : t("noteDaily");
    $("#table-toggle").textContent = state.table ? t("showChart") : t("showTable");
    $("#table-toggle").setAttribute("aria-pressed", String(state.table));
    $("#trend-chart").hidden = state.table;
    $("#trend-table").hidden = !state.table;
    if (state.table) return renderTable(series);
    drawLines($("#trend-chart"), series);
  }

  function renderTable(series) {
    const rows = new Map();
    const hourly = state.range === "7d";
    for (const se of series) for (const [x, v] of se.pts) {
      const k = hourly ? fmtTime(new Date(x).toISOString()) : new Date(x).toISOString().slice(0, 10);
      if (!rows.has(x)) rows.set(x, { k, vals: {} });
      rows.get(x).vals[se.key] = v;
    }
    const sorted = [...rows.entries()].sort((a, b) => b[0] - a[0]);
    const table = h("table", null,
      h("thead", null, h("tr", null, h("th", null, t("date")), series.map((se) => h("th", null, se.name)))),
      h("tbody", null, sorted.map(([, r]) => h("tr", null, h("td", null, r.k),
        series.map((se) => h("td", null, r.vals[se.key] == null ? "—" : Math.round(r.vals[se.key])))))));
    $("#trend-table").replaceChildren(table);
  }

  function drawLines(box, series) {
    const W = Math.max(320, box.clientWidth), H = W < 600 ? 260 : 320;
    const M = { l: 34, r: W < 600 ? 12 : (state.lang === "zh" ? 84 : 128), t: 12, b: 26 };
    const all = series.flatMap((se) => se.pts.map((p) => p[0]));
    box.replaceChildren();
    if (!all.length) return;
    const x0 = Math.min(...all), x1 = Math.max(...all) || x0 + 1;
    const X = (x) => M.l + ((x - x0) / Math.max(1, x1 - x0)) * (W - M.l - M.r);
    const Y = (v) => M.t + (1 - v / 100) * (H - M.t - M.b);
    const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img", tabindex: 0,
      "aria-label": `${t("trend")} (0–100)` });

    // zone tint + gridlines
    svg.append(s("rect", { x: M.l, y: Y(100), width: W - M.l - M.r, height: Y(75) - Y(100), fill: css("--greed-2"), opacity: 0.05 }));
    svg.append(s("rect", { x: M.l, y: Y(25), width: W - M.l - M.r, height: Y(0) - Y(25), fill: css("--fear-2"), opacity: 0.05 }));
    for (const v of [0, 25, 50, 75, 100]) {
      svg.append(s("line", { x1: M.l, x2: W - M.r, y1: Y(v), y2: Y(v), stroke: v === 0 ? css("--axis") : css("--grid"), "stroke-width": 1 }));
      svg.append(s("text", { x: M.l - 8, y: Y(v) + 4, "text-anchor": "end" }, v));
    }
    if (W >= 600) {
      svg.append(s("text", { x: M.l + 6, y: Y(100) + 14 }, t("greedZone")));
      svg.append(s("text", { x: M.l + 6, y: Y(0) - 6 }, t("fearZone")));
    }
    // x ticks
    const span = x1 - x0, hourly = state.range === "7d";
    const n = Math.max(2, Math.min(7, Math.floor((W - M.l - M.r) / 110)));
    for (let i = 0; i <= n; i++) {
      const x = x0 + (span * i) / n;
      const d = new Date(x);
      const label = hourly ? d.toLocaleDateString(state.lang === "zh" ? "zh-CN" : "en-US", { month: "numeric", day: "numeric" })
        : fmtDate(d, state.range === "1y" && (i === 0 || d.getUTCMonth() === 0));
      svg.append(s("text", { x: X(x), y: H - 6, "text-anchor": i === 0 ? "start" : i === n ? "end" : "middle" }, label));
    }
    // lines
    for (const se of series) {
      if (!se.pts.length) continue;
      let d = "", prev = null;
      for (const [x, v] of se.pts) {
        const gapBreak = prev && x - prev > (hourly ? 6 * 3600e3 : 6 * 864e5);
        d += `${!d || gapBreak ? "M" : "L"}${X(x).toFixed(1)},${Y(v).toFixed(1)}`;
        prev = x;
      }
      svg.append(s("path", { d, fill: "none", stroke: css(se.colorVar), "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
      const [lx, lv] = se.pts[se.pts.length - 1];
      svg.append(s("circle", { cx: X(lx), cy: Y(lv), r: 4, fill: css(se.colorVar), stroke: css("--surface"), "stroke-width": 2 }));
    }
    // end labels (wide screens only), nudged apart when close
    if (W >= 600) {
      const ends = series.filter((se) => se.pts.length).map((se) => ({ se, y: Y(se.pts[se.pts.length - 1][1]), v: se.pts[se.pts.length - 1][1] }))
        .sort((a, b) => a.y - b.y);
      for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
      for (const e of ends) svg.append(s("text", { x: W - M.r + 8, y: e.y + 4, fill: css("--text"), "font-weight": 600 }, `${Math.round(e.v)} ${e.se.name}`));
    }

    // crosshair + tooltip
    const cross = s("line", { y1: M.t, y2: H - M.b, stroke: css("--axis"), "stroke-width": 1, visibility: "hidden" });
    const dots = series.map((se) => s("circle", { r: 4, fill: css(se.colorVar), stroke: css("--surface"), "stroke-width": 2, visibility: "hidden" }));
    svg.append(cross, ...dots);
    const xs = [...new Set(all)].sort((a, b) => a - b);
    const tip = $("#tooltip");
    let idx = xs.length - 1;
    const valueAt = (se, x) => {
      let best = null;
      for (const p of se.pts) { if (p[0] <= x) best = p; else break; }
      if (best && x - best[0] > (hourly ? 3 * 3600e3 : 4 * 864e5)) return null;
      return best;
    };
    function show(i, clientX, clientY) {
      idx = Math.max(0, Math.min(xs.length - 1, i));
      const x = xs[idx];
      cross.setAttribute("x1", X(x)); cross.setAttribute("x2", X(x)); cross.setAttribute("visibility", "visible");
      const rows = [];
      series.forEach((se, k) => {
        const p = valueAt(se, x);
        if (p) { dots[k].setAttribute("cx", X(p[0])); dots[k].setAttribute("cy", Y(p[1])); dots[k].setAttribute("visibility", "visible"); }
        else dots[k].setAttribute("visibility", "hidden");
        rows.push({ se, v: p ? p[1] : null });
      });
      rows.sort((a, b) => (b.v ?? -1) - (a.v ?? -1));
      const d = new Date(x);
      tip.replaceChildren(
        h("div", { class: "tt-date" }, hourly ? fmtTime(d.toISOString()) : fmtDate(d, true)),
        ...rows.map((r) => h("div", { class: "tt-row" },
          h("span", null, h("i", { style: `background:${r.se.color}` }), r.se.name),
          h("b", null, r.v == null ? "—" : `${Math.round(r.v)} · ${t("labels")[bandOf(r.v).key]}`))));
      tip.hidden = false;
      const rect = svg.getBoundingClientRect();
      const px = clientX ?? rect.left + (X(x) / W) * rect.width;
      const py = clientY ?? rect.top + 40;
      const tw = tip.offsetWidth;
      tip.style.left = `${px + 14 + tw > window.innerWidth ? px - tw - 14 : px + 14}px`;
      tip.style.top = `${Math.max(8, py - 20)}px`;
    }
    function hide() {
      cross.setAttribute("visibility", "hidden"); dots.forEach((d) => d.setAttribute("visibility", "hidden")); tip.hidden = true;
    }
    const nearest = (px) => {
      const x = x0 + ((px - M.l) / (W - M.l - M.r)) * (x1 - x0);
      let lo = 0, hi = xs.length - 1;
      while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (xs[mid] < x) lo = mid; else hi = mid; }
      return Math.abs(xs[lo] - x) < Math.abs(xs[hi] - x) ? lo : hi;
    };
    svg.addEventListener("pointermove", (e) => {
      const r = svg.getBoundingClientRect();
      show(nearest(((e.clientX - r.left) / r.width) * W), e.clientX, e.clientY);
    });
    svg.addEventListener("pointerleave", hide);
    svg.addEventListener("blur", hide);
    svg.addEventListener("focus", () => show(idx));
    svg.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft") { show(idx - 1); e.preventDefault(); }
      if (e.key === "ArrowRight") { show(idx + 1); e.preventDefault(); }
      if (e.key === "Escape") hide();
    });
    box.append(svg);
  }

  // ---------- detail ----------
  function selectMarket(key) {
    state.market = key;
    renderCards();
    renderTabs();
    renderDetail();
  }

  function renderTabs() {
    const box = $("#tabs");
    box.replaceChildren(...state.latest.markets.map((m) => h("button", {
      type: "button", role: "tab", class: "tab", "aria-selected": String(m.key === state.market),
      onclick: () => selectMarket(m.key),
    }, h("i", { class: "swatch", style: `background:var(${MARKET_COLOR[m.key]})` }), name(m.name),
      m.score == null ? null : ` ${Math.round(m.score)}`)));
  }

  function renderDetail() {
    const m = state.latest.markets.find((x) => x.key === state.market);
    if (!m) return;
    const meters = h("ul", { class: "meters" }, m.components.map((c) => h("li", { class: "meter" },
      h("div", { class: "meter-top" },
        h("span", { class: "meter-name" }, name(c.name)),
        h("span", { class: "meter-val" }, c.key === "news" && c.extra
          ? `${t("positive")} ${c.extra.positive} · ${t("negative")} ${c.extra.negative}` : (c.value ?? ""), c.score == null ? null : h("b", null, Math.round(c.score)))),
      c.score == null
        ? h("p", { class: "meter-na" }, t("unavailable"))
        : h("div", { class: "meter-bar", role: "meter", "aria-valuemin": 0, "aria-valuemax": 100, "aria-valuenow": Math.round(c.score),
            "aria-label": `${name(c.name)} ${Math.round(c.score)}` },
          h("span", { class: "pin", style: `left:${c.score}%` })),
      h("p", { class: "meter-desc" }, name(c.desc), c.as_of && c.key !== "news" ? ` (${c.as_of})` : ""))));

    const nc = m.news_counts;
    let summary = null;
    if (nc && nc.n) {
      const parts = [["positive", nc.positive, "--pos"], ["neutralN", nc.neutral, "--neutral"], ["negative", nc.negative, "--neg"]];
      summary = h("div", { class: "news-summary" },
        h("div", { class: "segbar", role: "img", "aria-label": parts.map(([k, n]) => `${t(k)} ${n}`).join(", ") },
          parts.filter(([, n]) => n > 0).map(([, n, v]) => h("i", { style: `flex:${n};background:var(${v})` }))),
        h("div", { class: "news-counts" }, `${nc.n} ${t("headlines")}`,
          parts.map(([k, n, v]) => h("span", null, h("i", { style: `background:var(${v})` }), `${t(k)} ${n}`))));
    }
    const tagFor = (snt) => snt === "positive" ? ["positive", "--pos"] : snt === "negative" ? ["negative", "--neg"] : ["neutralN", "--neutral"];
    const newsList = m.news && m.news.length
      ? h("ul", { class: "news" }, m.news.map((n) => {
          const [k, v] = tagFor(n.sentiment);
          const safe = /^https?:\/\//.test(n.link || "") ? n.link : null;
          return h("li", null,
            h("span", { class: "tag" }, h("i", { style: `background:var(${v})` }), t(k)),
            h("div", null,
              safe ? h("a", { href: safe, target: "_blank", rel: "noopener noreferrer" }, n.title) : h("span", null, n.title),
              h("div", { class: "meta" }, [n.source, ago(n.ts)].filter(Boolean).join(" · "))));
        }))
      : h("p", { class: "meter-na" }, t("noNews"));

    $("#detail").replaceChildren(h("div", { class: "detail-grid" },
      h("div", null, h("h3", null, t("components")), meters),
      h("div", null, h("h3", null, t("news")), summary, newsList)));
  }

  // ---------- chrome ----------
  function applyLang() {
    document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";
    document.title = state.lang === "zh" ? "市场情绪仪表盘 · Market Mood Monitor" : "Market Mood Monitor · 市场情绪仪表盘";
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang)));
    $("#method-body").innerHTML = METHOD[state.lang]; // static, authored above
  }

  function renderAll() {
    applyLang();
    document.querySelectorAll("[data-range]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.range === state.range)));
    if (!state.latest) return;
    $("#updated").textContent = fmtTime(state.latest.generated_at);
    $("#updated").setAttribute("datetime", state.latest.generated_at);
    renderCards();
    renderTrend();
    renderTabs();
    renderDetail();
  }

  function setupControls() {
    document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => {
      state.lang = b.dataset.lang; localStorage.setItem("lang", state.lang); renderAll();
    }));
    document.querySelectorAll("[data-range]").forEach((b) => b.addEventListener("click", () => {
      state.range = b.dataset.range; localStorage.setItem("range", state.range); renderAll();
    }));
    $("#table-toggle").addEventListener("click", () => { state.table = !state.table; renderTrend(); });
    const saved = localStorage.getItem("theme");
    if (saved) document.documentElement.dataset.theme = saved;
    $("#theme-btn").addEventListener("click", () => {
      const dark = document.documentElement.dataset.theme
        ? document.documentElement.dataset.theme === "dark"
        : matchMedia("(prefers-color-scheme: dark)").matches;
      const next = dark ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("theme", next);
      renderAll();
    });
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", renderAll);
    let rt;
    window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => state.latest && renderTrend(), 150); });
  }

  async function load() {
    const bust = `?t=${Math.floor(Date.now() / 300000)}`; // refresh at most every 5 minutes
    document.body.classList.toggle("loading", !!state.latest);
    try {
      const [latest, history] = await Promise.all([
        fetch(`data/latest.json${bust}`).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }),
        fetch(`data/history.json${bust}`).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }),
      ]);
      state.latest = latest; state.history = history;
      renderAll();
    } catch (e) {
      if (!state.latest) $("#cards").replaceChildren(h("p", { class: "meter-na" }, t("loadError")));
    } finally {
      document.body.classList.remove("loading");
    }
  }

  setupControls();
  renderAll();
  load();
  setInterval(load, 10 * 60 * 1000);
})();
