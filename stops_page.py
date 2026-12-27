"""止损单如何过滤机器人扫盘：reports/stops.html（主页面底部链接打开）。

止损放在“当天最低点下方再让 0.3–0.5% 的冷门零头价”，结合 Qullamaggie / Martin Luk 的止损宽度上限和仓位公式。
附止损计算器（JS），以及当天 10 只候选的建议止损价。
"""
from __future__ import annotations

import html
import math

import pandas as pd

from market_page import CSS as BASE_CSS

BAD_LAST_DIGITS = {0, 5, 8, 9, 1}       # 冷门价：分位尾数避开 0/5（整数、半数、25、75…）、8/9（.98 .99 这类“低 1 分”）、1（.01 .51）


def cold_price(low: float, buf: float = 0.004, lo_buf: float = 0.003, hi_buf: float = 0.005) -> float:
    """在“最低点下方 0.3%–0.5%”区间里，找一个分位尾数是 2/3/4/6/7 的冷门价，尽量靠近 buf。"""
    start = math.floor(low * (1 - buf) * 100)
    hi_c, lo_c = math.floor(low * (1 - lo_buf) * 100), math.ceil(low * (1 - hi_buf) * 100)
    cands = [c for c in range(lo_c, hi_c + 1) if (c % 10) not in BAD_LAST_DIGITS and (c % 100) not in (49, 51)]
    if not cands:
        return start / 100
    return min(cands, key=lambda c: (abs(c - start), -c)) / 100


EXAMPLES = [30.00, 50.00, 300.00]

CSS = BASE_CSS + """
main { max-width: 1040px; }
.core { margin-top: 20px; border-left: 5px solid var(--accent); font-size: 14.5px; line-height: 1.75; }
h2.sec { font-size: 19px; margin: 32px 0 8px; }
.sec-note { margin: 0 0 10px; font-size: 13.5px; color: var(--muted); }
.card p, .card li { font-size: 14px; line-height: 1.7; }
.card ul, .card ol { margin: 4px 0; padding-left: 20px; } .card li { margin: 5px 0; }
.why3 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; align-items: start; }
.ladder { font-variant-numeric: tabular-nums; font-size: 13px; }
.ladder .lr { display: grid; grid-template-columns: 64px 1fr 150px; gap: 8px; align-items: center; padding: 3px 0; }
.ladder .px { font-weight: 700; text-align: right; }
.ladder .bar { height: 12px; border-radius: 4px; background: var(--line); }
.ladder .bar.h3 { background: var(--down); } .ladder .bar.h2 { background: #e8857d; } .ladder .bar.h1 { background: var(--down-bg); }
.ladder .tx { font-size: 12px; color: var(--muted); }
.ladder .lr.me .px { color: var(--up); } .ladder .lr.me .bar { background: var(--up); width: 18%; }
.ladder .lr.low .px { color: var(--ink); }
.ladder .sweep { margin: 6px 0 0; font-size: 12px; color: var(--down); }
table.ex td, table.ex th { white-space: normal; text-align: left !important; }
.cmp { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.cmp .card h3 { margin: 0 0 6px; font-size: 15px; }
.cmp .rec { border: 2px solid var(--up); }
.tagrec { font-size: 11px; font-weight: 700; padding: 1px 8px; border-radius: 999px; background: var(--up-bg); color: var(--up); margin-left: 6px; }
.calc .row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.calc label { font-size: 12px; color: var(--muted); display: block; }
.calc input, .calc select { width: 100%; font: inherit; font-size: 14px; padding: 6px 8px; border: 1px solid var(--line); border-radius: 8px; background: var(--bg); color: var(--ink); margin-top: 3px; }
.calc .out { margin-top: 14px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
.calc .o { background: var(--bg); border-radius: 10px; padding: 10px 12px; }
.calc .o .k { font-size: 12px; color: var(--muted); } .calc .o .v { font-size: 20px; font-weight: 800; font-variant-numeric: tabular-nums; }
.calc .msgs { margin-top: 10px; display: grid; gap: 6px; }
.calc .m { padding: 6px 10px; border-radius: 8px; font-size: 13px; }
.calc .m.y { background: var(--up-bg); color: var(--up); } .calc .m.w { background: var(--amber-bg); color: var(--amber); } .calc .m.n { background: var(--down-bg); color: var(--down); }
.set td:first-child { font-weight: 700; white-space: nowrap; }
.set td, .set th { white-space: normal; text-align: left !important; }
td.name { white-space: normal; min-width: 170px; }
.lt-y { color: var(--up); font-weight: 700; } .lt-w { color: var(--amber); font-weight: 700; } .lt-n { color: var(--down); font-weight: 700; }
@media (max-width: 760px) { .why3, .cmp { grid-template-columns: 1fr; } .calc .row, .calc .out { grid-template-columns: 1fr 1fr; } }
"""

JS = r"""
<script>
(function () {
  var BAD = [0, 5, 8, 9, 1];
  function cold(low, buf) {
    var start = Math.floor(low * (1 - buf) * 100), hi = Math.floor(low * 0.997 * 100), lo = Math.ceil(low * 0.995 * 100), best = null;
    for (var c = lo; c <= hi; c++) {
      if (BAD.indexOf(c % 10) >= 0 || c % 100 === 49 || c % 100 === 51) continue;
      if (best === null || Math.abs(c - start) < Math.abs(best - start) || (Math.abs(c - start) === Math.abs(best - start) && c > best)) best = c;
    }
    return (best === null ? start : best) / 100;
  }
  function num(id) { var v = parseFloat(String(document.getElementById(id).value).replace(/[, ]/g, "")); return isNaN(v) ? null : v; }
  function fmt(x, d) { return x.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function run() {
    var low = num("s-low"), entry = num("s-entry"), adr = num("s-adr"), acct = num("s-acct"), risk = num("s-risk"), buf = parseFloat(document.getElementById("s-buf").value);
    var out = document.getElementById("s-out"), msgs = document.getElementById("s-msgs");
    if (low == null || entry == null || entry <= low) { out.innerHTML = ""; msgs.innerHTML = '<div class="m w">填入买入价和当天最低价（买入价要高于最低价）。</div>'; return; }
    var stop = cold(low, buf / 100), dist = (entry - stop) / entry * 100, per = entry - stop;
    var html = '<div class="o"><div class="k">建议止损价（冷门价）</div><div class="v">' + fmt(stop, 2) + '</div></div>' +
               '<div class="o"><div class="k">止损距离</div><div class="v">' + dist.toFixed(2) + '%</div></div>';
    var m = [];
    if (adr) {
      var r = dist / adr;
      html += '<div class="o"><div class="k">相当于几个 ADR</div><div class="v">' + r.toFixed(2) + '</div></div>';
      if (r <= 0.5) m.push('<div class="m y">✓ 止损 ≤ 半个 ADR：Qullamaggie 和 Martin 都认为这是好的风险回报。</div>');
      else if (r <= 1) m.push('<div class="m w">△ 止损在半个到 1 个 ADR 之间：Qullamaggie 能接受，Martin 会放弃，等更近的买点。</div>');
      else m.push('<div class="m n">✗ 止损超过 1 个 ADR：风险回报失衡，这笔不做。</div>');
    }
    if (dist > 5) m.push('<div class="m n">✗ 止损超过 5%：Martin 的硬上限，不做。</div>');
    else if (dist > 3) m.push('<div class="m w">△ 止损超过 3%：Martin 实际上基本不做，等回调或更小周期的买点。</div>');
    if (acct && risk) {
      var riskAmt = acct * risk / 100, sh = Math.floor(riskAmt / per), pos = sh * entry, pct = pos / acct * 100;
      html += '<div class="o"><div class="k">买入股数</div><div class="v">' + sh + '</div></div>';
      m.push('<div class="m ' + (pct > 25 ? "w" : "y") + '">最多亏 ' + fmt(riskAmt, 0) + '（账户 ' + risk + '%）；买 ' + sh + ' 股 ≈ ' + fmt(pos, 0) + '，占账户 ' + pct.toFixed(0) + '%' +
             (pct > 25 ? '：超过 25% 上限，按 25% 买（' + Math.floor(acct * 0.25 / entry) + ' 股）。' : '。') + '</div>');
    }
    out.innerHTML = html; msgs.innerHTML = m.join("");
  }
  document.querySelectorAll(".calc input, .calc select").forEach(function (i) { i.addEventListener("input", run); });
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-fill]"); if (!b) return;
    var d = b.dataset.fill.split("|");
    document.getElementById("s-entry").value = d[0]; document.getElementById("s-low").value = d[1]; document.getElementById("s-adr").value = d[2];
    document.getElementById("calc").scrollIntoView({ behavior: "smooth", block: "start" }); run();
  });
  run();
})();
</script>
"""


def _ladder() -> str:
    rows = [
        ("48.20", "", "", ""),
        ("48.00", "h3", "整数关口：止损单最密集", ""),
        ("47.99", "h3", "“低 1 美分”：一样挤满", ""),
        ("47.98", "h2", "", ""),
        ("47.95", "h2", "“低 5 美分”：常见", ""),
        ("47.90", "h1", "", ""),
        ("47.85", "h1", "", ""),
        ("47.77", "", "冷门零头价：几乎没人挂", "me"),
        ("47.60", "", "", ""),
    ]
    widths = {"h3": "92%", "h2": "64%", "h1": "34%", "": "6%"}
    out = "".join(f'<div class="lr {cls}"><span class="px">${p}</span><span class="bar {h}" style="width:{widths[h] if cls != "me" else "18%"}"></span>'
                  f'<span class="tx">{html.escape(t)}</span></div>' for p, h, t, cls in rows)
    return (f'<div class="ladder">{out}<p class="sweep">⚡ 机器人一根插针通常打穿 10–25 美分（约股价 0.2%–0.5%）：48.00 到 47.80 之间的单子会被一锅端，打完立刻拉回。</p></div>')


def _today_table(top: pd.DataFrame | None) -> str:
    if top is None or not len(top):
        return '<p class="sec-note">今天还没有扫描结果。</p>'
    rows = ""
    for i, r in enumerate(top.to_dict("records"), 1):
        entry, stop0, adr = float(r["entry"]), float(r["stop"]), float(r["adr"])
        st = cold_price(stop0)
        dist = (entry - st) / entry * 100
        ratio = dist / adr if adr else 0
        cls, verdict = (("lt-y", "≤ 半个 ADR，好") if ratio <= 0.5 else
                        ("lt-w", "半个到 1 个 ADR，可接受") if ratio <= 1 else ("lt-n", "超过 1 个 ADR，不做"))
        if dist > 3 and ratio <= 1:
            verdict += "（>3%，Martin 会放弃）"
        url = html.escape(str(r.get("tv_url") or ""))
        rows += (f'<tr><td class="rank">{i}</td><td class="name"><a href="{url}" target="_blank" rel="noopener">{html.escape(str(r.get("name") or r["symbol"]))}</a>'
                 f'<span class="tk">{r["symbol"]}</span></td><td data-l="买点">&gt; {entry:.2f}</td><td data-l="程序草稿止损">{stop0:.2f}</td>'
                 f'<td data-l="冷门价止损"><b>{st:.2f}</b></td><td data-l="止损距离">{dist:.1f}%</td><td data-l="ADR">{adr:.1f}%</td>'
                 f'<td data-l="判断"><span class="{cls}">{ratio:.2f} 个 ADR</span><span class="sub">{verdict}</span></td>'
                 f'<td class="act"><button type="button" class="view" data-fill="{entry:.2f}|{stop0:.2f}|{adr:.2f}">填入计算器</button></td></tr>')
    return (f'<div class="card tbl"><table><thead><tr><th>#</th><th>名称 / 代码</th><th>买点</th><th>程序草稿止损</th><th>冷门价止损</th>'
            f'<th>止损距离</th><th>ADR</th><th>判断</th><th></th></tr></thead><tbody>{rows}</tbody></table></div>')


def build(top: pd.DataFrame | None, generated: str, data_date: str = "") -> str:
    ex_rows = ""
    for p in EXAMPLES:
        st = cold_price(p)
        ex_rows += (f"<tr><td>${p:,.2f}</td><td>${p * 0.997:,.2f} – ${p * 0.995:,.2f}</td><td><b>${st:,.2f}</b></td>"
                    f"<td>{(p - st):.2f} 美元（{(p - st) / p * 100:.2f}%）</td></tr>")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>止损单过滤机器人扫盘</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>止损单如何过滤机器人扫盘</h1>
    <p>止损放在哪、怎么挂、放多宽、买多少股 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<div class="card core"><b>一句话</b>：止损放在<b>进场当天最低点下方再让出 0.3%–0.5% 的冷门零头价</b>；让出来的距离用<b>少买几股</b>抵消，单笔总亏损锁死在账户的 <b>0.5%</b> 以内；如果让完以后止损超过半个到 1 个 ADR，这笔就不做。</div>

<h2 class="sec">一、为什么“低 1 美分”挡不住机器人</h2>
<div class="why3">
  <div class="card"><ol>
    <li><b>整数位人人皆知</b>：全市场的散户和基础程序都知道“整数位会被打穿”，所以 $48.00 的止损单最多。</li>
    <li><b>大家都在低 1 美分（挂单扎堆区）</b>：于是 $48.00 下面的 $47.99、$47.98、$47.95 这几美分里，同样密密麻麻挤满了止损单。</li>
    <li><b>美股报价精度是“亚美分”（Sub-penny）</b>：做市商和高频算法可以按 $47.985 这种小数点后三四位的价格撮合。为了吃掉 $48.00 下方那批止损单的流动性，机器人的一根瞬时插针通常会往下打穿 <b>10–25 美分（约股价的 0.2%–0.5%）</b>，打完立刻拉回。只让 1 美分，照样会被一锅端。</li>
  </ol></div>
  <div class="card">{_ladder()}</div>
</div>

<h2 class="sec">二、怎么设：最低点下方 0.3%–0.5% 的冷门零头价</h2>
<div class="card">
  <p>假设某只股票当天最低点是 <b>$50.00</b>：</p>
  <ul>
    <li>不要挂 $50.00，也不要挂 $49.99 或 $49.50，这些全都是大众心理关口。</li>
    <li>往下让出约 0.3%–0.5%（即 15–25 美分），故意挂在一个<b>冷门零头数字</b>上，比如 <b>$49.77 或 $49.83</b>。这些非整数位上几乎没有散户挂单，机器人猎杀止损时很少会特意打到这些冷门位置。</li>
    <li><b>冷门价的挑法</b>：分位的最后一位用 2、3、4、6、7；避开 0 和 5（整数、半数、.25、.75）、8 和 9（.98、.99 这类“低 1–2 分”）、1（.01、.51）。下面的计算器会自动挑。</li>
    <li><b>不同价位的股票都按百分比让</b>：30 美元的股票让 9–15 美分，300 美元的股票让 0.9–1.5 美元。</li>
  </ul>
  <table class="ex" style="margin-top:8px"><thead><tr><th>当天最低点</th><th>让 0.3%–0.5% 的区间</th><th>冷门价止损</th><th>比最低点低</th></tr></thead><tbody>{ex_rows}</tbody></table>
</div>

<h2 class="sec">三、让完以后，止损不能太宽（结合 Qullamaggie 和 Martin）</h2>
<div class="card"><ul>
  <li><b>先看止损距离是几个 ADR</b>：止损距离 = (买入价 − 冷门价止损) ÷ 买入价。Qullamaggie 理想是 <b>1/3 到 1/2 个 ADR</b>，最多 1 个 ADR；Martin 的上限是<b>半个 ADR 且不超过 5%</b>，实际超过 3% 他就不做。</li>
  <li><b>太宽怎么办</b>：不是把缓冲删掉，而是<b>换一个更近的买点</b>：用 1 分钟而不是 5 分钟开盘区间高点、等回调到均线支撑再买（Martin 的回调买法）；或者像 Martin 那样，当天最低点太远时改用<b>触发买入那根 K 线（或前一根）的最低点</b>，再让出 0.3%–0.5%。</li>
  <li><b>当天已经涨超过 1 个 ATR 就不追</b>（Qullamaggie）：这时候止损必然很宽。</li>
</ul></div>

<h2 class="sec">四、算仓位：让出去的距离用少买几股抵消</h2>
<div class="card">
  <p><b>股数 = 账户 × 风险% ÷（买入价 − 止损价）</b>，风险% 统一用 0.5%（Qullamaggie 0.3–0.5%，Martin 约 0.5%）；单只仓位不超过账户的 25%。</p>
  <p class="sub">例：账户 €20,000，风险 0.5% = €100。买入 $50.40，当天最低 $50.00。挂 $49.99（风险 $0.41）能买 243 股；挂冷门价 $49.82（风险 $0.58）买 172 股。少买 71 股，被扫的概率小了，最坏情况仍然只亏 €100。</p>
  <p class="sub">再检查仓位上限：172 股 × $50.40 ≈ €8,669，占账户 43%，超过 25%。止损很窄时经常会这样，这时按 25% 买（99 股），实际最坏亏损约 €57，比 0.5% 还少。Qullamaggie 单只最多 25%；Martin 多数在 25%–30%，小盘股降到 20% 左右。</p>
</div>

<h2 class="sec">五、两种思路怎么选</h2>
<div class="cmp">
  <div class="card rec"><h3>A. 缓冲 + 冷门价 <span class="tagrec">建议默认</span></h3><ul>
    <li>止损 = 当天最低点下方 0.3%–0.5% 的冷门价，挂好就不管。</li>
    <li>被插针扫掉的次数明显减少；代价是每股风险变大一点、股数变少。</li>
    <li>适合不能一直盯盘的人：美股是荷兰时间 15:30–22:00，晚上不一定能守着。</li></ul></div>
  <div class="card"><h3>B. 极窄止损 + 被扫再买（Martin）</h3><ul>
    <li>止损贴着当天最低点（他的 SOFI 止损就是最低点下 1 美分），每股风险极小、股数多、R 倍数高。</li>
    <li>被扫是常态，靠<b>再买一次</b>补回来：形态还在、价格收回止损位上方、再涨过前一根 K 线高点时，按同样风险重新进场。</li>
    <li>需要盯盘和很强的纪律；建议每只每天最多再买 1 次，连续两次被扫就当天放弃。</li></ul></div>
</div>

<h2 class="sec">六、下单设置细节</h2>
<div class="card"><ul>
  <li><b>买进后马上挂止损</b>（Martin 从不破例）：成交后立刻挂，不要等“看看再说”。</li>
  <li><b>订单类型</b>：用止损单（Stop / Stop Market，触发后按市价卖），不要用止损限价单：遇到急跌，限价单可能一路滑过去卖不掉。</li>
  <li><b>有效期和时段</b>：有效期选长期有效（GTC）；如果券商有选项，设为<b>只在常规交易时段触发</b>，避免盘前盘后报价稀薄时被打掉。</li>
  <li><b>止损只往上挪，永远不往下挪</b>。</li>
  <li><b>移到保本时也让一点</b>：卖掉第一批（3–5 天后）或日线 9 EMA 升到成本价上方时（Martin），把止损移到<b>成本价下方约 0.2% 的冷门价</b>，不要正好挂在成本价上。</li>
  <li><b>剩余仓位的跟踪止损</b>：Qullamaggie 看<b>收盘</b>跌破 10 日线才卖，盘中插针扫不到（荷兰时间 21:45 左右看一眼即可）；Martin 因为时差改成提前挂单：挂在 9 EMA 下方、前面某根 K 线最低点下，同样让出冷门零头，随均线往上挪。</li>
  <li><b>止损单防不了跳空</b>：财报或重大消息隔夜跳空，开盘价可能直接低于止损价，按开盘价成交。所以<b>刚买进、还没有利润垫的仓位，不要拿着过财报日</b>：买之前先看首页「下次财报」一列，持有期间会发财报就先别买；已经卖掉一批、止损移到成本价、账上利润足够扛一次跳空的老仓位，才可以拿着过财报。</li>
</ul></div>

<h2 class="sec" id="calc-h">止损计算器</h2>
<div class="card calc" id="calc">
  <div class="row">
    <div><label for="s-entry">买入价</label><input id="s-entry" inputmode="decimal" placeholder="例如 50.40"></div>
    <div><label for="s-low">当天最低价（或触发 K 线最低价）</label><input id="s-low" inputmode="decimal" placeholder="例如 50.00"></div>
    <div><label for="s-buf">让出多少</label><select id="s-buf"><option value="0.3">0.3%</option><option value="0.4" selected>0.4%</option><option value="0.5">0.5%</option></select></div>
    <div><label for="s-adr">ADR %（可选）</label><input id="s-adr" inputmode="decimal" placeholder="例如 5.5"></div>
    <div><label for="s-acct">账户金额（可选）</label><input id="s-acct" inputmode="decimal" placeholder="例如 20000"></div>
    <div><label for="s-risk">每笔风险 %</label><input id="s-risk" inputmode="decimal" value="0.5"></div>
  </div>
  <div class="out" id="s-out"></div>
  <div class="msgs" id="s-msgs"></div>
</div>

<h2 class="sec">今日 10 只：冷门价止损参考</h2>
<p class="sec-note">程序草稿止损 = 近 5 日最低点（不超过 1 个 ADR），在它下方再让 0.4% 取冷门价。实盘时把“近 5 日最低点”换成<b>进场当天的最低点</b>，用上面的计算器重算。数据截至美股 {html.escape(str(data_date))} 收盘。</p>
{_today_table(top)}

<h2 class="sec">动量波段账户统一设置</h2>
<div class="card tbl"><table class="set"><thead><tr><th>项目</th><th>设置</th></tr></thead><tbody>
<tr><td>止损位置</td><td>进场当天最低点下方 0.3%–0.5% 的冷门零头价；当天最低点太远时，用触发 K 线最低点再让 0.3%–0.5%</td></tr>
<tr><td>宽度上限</td><td>理想 ≤ 半个 ADR；超过 1 个 ADR 或超过 5% 不做（超过 3% 尽量等更近的买点）</td></tr>
<tr><td>每笔风险</td><td>账户的 0.5% 以内，股数按公式倒算；单只仓位 ≤ 25%</td></tr>
<tr><td>挂单方式</td><td>成交后立刻挂止损单（Stop Market）、长期有效、只在常规时段触发</td></tr>
<tr><td>移到保本</td><td>卖第一批后，移到成本价下方约 0.2% 的冷门价</td></tr>
<tr><td>跟踪止损</td><td>收盘跌破 10 日线卖（能看收盘时）；不能看收盘就挂在 9/10 日均线下方、前一根 K 线最低点下的冷门价</td></tr>
<tr><td>被扫之后</td><td>形态还在、收回止损位、再涨过前一根 K 线高点，可按同样风险再买一次；当天连续两次被扫就放弃</td></tr>
</tbody></table></div>

<footer>仅供学习，不构成投资建议。“机器人很少打到冷门价”是经验说法，不是保证；任何止损都可能被打到，关键是每次只亏一点。</footer>
</main>
{JS}
</body>
</html>"""
