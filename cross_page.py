"""交叉股票页面：reports/cross.html（主页面顶部“交叉股票”按钮打开）。

列表 = 林奇基本面名单 × Qullamaggie 动量扫描的交叉；底部“我的关注”和美股市场页面共用同一份关注列表
（浏览器 localStorage 的 mk-watch），在任一页面加星，两边都能看到。
"""
from __future__ import annotations

import html
import json

import cross
from market_page import CSS as BASE_CSS

CSS = BASE_CSS + """
.mkt { margin-top: 20px; display: flex; gap: 14px; align-items: flex-start; border-left: 5px solid var(--line); }
.mkt.down { border-left-color: var(--down); } .mkt.up { border-left-color: var(--up); } .mkt.mixed { border-left-color: var(--amber); }
.mkt .ic { font-size: 24px; line-height: 1; }
.mkt b { font-size: 15px; }
.mkt p { margin: 4px 0 0; font-size: 13.5px; }
.tiers { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 14px; }
.tiers .card { padding: 14px 16px; font-size: 13px; }
.tiers .n { float: right; font-size: 20px; font-weight: 700; font-variant-numeric: tabular-nums; }
.tb { display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 8px; border-radius: 6px; margin-top: 3px; }
.tb.both { background: var(--up-bg); color: var(--up); }
.tb.leader { background: var(--amber-bg); color: var(--amber); }
.tb.watch { background: var(--bg); color: var(--muted); border: 1px solid var(--line); }
.mas { display: inline-flex; gap: 4px; }
.ma { font-size: 11.5px; font-weight: 700; padding: 1px 6px; border-radius: 6px; }
.ma.y { background: var(--up-bg); color: var(--up); } .ma.n { background: var(--down-bg); color: var(--down); }
.pct-top { font-weight: 700; }
td.name { white-space: normal; min-width: 210px; }
@media (max-width: 900px) { .tiers { grid-template-columns: 1fr; } }
"""

JS = r"""
<script>
(function () {
  var KEY = "mk-watch", D = JSON.parse(document.getElementById("cx-data").textContent);
  var body = document.getElementById("watch-body"), cnt = document.getElementById("watch-n");
  function load() { try { var v = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(watch)); } catch (e) {} }
  var watch = load();
  function has(s) { return watch.some(function (x) { return x.s === s; }); }
  function esc(t) { return String(t == null ? "" : t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function pct(x, d) { if (x == null || isNaN(x)) return "—"; var c = x > 0 ? "pos" : x < 0 ? "neg" : ""; return '<span class="' + c + '">' + (x > 0 ? "+" : "") + (x * 100).toFixed(d) + "%</span>"; }
  function num(x) { return x == null ? "—" : x.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function ma(close, v, n) { if (v == null || close == null) return ""; var up = close > v; return '<span class="ma ' + (up ? "y" : "n") + '">' + n + (up ? " ✓" : " ✗") + "</span>"; }
  function tv(sym, ex) { return "https://www.tradingview.com/chart/" + (D.layout ? D.layout + "/" : "") + "?symbol=" + (ex ? ex + "%3A" : "") + sym.replace(/-/g, ".") + "&interval=D"; }
  var TB = { both: "★★ 双重合格", leader: "★ 动量龙头", watch: "候补" };
  function row(i, w) {
    var s = w.s, c = D.cross[s], a = D.all[s], l = D.lynch[s], r;
    if (c) r = { name: c.name, close: c.close, chg: c.chg1d, m1: c.r1m, m3: c.r3m, s20: c.sma20, s50: c.sma50, s200: c.sma200, url: c.tv_url };
    else if (a) r = { name: a[0], close: a[1], chg: a[2], m1: a[3], m3: a[4], s20: a[5], s50: a[6], s200: a[7], url: tv(s, a[11]) };
    var star = '<button type="button" class="star" data-sym="' + esc(s) + '" aria-pressed="true" aria-label="取消关注 ' + esc(s) + '" title="取消关注">★</button>';
    var since = w.t ? '<span class="sub">关注于 ' + esc(w.t.slice(5)) + "</span>" : "";
    if (!r) return '<tr><td class="rank">' + i + '</td><td class="name"><b>' + esc(s) + "</b>" + star + since +
      '<span class="wst out">今日没有数据（可能停牌或退市）</span></td><td colspan="6"></td></tr>';
    var st;
    if (c) st = '<span class="tb ' + c.tier + '">今日交叉 · ' + TB[c.tier] + "</span>";
    else if (l && D.setups[s]) st = '<span class="wst in">林奇名单 + 动量形态</span>';
    else if (l) st = '<span class="wst in">在林奇名单（今日未交叉）</span>';
    else if (D.setups[s]) st = '<span class="wst in">动量形态合格（不在林奇名单）</span>';
    else st = '<span class="wst out">两边都不在</span>';
    var lyc = l ? esc(l.typ) + '<span class="sub">林奇分 ' + Math.round(l.score) + " · PEG " + (l.peg != null ? l.peg.toFixed(2) : "—") + "</span>" : '<span class="mut">—</span>';
    return '<tr><td class="rank">' + i + "</td>" +
      '<td class="name"><a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.name || s) + '</a><span class="tk">' + esc(s) + "</span>" + star +
      "<br>" + st + since + "</td>" +
      '<td data-l="收盘">' + num(r.close) + '<span class="sub">' + pct(r.chg, 1) + "</span></td>" +
      '<td data-l="1 个月 / 3 个月">' + pct(r.m1, 0) + '<span class="sub">3 个月 ' + pct(r.m3, 0) + "</span></td>" +
      '<td class="wide" data-l="均线"><span class="mas">' + ma(r.close, r.s20, 20) + ma(r.close, r.s50, 50) + ma(r.close, r.s200, 200) + "</span></td>" +
      '<td data-l="林奇">' + lyc + "</td>" +
      '<td class="act"><a class="view" href="' + esc(r.url) + '" target="_blank" rel="noopener" title="在 TradingView 打开 ' + esc(s) + ' 图表">查看 ↗</a></td></tr>';
  }
  function render() {
    cnt.textContent = watch.length ? "（" + watch.length + " 只）" : "";
    body.innerHTML = watch.length ? watch.map(function (w, i) { return row(i + 1, w); }).join("")
      : '<tr><td colspan="7" class="empty">还没有关注的股票。在上面列表里点股票名旁边的 ☆ 加入。</td></tr>';
  }
  function sync() {
    document.querySelectorAll("#cx-list .star").forEach(function (b) {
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
  window.addEventListener("storage", function (e) { if (e.key === KEY) { watch = load(); sync(); } });
  sync();
})();
</script>
"""

STAGE_NAME = {1: "① 熊市恐慌期", 2: "② 牛市初期", 3: "③ 牛市中后期", 4: "④ 牛市狂热期"}


def _p(x, d=0, signed=True):
    if x is None:
        return "—"
    cls = "pos" if x > 0 else ("neg" if x < 0 else "")
    return f'<span class="{cls}">{x * 100:+.{d}f}%</span>' if signed else f"{x * 100:.{d}f}%"


def _ma(close, v, n):
    if v is None or close is None:
        return ""
    up = close > v
    return f'<span class="ma {"y" if up else "n"}">{n} {"✓" if up else "✗"}</span>'


def _market(m: dict | None, n_both: int) -> str:
    if not m:
        return ""
    stage = "调整 / 过渡期" if m.get("transition") else STAGE_NAME.get(m.get("stage"), "")
    if m["iron"] == "up":
        ic, head = "📈", f"铁律：顺风 · 林奇晴雨表：{stage}"
        txt = ("大盘站稳 20/50 日线且均线向上。★★ 双重合格的股票，突破买点（近 5 日高点）可以按 Qullamaggie 规则执行，"
               "止损不超过 1 个 ADR；★ 和候补先关注，等它们收紧整理。")
    elif m["iron"] == "down":
        ic, head = "📉", f"铁律：逆风 · 林奇晴雨表：{stage}"
        txt = ("大盘在 20/50 日线下方且均线向下：哪怕是两种方法都看中的好股票，也不要追突破。现在只加关注、跟踪它们是不是继续扛跌；"
               "等铁律转顺风，这里的股票就是第一批要买的。")
    else:
        ic, head = "⏸", f"铁律：方向不一致 · 林奇晴雨表：{stage}"
        txt = "大盘均线方向还没统一。★★ 股票最多用很小的仓位试探，其余先关注。"
    return (f'<div class="card mkt {m["iron"]}"><span class="ic" aria-hidden="true">{ic}</span>'
            f'<div><b>{html.escape(head)}</b><p>{html.escape(txt)}</p></div></div>')


def _row(i: int, it: dict) -> str:
    t = it["tier"]
    pm = 100 - it["p_mom"]
    plan = (f'&gt; {it["entry"]:.2f}<span class="sub">止损 {it["stop"]:.2f}（−{it["risk_pct"]:.1f}%）</span>'
            if t == "both" and it.get("entry") else '<span class="mut">等形态</span>')
    ly = (f'{html.escape(it["typ"])}<span class="sub">林奇分 {it["lynch_score"]:.0f} · PEG '
          f'{it["peg"]:.2f}</span>' if it.get("peg") else f'{html.escape(it["typ"])}<span class="sub">林奇分 {it["lynch_score"]:.0f}</span>')
    url = html.escape(it["tv_url"])
    return (
        f'<tr><td class="rank">{i}</td>'
        f'<td class="name"><a href="{url}" target="_blank" rel="noopener">{html.escape(it["name"])}</a><span class="tk">{it["symbol"]}</span>'
        f'<button type="button" class="star" data-sym="{it["symbol"]}" aria-pressed="false" aria-label="关注 {it["symbol"]}" title="关注">☆</button>'
        f'<br><span class="tb {t}" title="{html.escape(cross.TIERS[t]["note"])}">{cross.TIERS[t]["badge"]}</span>'
        f'<span class="co">{html.escape(it["sector"])} · {html.escape(it["industry"])}</span></td>'
        f'<td data-l="收盘">{it["close"]:.2f}<span class="sub">{_p(it.get("chg1d"), 1)}</span></td>'
        f'<td data-l="1 / 3 / 6 个月">{_p(it.get("r1m"))}<span class="sub">3 月 {_p(it.get("r3m"))} · 6 月 {_p(it.get("r6m"))}</span></td>'
        f'<td data-l="动量排名"><span class="{"pct-top" if pm <= 3 else ""}">前 {max(pm, 0.1):.0f}%</span>'
        f'<span class="sub">ADR {it["adr"]:.1f}% · 距高点 {_p(it.get("dist_hi"))}</span></td>'
        f'<td data-l="均线"><span class="mas">{_ma(it["close"], it.get("sma20"), 20)}{_ma(it["close"], it.get("sma50"), 50)}'
        f'{_ma(it["close"], it.get("sma200"), 200)}</span></td>'
        f'<td data-l="林奇">{ly}</td>'
        f'<td data-l="营收 / 净利 3 年复合">{_p(it.get("rev_cagr"), 0, False)}<span class="sub">净利 {_p(it.get("ni_cagr"), 0, False)}</span></td>'
        f'<td data-l="买点 / 止损">{plan}</td>'
        f'<td class="act"><a class="view" href="{url}" target="_blank" rel="noopener" title="在 TradingView 打开 {it["symbol"]} 图表">查看 ↗</a></td></tr>')


def build(cx: dict | None, all_data: dict | None, lynch_rows: list[dict], setup_syms: list[str],
          generated: str, layout: str = "") -> str:
    items = (cx or {}).get("items", [])
    counts = {k: sum(1 for x in items if x["tier"] == k) for k in cross.TIERS}
    tiers = "".join(
        f'<div class="card"><span class="n">{counts[k]}</span><span class="tb {k}">{v["badge"]}</span>'
        f'<p style="margin:8px 0 0">{html.escape(v["note"])}</p></div>' for k, v in cross.TIERS.items())
    body = "".join(_row(i, it) for i, it in enumerate(items, 1)) or \
        '<tr><td colspan="10" class="empty">今天没有交叉股票。两种方法同时看中的情况本来就少，调整期更少；可以先看下面“我的关注”。</td></tr>'
    data = dict(
        layout=layout,
        cross={x["symbol"]: x for x in items},
        all=(all_data or {}).get("stocks", {}),
        lynch={r["symbol"]: dict(typ=r.get("typ"), score=r.get("score"), peg=r.get("peg")) for r in lynch_rows},
        setups={s: 1 for s in setup_syms},
    )
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    sub = (f'数据截至美股 {html.escape(str(cx.get("data_date", "")))} 收盘 · 林奇名单更新于 {html.escape(str(cx.get("lynch_date", "")))}'
           f'（{cx.get("n_lynch", 0)} 只）· 动量形态合格 {cx.get("n_setups", 0)} 只 · 生成于 {generated}') if cx else f"生成于 {generated}"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>交叉股票</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>交叉股票 {len(items)} 只</h1>
    <p>林奇基本面 × Qullamaggie 动量：两种方法同时看中的股票 · {sub}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

{_market((cx or {}).get("market"), counts["both"])}

<div class="tiers">{tiers}</div>

<div class="card tbl" id="cx-list" style="margin-top:16px"><table><thead><tr>
  <th>#</th><th>名称 / 代码</th><th>收盘</th><th>1 个月<br>3 / 6 个月</th><th>动量排名</th><th>均线</th>
  <th>林奇类型</th><th>营收 / 净利<br>3 年复合</th><th>买点 / 止损</th><th></th>
</tr></thead><tbody>{body}</tbody></table></div>
<p class="note">动量排名 = 1/3/6 个月涨幅里最好的那项在全市场的百分位，“前 3%”就是 Qullamaggie 说的龙头。
买点 / 止损只给 ★★ 双重合格的股票（突破近 5 日高点买入，止损不超过 1 个 ADR）。林奇名单每周六更新，动量扫描每天更新。</p>

<section class="watch" id="watch">
  <div class="watch-head"><h2>★ 我的关注 <span class="mut" id="watch-n" style="font-size:14px;font-weight:500"></span></h2>
  <span class="mut" style="font-size:12.5px">在上面列表里点 ☆ 加入；在这里点 ★ 取消。和「美股市场」页面共用同一份关注列表，存在这台电脑的浏览器里。</span></div>
  <div class="card tbl" style="margin-top:10px"><table><thead><tr>
    <th>#</th><th>名称 / 代码</th><th>收盘</th><th>1 个月<br>3 个月</th><th>均线</th><th>林奇</th><th></th>
  </tr></thead><tbody id="watch-body"><tr><td colspan="7" class="empty">还没有关注的股票。</td></tr></tbody></table></div>
  <p class="note">每天更新：还是交叉股的标“今日交叉”；只剩一边符合的会写明是林奇名单还是动量形态；两边都不在了也保留在这里，价格和均线照常更新。
  换浏览器或清除浏览器数据，关注列表会清空。</p>
</section>

<footer>仅供学习，不构成投资建议。</footer>
</main>
<script type="application/json" id="cx-data">{blob}</script>
{JS}
</body>
</html>"""
