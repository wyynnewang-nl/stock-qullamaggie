"""交易计划页：reports/plan.html（首页顶部“🤖 交易计划”按钮打开）。计划由 planner.plan() 算出。"""
from __future__ import annotations

import html

import planner
from market_page import CSS as BASE_CSS

WD = "一二三四五六日"

CSS = BASE_CSS + """
main { max-width: 1100px; }
.banner { padding: 14px 16px; margin-top: 16px; border-left: 5px solid var(--amber); }
.banner.go { border-left-color: var(--up); } .banner.wait { border-left-color: var(--down); }
.banner b.big { font-size: 17px; }
.banner p { margin: 6px 0 0; }
.stats { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; margin-top: 14px; }
.stats .card { padding: 10px 12px; }
.stats .k { font-size: 12.5px; color: var(--muted); }
.stats .v { font-size: 22px; font-weight: 750; margin-top: 2px; }
.stats .s { font-size: 12px; color: var(--muted); }
.stock { margin-top: 16px; padding: 14px 16px; }
.stock h2 { font-size: 18px; margin: 0; display: flex; gap: 10px; align-items: baseline; flex-wrap: wrap; }
.stock h2 a { color: var(--ink); text-decoration: none; } .stock h2 a:hover { color: var(--accent); }
.stock .tk { font-size: 13px; color: var(--muted); font-weight: 600; }
.tag { font-size: 12px; font-weight: 700; padding: 2px 8px; border-radius: 4px; white-space: nowrap; }
.tag.today { background: var(--up-bg); color: var(--up); } .tag.later { background: var(--amber-bg); color: var(--amber); }
.tag.sim { background: var(--down-bg); color: var(--down); } .tag.info { background: var(--card); color: var(--muted); border: 1px solid var(--line); }
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 10px; }
.box h3 { font-size: 14px; margin: 0 0 6px; color: var(--muted); }
.order { font-size: 15px; line-height: 1.7; }
.order b { font-size: 16px; }
.num { font-variant-numeric: tabular-nums; }
.box ul { margin: 4px 0 0; padding-left: 18px; } .box li { margin: 3px 0; font-size: 13.5px; line-height: 1.55; }
table.steps { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13.5px; }
table.steps th { text-align: left; color: var(--muted); font-weight: 600; font-size: 12.5px; border-bottom: 2px solid var(--line); padding: 6px 8px; }
table.steps td { border-bottom: 1px solid var(--line); padding: 7px 8px; vertical-align: top; line-height: 1.55; text-align: left; white-space: normal; }
table.steps td.when { white-space: nowrap; font-weight: 650; }
table.steps td.sh { white-space: nowrap; font-weight: 750; }
.buy { color: var(--up); } .sell { color: var(--down); } .warn { color: var(--amber); }
.skip td { font-size: 13.5px; }
.rules li { margin: 5px 0; line-height: 1.6; font-size: 13.5px; }
.gr { display: inline-block; min-width: 22px; text-align: center; font-size: 11.5px; font-weight: 700; padding: 0 5px; border-radius: 3px; background: var(--accent); color: var(--card); margin-right: 4px; }
.src { font-size: 12.5px; color: var(--muted); margin-top: 18px; } .src a, .card a { color: var(--accent); }
@media (max-width: 860px) { .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } .cols { grid-template-columns: 1fr; } }
@media (max-width: 600px) {
  table.steps thead { display: none; }
  table.steps, table.steps tbody, table.steps tr, table.steps td { display: block; width: 100%; }
  table.steps tr { padding: 8px 0; border-bottom: 1px solid var(--line); }
  table.steps td { border: 0; padding: 2px 0; white-space: normal; }
  table.steps td.when, table.steps td.sh { display: inline-block; width: auto; margin-right: 10px; }
  .tag { white-space: normal; }
}
"""


def _d(d) -> str:
    return f"{d.month}-{d.day}（周{WD[d.weekday()]}）"


def _money(x: float) -> str:
    return f"${x:,.0f}"


def _stock(i: int, x: dict, p: dict) -> str:
    t, days, state = p["times"], p["days"], p["state"]
    today = x["today"]
    n = x["shares_today"] if today else x["shares"]
    part1 = x["shares_today_part1"] if today else x["shares_part1"]
    rest = n - part1
    if state == "wait":
        tag = '<span class="tag sim">红灯：只模拟</span>'
    elif today:
        tag = f'<span class="tag today">今天可以做{"（风险减半）" if p["risk_pct_today"] < planner.RISK_PCT else ""}</span>'
    else:
        tag = '<span class="tag later">转绿再做</span>'
    flags = []
    if x["small"]:
        flags.append(f"小市值：单只上限 {x['cap_pct']:.0f}%，少拿过夜")
    if x["biotech"]:
        flags.append("生物医药：风险已减半")
    if x["short"] >= 20:
        flags.append(f"做空比例 {x['short']:.0f}%")
    fee_pct = x["fee_pct_today"] if today and state != "wait" and x["shares_today"] else x["fee_pct"]
    if fee_pct > 10:
        flags.append(f"股数少，佣金约占风险 {fee_pct:.0f}%（超过 10%，可以一次卖完省一单）")
    flag_html = "".join(f'<span class="tag info">{html.escape(f)}</span>' for f in flags)
    shown_note = "" if today or state == "wait" else f"（转绿时的股数；今天大盘{'黄灯' if state == 'caution' else '状态'}不做）"
    risk = n * (x["entry"] - x["stop"])
    earn = x["earn"]
    earn_row = ""
    if earn:
        earn_row = (f'<tr><td class="when">财报前一天<br>{html.escape(earn)} 之前</td><td class="sh sell">视情况</td>'
                    f'<td>止损已经移到买入价以上的，可以拿过财报；否则财报前一天收盘前全部卖掉（E2）</td></tr>')
    return f"""
<div class="card stock">
  <h2><span>{i}.</span><a href="{html.escape(x['url'])}" target="_blank" rel="noopener">{html.escape(str(x['name']))}</a>
    <span class="tk">{x['symbol']} · {html.escape(x['industry'])} · ADR {x['adr']:.1f}%</span>{tag}{flag_html}</h2>
  <div class="cols">
    <div class="box"><h3>买入{shown_note}</h3>
      <div class="order num">买 <b>{n} 股</b>，约 {_money(n * x['entry'])}（账户的 {n * x['entry'] / planner.ACCOUNT_USD * 100:.0f}%）<br>
      订单：<b>Buy Stop-Limit</b>，触发价 <b>{x['entry']:.2f}</b>，限价 <b>{x['limit']:.2f}</b>，只当天有效（DAY）</div>
      <ul>
        <li><b>不盯盘</b>：荷兰时间 {t['open']} 开盘前挂好。触发价 = 近 5 日最高价上方一点，现价 {x['close']:.2f}。</li>
        <li><b>能盯盘（更好）</b>：等 {t['open']}–{t['orh5']} 第一根 5 分钟 K 线走完，价格再突破这根 K 线的高点、并且高于 {x['entry']:.2f} 时买（ORH，B2）。</li>
        <li>开盘直接跳空到 {x['limit']:.2f} 以上：限价单不会成交，<b>不追</b>。当天没成交就作废，明天看新计划。</li>
      </ul></div>
    <div class="box"><h3>止损（成交后马上挂）</h3>
      <div class="order num"><b class="sell">Sell Stop {n} 股 @ {x['stop']:.2f}</b>，一直有效（GTC）<br>
      距买入价 {x['stop_pct']:.1f}%（{x['stop_pct'] / x['adr']:.2f} 个 ADR），这笔最多亏约 <b>{_money(risk)}</b></div>
      <ul>
        <li>止损来源：{html.escape(x['stop_src'])}，取冷门价（避开整数和 .x0 / .x5 / .x9）。</li>
        <li>买入当天收盘后：如果“当天最低价下方 0.3–0.5% 的冷门价”比 {x['stop']:.2f} 高，就把止损<b>上移</b>到那里（X1）。止损只上移，不下移。</li>
        <li>普通止损单在盘前盘后不触发，跳空低开会按开盘价成交，可能亏得比计划多（A6、A7）。</li>
      </ul></div>
  </div>
  <table class="steps"><thead><tr><th>时间（荷兰）</th><th>股数</th><th>做什么</th></tr></thead><tbody>
    <tr><td class="when">{_d(days[0])} {t['open']} 起</td><td class="sh buy">买 {n}</td><td>按上面的订单买入；成交后立刻挂止损</td></tr>
    <tr><td class="when">{_d(days[0])}–{_d(days[1])}</td><td class="sh sell">卖 {n}</td><td>跌到 {x['stop']:.2f} 止损单自动全部卖出，不手动干预（X2）</td></tr>
    <tr><td class="when">{_d(days[2])}–{_d(days[4])}<br>收盘前 {t['check']}</td><td class="sh sell">卖 {part1}</td>
      <td>第 3–5 天里，价格明显高于买入价时先卖约 1/3（{part1} 股）锁定利润；剩下 {rest} 股的止损移到买入价 {x['entry']:.2f}（X3）</td></tr>
    <tr><td class="when">之后每天<br>收盘前 {t['check']}</td><td class="sh sell">卖 {rest}</td>
      <td>收盘价跌破 <b>{x['trail']}</b>（现在约 {x['trail_val']:.2f}，每天会变）就把剩下 {rest} 股卖掉。只看收盘，盘中跌破又收回不卖（X4、X8）</td></tr>
    {earn_row}
  </tbody></table>
</div>"""


def build(p: dict, generated: str) -> str:
    t, tot, state = p["times"], p["totals"], p["state"]
    cls = {"fast": "go", "go": "go", "caution": "", "wait": "wait"}.get(state, "")
    light = {"fast": "🟢", "go": "🟢", "caution": "🟡", "wait": "🔴"}.get(state, "")
    risk_today_usd = planner.ACCOUNT_USD * p["risk_pct_today"] / 100
    early = "（今天美股提前在荷兰时间 " + t["close"] + " 收盘）" if t["early"] else ""
    stocks = "".join(_stock(i, x, p) for i, x in enumerate(p["rows"], 1)) or \
        '<div class="card stock"><p>今天 10 只候选里没有一只通过全部规则，不开新仓。</p></div>'
    few = "" if p["enough"] else f'<p class="warn">只有 {len(p["rows"])} 只通过全部规则，少于 {planner.N_MIN} 只：宁可少做，不为凑数降低标准。</p>'
    skip = "".join(f'<tr><td><b>{html.escape(s["symbol"])}</b> {html.escape(str(s["name"]))}</td><td>{html.escape(s["why"])}</td></tr>'
                   for s in p["skipped"])
    n_today = sum(1 for x in p["rows"] if x["today"]) if state != "wait" else 0
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>交易计划 {p['session']}</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>🤖 交易计划：{_d(p['session'])}美股</h1>
    <p>账户 {_money(planner.ACCOUNT_USD)} · 每批 {planner.N_MIN}–{planner.N_MAX} 只 · 数据截至美股 {p['data_date']} 收盘 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<div class="card banner {cls}">
  <b class="big">{light} {html.escape(p['regime_note'])}</b>
  <p>美股开盘：荷兰时间 {t['open']}，收盘 {t['close']}{early}。这是程序按规则算出的<b>参考计划</b>，不是投资建议。还没在模拟盘照着执行满 30 笔之前，先用模拟盘。</p>
  {few}
</div>

<div class="stats">
  <div class="card"><div class="k">今天每笔风险</div><div class="v">{_money(risk_today_usd)}</div><div class="s">账户的 {p['risk_pct_today']:.2f}%（绿灯 {planner.RISK_PCT}%）</div></div>
  <div class="card"><div class="k">计划只数</div><div class="v">{len(p['rows'])}</div><div class="s">今天可做 {n_today} 只</div></div>
  <div class="card"><div class="k">全部成交要的资金</div><div class="v">{_money(tot['pos'])}</div><div class="s">账户的 {tot['pos'] / planner.ACCOUNT_USD * 100:.0f}%（绿灯版）</div></div>
  <div class="card"><div class="k">全部止损最多亏</div><div class="v">{_money(tot['risk'])}</div><div class="s">账户的 {tot['risk'] / planner.ACCOUNT_USD * 100:.1f}%（上限 {planner.MAX_TOTAL_RISK_PCT:.0f}%）</div></div>
  <div class="card"><div class="k">今天实际</div><div class="v">{_money(tot['pos_today'])}</div><div class="s">最多亏 {_money(tot['risk_today'])}</div></div>
</div>

{stocks}

<div class="card" style="margin-top:16px;padding:14px 16px">
  <h3 style="margin:0 0 6px;font-size:15px">没选上的候选</h3>
  <table class="steps skip"><tbody>{skip or '<tr><td>无</td></tr>'}</tbody></table>
</div>

<div class="card" style="margin-top:16px;padding:14px 16px">
  <h3 style="margin:0 0 6px;font-size:15px">这个计划按哪些规则算的</h3>
  <ul class="rules">
    <li><span class="gr">A</span>大盘：绿灯正常做；黄灯每笔风险减半、只做前 2 只；红灯不开新仓（B1、P6）</li>
    <li><span class="gr">A</span>股数 = 每笔风险金额 ÷（买入价 − 止损价）；单只不超过账户 {planner.MAX_POS_PCT:.0f}%（小市值 {planner.SMALL_CAP_POS_PCT:.0f}%）；几只全部成交也不超过现金，不加杠杆（P2、P3、G8）</li>
    <li><span class="gr">A</span>止损距离不超过 1 个 ADR；财报 {planner.EARN_BLOCK_DAYS} 天内不开新仓；同一细分行业最多 {planner.MAX_PER_INDUSTRY} 只；全部风险合计 ≤ {planner.MAX_TOTAL_RISK_PCT:.0f}%（P4、E1、G3、G1）</li>
    <li><span class="gr">B</span>买点：突破近 5 日高点，或开盘区间高点（ORH）；用 stop-limit 单，不追高（B2–B4）</li>
    <li><span class="gr">B</span>卖出：第 1–2 天只看止损；第 3–5 天先卖约 1/3，剩余止损移到成本；之后收盘破 {planner.FAST_ADR}% ADR 以上的快票看 10 日线，慢票看 20 日线（X2–X4）</li>
    <li><span class="gr">A</span>佣金按盈透 Pro Tiered 约 ${planner.COMMISSION_PER_ORDER:.2f}/单 × {planner.ORDERS_PER_TRADE} 单，不能超过这笔风险的 10%（P5）</li>
  </ul>
  <p class="src">止损宽度用的是“1 个 ADR 上限”，比 Qullamaggie 理想的 1/3–1/2 个 ADR 宽，所以股数偏少。能盯盘、用开盘区间高点买入的话，当天最低价通常更近，止损可以收紧。
  规则全文见 <a href="https://wyynnewang-nl.github.io/stock-qullamaggie/notes/trading-agent/spec.html">Trading Agent 特征与规则规格</a>；止损冷门价见 <a href="stops.html">止损页</a>；参数在 planner.py 顶部修改（账户资金、风险 %、只数）。</p>
</div>
<footer>仅供学习，不构成投资建议。</footer>
</main>
</body>
</html>"""
