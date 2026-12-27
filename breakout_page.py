"""真假突破怎么判断：reports/breakout.html（主页面底部链接打开）。静态内容，每次生成网页时一起写出。

来源：2026-12-03 和 2026-12-15 两段 Google AI 模式对话（PDF 存在 notes/google-ai/），经过核对整理；
和项目里已有页面（filter5 / signals / winrate / anti-ai / stops）重复的部分只给链接。
"""
from __future__ import annotations

from market_page import CSS as BASE_CSS

CSS = BASE_CSS + """
main { max-width: 1000px; }
.core { margin-top: 20px; border-left: 5px solid var(--accent); font-size: 15px; line-height: 1.75; }
.core b { color: var(--accent); }
section.blk { margin-top: 28px; }
section.blk > h2 { font-size: 19px; margin: 0 0 6px; }
.when { margin: 0 0 10px; font-size: 13.5px; color: var(--muted); }
.card p { margin: 6px 0; font-size: 14px; line-height: 1.7; }
.card ol, .card ul { margin: 6px 0; padding-left: 20px; } .card li { margin: 5px 0; font-size: 14px; line-height: 1.65; }
table.tf { margin-top: 4px; }
table.tf th, table.tf td { text-align: left; vertical-align: top; padding: 8px 10px; border-bottom: 1px solid var(--line); line-height: 1.6; }
table.tf th { font-size: 12.5px; color: var(--muted); font-weight: 600; }
table.tf td:first-child { font-weight: 600; white-space: nowrap; }
td.ok { background: var(--up-bg); width: 41%; } td.bad { background: var(--down-bg); width: 41%; }
.use { margin-top: 10px; font-size: 12.5px; color: var(--muted); }
.use a, .card a { color: var(--accent); }
.tag { display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 8px; border-radius: 6px; margin-left: 6px; vertical-align: 2px; }
.tag.q { background: var(--up-bg); color: var(--up); } .tag.g { background: var(--amber-bg); color: var(--amber); }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.two > div { border-radius: 10px; padding: 10px 14px; background: var(--bg); font-size: 13.5px; line-height: 1.65; }
.two b { display: block; margin-bottom: 4px; }
.warn { border-left: 5px solid var(--amber); }
.warn li { font-size: 13.5px; }
@media (max-width: 720px) { .two { grid-template-columns: 1fr; } table.tf td:first-child { white-space: normal; } }
"""


def _row(dim: str, ok: str, bad: str) -> str:
    return f"<tr><td>{dim}</td><td class='ok'>{ok}</td><td class='bad'>{bad}</td></tr>"


def _table(rows: list[tuple[str, str, str]], ok_h: str = "真突破", bad_h: str = "假突破") -> str:
    body = "".join(_row(*r) for r in rows)
    return f"<table class='tf'><thead><tr><th>看什么</th><th>{ok_h}</th><th>{bad_h}</th></tr></thead><tbody>{body}</tbody></table>"


CLOSE_ROWS = [
    ("K 线", "大阳线，<b>收盘在当天振幅的上 1/3</b>，上影线短", "长上影线、高开低走，<b>收盘跌回箱体里</b>"),
    ("成交量", "<b>≥ 20 日均量的 2 倍</b>", "放量但涨不动（放量滞涨），或者没量的虚涨"),
    ("收在哪里", "明显站在箱体上沿之上（稳健派要求高出 3%，大盘股 1.5–2%）", "只刺穿上沿几分钱，或收回上沿以下"),
    ("板块和消息", "有实际利好，同板块几只一起涨", "只有这一只在涨，板块在跌；只有模糊传闻"),
]

AFTER_ROWS = [
    ("回调时的量", "回调<b>缩量</b>（没人卖）", "回调<b>放量</b>（有人在出货）"),
    ("缺口 / 箱体上沿", "缺口一直不回补；回踩箱体上沿能很快拉回", "<b>1–3 天内跌回缺口里</b>，跌穿箱体上沿"),
    ("站不站得回去", "跌破后 1–2 天就收回", "<b>3 天都收不回</b>：上面全是刚追高被套的人，动能耗尽"),
]

INTRADAY_ROWS = [
    ("下跌时的量", "越跌量越小，只是把止损单打掉", "下跌的 K 线量比冲高时还大：有人在大批卖"),
    ("VWAP（当日成交量加权均价）", "跌到 VWAP 就止住，留下下影线", "放量跌穿 VWAP，之后反弹站不回去"),
    ("恢复速度", "30–60 分钟内放量收回，收盘站回突破位", "在低位横着磨，或者“缩量反弹、放量再跌”"),
    ("日线位置", "长期横盘后刚突破，离 10/20 日均线不远", "已经连涨几周，远远高于 10/20 日均线（末段加速）"),
]

GAP_ROWS = [
    ("普通缺口", "横盘箱体内部，没有大消息", "量小", "很容易补，几天内"),
    ("突破缺口（EP 属于这类）", "直接跳出几个月的整理区，有重大消息", "<b>巨量</b>", "很难补，常常是新趋势的起点"),
    ("持续缺口", "上涨途中再加速跳空", "温和放大", "短期不补"),
    ("衰竭缺口", "已经涨了一倍以上，天量高开后涨不动", "天量", "几天内就补，接着趋势反转"),
]


def build(generated: str) -> str:
    close_t = _table(CLOSE_ROWS)
    after_t = _table(AFTER_ROWS)
    intra_t = _table(INTRADAY_ROWS, "正常洗盘（可以考虑买回）", "真突破失败（今天别再碰）")
    gap_rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in GAP_ROWS)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>真假突破怎么判断</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>真假突破怎么判断</h1>
    <p>按时间顺序，从突破前到被止损后 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<div class="card core">
  <b>核心</b>：真假突破<b>不是在突破那一刻就能看出来的</b>，要一步一步验证：
  突破前的质量决定成功的概率；盘中看量和开盘区间；收盘看 K 线位置；之后 1–3 天看守不守得住。
  任何一步不合格就走，每次只亏 1R。剩下那几次真突破，赚 5–20R，足够覆盖前面的小亏损。
</div>

<section class="blk">
  <h2>① 突破前：这次值不值得做</h2>
  <p class="when">决定概率。前一天晚上看日线就能判断。</p>
  <div class="card"><ul>
    <li>前面有一段大涨（1–3 个月涨 30–100% 以上），然后横盘 2–8 周，<b>振幅越来越小、成交量越来越少</b>，贴着 10/20 日线。</li>
    <li>上方没有密集的历史套牢区，最好是创数月或历史新高。</li>
    <li>不是 V 型急跌后直接拉回前高（中间要在阻力线下停顿 2–4 天）。</li>
    <li>大盘顺风：QQQ 在 10 日、20 日均线上方，均线向上。逆风时假突破多很多。</li>
  </ul>
  <p class="use">详细的检查和每天 10 只的自动打灯见 <a href="filter5.html">⏱ 5 秒快速过滤劣质突破</a>；大盘开关见首页铁律。</p></div>
</section>

<section class="blk">
  <h2>② 突破当天盘中：要不要买</h2>
  <p class="when">Qullamaggie 的做法：价格突破开盘区间高点（ORH）时买，止损设在当天最低点。</p>
  <div class="card"><ul>
    <li><b>量</b>：开盘 30 分钟的相对成交量（RVOL）≥ 2；EP 跳空要 ≥ 3–5。量不够的突破，多半是假的。</li>
    <li><b>价</b>：突破后站在 VWAP 之上。冲高后放量跌穿 VWAP，是第一个危险信号。</li>
    <li><b>止损</b>：设在当天最低点下方一点、避开整数价；距离不超过 1 个 ADR，超过就不做。</li>
  </ul>
  <p class="use">开盘区间怎么等、需要多少量见 <a href="winrate.html">🎯 提高成功率</a> 和 <a href="anti-ai.html">🛡 防止被 AI 洗盘</a>；止损价怎么挑见 <a href="stops.html">🧷 止损单</a>。</p></div>
</section>

<section class="blk">
  <h2>③ 突破当天收盘：日线上看真假</h2>
  <p class="when">收盘前 15 分钟（荷兰时间约 21:45）或收盘后看。</p>
  <div class="card">{close_t}
  <p class="use">K 线图示见 <a href="signals.html">🕯 看盘信号</a> 里的「假突破」。</p></div>
</section>

<section class="blk">
  <h2>④ 之后 1–3 天：守不守得住</h2>
  <div class="card">{after_t}
  <p>Qullamaggie 的后续动作：3–5 天后卖掉 1/3 到 1/2，剩下的<b>收盘跌破 10 日或 20 日均线</b>再走。</p></div>
</section>

<section class="blk">
  <h2>⑤ 被止损了：是正常洗盘还是突破失败</h2>
  <p class="when">打开 5 分钟或 15 分钟图对照。</p>
  <div class="card">{intra_t}</div>

  <div class="card" style="margin-top:12px">
    <p><b>可以买回的三种信号</b>（满足一种即可，买回算一笔全新的交易，重新算风险）</p>
    <ol>
      <li><b>当天收回</b>：盘中跌破止损位，但收盘又站回突破位，或者收在当天振幅的上 25%。收盘前 15 分钟买，止损设在当天最低点；或者等第二天突破这根 K 线的最高点再买。</li>
      <li><b>缩量回踩均线</b>：缩量回到 10 日或 20 日线，出现内包日（最高、最低都在前一天范围内）或十字星，第二天突破它的最高点时买，止损放在它的低点。</li>
      <li><b>1 小时图反包</b>：一根放量下跌的 1 小时 K 线之后，紧接着一根量相同或更大的阳线把它吃掉，1 小时级别的 10/20 均线仍向上。</li>
    </ol>
    <p><b>出现以下任何一条，今天不要再买回</b></p>
    <ul>
      <li>成交量超过 20 日均量 1.5 倍的长阴线，收盘跌破 10 日线。</li>
      <li>QQQ 当天也放量跌破 10 日或 20 日线。</li>
      <li>跌破后 3 天都收不回突破位。</li>
    </ul>
    <p><b>限制在同一只股票上反复亏钱</b> <span class="tag g">自定规则，不是 Qullamaggie 原话</span></p>
    <ul>
      <li>同一波走势最多试 2 次（第一次突破 + 一次买回）；第二次也止损，5 个交易日不碰这只股票。</li>
      <li>第二次的风险减半：第一次最多亏 0.5%，第二次就只亏 0.25%。两次都错，总共亏 0.75%。</li>
      <li>止损后 30 分钟内不下单，等情绪过去再看收盘形态。</li>
    </ul>
    <p class="use">Qullamaggie 本人会在同一只股票上被止损 3–4 次后照样买回，前提是图形重新走好。新手先用上面更严格的版本。</p>
  </div>
</section>

<section class="blk">
  <h2>缺口：跳空之后看什么</h2>
  <div class="card">
    <table class="tf"><thead><tr><th>类型</th><th>出现在哪里</th><th>成交量</th><th>会不会回补</th></tr></thead><tbody>{gap_rows}</tbody></table>
    <ul style="margin-top:10px">
      <li><b>Unfilled gap（未回补缺口）</b>：向上跳空后，价格一直没有跌回跳空前一天的最高价。未回补说明跳空后一直有人在高位买。</li>
      <li><b>EP 失败</b>：价格跌回缺口里，并且<b>收盘跌破跳空当天的最低点</b>。EP 的止损就设在跳空当天的最低点。</li>
      <li>四句口诀：底部放巨量跳出箱体 = 突破缺口，别等回补；涨到一半加速跳空 = 持续缺口，拿着；连涨翻倍后天量高开涨不动 = 衰竭缺口，准备走；箱体里没量的小跳空 = 普通缺口，不用管。</li>
    </ul>
  </div>
</section>

<section class="blk">
  <h2>两套做法，选一套，不要混用</h2>
  <div class="two">
    <div><b>Qullamaggie：盘中确认 <span class="tag q">本项目的主线</span></b>
      开盘区间突破时买，止损设在当天最低点，盘中触发就走。买点早、止损近，盈亏比高，但会被洗出去比较多次，需要接受 25–35% 的胜率。</div>
    <div><b>稳健派：收盘 / 回踩确认</b>
      等收盘站稳、连续 3 天不跌回，或者等缩量回踩箱体上沿再买，收盘跌回箱体才走。假突破少很多，但买点晚、止损远，同样风险下买的股数少。</div>
  </div>
  <p class="use">混用的典型错误：按盘中突破买进，却用“等收盘再说”来拖延止损。止损放远了，股数却没有相应减少。</p>
</section>

<section class="blk">
  <div class="card warn">
    <p><b>核对时发现的问题</b>（原对话里有，但这页没有采用）</p>
    <ul>
      <li>NVDA 2024-01-08 那个“9:45 跌破 505、10:15 放量反包”的分钟级案例是编的：同一段对话后面给的日线数据显示，当天最低价在开盘，之后一路走高，收在最高点附近。SMCI 2024-03-08 单日暴跌约 20% 是真的，但分钟级成交量的描述没有来源。</li>
      <li>“没有催化剂的突破极易失败，所以必须有 EP”不对：EP 才需要催化剂，普通横盘突破不需要。<a href="anti-ai.html">防止被 AI 洗盘</a>页里“只做有故事支撑的突破”是更严格的自选条件，不是 Qullamaggie 的规则。</li>
      <li>没有来源的数字：小盘股胜率 20–30% 对机构股 35–45%、年化 50–150%、个人交易者 10–20% 能赚钱、量化专门猎杀 Qullamaggie 形态、他 2022 年回撤的金额、成交额下限设为账户的 50 倍。</li>
      <li>《Boys Will Be Boys》研究：频繁交易让男性年收益少 2.65 个百分点、女性少 1.72 个，两者相差约 0.94 个百分点，不是“男性比女性低 2.65 个百分点”。</li>
    </ul>
  </div>
</section>

<footer>来源：Google AI 模式对话（2026-12-03、2026-12-15），经核对整理。仅供学习，不构成投资建议。</footer>
</main>
</body>
</html>"""
