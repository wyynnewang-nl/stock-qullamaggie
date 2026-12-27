"""美股市场页面：reports/market.html（主页面顶部“美股市场”按钮打开）。"""
from __future__ import annotations

import html
import json

import market

CSS = """
:root {
  --bg: #f6f5f1; --card: #ffffff; --ink: #1d1d1b; --muted: #6b6a65; --line: #e4e2db;
  --up: #12805c; --down: #c23b32; --up-bg: #e3f3ec; --down-bg: #fbe7e5;
  --amber: #a86400; --amber-bg: #fdf0d9; --accent: #1f4fd1;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #141412; --card: #1e1e1b; --ink: #ecebe6; --muted: #9c9a93; --line: #2f2e2a;
    --up: #4cc794; --down: #f0776d; --up-bg: #163a2b; --down-bg: #43201d;
    --amber: #f2b45a; --amber-bg: #3c2c12; --accent: #8aa8ff;
  }
}
:root[data-theme="dark"] {
  --bg: #141412; --card: #1e1e1b; --ink: #ecebe6; --muted: #9c9a93; --line: #2f2e2a;
  --up: #4cc794; --down: #f0776d; --up-bg: #163a2b; --down-bg: #43201d;
  --amber: #f2b45a; --amber-bg: #3c2c12; --accent: #8aa8ff;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink);
  font: 15px/1.55 -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", sans-serif; }
main { max-width: 1360px; margin: 0 auto; padding: 28px 16px 48px; }
header { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; flex-wrap: wrap; }
h1 { font-size: 26px; margin: 0 0 4px; }
header p { margin: 0; color: var(--muted); font-size: 13px; }
h2 { font-size: 17px; margin: 0; }
h3 { font-size: 15px; margin: 24px 0 10px; }
.btn { display: inline-block; font: inherit; font-size: 13px; font-weight: 600; color: var(--accent); text-decoration: none;
  background: var(--card); border: 1px solid var(--line); border-radius: 999px; padding: 6px 14px; cursor: pointer; }
.btn:hover, .btn:focus-visible { border-color: var(--accent); outline: none; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 20px; }
.pos { color: var(--up); } .neg { color: var(--down); } .mut { color: var(--muted); }
.sub { display: block; font-size: 12px; color: var(--muted); }

.bar { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin: 24px 0 10px; }
.sort { display: inline-flex; gap: 4px; padding: 3px; background: var(--card); border: 1px solid var(--line); border-radius: 999px; font-size: 13px; }
.sort button { font: inherit; border: 0; background: none; color: var(--muted); padding: 4px 12px; border-radius: 999px; cursor: pointer; }
.sort button[aria-pressed="true"] { background: var(--ink); color: var(--card); font-weight: 650; }
.tabs { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; }
.tab { font: inherit; text-align: left; cursor: pointer; background: var(--card); color: var(--ink); border: 1px solid var(--line);
  border-left: 4px solid var(--line); border-radius: 10px; padding: 8px 10px; }
.tab:hover { border-color: var(--accent); }
.tab:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
.tab[aria-selected="true"] { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent) inset; }
.tab.green { border-left-color: var(--up); } .tab.yellow { border-left-color: var(--amber); } .tab.red { border-left-color: var(--down); }
.tab .t1 { display: flex; justify-content: space-between; align-items: baseline; gap: 6px; }
.tab .sym { font-weight: 700; } .tab .cn { font-size: 13px; color: var(--muted); }
.tab .t2 { display: block; font-size: 12px; font-variant-numeric: tabular-nums; margin-top: 2px; }
.tab .rk { display: inline-block; min-width: 26px; font-size: 11px; font-weight: 700; color: var(--muted); }

.panel[hidden] { display: none; }
.ov { margin-top: 16px; }
.ov-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.ov-head .px { font-size: 24px; font-weight: 700; font-variant-numeric: tabular-nums; }
.verdict { display: inline-block; margin-top: 8px; font-size: 13px; font-weight: 650; padding: 4px 10px; border-radius: 8px; }
.verdict.green { background: var(--up-bg); color: var(--up); } .verdict.yellow { background: var(--amber-bg); color: var(--amber); }
.verdict.red { background: var(--down-bg); color: var(--down); }
.stats { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; margin-top: 14px; }
.stat { background: var(--bg); border-radius: 10px; padding: 10px 12px; }
.stat .k { font-size: 12px; color: var(--muted); }
.stat .v { font-size: 18px; font-weight: 700; font-variant-numeric: tabular-nums; }
.chips { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 12px; }
.chip { font-size: 12.5px; padding: 3px 9px; border-radius: 6px; font-variant-numeric: tabular-nums; }
.chip.y { background: var(--up-bg); color: var(--up); } .chip.n { background: var(--down-bg); color: var(--down); }

table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 13.5px; }
th { text-align: right; font-size: 12px; font-weight: 600; color: var(--muted); padding: 0 8px 10px; border-bottom: 1px solid var(--line); white-space: nowrap; vertical-align: bottom; }
td { text-align: right; padding: 10px 8px; border-bottom: 1px solid var(--line); white-space: nowrap; }
th:nth-child(-n+2), td:nth-child(-n+2) { text-align: left; }
tr:last-child td { border-bottom: 0; }
.tbl { overflow-x: auto; padding: 14px 16px; }
.rank { color: var(--muted); }
.name a { color: var(--ink); font-weight: 650; text-decoration: none; }
.name a:hover { color: var(--accent); }
.name .tk { margin-left: 6px; font-size: 12px; font-weight: 600; color: var(--accent); }
.name .co { display: block; font-size: 12px; color: var(--muted); white-space: normal; max-width: 240px; }
.tag { display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 6px; margin-top: 3px; }
.tag.ok { background: var(--up-bg); color: var(--up); } .tag.ld { background: var(--bg); color: var(--muted); }
.pp { display: inline-block; font-size: 12px; font-weight: 700; padding: 2px 8px; border-radius: 6px; background: var(--up-bg); color: var(--up); }
.soon { color: var(--down); font-weight: 650; }
.hi { font-weight: 700; }
.empty { color: var(--muted); padding: 8px 0; }
.star { font: inherit; font-size: 17px; line-height: 1; vertical-align: -1px; margin-left: 6px; padding: 2px 4px; border: 0;
  background: none; color: var(--muted); cursor: pointer; border-radius: 6px; }
.star:hover, .star:focus-visible { color: var(--amber); background: var(--amber-bg); outline: none; }
.star[aria-pressed="true"] { color: var(--amber); }
.watch { margin-top: 36px; }
.watch-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.watch-head h2 { font-size: 18px; }
.wst { display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 6px; margin-top: 3px; }
.wst.in { background: var(--up-bg); color: var(--up); } .wst.out { background: var(--bg); color: var(--muted); }
td.act { padding-left: 4px; }
.view { display: inline-block; font-size: 13px; font-weight: 600; color: var(--accent); text-decoration: none;
  border: 1px solid var(--line); border-radius: 8px; padding: 5px 11px; background: var(--card); }
.view:hover, .view:focus-visible { border-color: var(--accent); background: var(--accent); color: var(--card); outline: none; }

.tip-wrap { position: relative; display: inline-block; vertical-align: 1px; }
.info-btn { width: 16px; height: 16px; padding: 0; border-radius: 50%; border: 1px solid var(--muted); background: none;
  color: var(--muted); font: italic 700 10px/14px Georgia, serif; cursor: help; text-align: center; }
.info-btn:hover, .info-btn:focus-visible, .tip-wrap.open .info-btn { border-color: var(--accent); color: var(--accent); outline: none; }
.tip { display: none; position: absolute; right: 0; top: calc(100% + 8px); z-index: 10; width: min(300px, calc(100vw - 32px));
  background: var(--card); color: var(--ink); border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px;
  font-size: 13px; font-weight: 400; line-height: 1.6; text-align: left; white-space: normal; box-shadow: 0 12px 32px rgba(0,0,0,.14); }
.tip::before { content: ""; position: absolute; top: -8px; left: 0; right: 0; height: 8px; }
.tip .tl { display: block; margin-top: 6px; }
.tip-wrap:hover .tip, .tip-wrap:focus-within .tip, .tip-wrap.open .tip { display: block; }
.note { margin-top: 12px; font-size: 12.5px; color: var(--muted); }
footer { margin-top: 32px; font-size: 12px; color: var(--muted); }

@media (max-width: 720px) {
  .tabs { grid-template-columns: 1fr 1fr; }
  .stats { grid-template-columns: 1fr 1fr; }
  .tbl { padding: 4px 16px; }
  table, tbody, tr, td { display: block; width: 100%; }
  thead { display: none; }
  tr { padding: 12px 0; border-bottom: 1px solid var(--line); display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px 10px; }
  tr:last-child { border-bottom: 0; }
  td { border: 0; padding: 0; text-align: left !important; white-space: normal; }
  td.rank { display: none; }
  td.name, td.wide, td.act { grid-column: 1 / -1; }
  .view { display: block; text-align: center; padding: 8px; }
  td[data-l]::before { content: attr(data-l); display: block; font-size: 11px; color: var(--muted); }
  .tip { left: 0; right: auto; }
}
"""


def _tip(label: str, body: str) -> str:
    return (f'<span class="tip-wrap"><button type="button" class="info-btn" aria-label="{label}">i</button>'
            f'<span class="tip" role="tooltip">{body}</span></span>')


PP_TIP = _tip("Pocket Pivot 说明", (
    "<b>Pocket Pivot 口袋支点</b>：一个机构吸筹信号。"
    '<span class="tl">图形特征：股票在 10 / 20 日均线附近横盘整理期间，某一天突然收出一根阳线，且这一天的上涨成交量，大于过去 10 个交易日里任何一天的下跌成交量。</span>'
    f'<span class="tl">这里只标记最近 {market.PP_LOOKBACK} 个交易日内出现过的，显示最近一次的日期；没有就留空。</span>'))
IO_TIP = _tip("Inst Own 说明", "<b>Inst Own 机构持股</b>：所有华尔街大机构持有总比例汇总。"
              '<span class="tl">来自 Finviz。比例高说明有大资金看好，但太高（&gt;90%）时也意味着没多少新买家了。超过 100% 是机构 13F 报告重复统计、融券等造成的，小盘股常见。</span>')
IT_TIP = _tip("Inst Trans 说明", "<b>Inst Trans 机构增减仓</b>：代表上一季度机构整体增减仓的变化幅度。"
              '<span class="tl">正数 = 机构在加仓（绿），负数 = 在减仓（红）。来自 Finviz。</span>')
EA_TIP = _tip("Earnings 说明", "<b>Earnings 财报日</b>：最近一次财报发布日，看未来日期就能避开财报雷区。"
              '<span class="tl">AMC = 美股收盘后公布，BMO = 开盘前公布。下面小字是距今天数；14 天内的标红，按铁律财报前不开新仓。</span>'
              '<span class="tl">来自 Finviz（公司已公布下次日期时显示下次，否则显示上一次）。</span>')
VO_TIP = _tip("Volatility 说明", "<b>Volatility 波动率</b>：分别代表过去一周和过去一个月的日均波动幅度（类似 ADR%）。"
              '<span class="tl">数值大于 4–5% 说明这只票的股性非常活跃（加粗）。来自 Finviz，拿不到时用日线自己算。</span>')
SMA_TIP = _tip("SMA 说明", "<b>SMA = 简单移动平均线</b>"
               '<span class="tl">上面是均线价格，✓ = 收盘在均线上方，✗ = 在下方。SMA20 / 50 看中短期趋势，SMA200 看长期趋势。</span>')


def _pct(x: float, d: int = 1) -> str:
    cls = "pos" if x > 0 else "neg" if x < 0 else ""
    return f'<span class="{cls}">{x * 100:+.{d}f}%</span>'


def _sma(c: dict, n: int) -> str:
    v, ab = c.get(f"sma{n}"), c.get(f"above{n}")
    if v is None:
        return f'<td data-l="SMA{n}"><span class="mut">—</span></td>'
    return (f'<td data-l="SMA{n}">{v:,.2f}<span class="sub {"pos" if ab else "neg"}">'
            f'{"✓ 上方" if ab else "✗ 下方"}</span></td>')


def _stock_rows(stocks: list[dict]) -> str:
    if not stocks:
        return ('<tr><td colspan="14" class="empty">这个板块今天没有符合规则的股票'
                '（既没有形态合格的，也没有 1/3/6 个月涨幅前 3% 的龙头）。</td></tr>')
    out = []
    for i, c in enumerate(stocks, 1):
        url = html.escape(c.get("tv_url") or f"https://www.tradingview.com/chart/?symbol={c['symbol']}")
        tag = ('<span class="tag ok">形态合格</span>' if c["setup"]
               else '<span class="tag ld">动量龙头 · 形态未合格</span>')
        pp = (f'<span class="pp">有 · {c["pp_date"][5:]}</span>' if c.get("pp_date") else "")
        it = c.get("inst_trans") or ""
        try:
            itv = float(it.rstrip("%"))
        except ValueError:
            itv = 0.0
        it_cls = "pos" if itv > 0 else "neg" if itv < 0 else ""
        ea, days = market.earnings_info(c.get("earnings", ""))
        if days is None:
            ea_sub = ""
        elif days >= 0:
            ea_sub = f'<span class="sub {"soon" if days <= 14 else ""}">{days} 天后</span>'
        else:
            ea_sub = f'<span class="sub">已过 {-days} 天</span>'
        vw, vm = c.get("vol_w") or "", c.get("vol_m") or ""
        if not vw:
            vw, vm = f'{c["vol_w_calc"]:.2f}%', f'{c["vol_m_calc"]:.2f}%'
        try:
            hot = float(vm.rstrip("%")) >= 4
        except ValueError:
            hot = False
        out.append(
            f'<tr><td class="rank">{i}</td>'
            f'<td class="name"><a href="{url}" target="_blank" rel="noopener">{html.escape(c.get("name") or c["symbol"])}</a>'
            f'<span class="tk">{html.escape(c["symbol"])}</span>'
            f'<button type="button" class="star" data-sym="{html.escape(c["symbol"])}" aria-pressed="false" '
            f'aria-label="关注 {html.escape(c["symbol"])}" title="关注">☆</button>'
            f'<span class="co">{html.escape(c.get("industry") or "")}</span>{tag}</td>'
            f'<td data-l="收盘">{c["close"]:,.2f}<span class="sub">{_pct(c["chg1d"])}</span></td>'
            f'<td data-l="1 个月 / 3 个月">{_pct(c["r1m"], 0)}<span class="sub">3 个月 {_pct(c["r3m"], 0)}</span></td>'
            + _sma(c, 20) + _sma(c, 50) + _sma(c, 200)
            + f'<td data-l="Pocket Pivot">{pp}</td>'
            f'<td data-l="Inst Own">{html.escape(c.get("inst_own") or "—")}</td>'
            f'<td data-l="Inst Trans"><span class="{it_cls}">{html.escape(it or "—")}</span></td>'
            f'<td data-l="Earnings">{html.escape(ea or "—")}{ea_sub}</td>'
            f'<td data-l="Volatility W / M"><span class="{"hi" if hot else ""}">{html.escape(vw)} / {html.escape(vm)}</span></td>'
            f'<td class="act"><a class="view" href="{url}" target="_blank" rel="noopener" '
            f'title="在 TradingView 打开 {html.escape(c["symbol"])} 图表">查看 ↗</a></td>'
            f'</tr>')
    return "".join(out)


def _data_json(mk, all_data, fv, secs, tv_layout) -> str:
    cand = {c["symbol"]: c for c in (mk or {}).get("stocks", [])}
    shown = {}
    for k, lst in secs.items():
        for c in lst:
            shown.setdefault(c["symbol"], []).append(k)
    keep = ("inst_own", "inst_trans", "earnings", "vol_w", "vol_m", "industry", "date")
    d = dict(all=(all_data or {}).get("stocks", {}), day=(all_data or {}).get("day", ""),
             cand=cand, shown=shown, fv={s: {k: v.get(k, "") for k in keep} for s, v in (fv or {}).items()},
             sec=dict(market.SECTORS), layout=tv_layout)
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"), default=str).replace("</", "<\\/")


WATCH_JS = r"""
// ---- 我的关注：星标存在 localStorage，行数据来自页面里嵌入的当日数据 ----
(function () {
  var KEY = "mk-watch", D = JSON.parse(document.getElementById("mk-data").textContent);
  var body = document.getElementById("watch-body"), cnt = document.getElementById("watch-n");
  function load() { try { var v = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(watch)); } catch (e) {} }
  var watch = load();
  function has(s) { return watch.some(function (x) { return x.s === s; }); }
  function esc(t) { return String(t == null ? "" : t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function pct(x, d) { if (x == null || isNaN(x)) return "—"; var c = x > 0 ? "pos" : x < 0 ? "neg" : ""; return '<span class="' + c + '">' + (x > 0 ? "+" : "") + (x * 100).toFixed(d) + "%</span>"; }
  function num(x) { return x == null ? "—" : x.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function sma(v, close, n) {
    if (v == null) return '<td data-l="SMA' + n + '"><span class="mut">—</span></td>';
    var up = close > v; return '<td data-l="SMA' + n + '">' + num(v) + '<span class="sub ' + (up ? "pos" : "neg") + '">' + (up ? "✓ 上方" : "✗ 下方") + "</span></td>";
  }
  var MON = { Jan: 0, Feb: 1, Mar: 2, Apr: 3, May: 4, Jun: 5, Jul: 6, Aug: 7, Sep: 8, Oct: 9, Nov: 10, Dec: 11 };
  function eDays(s) {
    var m = /^([A-Z][a-z]{2})\s+(\d{1,2})/.exec(s || ""); if (!m || !(m[1] in MON)) return null;
    var now = new Date(); now.setHours(0, 0, 0, 0); var best = null;
    [-1, 0, 1].forEach(function (k) { var d = new Date(now.getFullYear() + k, MON[m[1]], +m[2]); if (best === null || Math.abs(d - now) < Math.abs(best - now)) best = d; });
    return Math.round((best - now) / 864e5);
  }
  function tv(sym, ex) { return "https://www.tradingview.com/chart/" + (D.layout ? D.layout + "/" : "") + "?symbol=" + (ex ? ex + "%3A" : "") + sym.replace(/-/g, ".") + "&interval=D"; }
  function row(i, w) {
    var s = w.s, c = D.cand[s], a = D.all[s], f = D.fv[s] || {}, r;
    if (c) {
      r = { name: c.name, close: c.close, chg: c.chg1d, m1: c.r1m, m3: c.r3m, s20: c.sma20, s50: c.sma50, s200: c.sma200, pp: c.pp_date,
            io: c.inst_own, it: c.inst_trans, ea: c.earnings, vw: c.vol_w || (c.vol_w_calc != null ? c.vol_w_calc.toFixed(2) + "%" : ""),
            vm: c.vol_m || (c.vol_m_calc != null ? c.vol_m_calc.toFixed(2) + "%" : ""), ind: c.industry, url: c.tv_url, fvd: "" };
    } else if (a) {
      r = { name: a[0], close: a[1], chg: a[2], m1: a[3], m3: a[4], s20: a[5], s50: a[6], s200: a[7], pp: a[8],
            io: f.inst_own, it: f.inst_trans, ea: f.earnings, vw: a[9] != null ? a[9].toFixed(2) + "%" : "", vm: a[10] != null ? a[10].toFixed(2) + "%" : "",
            ind: f.industry, url: tv(s, a[11]), fvd: f.date || "" };
    }
    var star = '<button type="button" class="star" data-sym="' + esc(s) + '" aria-pressed="true" aria-label="取消关注 ' + esc(s) + '" title="取消关注">★</button>';
    var since = w.t ? '<span class="sub">关注于 ' + esc(w.t.slice(5)) + "</span>" : "";
    if (!r) return '<tr><td class="rank">' + i + '</td><td class="name"><b>' + esc(s) + "</b>" + star + since +
      '<span class="wst out">今日没有数据（可能停牌或退市）</span></td><td colspan="12"></td></tr>';
    var shown = D.shown[s], st;
    if (shown) st = '<span class="wst in">今日仍在列表 · ' + shown.map(function (k) { return esc(D.sec[k] || k) + " " + k; }).join(" / ") + "</span>";
    else if (c) st = '<span class="wst in">今日仍符合条件（板块里未进前 10）</span>';
    else st = '<span class="wst out">已不符合筛选条件</span>';
    var itv = parseFloat(r.it), itc = itv > 0 ? "pos" : itv < 0 ? "neg" : "";
    var dd = eDays(r.ea), esub = dd === null ? "" : dd >= 0 ? '<span class="sub ' + (dd <= 14 ? "soon" : "") + '">' + dd + " 天后</span>" : '<span class="sub">已过 ' + (-dd) + " 天</span>";
    var hot = parseFloat(r.vm) >= 4;
    var fvNote = r.fvd && r.fvd !== D.day ? '<span class="sub">资料 ' + esc(r.fvd.slice(5)) + "</span>" : "";
    return '<tr><td class="rank">' + i + "</td>" +
      '<td class="name"><a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.name || s) + '</a><span class="tk">' + esc(s) + "</span>" + star +
      '<span class="co">' + esc(r.ind || "") + "</span>" + st + since + "</td>" +
      '<td data-l="收盘">' + num(r.close) + '<span class="sub">' + pct(r.chg, 1) + "</span></td>" +
      '<td data-l="1 个月 / 3 个月">' + pct(r.m1, 0) + '<span class="sub">3 个月 ' + pct(r.m3, 0) + "</span></td>" +
      sma(r.s20, r.close, 20) + sma(r.s50, r.close, 50) + sma(r.s200, r.close, 200) +
      '<td data-l="Pocket Pivot">' + (r.pp ? '<span class="pp">有 · ' + esc(r.pp.slice(5)) + "</span>" : "") + "</td>" +
      '<td data-l="Inst Own">' + esc(r.io || "—") + fvNote + "</td>" +
      '<td data-l="Inst Trans"><span class="' + itc + '">' + esc(r.it || "—") + "</span></td>" +
      '<td data-l="Earnings">' + esc(r.ea || "—") + esub + "</td>" +
      '<td data-l="Volatility W / M"><span class="' + (hot ? "hi" : "") + '">' + esc(r.vw) + " / " + esc(r.vm) + "</span></td>" +
      '<td class="act"><a class="view" href="' + esc(r.url) + '" target="_blank" rel="noopener" title="在 TradingView 打开 ' + esc(s) + ' 图表">查看 ↗</a></td></tr>';
  }
  function render() {
    cnt.textContent = watch.length ? "（" + watch.length + " 只）" : "";
    body.innerHTML = watch.length ? watch.map(function (w, i) { return row(i + 1, w); }).join("")
      : '<tr><td colspan="14" class="empty">还没有关注的股票。在上面板块列表里点股票名旁边的 ☆ 加入。</td></tr>';
  }
  function sync() {
    document.querySelectorAll(".panel .star").forEach(function (b) {
      var on = has(b.dataset.sym);
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.textContent = on ? "★" : "☆";
      b.title = on ? "取消关注" : "关注";
      b.setAttribute("aria-label", (on ? "取消关注 " : "关注 ") + b.dataset.sym);
    });
    render();
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest(".star"); if (!b) return;
    var s = b.dataset.sym;
    if (has(s)) watch = watch.filter(function (x) { return x.s !== s; });
    else { var t = new Date(); watch.push({ s: s, t: t.getFullYear() + "-" + ("0" + (t.getMonth() + 1)).slice(-2) + "-" + ("0" + t.getDate()).slice(-2) }); }
    save(); sync();
  });
  window.addEventListener("storage", function (e) { if (e.key === KEY) { watch = load(); sync(); } });  // 另一个标签页改了也同步
  sync();
})();
"""


def build(ov: dict | None, mk: dict | None, generated: str, all_data: dict | None = None,
          fv: dict | None = None, tv_layout: str = "") -> str:
    rows = (ov or {}).get("rows", [])
    secs = market.by_sector(mk or {})
    tabs, panels = [], []
    for i, r in enumerate(sorted(rows, key=lambda x: x["rank_r1m"])):
        sym = r["sym"]
        tabs.append(
            f'<button type="button" class="tab {r["vcolor"]}" role="tab" id="t-{sym}" aria-controls="p-{sym}" '
            f'aria-selected="false" data-sym="{sym}" data-r1="{r["rank_r1m"]}" data-r3="{r["rank_r3m"]}">'
            f'<span class="t1"><span class="sym">{sym}</span><span class="cn">{r["cn"]}</span></span>'
            f'<span class="t2"><span class="rk">#{r["rank_r1m"]}</span>1 个月 {_pct(r["r1m"])}</span>'
            f'<span class="t2"><span class="rk">#{r["rank_r3m"]}</span>3 个月 {_pct(r["r3m"])}</span></button>')
        chips = "".join(
            f'<span class="chip {"y" if r[f"above{n}"] else "n"}">{n} 日线 {r[f"sma{n}"]:,.2f} '
            f'{"✓" if r[f"above{n}"] else "✗"} {"↑" if r[f"up{n}"] else "↓"}</span>' for n in (10, 20, 50, 200))
        stocks = secs.get(sym, [])
        n_ok = sum(1 for c in stocks if c["setup"])
        panels.append(
            f'<section class="panel" role="tabpanel" id="p-{sym}" aria-labelledby="t-{sym}" hidden>'
            f'<div class="card ov"><div class="ov-head"><div><h2>{sym} · {r["cn"]}</h2>'
            f'<span class="sub">{html.escape(r["note"])}</span></div>'
            f'<div class="px">{r["close"]:,.2f} <small>{_pct(r["chg1d"])}</small></div></div>'
            f'<span class="verdict {r["vcolor"]}">{html.escape(r["verdict"])}</span>'
            f'<div class="stats">'
            f'<div class="stat"><div class="k">近 1 个月 · 排名 #{r["rank_r1m"]}/{len(rows)}</div><div class="v">{_pct(r["r1m"])}</div></div>'
            f'<div class="stat"><div class="k">近 3 个月 · 排名 #{r["rank_r3m"]}/{len(rows)}</div><div class="v">{_pct(r["r3m"])}</div></div>'
            f'<div class="stat"><div class="k">近 6 个月</div><div class="v">{_pct(r["r6m"])}</div></div>'
            f'<div class="stat"><div class="k">1 个月相对标普</div><div class="v">{_pct(r["rs1m"])}</div></div>'
            f'<div class="stat"><div class="k">3 个月相对标普</div><div class="v">{_pct(r["rs3m"])}</div></div>'
            f'</div><div class="chips">{chips}</div>'
            f'<p class="note" style="margin-bottom:0">✓ = 收盘在该均线上方，↑↓ = 均线和一周前相比的方向。相对标普 = 板块涨跌幅减去 SPY 涨跌幅，正数说明跑赢大盘。</p></div>'
            f'<h3>{r["cn"]}板块里符合规则的股票（{len(stocks)} 只，其中形态合格 {n_ok} 只）</h3>'
            f'<div class="card tbl"><table><thead><tr>'
            f'<th>#</th><th>名称 / 代码</th><th>收盘</th><th>1 个月<br>3 个月</th>'
            f'<th>SMA20 {SMA_TIP}</th><th>SMA50</th><th>SMA200</th><th>Pocket Pivot {PP_TIP}</th>'
            f'<th>Inst Own {IO_TIP}</th><th>Inst Trans {IT_TIP}</th><th>Earnings {EA_TIP}</th>'
            f'<th>Volatility {VO_TIP}<br>周 / 月</th><th></th>'
            f'</tr></thead><tbody>{_stock_rows(stocks)}</tbody></table></div></section>')

    if not rows:
        panels.append('<div class="card" style="margin-top:16px">板块数据暂缺，下次运行后会出现。</div>')
    mk_day = (mk or {}).get("day", "—")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>美股市场</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div><h1>美股市场 · 行业板块</h1>
  <p>标准 11 个行业 + 半导体 SMH、生物科技 XBI · 板块数据截至 {(ov or {}).get("date", "—")} · 个股来自 {mk_day} 的扫描 · 生成于 {generated}</p></div>
  <a class="btn" href="latest.html">← 回到今日动量股</a>
</header>

<div class="bar">
  <span class="mut" style="font-size:13px">点板块看整体情况和里面符合规则的股票。#数字是在 {len(rows)} 个板块里的涨幅排名；左边色条：绿 = 偏强，黄 = 震荡，红 = 弱势。</span>
  <span class="sort" role="group" aria-label="板块排序"><button type="button" data-k="r1" aria-pressed="true">按 1 个月排</button><button type="button" data-k="r3" aria-pressed="false">按 3 个月排</button></span>
</div>
<div class="tabs" role="tablist" aria-label="行业板块" id="tabs">{"".join(tabs)}</div>
{"".join(panels)}

<section class="watch" id="watch">
  <div class="watch-head"><h2>★ 我的关注 <span class="mut" id="watch-n" style="font-size:14px;font-weight:500"></span></h2>
  <span class="mut" style="font-size:12.5px">在上面的板块里点 ☆ 加入；在这里点 ★ 取消。关注列表存在这台电脑的浏览器里。</span></div>
  <div class="card tbl" style="margin-top:10px"><table><thead><tr>
    <th>#</th><th>名称 / 代码</th><th>收盘</th><th>1 个月<br>3 个月</th>
    <th>SMA20 {SMA_TIP}</th><th>SMA50</th><th>SMA200</th><th>Pocket Pivot {PP_TIP}</th>
    <th>Inst Own {IO_TIP}</th><th>Inst Trans {IT_TIP}</th><th>Earnings {EA_TIP}</th>
    <th>Volatility {VO_TIP}<br>周 / 月</th><th></th>
  </tr></thead><tbody id="watch-body"><tr><td colspan="14" class="empty">还没有关注的股票。</td></tr></tbody></table></div>
  <p class="note">每天更新：还符合筛选条件的标“今日仍在列表”；跌出条件的标“已不符合条件”，仍然保留在这里，价格、均线、Pocket Pivot、波动率照常每天更新，
  Inst Own / Inst Trans / Earnings 用它最后一次进候选时从 Finviz 抓到的数据（标了资料日期）。换浏览器或清除浏览器数据，关注列表会清空。</p>
</section>
<script type="application/json" id="mk-data">{_data_json(mk, all_data, fv, secs, tv_layout)}</script>

<p class="note">个股的挑选：先放完全符合筛选规则的“形态合格”股（按评分），不足 {market.PER_SECTOR} 只再用 1/3/6 个月涨幅前 3% 的“动量龙头”补上。
行业分类来自 Finviz（半导体行业的股票同时出现在 XLK 和 SMH，生物科技同时出现在 XLV 和 XBI）。点公司名打开 TradingView 图表。</p>
<footer>仅供学习，不构成投资建议。板块 ETF 数据来自 Yahoo Finance，机构持股、财报日、波动率来自 Finviz。</footer>
</main>
<script>
(function () {{
  var box = document.getElementById("tabs");
  if (!box) return;
  var tabs = Array.prototype.slice.call(box.querySelectorAll(".tab"));
  function show(sym) {{
    tabs.forEach(function (t) {{
      var on = t.dataset.sym === sym;
      t.setAttribute("aria-selected", on ? "true" : "false");
      document.getElementById("p-" + t.dataset.sym).hidden = !on;
    }});
    try {{ localStorage.setItem("mk-tab", sym); }} catch (e) {{}}
  }}
  tabs.forEach(function (t) {{ t.addEventListener("click", function () {{ show(t.dataset.sym); }}); }});
  document.querySelectorAll(".sort button").forEach(function (b) {{
    b.addEventListener("click", function () {{
      document.querySelectorAll(".sort button").forEach(function (x) {{ x.setAttribute("aria-pressed", x === b ? "true" : "false"); }});
      var k = b.dataset.k;
      tabs.sort(function (a, c) {{ return (+a.dataset[k]) - (+c.dataset[k]); }}).forEach(function (t) {{ box.appendChild(t); }});
      try {{ localStorage.setItem("mk-sort", k); }} catch (e) {{}}
    }});
  }});
  var saved = null, sort = null;
  try {{ saved = localStorage.getItem("mk-tab"); sort = localStorage.getItem("mk-sort"); }} catch (e) {{}}
  if (sort === "r3") document.querySelector('.sort button[data-k="r3"]').click();
  var want = (location.hash || "").slice(1).toUpperCase();
  if (want && document.getElementById("p-" + want)) saved = want;
  show(saved && document.getElementById("p-" + saved) ? saved : (tabs[0] && tabs[0].dataset.sym));
  window.addEventListener("hashchange", function () {{
    var h = (location.hash || "").slice(1).toUpperCase();
    if (document.getElementById("p-" + h)) show(h);
  }});
}})();
{WATCH_JS}
// 手机上点 i 开关说明
document.addEventListener("click", function (e) {{
  var btn = e.target.closest(".info-btn"), mine = btn ? btn.closest(".tip-wrap") : null;
  document.querySelectorAll(".tip-wrap.open").forEach(function (w) {{ if (w !== mine) w.classList.remove("open"); }});
  if (mine) mine.classList.toggle("open");
}});
</script>
</body>
</html>"""
