"""个人交易统计页面：reports/journal.html（主页面顶部按钮打开）。"""
from __future__ import annotations

import html
from datetime import date

import numpy as np
import pandas as pd

import journal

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
main { max-width: 1200px; margin: 0 auto; padding: 28px 16px 48px; }
header { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; flex-wrap: wrap; }
h1 { font-size: 26px; margin: 0 0 4px; }
header p { margin: 0; color: var(--muted); font-size: 13px; }
h2 { font-size: 17px; margin: 32px 0 12px; }
h3 { font-size: 15px; margin: 0 0 10px; }
a { color: var(--accent); }
.btn { display: inline-block; font-size: 13px; font-weight: 600; color: var(--accent); text-decoration: none; background: var(--card);
  border: 1px solid var(--line); border-radius: 999px; padding: 6px 14px; cursor: pointer; font-family: inherit; }
.btn:hover, .btn:focus-visible { border-color: var(--accent); outline: none; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 20px; }
.rules { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 20px; }
.rules .card { padding: 14px 16px; font-size: 13.5px; }
.rules b { display: block; font-size: 14.5px; margin-bottom: 4px; }
.rules .f { color: var(--muted); }
.tiles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 12px 0; }
.tile { background: var(--card); border: 1px solid var(--line); border-left: 5px solid var(--line); border-radius: 12px; padding: 12px 14px; }
.tile .t { font-size: 13px; color: var(--muted); }
.tile .v { font-size: 26px; font-weight: 700; font-variant-numeric: tabular-nums; margin: 2px 0; }
.tile .l { font-size: 13px; font-weight: 650; }
.tile .s { font-size: 12px; color: var(--muted); margin-top: 2px; }
.tile.green { border-left-color: var(--up); } .tile.green .l { color: var(--up); }
.tile.yellow { border-left-color: var(--amber); } .tile.yellow .l { color: var(--amber); }
.tile.red { border-left-color: var(--down); background: linear-gradient(90deg, var(--down-bg), var(--card) 60%); } .tile.red .l { color: var(--down); }
.acc { margin-top: 16px; }
.acc[hidden] { display: none; }
.tabs { display: inline-flex; gap: 4px; padding: 4px; margin-top: 28px; background: var(--card); border: 1px solid var(--line); border-radius: 999px; }
.tab { font: inherit; font-size: 14px; font-weight: 650; padding: 7px 18px; border-radius: 999px; border: 0; background: none;
  color: var(--muted); cursor: pointer; }
.tab .cnt { font-weight: 500; font-size: 12px; margin-left: 4px; }
.tab[aria-selected="true"] { background: var(--ink); color: var(--card); }
.tab:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.acc-head { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.acc-head .badge { font-size: 12px; font-weight: 700; padding: 2px 10px; border-radius: 999px; background: var(--amber-bg); color: var(--amber); }
.acc-head .badge.real { background: var(--down-bg); color: var(--down); }
.small { font-size: 12.5px; color: var(--muted); }
.warn { margin-top: 10px; padding: 10px 14px; border-radius: 10px; background: var(--down-bg); color: var(--down); font-weight: 600; font-size: 13.5px; }
.hint { margin-top: 10px; padding: 10px 14px; border-radius: 10px; background: var(--amber-bg); color: var(--amber); font-size: 13.5px; }
.tbl { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 13.5px; }
th { text-align: right; font-size: 12px; font-weight: 600; color: var(--muted); padding: 0 8px 8px; border-bottom: 1px solid var(--line); white-space: nowrap; }
td { text-align: right; padding: 9px 8px; border-bottom: 1px solid var(--line); white-space: nowrap; }
th:first-child, td:first-child, th.l, td.l { text-align: left; }
td.wrap { white-space: normal; min-width: 160px; text-align: left; }
tr:last-child td { border-bottom: 0; }
.pos { color: var(--up); } .neg { color: var(--down); } .mut { color: var(--muted); }
.form { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; }
.form label { font-size: 12px; color: var(--muted); display: block; }
.form input, .form select { width: 100%; font: inherit; font-size: 14px; padding: 6px 8px; margin-top: 3px;
  border: 1px solid var(--line); border-radius: 8px; background: var(--card); color: var(--ink); }
.form input:focus, .form select:focus { outline: 2px solid var(--accent); outline-offset: -1px; }
.line-out { margin-top: 12px; display: flex; gap: 8px; align-items: center; }
.line-out code { flex: 1; font: 12.5px/1.5 "SF Mono", ui-monospace, Menlo, monospace; background: var(--bg); border-radius: 8px;
  padding: 8px 10px; overflow-x: auto; white-space: nowrap; }
.steps { margin: 0; padding-left: 20px; font-size: 14px; }
.steps li { margin: 4px 0; }
code.inl { font: 12.5px "SF Mono", ui-monospace, Menlo, monospace; background: var(--bg); padding: 1px 5px; border-radius: 4px; }
footer { margin-top: 32px; font-size: 12px; color: var(--muted); }
@media (max-width: 720px) {
  .rules, .tiles { grid-template-columns: 1fr; }
  .form { grid-template-columns: 1fr 1fr; }
  .line-out { flex-direction: column; align-items: stretch; }
}
"""


def _num(x, d=2):
    return "—" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:,.{d}f}"


def _tiles(st: dict) -> str:
    wr_l, wr_c = journal.level_wr(st["win_rate"])
    po_l, po_c = journal.level_payoff(st["payoff"])
    ml_l, ml_c = journal.level_maxloss(st["max_loss"])
    po_v = "∞" if st["payoff"] == np.inf else _num(st["payoff"], 2)
    worst = f"{st['max_loss_sym']} · {st['max_loss_date']}" if st["max_loss_sym"] else "还没有亏损单"
    return (
        f'<div class="tiles">'
        f'<div class="tile {wr_c}"><div class="t">胜率 Win Rate</div><div class="v">{st["win_rate"] * 100:.0f}%</div>'
        f'<div class="l">{wr_l}</div><div class="s">赚 {st["wins"]} 笔 / 共 {st["n"]} 笔</div></div>'
        f'<div class="tile {po_c}"><div class="t">平均盈亏比 Avg Win / Avg Loss</div><div class="v">{po_v}</div>'
        f'<div class="l">{po_l}</div><div class="s">平均赚 {_num(st["avg_win"], 0)} · 平均亏 {_num(st["avg_loss"], 0)}</div></div>'
        f'<div class="tile {ml_c}"><div class="t">最大单笔亏损 Max Loss</div><div class="v">{st["max_loss"] * 100:.2f}%</div>'
        f'<div class="l">{ml_l}</div><div class="s">{html.escape(worst)}</div></div>'
        f'</div>'
    )


def _behavior(a: dict) -> str:
    """行为检查：处置效应、过度交易（行为金融里证据最硬的两个散户毛病）。"""
    hw, hl, pm = a.get("hold_win"), a.get("hold_loss"), a.get("per_month", 0)
    parts = []
    if hw == hw and hl == hl and hw is not None and hl is not None:
        bad = hl > hw
        parts.append(f'赚钱单平均拿 <b>{hw:.1f}</b> 个交易日，亏钱单平均拿 <b>{hl:.1f}</b> 个交易日'
                     + ('。<b>亏钱单拿得比赚钱单还久</b>：这是“处置效应”（过早卖赚钱的、死拿亏钱的），检查止损是不是挂晚了、赚钱单是不是没按 10 / 20 日线拿住。'
                        if bad else '。赚钱单拿得更久，方向对。'))
    if pm:
        parts.append(f'平均每月 <b>{pm:.1f}</b> 笔' + ('。每月超过 10 笔时，检查是不是在凑交易：研究发现交易越频繁的散户，扣掉成本后收益越差。' if pm > 10 else '。'))
    if not parts:
        return ""
    cls = "warn" if (hw == hw and hl == hl and hw is not None and hl is not None and hl > hw) or pm > 10 else "hint"
    return f'<div class="{cls}"><b>行为检查</b>：{"".join(parts)}</div>'


def _concentration(rows: list) -> str:
    """持仓相关性：同一细分行业 / 同一大板块拿了 2 只以上，板块一跌会一起止损，等于一笔放大的仓位。"""
    syms = sorted({str(o["symbol"]).strip().upper() for o in rows if str(o.get("symbol", "")).strip()})
    if len(syms) < 2:
        return ""
    try:
        import market
        fv = market.finviz_many(syms)
    except Exception:  # noqa: BLE001
        return ""
    by_ind, by_sec = {}, {}
    for s in syms:
        f = fv.get(s) or {}
        if f.get("industry"):
            by_ind.setdefault(f["industry"], []).append(s)
        if f.get("sector"):
            by_sec.setdefault(f["sector"], []).append(s)
    ind = {k: v for k, v in by_ind.items() if len(v) >= 2}
    sec = {k: v for k, v in by_sec.items() if len(v) >= 2 and not any(set(v) <= set(x) for x in ind.values())}
    if not ind and not sec:
        return ""
    parts = [f'{html.escape(k)}：{"、".join(v)}' for k, v in {**ind, **sec}.items()]
    cls = "warn" if ind else "hint"
    return (f'<div class="{cls}"><b>持仓相关性</b>：{"；".join(parts)}。'
            '同一个行业 / 板块的几只股票会一起涨跌，板块一跌就会同时止损，实际风险是单笔的几倍。'
            '要么只留最强的一只，要么把这几只的风险加起来不超过 1–1.5% 账户。</div>')


def _batches(rows: list) -> str:
    if not rows:
        return ""
    tr = []
    for b in rows:
        po = "∞" if b["payoff"] == np.inf else _num(b["payoff"], 2)
        tr.append(
            f'<tr><td>{b["label"]}{"" if b["done"] else " <span class=mut>· 进行中</span>"}</td><td>{b["n"]}</td>'
            f'<td>{b["win_rate"] * 100:.0f}%</td><td>{po}</td>'
            f'<td class="{"neg" if b["max_loss"] < -journal.MAX_LOSS_TOL else ""}">{b["max_loss"] * 100:.2f}%</td>'
            f'<td>{len(b["violations"]) or "—"}</td><td>{_num(b["exp_r"], 2)}R</td>'
            f'<td class="{"pos" if b["total"] > 0 else "neg" if b["total"] < 0 else ""}">{_num(b["total"], 0)}</td></tr>')
    return ('<h3 style="margin-top:16px">每 20 笔一批</h3><div class="card tbl"><table><thead><tr>'
            '<th>批次</th><th>笔数</th><th>胜率</th><th>盈亏比</th><th>最大单笔亏损</th><th>违规笔数</th>'
            '<th title="平均每笔赚多少个 R（R = 计划风险金额）。正数才说明系统长期能赚钱">期望值</th><th>合计盈亏</th>'
            f'</tr></thead><tbody>{"".join(tr)}</tbody></table></div>')


def _open(rows: list) -> str:
    if not rows:
        return ""
    today = date.today()
    tr = []
    for o in rows:
        d = o["date_in"]
        n = int(np.busday_count(d, today)) + 1 if d is not None and pd.notna(d) else None
        hint = ""
        if n is not None:
            if n <= 2:
                hint = "跌破买入当天最低价就全部止损"
            elif n <= 5:
                hint = "第 3–5 天：卖 1/3–1/2，剩余止损移到成本价"
            else:
                hint = "收盘守住 10 / 20 日线就拿，收盘跌破清仓"
        risk = o["planned_risk_pct"]
        tr.append(
            f'<tr><td>{html.escape(str(o["symbol"]))}</td><td>{d or "—"}</td><td>{n if n else "—"}</td>'
            f'<td>{_num(o["entry"])}</td><td>{_num(o["stop"])}</td><td>{_num(o["shares"], 0)}</td>'
            f'<td class="{"neg" if isinstance(risk, float) and risk > journal.MAX_LOSS_LINE + 1e-9 else ""}">'
            f'{"—" if not isinstance(risk, float) or not np.isfinite(risk) else f"{risk * 100:.2f}%"}</td>'
            f'<td class="wrap">{hint}</td></tr>')
    return ('<h3 style="margin-top:16px">持仓中</h3><div class="card tbl"><table><thead><tr>'
            '<th>代码</th><th class="l">开仓日</th><th>第几个交易日</th><th>买入价</th><th>止损价</th><th>股数</th>'
            '<th title="(买入价 − 止损价) × 股数 ÷ 本金">计划风险</th><th class="l">今天该做什么</th>'
            f'</tr></thead><tbody>{"".join(tr)}</tbody></table></div>')


def _recent(rows: list) -> str:
    if not rows:
        return ""
    tr = []
    for t in rows:
        pnl, pct, r = t["pnl"], t["pct_cap"], t["r"]
        cls = "pos" if pnl > 0 else "neg" if pnl < 0 else ""
        tr.append(
            f'<tr><td>{t["date_out"]}</td><td class="l">{html.escape(str(t["symbol"]))}</td>'
            f'<td>{_num(t["entry"])} → {_num(t["exit"])}</td><td>{_num(t["shares"], 0)}</td>'
            f'<td class="{cls}">{_num(pnl, 0)}</td>'
            f'<td class="{"neg" if isinstance(pct, float) and pct < -journal.MAX_LOSS_LINE else cls}">'
            f'{"—" if not isinstance(pct, float) or not np.isfinite(pct) else f"{pct * 100:+.2f}%"}</td>'
            f'<td class="{cls}">{"—" if not isinstance(r, float) or not np.isfinite(r) else f"{r:+.1f}R"}</td>'
            f'<td>{"—" if not isinstance(t["days"], (int, float)) or not np.isfinite(t["days"]) else int(t["days"])}</td>'
            f'<td class="wrap">{html.escape(t["exit_reason"])}</td><td class="wrap">{html.escape(t["review"])}'
            f'{"<br><span class=mut>" + html.escape(t["notes"]) + "</span>" if t["notes"] else ""}</td></tr>')
    return ('<h3 style="margin-top:16px">最近的交易（新的在上）</h3><div class="card tbl"><table><thead><tr>'
            '<th>平仓日</th><th class="l">代码</th><th>买 → 卖</th><th>股数</th><th>盈亏</th><th>占本金</th><th>R</th>'
            '<th>持有天数</th><th class="l">出场原因</th><th class="l">复盘</th>'
            f'</tr></thead><tbody>{"".join(tr)}</tbody></table></div>')


FORM = """
<h2>记一笔</h2>
<div class="card">
<p class="small" style="margin-top:0">这是本地网页，不能直接写文件。填好后点“复制”，粘贴到 <code class="inl">journal/trades.csv</code> 最后一行，保存后重跑
<code class="inl">./run.sh</code>（或 <code class="inl">.venv/bin/python screener.py --page-only</code>）就会更新统计。也可以直接把成交情况告诉 Claude 帮你记。</p>
<div class="form" id="jf">
  <div><label for="f-no">序号</label><input id="f-no" type="number" min="1" value="__NEXT__"></div>
  <div><label for="f-acc">账户</label><select id="f-acc"><option>模拟</option><option>实盘</option></select></div>
  <div><label for="f-sym">代码</label><input id="f-sym" placeholder="如 CLMB" autocapitalize="characters"></div>
  <div><label for="f-setup">形态</label><select id="f-setup"><option>突破</option><option>EP</option><option>其他</option></select></div>
  <div><label for="f-din">开仓日期</label><input id="f-din" type="date"></div>
  <div><label for="f-entry">买入价</label><input id="f-entry" type="number" step="0.01" inputmode="decimal"></div>
  <div><label for="f-stop">止损价（当天最低）</label><input id="f-stop" type="number" step="0.01" inputmode="decimal"></div>
  <div><label for="f-sh">股数</label><input id="f-sh" type="number" step="1" inputmode="numeric"></div>
  <div><label for="f-cap">本金</label><input id="f-cap" type="number" step="100" inputmode="decimal"></div>
  <div><label for="f-dout">平仓日期（持仓中留空）</label><input id="f-dout" type="date"></div>
  <div><label for="f-exit">卖出均价（持仓中留空）</label><input id="f-exit" type="number" step="0.01" inputmode="decimal"></div>
  <div><label for="f-fee">手续费</label><input id="f-fee" type="number" step="0.01" inputmode="decimal" value="0"></div>
  <div><label for="f-reason">出场原因</label><input id="f-reason" placeholder="跌破当天低点 / 第4天减半+跌破10日线"></div>
  <div><label for="f-review">复盘分类</label><select id="f-review"><option></option><option>按规则止损</option><option>形态没走好（手痒）</option>
    <option>标准形态遇大盘跳水</option><option>按规则卖</option><option>情绪提前卖</option></select></div>
  <div><label for="f-notes">备注</label><input id="f-notes" placeholder="截图文件名、心得"></div>
</div>
<div class="line-out"><code id="f-line">填写后这里生成一行</code><button type="button" class="btn" id="f-copy">复制这一行</button></div>
<p class="small" id="f-risk"></p>
</div>
<script>
(function () {
  var ids = ["no", "acc", "sym", "setup", "din", "entry", "stop", "sh", "cap", "dout", "exit", "fee", "reason", "review", "notes"];
  var el = {}; ids.forEach(function (k) { el[k] = document.getElementById("f-" + k); });
  try { var c = localStorage.getItem("j-cap"); if (c) el.cap.value = c; } catch (e) {}
  function clean(v) { v = String(v || "").trim(); return /[",\\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }
  function upd() {
    try { localStorage.setItem("j-cap", el.cap.value); } catch (e) {}
    el.sym.value = el.sym.value.toUpperCase();
    document.getElementById("f-line").textContent = ids.map(function (k) { return clean(el[k].value); }).join(",");
    var E = +el.entry.value, S = +el.stop.value, N = +el.sh.value, C = +el.cap.value, out = "";
    if (E > 0 && S > 0 && N > 0 && C > 0) {
      var risk = (E - S) * N / C * 100;
      out = "计划风险：" + risk.toFixed(2) + "% 本金" + (risk > 0.5 ? "，超过 0.5% 红线，股数要减少到 " + Math.floor(C * 0.005 / (E - S)) + " 股以内" : "，在 0.5% 以内");
    }
    document.getElementById("f-risk").textContent = out;
  }
  ids.forEach(function (k) { el[k].addEventListener("input", upd); el[k].addEventListener("change", upd); });
  document.getElementById("f-copy").addEventListener("click", function () {
    var t = document.getElementById("f-line").textContent, b = this;
    function done() { b.textContent = "已复制 ✓"; setTimeout(function () { b.textContent = "复制这一行"; }, 1500); }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).then(done, fallback);
    } else { fallback(); }
    function fallback() {
      var r = document.createRange(); r.selectNodeContents(document.getElementById("f-line"));
      var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
      try { document.execCommand("copy"); done(); } catch (e) { b.textContent = "已选中，按 ⌘C"; }
    }
  });
  upd();
})();
</script>
"""


def build(summary: dict, generated: str) -> str:
    names = ["模拟", "实盘"] + [a for a in summary if a not in ("模拟", "实盘")]
    tabs, accounts = [], []
    for i, acc in enumerate(names):
        v = summary.get(acc) or dict(all=None, batches=[], recent=[], open=[])
        a = v["all"]
        body = ""
        if a:
            body += _tiles(a)
            if a["n"] < journal.BATCH:
                body += f'<p class="small">已平仓 {a["n"]} 笔，还不到 20 笔，数字波动会很大，仅供参考。满 20 笔先查纪律，胜率和盈亏比累计 30 笔以上再下结论。</p>'
            if a["violations"]:
                items = "、".join(f'#{x["no"]} {x["symbol"]}（{x["date_out"]}，{x["pct_cap"] * 100:.2f}%）'
                                 for x in a["violations"])
                body += f'<div class="warn">⚠ 明显超过 0.5% 红线（&gt;0.55%）的交易：{html.escape(items)}。复盘：是止损挂晚了、仓位算错了，还是跳空滑点？</div>'
            if a["slight"]:
                body += (f'<div class="hint">{a["slight"]} 笔亏损在 0.50–0.55% 之间，多半是手续费或滑点。'
                         '算仓位时按 0.45% 左右留点余地，止损打到时就能守在 0.5% 以内。</div>')
            body += _behavior(a)
            if np.isfinite(a["payoff"]) and a["payoff"] < 2.5 and a["n"] >= 10:
                body += '<div class="hint">盈亏比低于 2.5：看看“最近的交易”里赚钱的单是不是持有天数太短（没拿住），亏钱的单是不是止损放太宽。</div>'
        body += _batches(v["batches"]) + _open(v["open"]) + _concentration(v["open"]) + _recent(v["recent"])
        if not body:
            tip = ("先按铁律做模拟盘：每做一笔，用下面的“记一笔”生成一行，粘贴到 journal/trades.csv。"
                   "平仓后补上平仓日期、卖出均价、出场原因和复盘分类。" if acc == "模拟" else
                   "模拟盘累计 30 笔以上、三个数字都达标后，再用小钱实盘（头 30 笔每笔风险 0.25–0.5%）。")
            body = f'<div class="card"><p style="margin:0">还没有{html.escape(acc)}盘记录。</p><p class="small" style="margin:6px 0 0">{html.escape(tip)}</p></div>'
        n_closed = a["n"] if a else 0
        tabs.append(f'<button type="button" class="tab" role="tab" id="tab-{i}" aria-controls="acc-{i}" '
                    f'aria-selected="{"true" if i == 0 else "false"}" data-acc="{html.escape(acc)}">'
                    f'{html.escape(acc)}盘<span class="cnt">{n_closed}</span></button>')
        accounts.append(
            f'<section class="acc" role="tabpanel" id="acc-{i}" aria-labelledby="tab-{i}"{"" if i == 0 else " hidden"}>'
            f'<p class="small">已平仓 {n_closed} 笔 · 持仓中 {len(v["open"])} 笔</p>{body}</section>')

    nxt = 1
    try:
        nos = pd.to_numeric(journal.load()["no"], errors="coerce").dropna()
        nxt = int(nos.max()) + 1 if len(nos) else 1
    except Exception:  # noqa: BLE001
        pass

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>个人复盘表</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div><h1>个人交易统计</h1>
  <p>比任何外部指标都重要 · 每做完 20 笔算一次 · 数据来自 journal/trades.csv · 生成于 {generated}</p></div>
  <a class="btn" href="latest.html">← 回到今日动量股</a>
</header>

<div class="rules">
  <div class="card"><b>胜率 Win Rate</b><span class="f">赚钱次数 ÷ 总交易次数</span><br>保持在 <b style="display:inline">25–40%</b> 就属正常。动量突破本来就是“亏多赚少、亏小赚大”。</div>
  <div class="card"><b>平均盈亏比 Avg Win / Avg Loss</b><span class="f">平均每笔赚的钱 ÷ 平均每笔亏的钱</span><br>必须 <b style="display:inline">大于 2.5–3 倍</b>，否则要么没拿住大赢单，要么止损放太宽。</div>
  <div class="card"><b>最大单笔亏损 Max Loss</b><span class="f">亏得最多那一笔占本金的 %</span><br>检查有没有任何一笔超过 <b style="display:inline">0.5% 红线</b>。只要这个数字永远不失控，账户就永远安全。<span class="f">（超过 0.55% 算违规；0.50–0.55% 标黄，多半是手续费 / 滑点）</span></div>
</div>

<div class="tabs" role="tablist" aria-label="账户">{"".join(tabs)}</div>
{"".join(accounts)}
{FORM.replace("__NEXT__", str(nxt))}
<script>
// 模拟盘 / 实盘切换，记住上次看的标签；“记一笔”的账户跟着切换
(function () {{
  var tabs = document.querySelectorAll(".tab"), acc = document.getElementById("f-acc");
  function show(i) {{
    tabs.forEach(function (t, j) {{
      t.setAttribute("aria-selected", i === j ? "true" : "false");
      document.getElementById("acc-" + j).hidden = i !== j;
    }});
    if (acc) {{ acc.value = tabs[i].dataset.acc; acc.dispatchEvent(new Event("change")); }}
    try {{ localStorage.setItem("j-tab", i); }} catch (e) {{}}
  }}
  tabs.forEach(function (t, i) {{ t.addEventListener("click", function () {{ show(i); }}); }});
  var saved = 0;
  try {{ saved = +(localStorage.getItem("j-tab") || 0); }} catch (e) {{}}
  show(saved < tabs.length ? saved : 0);
}})();
</script>

<footer>模拟盘和实盘分开统计。只算已平仓的交易；“占本金 %”用开仓时填的本金算；R = 盈亏 ÷ 计划风险金额（买入价 − 止损价）× 股数。</footer>
</main>
</body>
</html>"""
