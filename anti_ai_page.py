"""防止被 AI 洗盘：reports/anti-ai.html（主页面底部链接打开）。静态内容，每次生成网页时一起写出。"""
from __future__ import annotations

from market_page import CSS as BASE_CSS

CSS = BASE_CSS + """
main { max-width: 980px; }
.core { margin-top: 20px; border-left: 5px solid var(--accent); font-size: 15px; line-height: 1.7; }
.core b { color: var(--accent); }
section.blk { margin-top: 28px; }
section.blk > h2 { font-size: 19px; margin: 0 0 10px; }
.card p { margin: 6px 0; }
.card ol, .card ul { margin: 6px 0; padding-left: 20px; } .card li { margin: 5px 0; }
.prob { color: var(--muted); font-size: 13.5px; margin: 0 0 8px; }
.ex { margin-top: 10px; padding: 10px 14px; border-radius: 10px; background: var(--bg); font-size: 13px; font-variant-numeric: tabular-nums; }
.adj { margin-top: 16px; }
.adj h3 { font-size: 16px; margin: 0 0 8px; }
.adj .why { font-size: 14px; }
.vs { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 10px; }
.vs > div { border-radius: 10px; padding: 10px 14px; font-size: 13.5px; }
.vs .old { background: var(--bg); color: var(--muted); }
.vs .new { background: var(--up-bg); }
.vs b { display: block; font-size: 12px; margin-bottom: 3px; }
.vs .new b { color: var(--up); }
.use { margin-top: 10px; font-size: 12.5px; color: var(--muted); }
.use a, .card a { color: var(--accent); }
.check ol { counter-reset: none; }
.check li { font-size: 14.5px; }
.tag { display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 8px; border-radius: 6px; background: var(--amber-bg); color: var(--amber); margin-left: 6px; vertical-align: 2px; }
table.tf { margin-top: 4px; }
table.tf th, table.tf td { text-align: left; vertical-align: top; padding: 8px 10px; border-bottom: 1px solid var(--line); line-height: 1.6; white-space: normal; }
table.tf th { font-size: 12.5px; color: var(--muted); font-weight: 600; }
table.tf td:first-child { font-weight: 600; }
.steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 10px; }
.steps > div { background: var(--bg); border-radius: 10px; padding: 10px 14px; font-size: 13.5px; line-height: 1.6; }
.steps b { display: block; margin-bottom: 4px; }
.warn { border-left: 5px solid var(--amber); }
.warn li { font-size: 14px; } .warn a { color: var(--accent); }
.src { font-size: 12.5px; color: var(--muted); margin-top: 8px; }
@media (max-width: 720px) { .vs { grid-template-columns: 1fr; } .steps { grid-template-columns: 1fr; } }
"""


def build(generated: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>防止被 AI 洗盘</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>防止被 AI 洗盘</h1>
    <p>量化算法越来越多以后，突破交易怎么调整 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<div class="card core">
  <b>核心原则</b>：放弃与机器拼毫秒级的短线反应，转向机器最难覆盖的<b>“逻辑确认”</b>与<b>“极度克制的波段节奏”</b>。
</div>

<section class="blk">
  <h2>一、调宽止损缓冲</h2>
  <div class="card">
    <p class="prob">问题：算法最喜欢扫“所有人都看得见”的止损位：当天最低点下方 1 美分、整数关口（$50.00）、前一个低点。价格刺破一下、把止损单全部触发，然后马上拉回去。</p>
    <ol>
      <li><b>止损不放在最明显的位置</b>：在当天最低点下方再让出 <b>0.3%–0.5%</b>，挂在冷门零头价上，例如不放 $48.00 或 $48.49，放 $48.27 这种不规则价格（挑法和计算器见 <a href="stops.html">止损页</a>）。</li>
      <li><b>缓冲变宽，仓位就变小</b>：每笔亏损上限仍是账户的 0.25–1%。仓位 = 账户 × 风险% ÷（买入价 − 止损价），止损越远，买的股数越少，总风险不变。</li>
      <li><b>上限不变</b>：买入价到止损的距离加上缓冲后仍不能超过 <b>1 个 ADR</b>（Qullamaggie 的规则）。放不下，这笔就不做。经常被扫的票可以再放宽一点，但同样不能超过这条上限。</li>
    </ol>
    <div class="ex">例：账户 €20,000，每笔风险 0.5% = €100。买入 $50.00。<br>
      不加缓冲：止损 $48.50（每股风险 $1.50）→ 买 66 股。<br>
      加缓冲：止损 $48.27（每股风险 $1.73）→ 买 57 股。被扫的概率小了，最坏情况还是只亏 €100。</div>
  </div>
</section>

<section class="blk">
  <h2>二、看收盘价防洗盘</h2>
  <div class="card">
    <p class="prob">问题：盘中瞬间跌破均线或支撑、几分钟后又拉回来（日线上留下长下影线），是最典型的洗盘。盯着盘中价格做决定，很容易在最低点被洗出去。</p>
    <ol>
      <li><b>剩余仓位用收盘价判断</b>：已经卖掉一批、止损移到成本价之后，剩下的仓位只看<b>日线收盘</b>：收盘跌破 10 日线（快票）或 20 日线才卖，盘中跌破不卖。</li>
      <li><b>初始止损仍然是硬止损</b>：刚买入时用条件单挂好（带上第一条的缓冲），这是保命线，不改成看收盘。</li>
      <li><b>尾盘再决定</b>：要按收盘价操作的，在收盘前 15 分钟（荷兰时间约 21:45）再看是不是确实收在关键位下方，不在盘中恐慌时手动砍仓。</li>
      <li><b>例外：坏消息跳空</b>：财报暴雷、重大利空导致开盘直接跳空跌破止损，开盘就走，不等收盘。</li>
    </ol>
  </div>
</section>

<section class="blk">
  <h2>三、整个交易系统的选股、入场、止盈和心理预期：4 项策略调整</h2>

  <div class="card adj">
    <h3>1. 选股调整：从“纯看图形”升级为“图形 + 硬核催化（Catalyst）”</h3>
    <p class="why">AI 量化模型最擅长识别纯技术面的“漂亮图形”，并专门针对纯图形突破制造假动作。但在真实重磅利好（基本面突变）面前，算法和人类机构必须真金白银地持续买入，假突破概率会大幅降低。</p>
    <div class="vs">
      <div class="old"><b>以前</b>只要看到股价横盘收窄突破，哪怕不知道这家公司是干嘛的，也直接买。</div>
      <div class="new"><b>AI 时代调整</b>只做“有明确故事支撑”的突破。突破前必须伴随实打实的催化剂（例如：季度财报营收 / 利润大幅超预期、斩获大额 AI / 商业订单、重磅新药获批、行业政策大反转）。没有催化剂的“纯技术面突破”，在如今的市场里大概率是量化对倒诱多。</div>
    </div>
    <p class="use">在本项目里：首页的 Episodic Pivot（跳空 ≥10% + 放量）本身就带催化剂；<a href="cross.html">交叉股票</a>是基本面过硬 + 图形强势的公司，催化剂最容易找到。</p>
  </div>

  <div class="card adj">
    <h3>2. 入场调整：从“挂单盲抢突破瞬间”改为“开盘区间确认法（ORB）”</h3>
    <p class="why">以前很多突破交易员习惯提前在平台高点上方挂“突破买入条件单（Buy Stop）”，股价一碰就自动成交。但在 AI 时代，这种挂单极易被算法故意拉高 2 美分触发后立刻砸盘套牢。</p>
    <p><b>调整动作（等开盘第一根 K 线定乾坤）</b>：</p>
    <ul>
      <li>美股开盘后（荷兰时间 15:30），前 5 分钟到 15 分钟绝对不动手，让高频算法和隔夜订单先互相厮杀。</li>
      <li><b>观察指标</b>：记下开盘前 15 分钟（15:30–15:45）的最高点（Opening Range High）。只有当价格在 15:45 之后依然稳稳站在这个高点之上、且成交量明显放大时，才手动或条件单入场。这能帮你过滤掉至少一半以上的“开盘冲高回落陷阱”。</li>
    </ul>
    <p class="use">注意：每年 3 月和 10–11 月有几周美国和欧洲切换夏令时的时间不一样，那几周开盘是荷兰时间 14:30，开盘区间就是 14:30–14:45。以首页右上角的开盘倒计时为准。</p>
  </div>

  <div class="card adj">
    <h3>3. 止盈调整：从“死拿等翻倍”改为“分批落袋 + 移动保本”</h3>
    <p class="why">AI 时代的板块轮动速度比十年前快得多：以前一个热点题材（如消费连锁、传统科技）能炒半年到一年，现在 AI 资金往往几周内就把未来一年的预期打满，随后迅速切换赛道。</p>
    <p><b>调整动作（更快锁定利润）</b>：</p>
    <ol>
      <li><b>拉升 3–5 天先卖 1/3–1/2</b>：只要买入后顺利脱离成本区、暴涨 15%–25%（或达到 2–3 倍单笔止损风险的利润），立刻先卖出一半锁定胜果。</li>
      <li><b>剩余仓位立刻移至“保本线”</b>：卖出第一批后，立刻把剩余仓位的止损位上调到你的买入成本价。这样无论后面 AI 资金怎么突然撤退砸盘，这笔交易最差也是不赚不亏，心态会极度轻松。</li>
    </ol>
  </div>

  <div class="card adj">
    <h3>4. 心态与资金管理调整：接受更低胜率，降低交易频率</h3>
    <p class="why">算法把简单的机会都吃掉了，这意味着市场上“真正值得出手的 A+ 级好机会”变少了，平庸的震荡时间变多了。</p>
    <ul>
      <li><b>减少出手次数</b>：从“每周都想找几只股做突破”，调整为“一个月只重拳出击 2–4 次真正图形紧致 + 催化剂强劲的龙头股”，其余时间空仓看戏。</li>
      <li><b>把盈亏比拉得更极致</b>：既然 AI 扫损会让胜率从 40% 降到 30% 左右，那你每次抓到大行情时，必须依靠 10 日均线死死拿住剩余的一半仓位，确保每次大赚都能覆盖掉前面 5–8 次的小止损。</li>
    </ul>
    <p class="use">在本项目里：每做完 20 笔，到 <a href="journal.html">个人复盘表</a> 查纪律（有没有超过 0.5% 红线）；胜率和盈亏比要<b>累计 30 笔以上</b>再下结论（20 笔时胜率误差约 ±10 个百分点）。胜率 30% 时，盈亏比至少要 2.5 以上才赚钱。</p>
  </div>
</section>

<section class="blk">
  <h2>四、不同股票被扫多深、什么时候最容易被扫</h2>
  <div class="card">
    <p class="prob">流动性越差、市值越小，订单簿越薄，算法用很少的钱就能把价格砸穿箱底更深。下表是 Google AI 给的经验范围，没有出处，当量级看。</p>
    <table class="tf"><thead><tr><th>类型</th><th>例子</th><th>箱底 / 箱顶被刺穿的典型幅度</th><th>特点</th></tr></thead><tbody>
      <tr><td>超大盘龙头</td><td>AAPL、MSFT、NVDA、META</td><td>0.3%–0.8%</td><td>买卖价差只有 1 美分，很难砸深，常在整数位或均线外侧点一下就收回</td></tr>
      <tr><td>中大盘成长股</td><td>CRWD、PLTR、SNOW、APP</td><td>1.0%–2.5%</td><td>动量资金最集中，常在盘前盘后或开盘前 15 分钟做 1.5% 左右的假跌破</td></tr>
      <tr><td>小盘股 / 生物医药</td><td>市值 &lt; 20 亿美元的题材股</td><td>3%–7% 以上</td><td>订单簿很薄，一点钱就能砸出 5% 以上的坑，触发连锁止损</td></tr>
    </tbody></table>
    <p class="use"><b>这张表说明缓冲挡不住所有插针</b>：表里的幅度比第一节的 0.3%–0.5% 大得多，但缓冲放到 1–2% 以上，加上买点到最低点的距离，常常超过 1 个 ADR 的上限，这笔就做不了。所以能做的是：止损总距离 ≤ 1 ADR、仓位按止损算好、被扫后按 <a href="breakout.html">真假突破</a> 页第 ⑤ 步考虑买回。缓冲到底多大合适，用 <a href="journal.html">复盘表</a> 记下“被止损后当天又收回”的次数来校准。首页 10 只的 ADR 都在 4% 以上，基本属于第二、三档。</p>

    <h3 style="font-size:15px;margin:16px 0 6px">高危时段（荷兰时间 = 美东 + 6 小时，夏令时切换那几周是 + 5）</h3>
    <ul>
      <li><b>开盘 15:30–16:00</b>（美东 9:30–10:00）：隔夜挂的止损单集中成交，常见开盘几分钟快速下探、扫完再拉回。对应第三节第 2 条：开盘前 15 分钟不动手。</li>
      <li><b>美国午盘 18:00–20:00</b>（美东 12:00–14:00）：成交量明显变小，少量资金就能刺穿箱体边缘。这段时间盘中跌破先别慌，看能不能收回去。</li>
      <li><b>重大数据和财报公布时</b>：比如 CPI 在美东 8:30（荷兰 14:30）盘前公布，几秒内可能上下两头都扫。数据日开盘前后不追单；财报前不开新仓（首页规则）。</li>
    </ul>
  </div>
</section>

<section class="blk">
  <h2>五、威科夫 Spring（弹簧）：把箱底扫盘变成买点</h2>
  <div class="card">
    <p class="prob">思路：不预测突破，等机构把箱底下的止损扫掉、最后一批恐慌盘洗出去，价格重新收回箱体时做多。像弹簧往下压一下再弹起，所以叫 Spring（中文常译“弹簧效应”，原文写的“春意盎然”是误译）。</p>
    <p><b>三个条件，都满足才算洗盘、不是真崩：</b></p>
    <ol>
      <li><b>背景偏多</b>：上升趋势中途的整理箱体，或长期下跌后的底部吸筹箱体。不是刚从高位暴跌下来的半山腰。</li>
      <li><b>跌破的样子</b>：缩量小幅刺破（低位没人愿意卖）；或者放巨量跌破、但当天就拉回箱底上方收盘，留下很长的下影线（恐慌盘被全部接走）。</li>
      <li><b>二次测试（Test）</b>：收回箱体后几天内再小幅回落去试那个低点，<b>不破前低、成交量明显萎缩</b>，说明抛压没了。这一步最关键。</li>
    </ol>
    <div class="steps">
      <div><b>激进买点</b>当天跌破箱底、盘中迅速拉回，收盘稳稳站在箱底上方时买。</div>
      <div><b>稳健买点（推荐）</b>收回箱体后缩量回踩不破前低，随后出现一根放量阳线时买。</div>
      <div><b>止损</b>放在 Spring 刺出的最低点下方一点（同样避开整数价）。再跌破这个低点，说明护盘失败，无条件走。</div>
    </div>
    <p class="use">和本项目的关系：Qullamaggie 自己是在<b>箱顶</b>突破时买，Spring 是在<b>箱底</b>收回时买，是另一套做法，别在同一笔里混用。
    它和 <a href="breakout.html">真假突破</a> 页第 ⑤ 步“被止损后什么时候能买回”是同一个道理：被扫出去后，价格收回关键位、缩量回踩不破，才考虑重新进。
    做 Spring 也照样要大盘顺风、止损不超过 1 个 ADR、每笔只亏 0.5–1%。</p>
    <p class="use">带标注的示意图（和达瓦斯箱体放在一起）：<a href="boxes.html">📦 达瓦斯箱体 + 威科夫 Spring 图解</a>。</p>
  </div>
</section>

<section class="blk">
  <h2>核对时发现的问题</h2>
  <div class="card warn"><ol>
    <li><b>缓冲大小说法不一</b>：Google AI 两次分别说“多放 0.5–1 倍 ATR”和“中大盘成长股至少多留 1.5–2%”。0.5–1 倍 ATR 加上买点到箱底本来的距离，常常超过 Qullamaggie 的硬上限“买点到止损 ≤ 1 个 ADR”，那笔就不能做了。本页原来写“0.3–0.5 个 ADR”，和 <a href="stops.html">止损页</a> 的“0.3%–0.5%”差了约 8 倍（ADR 5% 时是 1.5–2.5% 对 0.3–0.5%）。2026-12-19 统一成止损页的做法：默认 0.3%–0.5% 冷门价，总距离 ≤ 1 ADR。这些数字都是 C 级（见 <a href="reliability.html">参数可靠度分级</a>），用复盘校准。</li>
    <li><b>“只看收盘价止损，能躲过 80% 以上的插针”</b>：80% 没有出处。而且如果连刚买入时的初始止损也改成看收盘，盘中真崩时等到收盘可能已经亏 2–3R，“每笔只亏 1R”就守不住。本页的做法不变：<b>初始止损是硬止损</b>，只有卖掉一批、止损移到成本价之后，剩下的仓位才看收盘（第二节）。</li>
    <li><b>“美东 10:00 前不按跌破箱底止损”</b>：同上，只适用于已经拿了几天、按收盘管理的仓位。当天开盘区间买入的新仓，止损是当天最低点，必须一开始就挂好。</li>
    <li><b>“算法只在边缘 1% 左右做文章”</b>：和 <a href="stops.html">止损页</a> 写的“插针 0.2–0.5%”、以及上面第四节的 0.3%–7% 都对不上。这些数字都没有出处，实际幅度跟着 ADR 变，以 ADR 为准。</li>
    <li><b>AI 最后提议“用 NVDA、TSLA 的真实走势拆解 Spring”</b>：之前同一来源给过一个编造的 NVDA 分钟级案例（见 <a href="breakout.html">真假突破</a> 页底部），所以案例要自己在 TradingView 上找、自己核对，不直接用 AI 给的。</li>
  </ol>
  <p class="src">来源：Google AI 模式对话（2026-12，算法扫盘、威科夫 Spring 两段）。第四、五节是转述整理，表中幅度和时段规律没有经过数据验证。</p></div>
</section>

<section class="blk check">
  <h2>下单前 6 问 <span class="tag">全部是“是”才下单</span></h2>
  <div class="card"><ol>
    <li>有实打实的催化剂吗（财报、订单、新药、政策）？</li>
    <li>首页铁律是顺风吗（标普、纳指站在 20/50 日线上且均线向上）？</li>
    <li>今天不是噪音日（四巫日、罗素调整日），或者噪音日后已经确认了吗？</li>
    <li>已经过了开盘前 15 分钟，价格稳稳站在开盘区间高点之上、成交量放大吗？</li>
    <li>止损带了缓冲、避开了整数价，且离买入价不超过 1 个 ADR 吗？</li>
    <li>仓位是按“账户 × 风险% ÷ 每股风险”算出来的吗？</li>
  </ol></div>
</section>

<footer>仅供学习，不构成投资建议。</footer>
</main>
</body>
</html>"""
