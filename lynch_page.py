"""彼得·林奇基本面选股页面：reports/lynch.html（主页面顶部“林奇基本面”按钮打开）。"""
from __future__ import annotations

import html

import lynch_market
import lynch_strategy
from market_page import CSS as BASE_CSS

CSS = BASE_CSS + """
.intro { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 20px; }
.intro .card { padding: 16px; font-size: 13.5px; }
.intro b { display: block; font-size: 14px; margin-bottom: 4px; }
.funnel { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 16px; font-size: 13px; }
.funnel .st { background: var(--card); border: 1px solid var(--line); border-radius: 8px; padding: 5px 10px; }
.funnel .st b { font-variant-numeric: tabular-nums; margin-right: 4px; }
.funnel .st.last { border-color: var(--accent); color: var(--accent); }
.funnel .ar { color: var(--muted); }

.ly { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
.ly th { text-align: right; font-size: 12px; font-weight: 600; color: var(--muted); padding: 0 9px 10px;
  border-bottom: 1px solid var(--line); white-space: nowrap; }
.ly td { text-align: right; padding: 12px 9px; border-bottom: 1px solid var(--line); white-space: nowrap; vertical-align: middle; }
.ly th:nth-child(-n+2), .ly td:nth-child(-n+2) { text-align: left; }
.ly tr:last-child td { border-bottom: 0; }
.ly th[title] { cursor: help; text-decoration: underline dotted; text-underline-offset: 3px; }
.ly .rank { color: var(--muted); width: 26px; }
.ly td.name { white-space: normal; min-width: 200px; max-width: 300px; }
.ly .name a { color: var(--ink); font-weight: 650; text-decoration: none; }
.ly .name a:hover { color: var(--accent); }
.ly .tk { margin-left: 6px; font-size: 12px; font-weight: 600; color: var(--accent); }
.ly .ind { display: block; font-size: 12px; color: var(--muted); }
.chip { display: inline-block; font-size: 11px; font-weight: 600; padding: 1px 7px; border-radius: 6px; margin-top: 4px; }
.chip.fast { background: var(--up-bg); color: var(--up); }
.chip.stal { background: var(--line); color: var(--ink); }
.chip.hot { background: var(--amber-bg); color: var(--amber); }
.chip.ok { background: var(--up-bg); color: var(--up); }
.acc { display: inline-block; font-size: 12px; font-weight: 700; padding: 2px 8px; border-radius: 999px; margin-top: 3px; }
.acc.强 { background: var(--up-bg); color: var(--up); }
.acc.有 { background: var(--amber-bg); color: var(--amber); }
.acc.弱 { background: var(--line); color: var(--muted); }
.bars { display: inline-block; vertical-align: middle; margin-right: 6px; }
.bars rect { fill: var(--accent); opacity: .75; }
.bars rect:last-child { opacity: 1; }
.good { color: var(--up); font-weight: 650; } .warn { color: var(--amber); font-weight: 650; } .bad { color: var(--down); }
.view { display: inline-block; font-size: 13px; font-weight: 600; color: var(--accent); text-decoration: none;
  border: 1px solid var(--line); border-radius: 8px; padding: 5px 10px; background: var(--card); }
.view:hover, .view:focus-visible { border-color: var(--accent); background: var(--accent); color: var(--card); outline: none; }
.view.sm { font-size: 12px; padding: 3px 8px; margin-top: 4px; }
.tblwrap { overflow-x: auto; }

.tip-wrap { position: relative; display: inline-block; }
.tip { display: none; position: absolute; right: 0; top: calc(100% + 8px); z-index: 20;
  width: min(460px, calc(100vw - 32px)); max-height: 70vh; overflow-y: auto; text-align: left; white-space: normal;
  background: var(--card); color: var(--ink); border: 1px solid var(--line); border-radius: 12px;
  padding: 16px 18px; font-size: 13px; font-weight: 400; line-height: 1.6; box-shadow: 0 12px 32px rgba(0, 0, 0, .14); }
.tip-wrap:hover .tip, .tip-wrap:focus-within .tip, .tip-wrap.open .tip { display: block; }
.tip::before { content: ""; position: absolute; top: -8px; left: 0; right: 0; height: 8px; }
.tip h4 { font-size: 13px; margin: 0 0 6px; color: var(--muted); }
.tip h4:not(:first-child) { margin-top: 12px; }
.tip ul { margin: 0; padding-left: 18px; } .tip li { margin: 3px 0; }
.moat ol { margin: 8px 0 0; padding-left: 20px; font-size: 14px; } .moat li { margin: 6px 0; }
.note { margin-top: 12px; font-size: 12.5px; color: var(--muted); }
footer { margin-top: 32px; font-size: 12px; color: var(--muted); }


:root { --p1: #c23b32; --p1-bg: #fbe7e5; --p2: #12805c; --p2-bg: #e3f3ec; --p3: #1f4fd1; --p3-bg: #e6ecfb; --p4: #a86400; --p4-bg: #fdf0d9; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --p1: #f0776d; --p1-bg: #43201d; --p2: #4cc794; --p2-bg: #163a2b; --p3: #8aa8ff; --p3-bg: #1c2645; --p4: #f2b45a; --p4-bg: #3c2c12; } }
:root[data-theme="dark"] { --p1: #f0776d; --p1-bg: #43201d; --p2: #4cc794; --p2-bg: #163a2b; --p3: #8aa8ff; --p3-bg: #1c2645; --p4: #f2b45a; --p4-bg: #3c2c12; }
.lbaro, .iron { margin-top: 20px; }
.lb-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
.lb-head h2 { margin: 0; font-size: 17px; }
.lb-now { font-size: 15px; } .lb-now b { font-size: 17px; }
.lb-tag { display: inline-block; margin-left: 8px; font-size: 12px; font-weight: 700; padding: 2px 8px; border-radius: 6px;
  background: var(--ink); color: var(--card); }
.lb-bar { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.lseg { position: relative; border: 2px solid transparent; border-radius: 12px; padding: 12px 12px 10px; font-size: 12.5px; }
.lseg .ic { font-size: 20px; }
.lseg .nm { font-size: 14.5px; font-weight: 700; margin-top: 2px; }
.lseg .sb { font-size: 12px; font-weight: 600; opacity: .85; }
.lseg .ft { color: var(--muted); margin-top: 6px; line-height: 1.5; }
.lseg .cnt { margin-top: 8px; font-size: 11.5px; color: var(--muted); font-variant-numeric: tabular-nums; }
.lseg .flag { position: absolute; top: -10px; right: 10px; font-size: 11px; font-weight: 700; padding: 1px 8px; border-radius: 999px; color: var(--card); }
.lseg.near { border-style: dashed; }
.lseg.p1 { background: var(--p1-bg); } .lseg.p1 .nm, .lseg.p1 .sb { color: var(--p1); } .lseg.p1.cur, .lseg.p1.near { border-color: var(--p1); } .lseg.p1 .flag { background: var(--p1); }
.lseg.p2 { background: var(--p2-bg); } .lseg.p2 .nm, .lseg.p2 .sb { color: var(--p2); } .lseg.p2.cur, .lseg.p2.near { border-color: var(--p2); } .lseg.p2 .flag { background: var(--p2); }
.lseg.p3 { background: var(--p3-bg); } .lseg.p3 .nm, .lseg.p3 .sb { color: var(--p3); } .lseg.p3.cur, .lseg.p3.near { border-color: var(--p3); } .lseg.p3 .flag { background: var(--p3); }
.lseg.p4 { background: var(--p4-bg); } .lseg.p4 .nm, .lseg.p4 .sb { color: var(--p4); } .lseg.p4.cur, .lseg.p4.near { border-color: var(--p4); } .lseg.p4 .flag { background: var(--p4); }
.lb-axis { margin: 8px 0 0; font-size: 12px; color: var(--muted); }
.lb-why { margin-top: 14px; font-size: 13px; }
.lb-why .row { margin: 6px 0; }
.ck { display: inline-block; margin: 3px 6px 3px 0; padding: 2px 8px; border-radius: 6px; font-size: 12.5px; font-variant-numeric: tabular-nums; }
.ck.y { background: var(--up-bg); color: var(--up); } .ck.n { background: var(--bg); color: var(--muted); }
.lb-action { margin-top: 14px; padding: 14px 16px; border-radius: 10px; border-left: 5px solid var(--line); background: var(--bg); font-size: 14px; }
.lbaro.s1 .lb-action { border-left-color: var(--p1); } .lbaro.s2 .lb-action { border-left-color: var(--p2); }
.lbaro.s3 .lb-action { border-left-color: var(--p3); } .lbaro.s4 .lb-action { border-left-color: var(--p4); }
.lbaro.tr .lb-action { border-left-color: var(--amber); }
.lb-action h3 { margin: 0 0 6px; font-size: 14px; }
.lb-action p { margin: 4px 0; }
.tkr { display: inline-block; font-size: 12px; font-weight: 700; color: var(--accent); background: var(--card); border: 1px solid var(--line);
  border-radius: 6px; padding: 1px 7px; margin: 2px 4px 2px 0; text-decoration: none; }
.tkr:hover { border-color: var(--accent); }

.iron .lb-tag.up { background: var(--up); } .iron .lb-tag.down { background: var(--down); } .iron .lb-tag.mixed { background: var(--amber); }
.ir-idx { font-size: 13px; margin: 4px 0; } .ir-idx b { display: inline-block; min-width: 44px; }
.ir-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 14px; }
.ir { position: relative; border: 2px solid var(--line); border-radius: 12px; padding: 14px 16px; font-size: 13.5px; opacity: .7; }
.ir.on { opacity: 1; }
.ir.down.on { border-color: var(--down); background: var(--down-bg); } .ir.up.on { border-color: var(--up); background: var(--up-bg); }
.ir h3 { margin: 0 0 4px; font-size: 14.5px; }
.ir .cond { color: var(--muted); font-size: 12.5px; margin-bottom: 8px; }
.ir p { margin: 4px 0; }
.ir .flag { position: absolute; top: -10px; right: 12px; font-size: 11px; font-weight: 700; padding: 1px 8px; border-radius: 999px; color: var(--card); }
.ir.down .flag { background: var(--down); } .ir.up .flag { background: var(--up); }
.ir-mixed { margin-top: 12px; font-size: 13px; padding: 10px 14px; border-radius: 10px; background: var(--amber-bg); color: var(--amber); font-weight: 600; }
.ir-foot { margin-top: 12px; font-size: 12.5px; color: var(--muted); }

.strat { margin-top: 16px; }
.strat h3 { margin: 0 0 8px; font-size: 15px; }
.stabs { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
.stab { font: inherit; font-size: 13px; cursor: pointer; background: var(--card); color: var(--muted); border: 1px solid var(--line);
  border-radius: 999px; padding: 4px 12px; }
.stab:hover { border-color: var(--accent); color: var(--ink); }
.stab[aria-selected="true"] { background: var(--ink); color: var(--card); border-color: var(--ink); font-weight: 650; }
.stab .now { font-size: 10.5px; font-weight: 700; margin-left: 4px; color: var(--amber); }
.spanel[hidden] { display: none; }
.spanel .si { font-size: 13.5px; margin: 0 0 10px; }
.st-tbl { width: 100%; border-collapse: collapse; font-size: 13.5px; table-layout: fixed; }
.st-tbl th, .st-tbl td { white-space: normal; overflow-wrap: anywhere; text-align: left; }
.st-tbl th { text-align: left; font-size: 12px; color: var(--muted); font-weight: 600; padding: 0 10px 8px; border-bottom: 1px solid var(--line); }
.st-tbl td { vertical-align: top; padding: 12px 10px; border-bottom: 1px solid var(--line); line-height: 1.6; }
.st-tbl tr:last-child td { border-bottom: 0; }
.st-tbl .c1 { width: 22%; font-weight: 700; } .st-tbl .c1 .n { color: var(--muted); margin-right: 4px; }
.st-tbl .c2 { width: 38%; } .st-tbl th:nth-child(1) { width: 22%; } .st-tbl th:nth-child(2) { width: 38%; } .st-tbl .c2 b { display: block; }
.st-tbl .c3 .case { display: block; } .st-tbl .c3 .dir { display: block; margin-top: 4px; color: var(--muted); }
.st-tbl .live { display: block; margin-top: 6px; font-size: 12.5px; }
.st-tbl .live .lbl { color: var(--muted); margin-right: 4px; }
.st-tbl .live .none { color: var(--muted); }
.tkr.core { color: var(--ink); }
.st-tbl tr.more td { padding-top: 0; }
.st-more { background: var(--bg); border-radius: 10px; padding: 12px 14px; }
.st-rules { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; font-size: 13px; }
.st-rules b { display: block; font-size: 12px; margin-bottom: 2px; }
.st-rules .r-buy b { color: var(--up); } .st-rules .r-exit b { color: var(--accent); } .st-rules .r-trap b { color: var(--down); }
.cand { width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 12.5px; font-variant-numeric: tabular-nums; table-layout: auto; }
.cand th { text-align: right; font-size: 11.5px; color: var(--muted); font-weight: 600; padding: 0 8px 6px; border-bottom: 1px solid var(--line); white-space: nowrap; }
.cand td { text-align: right; padding: 6px 8px; border-bottom: 1px solid var(--line); white-space: nowrap; }
.cand th:first-child, .cand td:first-child { text-align: left; white-space: normal; }
.cand tr:last-child td { border-bottom: 0; }
.cand a { color: var(--accent); font-weight: 700; text-decoration: none; }
.cand .cn { color: var(--muted); margin-left: 6px; }
.cand-cap { margin-top: 10px; font-size: 12px; color: var(--muted); }
.alloc { margin: 0 0 12px; padding: 10px 14px; border-radius: 10px; background: var(--amber-bg); color: var(--ink); font-size: 13px; }
.alloc b { color: var(--amber); }
@media (max-width: 760px) {
  .st-rules { grid-template-columns: 1fr; }
  .cand-wrap { overflow-x: auto; }
}
@media (max-width: 760px) {
  .st-tbl thead { display: none; }
  .st-tbl, .st-tbl tbody, .st-tbl tr, .st-tbl td { display: block; width: 100% !important; }
  .st-tbl tr { padding: 10px 0; border-bottom: 1px solid var(--line); }
  .st-tbl td { border: 0; padding: 3px 0; }
}
@media (max-width: 900px) { .intro { grid-template-columns: 1fr; } .lb-bar { grid-template-columns: 1fr 1fr; gap: 14px; } }
@media (max-width: 600px) { .lb-bar, .ir-grid { grid-template-columns: 1fr; } }
@media (max-width: 760px) {
  .st-tbl table.cand { display: table; width: 100% !important; min-width: 520px; }
  .st-tbl table.cand thead { display: table-header-group; }
  .st-tbl table.cand tbody { display: table-row-group; }
  .st-tbl table.cand tr { display: table-row; padding: 0; border: 0; }
  .st-tbl table.cand th, .st-tbl table.cand td { display: table-cell; width: auto !important; padding: 6px 8px; border-bottom: 1px solid var(--line); }
  .st-tbl table.cand tr:last-child td { border-bottom: 0; }
  .st-tbl .cand-wrap { overflow-x: auto; -webkit-overflow-scrolling: touch; }
}
@media (max-width: 760px) {
  .tblwrap { overflow: visible; }
  .ly, .ly tbody, .ly tr, .ly td { display: block; width: 100%; }
  .ly thead { display: none; }
  .ly tr { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; padding: 14px 0; border-bottom: 1px solid var(--line); }
  .ly td { border: 0; padding: 0; text-align: left !important; white-space: normal; }
  .ly td.rank { display: none; }
  .ly td.name, .ly td.act { grid-column: 1 / -1; }
  .ly td[data-l]::before { content: attr(data-l); display: block; font-size: 11px; color: var(--muted); }
  .view { display: inline-block; }
  .ly td.act br { display: none; }
  .view.sm { margin: 0 0 0 6px; font-size: 13px; padding: 5px 10px; }
}
"""

JS = """
<script>
document.addEventListener("click", function (e) {
  var btn = e.target.closest(".tip-btn"), mine = btn ? btn.closest(".tip-wrap") : null, inTip = e.target.closest(".tip");
  document.querySelectorAll(".tip-wrap.open").forEach(function (w) { if (w !== mine && !(inTip && w.contains(inTip))) w.classList.remove("open"); });
  if (mine) mine.classList.toggle("open");
  var tb2 = e.target.closest(".stab");
  if (tb2) {
    document.querySelectorAll(".stab").forEach(function (b) { b.setAttribute("aria-selected", b === tb2 ? "true" : "false"); });
    document.querySelectorAll(".spanel").forEach(function (p) { p.hidden = p.id !== tb2.dataset.p; });
  }
  var sb = e.target.closest(".sort button");
  if (sb) {
    var key = sb.dataset.k, asc = sb.dataset.asc === "1", tb = document.querySelector(".ly tbody");
    var rows = Array.prototype.slice.call(tb.rows);
    rows.sort(function (a, b) {
      var x = parseFloat(a.dataset[key]), y = parseFloat(b.dataset[key]);
      if (isNaN(x)) x = asc ? 1e9 : -1e9; if (isNaN(y)) y = asc ? 1e9 : -1e9;
      return asc ? x - y : y - x;
    });
    rows.forEach(function (r, i) { r.querySelector(".rank").textContent = i + 1; tb.appendChild(r); });
    document.querySelectorAll(".sort button").forEach(function (b) { b.setAttribute("aria-pressed", b === sb ? "true" : "false"); });
  }
});
</script>
"""


def _p(x, d=0, signed=False):
    if x is None:
        return "—"
    return f"{x * 100:+.{d}f}%" if signed else f"{x * 100:.{d}f}%"


def _money(x):
    if not x:
        return "—"
    return f"${x / 1e12:.2f}T" if x >= 1e12 else (f"${x / 1e9:.1f}B" if x >= 1e9 else f"${x / 1e6:.0f}M")


def _bars(vals: list) -> str:
    v = [x for x in vals if x]
    if not v:
        return ""
    mx, w, gap, h = max(v), 9, 3, 22
    rects = "".join(
        f'<rect x="{i * (w + gap)}" y="{h - max(2, x / mx * h):.1f}" width="{w}" height="{max(2, x / mx * h):.1f}" rx="1.5"/>'
        for i, x in enumerate(v))
    return f'<svg class="bars" width="{len(v) * (w + gap) - gap}" height="{h}" aria-hidden="true">{rects}</svg>'


def _cls(x, good, warn, higher_better=True):
    if x is None:
        return ""
    if higher_better:
        return "good" if x >= good else ("warn" if x >= warn else "bad")
    return "good" if x <= good else ("warn" if x <= warn else "bad")


def _row(i: int, r: dict) -> str:
    typ_cls = {"快速增长型": "fast", "稳定增长型": "stal", "超高速": "hot", "周期型": "hot"}.get(r["typ"], "stal")
    peg = r.get("peg")
    peg_txt = f'<span class="{_cls(peg, 1.0, 1.5, False)}">{peg:.2f}</span>' if peg else "—"
    pe_txt = f'{r["pe"]:.0f}' if r.get("pe") else "—"
    gm_chip = '<span class="chip ok" title="近 4 年毛利率波动 ≤10 个百分点：定价权稳定，可能有壁垒">稳定</span>' if r.get("gm_stable") else ""
    fy = r.get("fy") or []
    yrs = f"{fy[0][:4]}–{fy[-1][:4]}" if fy else ""
    it = r.get("inst_trans")
    ud = r.get("ud")
    trend = "200 日线上方且向上" if r.get("above200") and r.get("up200") else ("200 日线上方" if r.get("above200") else "200 日线下方")
    acc_title = (f"机构 3 个月持股变化 {_p(it, 1, True)} · 近 50 日上涨日/下跌日成交量比 {ud:.2f} · {trend}"
                 if ud is not None else f"机构 3 个月持股变化 {_p(it, 1, True)} · {trend}")
    fin = f"https://finviz.com/quote.ashx?t={r['symbol']}"
    data = (f'data-score="{r["score"]:.2f}" data-growth="{r.get("ni_cagr") or 0:.4f}" '
            f'data-peg="{peg if peg else ""}" data-inst="{r["acc_pts"] * 100 + (it or 0) * 100:.3f}"')
    return f"""<tr id="row-{r["symbol"]}" {data}>
<td class="rank">{i}</td>
<td class="name"><a href="{html.escape(r.get("tv_url", fin))}" target="_blank" rel="noopener">{html.escape(r["name"])}</a><span class="tk">{r["symbol"]}</span>
  <span class="ind">{html.escape(r["sector"])} · {html.escape(r["industry"])} · {_money(r.get("mcap"))}</span>
  <span class="chip {typ_cls}" title="{html.escape(r["typ_note"])}">{r["typ"]}</span></td>
<td data-l="营收 {yrs}">{_bars(r.get("rev") or [])}<b>{_p(r.get("rev_cagr"))}</b><span class="sub">年复合 · 最近季 {_p(r.get("sales_q"), 0, True)}</span></td>
<td data-l="净利润"><b class="{_cls(r.get("ni_cagr"), 0.20, 0.10)}">{_p(r.get("ni_cagr"))}</b><span class="sub">年复合 · 最近季 EPS {_p(r.get("eps_q"), 0, True)}</span></td>
<td data-l="毛利率"><b>{_p(r.get("gm"))}</b><br>{gm_chip}</td>
<td data-l="ROIC"><span class="{_cls(r.get("roic"), 0.20, 0.12)}">{_p(r.get("roic"))}</span><span class="sub">营业利润率 {_p(r.get("om"))}</span></td>
<td data-l="自由现金流"><span class="{_cls(r.get("fcf_margin"), 0.15, 0.08)}">{_p(r.get("fcf_margin"))}</span><span class="sub">占营收 · 利润含金量 {(r.get("fcf_conv") or 0):.1f}×</span></td>
<td data-l="负债/权益"><span class="{_cls(r.get("debt_eq"), 0.2, 0.5, False)}">{(r.get("debt_eq") or 0):.2f}</span></td>
<td data-l="PE / PEG">{pe_txt}<span class="sub">PEG {peg_txt}</span></td>
<td data-l="机构建仓"><span title="{html.escape(acc_title)}">持股 {_p(r.get("inst_own"))}<span class="sub">3 月 {_p(it, 1, True)}</span><span class="acc {r["acc"]}">{r["acc"]}</span></span></td>
<td class="act"><a class="view" href="{html.escape(r.get("tv_url", fin))}" target="_blank" rel="noopener">图表 ↗</a><br>
  <a class="view sm" href="{fin}" target="_blank" rel="noopener">财务 ↗</a></td>
</tr>"""


NUM = "①②③④"


def _chips(cs: list[dict]) -> str:
    return "".join(f'<span class="ck {"y" if c["ok"] else "n"}">{"✓" if c["ok"] else "✗"} {html.escape(c["text"])}</span>' for c in cs)


def _lynch_barometer(mk: dict | None, rows: list[dict] | None = None, havens: dict | None = None) -> str:
    if not mk:
        return '<section class="card lbaro"><div class="lb-head"><h2>林奇晴雨表</h2></div><p class="note">大盘数据暂缺。</p></section>'
    st, tr, ok, checks = mk["stage"], mk["transition"], mk["ok"], mk["checks"]
    spx = mk["ix"]["^GSPC"]
    falling = spx["vs50"] < 0 and not spx["up50"]
    toward = 1 if (tr and falling and st != 1) else None          # 回落中：从 st 往 ① 走
    segs = []
    for s in lynch_market.STAGES:
        i = s["id"]
        cls, flag = "", ""
        if not tr and i == st:
            cls, flag = " cur", "当前"
        elif tr and i == st:
            cls, flag = " near", ("从这里回落" if toward else "最接近")
        elif tr and toward == i:
            cls, flag = " near", "正在靠近"
        segs.append(
            f'<div class="lseg p{i}{cls}">' + (f'<span class="flag">{flag}</span>' if flag else "")
            + f'<div class="ic" aria-hidden="true">{s["icon"]}</div><div class="nm">{NUM[i - 1]} {s["name"]}</div>'
            f'<div class="sb">{s["sub"]}</div><div class="ft">{html.escape(s["feature"])}</div>'
            f'<div class="cnt">条件满足 {ok[i]}/{len(checks[i])}</div></div>')
    info = lynch_market.STAGES[st - 1]
    if tr and toward:
        now = f'<b>调整 / 过渡期</b><span class="lb-tag">介于 {NUM[st - 1]} {info["name"]} 和 ① 熊市恐慌期之间</span>'
    elif tr:
        now = f'<b>调整 / 过渡期</b><span class="lb-tag">最接近 {NUM[st - 1]} {info["name"]}</span>'
    else:
        now = f'<b>{info["icon"]} {NUM[st - 1]} {info["name"]}</b><span class="lb-tag">{info["sub"]}</span>'

    why = []
    for i in [st] + ([toward] if toward else []):
        s = lynch_market.STAGES[i - 1]
        why.append(f'<div class="row"><b>{NUM[i - 1]} {s["name"]}</b>　{_chips(checks[i])}</div>')
    if tr and toward:
        miss = [c["text"] for c in checks[1] if not c["ok"]]
        need = max(0, 3 - ok[1])
        why.append(f'<p class="note">进入 ① 熊市恐慌期需要回撤 ≥15% 且 4 条里满足 3 条（还差 {need} 条）。未满足：{html.escape("；".join(miss))}</p>')

    if tr:
        act_title = "林奇式应对：调整期"
        act_detail = lynch_market.TRANSITION["action"] + "。" + lynch_market.TRANSITION["detail"]
    else:
        act_title, act_detail = f'林奇式应对：{info["action"]}', info["detail"]
    picks = "".join(f'<a class="tkr" href="#row-{p}">{p}</a>' for p in mk.get("picks", []))
    pick_html = f'<p><b>先从名单里看</b>：{html.escape(mk["pick_hint"])}{picks}</p>' if picks else ""
    return (
        f'<section class="card lbaro s{st}{" tr" if tr else ""}">'
        f'<div class="lb-head"><h2>林奇晴雨表 · 大盘处在哪个阶段</h2><div class="lb-now">当前：{now}</div></div>'
        f'<div class="lb-bar">{"".join(segs)}</div>'
        f'<p class="lb-axis">一轮完整的牛熊按 ①→②→③→④ 循环。阶段由程序每天按标普 / 纳指的回撤和均线、VIX、恐惧贪婪指数、市场广度 MMFI，'
        f'以及林奇名单本身（多少只跌破 50 日线、多少只估值还合理）自动判断。数据截至 {mk["date"]}。</p>'
        f'<div class="lb-why">{"".join(why)}</div>'
        f'<div class="lb-action"><h3>{html.escape(act_title)}</h3><p>{html.escape(act_detail)}</p>{pick_html}</div>'
        f'{_strategy(mk, rows or [], havens)}'
        f'</section>')


def _strategy(mk: dict | None, rows: list[dict], havens: dict | None = None) -> str:
    cur = "tr" if (not mk or mk["transition"]) else mk["stage"]
    pool = (mk or {}).get("pool", {})
    in_list = {r["symbol"] for r in rows}
    order = ["tr", 1, 2, 3, 4]
    names = {"tr": "调整 / 过渡期", 1: "① 熊市恐慌期", 2: "② 牛市初期", 3: "③ 牛市中后期", 4: "④ 牛市狂热期"}
    tabs, panels = [], []
    for k in order:
        sel = k == cur
        tabs.append(f'<button type="button" class="stab" role="tab" data-p="sp-{k}" aria-selected="{"true" if sel else "false"}">'
                    f'{names[k]}{"<span class=now>当前</span>" if sel else ""}</button>')
        S = lynch_strategy.STRATEGIES[k]
        trs = []
        for i, r in enumerate(S["rows"], 1):
            lst, core = lynch_strategy.matches(r.get("match"), rows, pool)
            chips = "".join(f'<a class="tkr" href="#row-{x}">{x}</a>' for x in lst if x in in_list)
            chips += "".join(f'<span class="tkr core" title="稳健底仓">{x}</span>' for x in core)
            if r.get("match") is None:
                live = '<span class="live"><span class="none">需要自己研究，程序无法自动筛选</span></span>'
            elif chips:
                live = f'<span class="live"><span class="lbl">现在符合：</span>{chips}</span>'
            else:
                live = '<span class="live"><span class="none">名单里暂时没有完全符合的</span></span>'
            trs.append(
                f'<tr><td class="c1"><span class="n">{i}.</span>{html.escape(r["cat"])}</td>'
                f'<td class="c2"><b>{html.escape(r["logic_t"])}</b>{html.escape(r["logic"])}</td>'
                f'<td class="c3"><span class="case">{html.escape(r["case"])}</span>'
                f'<span class="dir">对应方向：{html.escape(r["dir"])}</span>{live}</td></tr>')
            if r.get("buy"):
                ck = r.get("cands")
                items = _crushed_items(rows, pool) if ck == "crushed" else (havens or {}).get(ck, [])
                trs.append(
                    f'<tr class="more"><td colspan="3"><div class="st-more"><div class="st-rules">'
                    f'<div class="r-buy"><b>怎么买</b>{html.escape(r["buy"])}</div>'
                    f'<div class="r-exit"><b>何时换出</b>{html.escape(r["exit"])}</div>'
                    f'<div class="r-trap"><b>避坑</b>{html.escape(r["trap"])}</div></div>'
                    f'{_cand_table(ck, items) if ck else ""}</div></td></tr>')
        panels.append(
            f'<div class="spanel" id="sp-{k}" role="tabpanel"{"" if sel else " hidden"}>'
            f'<h3>{html.escape(S["title"])}</h3><p class="si">{html.escape(S["intro"])}</p>'
            + (f'<p class="alloc"><b>仓位参考</b>　{html.escape(S["alloc"])}</p>' if S.get("alloc") else "") +
            f'<table class="st-tbl"><thead><tr><th>股票类别</th><th>林奇的配置逻辑</th><th>历史典型案例与现实对应方向</th></tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table></div>')
    return (f'<div class="strat"><div class="stabs" role="tablist" aria-label="各时期操作建议">{"".join(tabs)}</div>'
            f'{"".join(panels)}'
            f'<p class="note">“现在符合”里蓝色代码在下方林奇名单中，点击跳到那一行；黑色代码来自主页面的稳健底仓。'
            f'切换上面的标签可以提前看其他时期该怎么做。</p></div>')


CAND_COLS = {
    "consumer": ("全市场必需消费龙头里，按 5 年利润增长、ROE、股息率、低波动、低市盈率综合排序",
                 [("股息率", "div", "p1"), ("派息率", "payout", "p0"), ("PE", "pe", "f0"), ("5 年 EPS 增速", "eps5y", "p0"), ("ROE", "roe", "p0"),
                  ("Beta", "beta", "f2"), ("距 200 日线", "vs200", "s1")]),
    "health": ("全市场市值 >100 亿、毛利率 >50%、净利率 >10%、有分红的医疗公司里，按明年利润增速、毛利率、股息率、PEG、低波动综合排序",
               [("股息率", "div", "p1"), ("派息率", "payout", "p0"), ("PE", "pe", "f0"), ("PEG", "peg", "f2"), ("明年 EPS 增速", "eps_next", "p0"),
                ("毛利率", "gm", "p0"), ("Beta", "beta", "f2")]),
    "income": ("美国公用事业（派息率 <80%）和美国区域银行（派息率 <60%）各取 3 只，已排除股息率 >8% 的“股息陷阱”",
               [("股息率", "div", "p1"), ("派息率", "payout", "p0"), ("PE", "pe", "f0"), ("Beta", "beta", "f2"),
                ("距 200 日线", "vs200", "s1"), ("距 52 周高点", "off_high", "s1")]),
    "crushed": ("林奇名单里同时满足 PEG <1、增速没放缓、净现金、已回调的公司",
                [("PEG", "peg", "f2"), ("最近季营收", "sales_q", "s0"), ("3 年营收复合", "rev_cagr", "p0"),
                 ("每股净现金", "net_cash", "d2"), ("距 52 周高点", "off_high", "s1")]),
}


def _fmt(v, kind):
    if v is None:
        return "—"
    if kind[0] == "p":
        return f"{v * 100:.{kind[1]}f}%"
    if kind[0] == "s":
        return f"{v * 100:+.{kind[1]}f}%"
    if kind[0] == "d":
        return f"${v:.{kind[1]}f}"
    return f"{v:.{kind[1]}f}"


def _cand_table(key: str, items: list[dict]) -> str:
    if key not in CAND_COLS:
        return ""
    cap, cols = CAND_COLS[key]
    if not items:
        return f'<p class="cand-cap">{html.escape(cap)}：这次没有筛到符合的。</p>'
    head = "".join(f"<th>{html.escape(c[0])}</th>" for c in cols)
    body = ""
    for it in items:
        url = html.escape(it.get("tv_url") or f"https://www.tradingview.com/chart/?symbol={it['symbol']}")
        nm = html.escape((it.get("name") or "")[:30])
        sub = f'<span class="cn">{nm}</span>' + (f'<span class="cn">· {html.escape(it["industry"])}</span>' if key == "income" and it.get("industry") else "")
        cells = "".join(
            f'<td class="bad" title="分红超过利润，要查是不是会计摊销压低了利润，还是分红不可持续">{_fmt(it.get(c[1]), c[2])} ⚠</td>'
            if c[1] == "payout" and (it.get("payout") or 0) > 1 else f"<td>{_fmt(it.get(c[1]), c[2])}</td>" for c in cols)
        body += f'<tr><td><a href="{url}" target="_blank" rel="noopener">{it["symbol"]}</a>{sub}</td>{cells}</tr>'
    return (f'<div class="cand-wrap"><table class="cand"><thead><tr><th>候选（点代码看图）</th>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div><p class="cand-cap">{html.escape(cap)}。Beta &lt; 1 = 波动比大盘小；派息率 = 分红 ÷ 利润，超过 100% 标 ⚠。</p>')


def _crushed_items(rows: list[dict], pool: dict) -> list[dict]:
    syms, _ = lynch_strategy.matches("crushed", rows, pool)
    out = []
    for r in rows:
        if r["symbol"] in syms:
            c, b, de = r.get("cash_ps"), r.get("book_ps"), r.get("debt_eq")
            out.append(dict(r, net_cash=(c - de * b) if None not in (c, b, de) else None))
    return sorted(out, key=lambda r: r.get("peg") or 9)


def _iron(mk: dict | None) -> str:
    if not mk:
        return ""
    ir = mk["iron"]
    label = {"up": "顺风 · 可以追突破", "down": "逆风 · 不追突破", "mixed": "方向不一致 · 先等等"}[ir["state"]]
    idx = "".join(f'<div class="ir-idx"><b>{p["cn"]}</b>{_chips(p["chips"])}</div>' for p in ir["per"])
    on_d = " on" if ir["state"] == "down" else ""
    on_u = " on" if ir["state"] == "up" else ""
    flag_d = '<span class="flag">当前</span>' if on_d else ""
    flag_u = '<span class="flag">当前</span>' if on_u else ""
    mixed = ('<div class="ir-mixed">现在两边都不完全符合（均线方向还没统一）。等标普和纳指都明确站稳或跌破 20/50 日线再说；'
             '这期间最多用很小的仓位试探。</div>') if ir["state"] == "mixed" else ""
    return f"""<section class="card iron">
<div class="lb-head"><h2>铁律 · 大盘在均线之上还是之下</h2><div class="lb-now">现在：<span class="lb-tag {ir["state"]}">{label}</span></div></div>
<p class="note" style="margin-top:0">把林奇选股和 Kullamägi 的图形突破结合起来用时，这条规则极其有效，而且不需要预测未来：只看标普 500 和纳指 100 当下在 20 / 50 日均线的哪一边。</p>
{idx}
<div class="ir-grid">
  <div class="ir down{on_d}">{flag_d}
    <h3>📉 大盘处于下降趋势</h3>
    <div class="cond">指数在 20 / 50 日均线下方，且均线向下</div>
    <p>哪怕林奇名单里的股票再好，<b>也不要右侧追突破（Breakout）</b>：大盘环境不支持，大部分突破都会被大盘拖下来打止损。</p>
    <p>要么空仓等待，要么只用<b>极小仓位</b>，在极度恐慌暴跌时<b>分批低吸</b>。</p>
  </div>
  <div class="ir up{on_u}">{flag_u}
    <h3>📈 大盘处于上升趋势</h3>
    <div class="cond">指数站稳 20 / 50 日均线，且均线向上</div>
    <p>大环境顺风：大胆用 Kullamägi 的<b>突破</b>和<b>财报跳空（EP）</b>买点，去介入林奇名单里的好公司。</p>
    <p>好公司 + 好买点 + 好大盘，三者合一时胜率最高。</p>
  </div>
</div>
{mixed}
<p class="ir-foot">和晴雨表的关系：晴雨表告诉你“该买哪类公司”，铁律告诉你“现在能不能用追突破的方式买”。两者冲突时听铁律。例如晴雨表在 ① 熊市恐慌期让你捡便宜，但铁律是逆风，就只能分批低吸，不能追突破。</p>
</section>"""


def build(res: dict, mk: dict | None = None) -> str:
    rows = res["rows"]
    pm = res.get("params", {})
    funnel = '<span class="ar">→</span>'.join(
        f'<span class="st{" last" if i == len(res["funnel"]) - 1 else ""}"><b>{n}</b>{html.escape(lbl)}</span>'
        for i, (lbl, n) in enumerate(res["funnel"]))
    body = "".join(_row(i, r) for i, r in enumerate(rows, 1))
    few = (f'<p class="note">今天只有 {len(rows)} 只全部过关。宁缺毋滥：林奇说过，找不到好公司时，什么都不买也是一种选择。</p>'
           if len(rows) < 20 else "")
    rules = f"""
<div class="tip-wrap"><button type="button" class="btn tip-btn">ⓘ 林奇标准</button>
<div class="tip" role="tooltip">
  <h4>硬标准 · 全部满足才入选</h4>
  <ul>
    <li><b>营收</b>：5 年年均增长 &gt;10%，最近 3 个财年每年都比上一年高，最近一季同比 &gt;5%</li>
    <li><b>利润</b>：每年都赚钱，最近一年增长，最多 1 年下滑，3 年复合增速 ≥ {pm.get("min_ni_cagr", .1) * 100:.0f}%；最近一季 EPS 同比为正</li>
    <li><b>毛利率</b> &gt;40%：卖的东西有溢价，通常意味着品牌、技术或转换成本</li>
    <li><b>现金流</b>：自由现金流连续 3 年为正，3 年合计 ≥ 净利润的 {pm.get("min_fcf_conv", .6) * 100:.0f}%（利润是真金白银，不是账面数字）</li>
    <li><b>负债</b>：负债/权益 ≤ {pm.get("max_debt_eq", .5)}。林奇：“没有负债的公司不会破产”</li>
    <li><b>存货</b>：存货占营收 ≥5% 的公司，存货增速不能比营收快超过 10 个百分点。林奇说存货堆积是业绩变坏的前兆</li>
    <li>市值 &gt; 3 亿美元</li>
  </ul>
  <h4>排序打分 · 满分 100</h4>
  <ul>
    <li>成长 30：营收、净利润 3 年复合增速，最近一季营收增速</li>
    <li>质量/壁垒 25：毛利率高低和稳定性、ROIC（投入资本回报率）、营业利润率</li>
    <li>现金流 15：自由现金流占营收比例、利润含金量</li>
    <li>估值 15：PEG 越低越好。林奇：PEG ≈1 合理，&lt;1 便宜，&gt;2 贵</li>
    <li>机构建仓 15：机构近 3 个月加仓、近 50 天上涨日成交量大于下跌日、站在向上的 200 日线上</li>
  </ul>
  <h4>机构建仓标签</h4>
  <ul><li>4 个信号（机构 3 月加仓、加仓 &gt;2%、上涨日量/下跌日量 &gt;1.1、200 日线上方且向上）满足 3 个以上为“强”，2 个“有”，其余“弱”。林奇其实更喜欢机构还没发现的公司，所以“持股”低、但开始加仓的最理想</li></ul>
</div></div>"""
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>林奇基本面选股</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>林奇基本面 {len(rows)} 只</h1>
    <p>按彼得·林奇的标准从全美股筛选 · 财务数据来自各公司最近 4 个财年年报 · 生成于 {res["generated"]} · 每周六更新</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

{_lynch_barometer(mk, rows, res.get("havens"))}
{_iron(mk)}

<div class="intro">
  <div class="card"><b>📈 持续成长</b>营收和利润一年比一年高，不是一两个季度的爆发。林奇最爱利润年增 20–50% 的“快速增长型”公司。</div>
  <div class="card"><b>🏰 生意过硬</b>毛利率高且多年稳定、投入资本回报率高、自由现金流充沛、几乎不借钱。这些是“壁垒”在财报上留下的痕迹。</div>
  <div class="card"><b>🏷 价格合理</b>用 PEG（市盈率 ÷ 增速）判断贵不贵：≈1 合理，&lt;1 便宜。再看机构是不是刚开始买，还没挤满。</div>
</div>

<div class="funnel">{funnel}</div>

<div class="bar">
  <h2>候选名单</h2>
  <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
    <div class="sort" role="group" aria-label="排序">
      <button type="button" data-k="score" aria-pressed="true">综合分</button>
      <button type="button" data-k="growth" aria-pressed="false">利润增速</button>
      <button type="button" data-k="peg" data-asc="1" aria-pressed="false">PEG 低</button>
      <button type="button" data-k="inst" aria-pressed="false">机构建仓</button>
    </div>
    {rules}
  </div>
</div>
<div class="card tblwrap">
<table class="ly">
<thead><tr>
  <th>#</th><th>公司</th>
  <th title="柱子是最近 4 个财年的营收；数字是年复合增速">营收</th>
  <th title="净利润 3 年复合增速">净利润</th>
  <th title="毛利率 = (营收 − 成本) ÷ 营收；“稳定”= 近 4 年波动 ≤10 个百分点">毛利率</th>
  <th title="投入资本回报率：每投入 1 块钱一年赚回多少。&gt;20% 通常说明有护城河">ROIC</th>
  <th title="最近一年自由现金流 ÷ 营收；下面是 3 年自由现金流 ÷ 净利润">自由现金流</th>
  <th title="总负债 ÷ 股东权益，越低越安全">负债/权益</th>
  <th title="PEG = 市盈率 ÷ 预期年增速。≈1 合理，&lt;1 便宜，&gt;2 贵">PE / PEG</th>
  <th title="机构持股比例、近 3 个月变化、建仓迹象（鼠标移到数字上看依据）">机构</th>
  <th></th>
</tr></thead>
<tbody>{body}</tbody>
</table>
</div>
{few}
<p class="note">绿色 = 达到林奇偏好的水平，橙色 = 及格，红色 = 偏弱。“财务”打开 Finviz 个股页，能看到逐年财报和机构持股明细。
数据来自 Finviz 和 Yahoo Finance，可能有延迟或口径差异；外国公司（ADR）财年和币种可能不同。机构持股超过 100% 是数据口径问题（同一批股票被借出、重复申报），说明机构已经买得很满。</p>

<h3>壁垒要自己判断：林奇的“两分钟故事”</h3>
<div class="card moat">
  数字只能说明这家公司<b>过去</b>很好。林奇说，买之前要能用两分钟讲清楚为什么它<b>以后</b>还会好。对名单里感兴趣的公司，逐条问自己：
  <ol>
    <li>它靠什么赚钱？能讲给孩子听懂吗？讲不清楚的不买。</li>
    <li>别人能轻易抄吗？看有没有专利、品牌、网络效应（用的人越多越好用）、转换成本（换掉很麻烦）、规模成本优势、牌照。</li>
    <li>毛利率多年稳定在高位（表里“稳定”标签）说明有定价权；毛利率一路下滑说明竞争在加剧。</li>
    <li>增长从哪来：开新店、进新市场、提价、新产品？这条路还能走几年？</li>
    <li>有没有一个大客户占营收太多？丢了它会怎样？</li>
    <li>是不是“无聊”、名字普通、华尔街不太关注的行业？林奇最喜欢这种，便宜货往往藏在这里。</li>
    <li>管理层和内部人在买还是在卖自己公司的股票？</li>
  </ol>
  <p class="note">去哪查：公司年报（10-K）的 “Business” 和 “Competition” 章节、最近一次财报电话会的文字稿。</p>
</div>

<footer>仅供学习，不构成投资建议。基本面好不等于马上会涨：先看主页面的大盘状态，再结合价格走势决定买点。</footer>
</main>
{JS}
</body>
</html>"""
