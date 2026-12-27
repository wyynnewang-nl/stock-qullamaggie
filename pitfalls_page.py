"""Qullamaggie 交易法则注意事项：reports/pitfalls.html（主页面底部链接打开）。

正文是散户最常见的五个失败原因 + 未来 20 笔交易的四条铁律；结合每日数据补充：
今天的大盘开关状态，30% 胜率下连续止损的概率（精确计算），以及固定金额 vs 按 R 定仓的对比。
"""
from __future__ import annotations

import html

import pandas as pd

from winrate_page import CSS as WR_CSS, _market

WIN = 0.30  # Qullamaggie 自述胜率 25%–35%，取中间


def streak_prob(n: int, k: int, q: float = 1 - WIN) -> float:
    """n 笔交易里至少出现一次连续 k 笔止损的概率（每笔独立，止损概率 q）。"""
    st, hit = [1.0] + [0.0] * (k - 1), 0.0
    for _ in range(n):
        new = [0.0] * k
        for r, v in enumerate(st):
            new[0] += v * (1 - q)
            if r + 1 == k:
                hit += v * q
            else:
                new[r + 1] += v * q
        st = new
    return hit


MISTAKES = [
    dict(n=1, title="承受不了“30% 胜率”带来的连续止损", tag="心理崩溃",
         rule="Qullamaggie 多次公开说，他的胜率通常只有 25%～35%：10 笔里有 6～7 笔是止损出局。盈利全靠 10%～20% 的超级大牛股（单笔赚 5R、10R 甚至 20R）覆盖前面所有的小亏损，整体才是正期望。",
         trap="连续止损 5 次后，普通人开始怀疑系统失效，于是做出两种致命操作：<b>① 放大止损空间</b>（不想再被扫损，结果一次大亏吞掉所有利润）；<b>② 错过真正的暴涨股</b>（害怕再止损，在最该扣扳机的第 6 次选择观望，偏偏那一只涨了 100%）。",
         fix="连亏是这套方法的常态，不是失效信号。判断系统是否失效要看 30 笔以上的总 R，不看最近 5 笔。下面“连续止损有多常见”一节有精确的概率。",
         use='<a href="journal.html">个人复盘表</a>按 R 统计每一笔，看总数而不是看最近几笔。'),
    dict(n=2, title="忽视“大盘环境过滤器”，逆风期强行交易", tag="交易成瘾",
         rule="Qullamaggie 体系的第一铁律不是选股，而是看大盘（QQQ / SPY / IWM）的均线状态。只有纳指 QQQ 的 10 日和 20 日均线向上、价格位于均线上方时，才加大出击力度。震荡市和熊市是动量突破的“绞肉机”，假突破（Squat）率很高。",
         trap="空仓一天就难受。QQQ 在均线下方或宽幅震荡时，依然每天在扫描器里强行找形态做突破，结果不断被“突破即回落”打脸，本金在震荡市里一点点磨光。",
         fix="大盘开关是硬条件：红灯不开新仓，黄灯最多用小仓位试探。空仓本身就是一种仓位。",
         use='首页第 1 部分“大盘环境”和“交易铁律”每天自动判断；今天的状态见下方。', market=True),
    dict(n=3, title="选股只看“形状”，没看“动能与催化剂”", tag="选股质量",
         rule="很多人把 Qullamaggie 简化成“找个三角形收敛突破就买”，忽略了前置条件：<b>① 必须是过去 1～3 个月涨幅排在全市场前 1%～2% 的最强领涨股</b>；<b>② 最好有明确的催化剂</b>：超预期财报、重磅新药获批、行业政策反转、颠覆性产品发布等。",
         trap="喜欢买“还没怎么涨、看起来很安全”的滞涨股。滞涨股缺乏资金关注，突破往往没有持续性；没有任何基本面或消息面支撑的纯图形突破，在量化算法主导的市场里很容易失败。",
         fix="补充一点：在他的三种形态里，<b>EP（Episodic Pivot）本身就是“催化剂跳空”这一种形态</b>；普通的横盘突破（Breakout）并不强制要求新闻，但前期必须有一轮由资金推动的大涨，而且最好属于当时的主线板块。“有催化剂”是加分项，“是领涨股”是硬条件。",
         use='首页 10 只已经按 1/3/6 个月涨幅前 3% 筛过；<a href="market.html">美股市场</a>页看主线板块；首页报告每天列出跳空 ≥10%、放量 3 倍的 EP 股票。'),
    dict(n=4, title="“卖飞”与“死扛”：不会用 10 日 / 20 日均线追踪止盈", tag="出场纪律",
         rule="买入后 3～5 天，通常先卖出 1/3 到 1/2 锁定利润，并把止损移到成本价；剩下的仓位以<b>收盘跌破 10 日或 20 日均线</b>作为最终离场信号（涨得快的票用 10 日线，慢一点的用 20 日线）。",
         trap="涨了 10% 就怕利润回吐全部卖光，永远抓不到翻倍股，也就覆盖不了前面的小止损；反过来，买完就跌破当天最低点（止损位），却舍不得割肉，幻想“等反弹一点再卖”，把本该 0.5% 账户净值的微亏拖成 5% 甚至 10% 的重伤。",
         fix="补充一点：Qullamaggie 的止损位是<b>当天最低点（LOD）</b>，入场点才是开盘区间高点（ORH）。止损单在买入的同时就挂好，不要靠盯盘手动执行。",
         use='首页每只股票的“卖出”按钮按这条规则写了操作说明；<a href="stops.html">止损单如何过滤机器人扫盘</a>页讲止损价具体放在哪里。'),
    dict(n=5, title="执行细节：盘中追高与仓位计算错误", tag="执行",
         rule="<b>追高恶化盈亏比</b>：Qullamaggie 很看重开盘前几分钟（1 分钟 / 5 分钟开盘区间突破，ORB）的入场，因为这时止损位（当天最低点）离入场价很近，可能只有 2%～4%，一旦走出来盈亏比极高。<br><b>按风险额度（R）定仓位</b>：先定好这笔最多亏总资金的 0.25%～0.5%（这就是 1R），再按止损距离反推股数。波动大的少买，波动小的多买，保证每次止损对账户的伤害一样。",
         trap="等股票已经涨了 8%、10% 才追进去，止损距离被迫拉大到 10% 以上，仓位要么缩得很小，要么一刀亏得很重；习惯每次固定买 5,000 美元，结果每笔止损的伤害大小完全不同。",
         fix="已经比开盘区间高点涨了超过 1 个 ADR 就不追；止损距离超过 1 个 ADR 的不做。下面有固定金额和按 R 定仓的对比。",
         use='<a href="stops.html">止损页</a>有仓位计算器，填入场价、止损价、账户金额就算出股数；首页每只股票都显示 ADR。', sizing=True),
]

CHECKLIST = [
    ("1. 大盘开关", "QQQ 收盘在 10 日和 20 日均线之上，而且均线向上发散", "避开震荡市里大量的假突破", "market"),
    ("2. 标的筛选", "过去 1～3 个月涨幅全市场前 2%，最好近期有放量财报跳空（EP）或属于板块主线",
     "确保有机构资金持续接力，而不是散户自嗨", '首页 10 只已按涨幅前 3% 筛过，再挑其中最强、有主线的'),
    ("3. 风险定仓", "单笔最大亏损控制在总资金的 0.25%～0.5%（止损设在当天最低点或突破 K 线低点）",
     "连续止损 10 次，账户只回撤 2.5%～5%，心态不变形", '<a href="stops.html#calc">止损页计算器</a>算股数'),
    ("4. 止盈纪律", "盈利后卖出 1/3 并把止损移到成本价，剩余仓位不收盘跌破 10 日 / 20 日均线就不清空",
     "强迫自己拿住 5R～20R 的大牛股，实现正的数学期望", '<a href="journal.html">复盘表</a>记录每笔的 R'),
]

PRECHECK = [
    "大盘开关是绿灯（或黄灯时只用试探仓）",
    "这只是最近 1～3 个月最强的领涨股之一",
    "止损价已经写好：当天最低点（LOD）下方的冷门价，距离不超过 1 个 ADR",
    "股数按 0.25%～0.5% 账户风险算好，不是按固定金额",
    "止盈规则已经写好：3～5 天后卖 1/3～1/2，止损移到成本价，剩下的收盘跌破 10/20 日线就走",
    "持有期间没有财报日（新仓不拿过财报）",
    "没有追高：现价离开盘区间高点不超过 1 个 ADR",
]

CSS = WR_CSS + """
.mist .rule, .mist .trap, .mist .fix { margin: 8px 0; font-size: 14px; line-height: 1.7; }
.mist .lab { display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 6px; margin-right: 6px; }
.mist .rule .lab { background: var(--bg); color: var(--muted); }
.mist .trap .lab { background: var(--down-bg); color: var(--down); }
.mist .fix .lab { background: var(--up-bg); color: var(--up); }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.two .card h3 { margin: 0 0 6px; font-size: 15px; }
.two .card p, .two .card li { font-size: 13.5px; line-height: 1.65; }
.big { font-size: 28px; font-weight: 800; }
table.sk td, table.sk th { text-align: center !important; }
table.sk td:first-child, table.sk th:first-child { text-align: left !important; }
.pre { margin-top: 12px; }
.pre label { display: flex; gap: 10px; align-items: flex-start; padding: 7px 4px; font-size: 14px; border-bottom: 1px solid var(--line); cursor: pointer; }
.pre label:last-of-type { border-bottom: 0; }
.pre input { margin-top: 4px; width: 16px; height: 16px; flex: none; }
.pre .st { margin-top: 10px; padding: 8px 12px; border-radius: 8px; font-size: 14px; font-weight: 700; }
.pre .st.n { background: var(--down-bg); color: var(--down); } .pre .st.y { background: var(--up-bg); color: var(--up); }
.pre button { font: inherit; font-size: 12.5px; border: 1px solid var(--line); background: var(--card); color: var(--muted); border-radius: 999px; padding: 2px 12px; cursor: pointer; margin-left: 8px; }
@media (max-width: 720px) { .two { grid-template-columns: 1fr; } }
"""

JS = r"""
<script>
(function () {
  var box = document.getElementById("pre"); if (!box) return;
  var cbs = box.querySelectorAll("input[type=checkbox]"), st = document.getElementById("pre-st");
  function run() {
    var n = 0; cbs.forEach(function (c) { if (c.checked) n++; });
    if (n === cbs.length) { st.className = "st y"; st.textContent = "✓ 全部打勾，可以下单（止损单和买单一起挂）"; }
    else { st.className = "st n"; st.textContent = "还有 " + (cbs.length - n) + " 项没打勾：不下单"; }
  }
  cbs.forEach(function (c) { c.addEventListener("change", run); });
  document.getElementById("pre-reset").addEventListener("click", function () { cbs.forEach(function (c) { c.checked = false; }); run(); });
  run();
})();
</script>
"""


def _streaks() -> str:
    rows = ""
    for n in (20, 50, 100):
        cells = "".join(f"<td>{streak_prob(n, k) * 100:.0f}%</td>" for k in (5, 7, 10))
        rows += f"<tr><td>{n} 笔交易</td>{cells}</tr>"
    p5 = streak_prob(20, 5) * 100
    return f"""
<h2 class="sec" id="streak">连续止损有多常见：胜率 30% 时的精确概率</h2>
<p class="sec-note">按每笔胜率 30%、每笔互相独立计算。表里是“至少出现一次连续 N 笔止损”的概率。</p>
<div class="two">
  <div class="card"><h3>在接下来 20 笔交易里，至少连亏 5 笔的概率</h3>
    <div class="big">{p5:.0f}%</div>
    <p>也就是说，<b>连亏 5 笔是大概率事件</b>，几乎一定会遇到。真正的风险不是连亏，而是连亏之后改规则：放宽止损、或者不敢下一单。</p></div>
  <div class="card"><h3>为什么 30% 胜率还能赚钱（10 笔的例子）</h3>
    <ul><li>7 笔止损，每笔 −1R：<b>−7R</b></li>
    <li>2 笔小赚，每笔 +2R：<b>+4R</b></li>
    <li>1 笔大牛股，+10R：<b>+10R</b></li>
    <li>合计 <b>+7R</b>。按每笔风险 0.5% 算，账户 +3.5%。</li></ul>
    <p>如果因为害怕在第 8 笔放弃了，而那一笔恰好是 +10R，合计就变成 −3R。</p></div>
</div>
<div class="card tbl" style="margin-top:12px"><table class="sk"><thead><tr><th></th><th>连亏 ≥ 5 笔</th><th>连亏 ≥ 7 笔</th><th>连亏 ≥ 10 笔</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<p class="note">连亏 10 笔、每笔风险 0.5% 时，账户回撤约 4.9%；每笔风险 2% 时回撤约 18%。这就是单笔风险必须小的原因。</p>
"""


def _sizing() -> str:
    acct, risk = 20000, 0.005
    r = acct * risk
    rows = ""
    for name, entry, stop in (("A：开盘区间高点入场，止损 3%", 50.0, 48.5), ("B：追高后入场，止损 8%", 50.0, 46.0)):
        fixed_sh = int(5000 // entry)
        fixed_loss = fixed_sh * (entry - stop)
        r_sh = int(r // (entry - stop))
        rows += (f"<tr><td>{name}</td><td>${entry:.2f} / ${stop:.2f}</td>"
                 f"<td>{fixed_sh} 股，止损亏 ${fixed_loss:,.0f}<span class=\"sub\">账户 {fixed_loss / acct * 100:.2f}%</span></td>"
                 f"<td>{r_sh} 股，止损亏 ${r_sh * (entry - stop):,.0f}<span class=\"sub\">账户 {r_sh * (entry - stop) / acct * 100:.2f}%</span></td></tr>")
    return (f'<div class="card tbl" style="margin-top:10px"><table class="pt"><thead><tr><th>情形（账户 ${acct:,}）</th><th>买入价 / 止损价</th>'
            f'<th>固定买 $5,000</th><th>按 R 定仓（1R = 0.5% = ${r:,.0f}）</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p class="note">固定金额时，止损宽的那笔亏得多一倍多；按 R 定仓时，两笔止损亏的钱一样。'
            f'B 的股数只有 A 的不到一半，同样涨 10% 赚得也少，这就是追高的代价。</p>')


def build(regime: dict | None, generated: str, breadth50: float | None = None) -> str:
    mk = _market(regime, breadth50).replace(
        "最多用第 6 条的试探仓。", '最多用 0.1%～0.25% 风险的小仓位试探（见<a href="winrate.html#f6">提高成功率第 6 条</a>）。')
    cards = ""
    for m in MISTAKES:
        extra = (mk if m.get("market") else "") + (_sizing() if m.get("sizing") else "")
        cards += (f'<div class="card flt mist" id="m{m["n"]}"><h3><span class="num">{m["n"]}</span>{html.escape(m["title"])}'
                  f'<span class="tg">{html.escape(m["tag"])}</span></h3>'
                  f'<p class="rule"><span class="lab">规则</span>{m["rule"]}</p>'
                  f'<p class="trap"><span class="lab">散户的死穴</span>{m["trap"]}</p>'
                  f'<p class="fix"><span class="lab">怎么做</span>{m["fix"]}</p>{extra}'
                  f'<p class="use">在本项目里：{m["use"]}</p></div>')
        if m["n"] == 1:
            cards += _streaks()
            cards += '<h2 class="sec">另外四个常见失败原因</h2>'

    ck = ""
    for a, b, c, d in CHECKLIST:
        if d == "market":
            if mk:
                cls = "y" if 'class="mk go"' in mk else "n"
                word = {"go": "今天：绿灯", "stop": "今天：红灯", "mid": "今天：黄灯"}[mk.split('class="mk ')[1].split('"')[0]]
                d = f'<span class="ck {cls}">{word}</span>（详见第 2 条）'
            else:
                d = "首页“大盘环境”"
        ck += f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>"
    pre = "".join(f'<label><input type="checkbox">{html.escape(x)}</label>' for x in PRECHECK)

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Qullamaggie 交易法则注意事项</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>Qullamaggie 交易法则注意事项</h1>
    <p>散户最常见的失败原因，以及未来 20 笔交易的四条铁律 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<div class="card core">
  <p>你在市场里的对手，是毫秒级的算法交易（量化）和程序化止损：它们没有任何情绪波动，专门收割市场的流动性。要在这里活下来，自己也要像程序一样执行：<b>买入之前，就把止损线和止盈规则写好</b>，下单后只照着做，不临场改。</p>
  <div class="warn"><b>最常见的两个错误</b><br>
  ① <b>放大止损空间</b>：不想再被扫损，结果一次大亏吞掉所有利润；<br>
  ② <b>错过真正的暴涨股</b>：害怕再次止损，在最该扣扳机的第 6 次选择观望，偏偏那一只涨了 100%。</div>
</div>

<h2 class="sec">一、最大的坑：承受不了连续止损</h2>
{cards}

<h2 class="sec" id="rules">💡 破局清单：未来 20 笔交易强制执行的四条铁律</h2>
<p class="sec-note">20 笔之后，用复盘表看总 R 再决定要不要调整，中途不改。</p>
<div class="card tbl"><table class="pt"><thead><tr><th>检查环节</th><th>必须满足的硬性标准</th><th>目的</th><th>在本项目里</th></tr></thead><tbody>{ck}</tbody></table></div>

<div class="card pre" id="pre"><h3 style="margin:0 0 6px;font-size:15px">下单前 30 秒自检<button type="button" id="pre-reset">清空</button></h3>
  {pre}
  <div class="st n" id="pre-st"></div>
</div>

<footer>仅供学习，不构成投资建议。胜率、R 倍数等是经验数字，不是保证；连亏概率按每笔独立、胜率 30% 计算。</footer>
</main>
{JS}
</body>
</html>"""
