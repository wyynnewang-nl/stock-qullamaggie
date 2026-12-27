"""视频学习笔记：reports/video-jack.html、reports/video-martin.html（主页面底部链接打开）。

每页：YouTube 链接 + 视频名称 + 总结（核心内容和实操细节）。静态内容，每次生成网页时一起写出。
总结依据视频字幕整理（英文为自动字幕）。
"""
from __future__ import annotations

import html

import trade_charts
from market_page import CSS as BASE_CSS

VIDEOS = {
    "jack": dict(
        file="video-jack.html", icon="🎬",
        link_text="Jack Corsellis 教学视频",
        url="https://www.youtube.com/watch?v=we5LLjFlHCc&t=19s", vid="we5LLjFlHCc",
        title="QULLAMAGGIE Stock Trading Strategy EXPLAINED | $5k to $100m!",
        channel="Jack Corsellis", duration="2:08:07", date="2023-05-12", lang="英文",
        lead="作者把 Qullamaggie 在直播、推特里说过的话整理成一套完整流程：怎么找机会 → 怎么控制初始风险 → 买入后怎么降低风险 → 怎么让利润最大化 → 心态和刻意练习。",
        sections=[
            ("一句话策略", """<p>做领涨的动量股，在风险小、上涨空间大的位置买入；买进后先降低风险，剩下的仓位沿着 10 日或 20 日均线一直拿着。
<b>他的胜率只有 20–35%</b>，靠亏小赚大。他有三种形态：延续型突破、EP（跳空缺口），以及做空的抛物线形态（视频不讲做空）。</p>"""),
            ("1. 大盘过滤", """<ul>
<li><b>只看纳斯达克综合指数（IXIC）</b>：10 日线在 20 日线上方、两条线都向上，才是适合做突破的环境；反过来时突破失败率很高，做多波段就不该做。</li>
<li><b>每年通常有 3–6 个月很难赚钱</b>：可以空仓几周甚至几个月。账户翻倍、翻三倍，靠的是另外那 3–6 个月的好行情。</li></ul>"""),
            ("2. 突破形态的条件", """<ul>
<li><b>前一波大涨</b>：过去 1–3 个月涨了 30–100% 以上，通常几天到几周内涨完。</li>
<li><b>有序回调</b>：低点一个比一个高，振幅越来越小（和 Minervini 的 VCP 一样），最好成交量也在萎缩。</li>
<li><b>整理时间 2 周到 2 个月</b>：整理期间股价贴着上升的 10 日线和/或 20 日线走，有时是 50 日线。他很少买 50 日线下方的股票。</li>
<li><b>走势要“干净”</b>：突破前的上涨越平滑越好。在均线上下乱窜（choppy）的股票不做，因为之后用均线管理仓位会被反复震出去。</li>
<li><b>相对强度</b>：还在整理时，相对强度线（RS 线）或股价就创出 52 周新高，是很强的信号（“被按在水下的篮球”，大盘一松手它就弹上来）。</li>
<li><b>板块效应</b>：如果所在板块是市场热点，3.5–4 星的形态也可以当 5 星做。</li>
<li><b>股票本身</b>：流动性好；ADR（日均振幅）3–6% 以上，越高越好。他的原话：“低 ADR 的股票等于垃圾，高 ADR 的等于黄金。”</li></ul>"""),
            ("3. 入场：开盘区间高点（ORH），附具体例子", """<ul>
<li><b>怎么买</b>：盯 1 分钟、5 分钟或 60 分钟的第一根 K 线，价格突破这根 K 线的最高点就买（60 分钟图上第一根其实只有 30 分钟）。</li>
<li><b>止损固定放在当天最低点</b>：止损距离必须小于 ADR 或 ATR（日均真实波幅），<b>最理想是 ADR 的 1/3 到 1/2</b>。</li></ul>
<table class="nt"><thead><tr><th>ONON（ADR 4.75%，突破前一天高点 30.09）</th><th>买入价</th><th>止损（当天最低 29.98）</th><th>判断</th></tr></thead><tbody>
<tr><td>1 分钟图</td><td>30.56</td><td>风险 1.89%，约 0.4 个 ADR</td><td class="g">很好</td></tr>
<tr><td>5 分钟图</td><td>30.87</td><td>风险 2.88%，约半个 ADR 多一点</td><td class="g">还可以</td></tr>
<tr><td>60 分钟图</td><td>32.18</td><td>风险 6.86%，超过 ADR</td><td class="r">不做（这次也没触发）</td></tr></tbody></table>
<ul><li><b>规律</b>：周期越长，确认越充分，但买得越贵、止损越宽。</li>
<li><b>另一条原则</b>：当天已经涨超过 1 个 ATR 就不买，最好在只涨了 ATR 的 1/3 到 2/3 时上车，否则就是在追高。</li></ul>"""),
            ("4. 仓位与风险", """<ul>
<li><b>每笔风险</b>：账户的 0.3–0.5%（账户小的时候用过 1%）。</li>
<li><b>单只上限</b>：一只股票最多占账户 25%。</li>
<li><b>只做有空间的交易</b>：判断赚不到 10 倍风险（10R）的就不做；他很多波段能赚 20–50R。</li></ul>"""),
            ("5. 降低风险 + 让利润奔跑", """<ul>
<li><b>买入方式</b>：一次买够，不分批加仓；但要分批卖。</li>
<li><b>3–5 天后卖掉 1/3 到 1/2</b>，止损移到成本价。</li>
<li><b>剩下的跟 10 日线</b>（快票、新手用这条）或 20 日线：等<b>第一次收盘</b>跌破才卖，盘中跌破不算。盘中刺破均线又收回的长下影线，常常是在洗盘。</li>
<li><b>均线分档</b>：最强的股票踩 10 日线，强的踩 20 日线，慢的踩 50 日线。他从 2023 年 2 月起改用 10 日指数均线（EMA）。</li>
<li><b>作者自己的统计</b>（500 个突破，平均止损 4.95%）：第一次收盘跌破 10 日 EMA 前，平均涨 28.8%，约 5.7R；第一次收盘跌破 21 日 EMA 前，平均涨 42%，约 7.8R。</li>
<li><b>模拟计算</b>（250 笔交易，胜率 40%）：平均亏损从 10% 降到 5%，总收益从 47% 变成 264%；再多 2 笔 +500% 和 +700% 的大赢家，总收益变成 1037%。结论：<b>控制亏损 + 抓住少数大赢家，决定一切</b>。</li></ul>"""),
            ("6. EP（跳空缺口）的条件", """<ul>
<li><b>跳空和成交量</b>：跳空超过 10%；开盘 15–30 分钟就能成交平时一整天的量。</li>
<li><b>基本面</b>：盈利、营收是两位数甚至三位数增长，并且大幅超预期，或者有重大消息（比如拿到长期大合同）。</li>
<li><b>位置</b>：从整理区（底部）里跳出来，而不是已经涨了好几个月之后。最好跳过整理区高点和所有均线。</li>
<li><b>要避开</b>：跳空撞上向下的 50 日线或 200 日线，或者上方有大量套牢盘（之前高位买入的人一回本就卖）。</li>
<li><b>买卖方法</b>：和突破一样，开盘区间高点买，止损当天最低点，之后用 10 日线或 20 日线跟踪。</li></ul>"""),
            ("7. 选股和基本面", """<ul>
<li><b>只用 3 个扫描</b>：1 个月、3 个月、6 个月涨幅榜，加上成交额和 ADR 两个条件，取涨幅前 7% 左右的股票。</li>
<li><b>收盘后扫描</b>：把好的形态放进观察名单，第二天只盯名单。</li>
<li><b>看市场健康度</b>：如果只有一两个板块有好形态，说明市场底层偏弱。</li>
<li><b>业绩是“火箭燃料”</b>：大涨背后通常是业绩大增。股价常常在业绩见顶时、甚至更早就见顶。</li></ul>"""),
            ("8. 心态和刻意练习", """<ul>
<li><b>大部分时间都在回撤中</b>：他 2020 年赚了 500%，但有一半时间账户处于回撤状态。</li>
<li><b>只跟价格，不预测</b>；<b>最好的交易员是最会认亏的人</b>。</li>
<li><b>刻意练习</b>：同一个形态要研究 500–1000 小时、上千个历史例子，建立自己的形态图库（model book）。</li>
<li><b>K 线逐根回放</b>：一小时能练几十笔，获得快速反馈。</li>
<li><b>复盘</b>：把每笔交易打印出来标注，找出自己的问题。</li>
<li><b>要用真钱练</b>：才能练到情绪控制。</li></ul>"""),
        ]),
    "martin": dict(
        file="video-martin.html", icon="🏆",
        link_text="Martin Luk 的经验总结",
        url="https://www.youtube.com/watch?v=Y7Xb8LjXacI", vid="Y7Xb8LjXacI",
        title="969%的收益率破了交易纪录，23岁香港交易员 Martin 拿下美国投资锦标赛年度冠军，他用的三种策略在圈内疯传。",
        channel="Speculation Lab", duration="12:24", date="2026-10-15", lang="中文",
        lead="Martin Luk 23 岁，2025 年美国投资锦标赛（股票、两万美元以上组）冠军，年收益 969%。他看 Qullamaggie 的直播学成，把止损收得越来越窄。",
        sections=[
            ("核心数字", """<ul>
<li><b>全年</b>：940 笔交易，亏了 731 笔，胜率约 22%。</li>
<li><b>单笔</b>：平均亏 2%，平均赚 14%，赚一笔够亏 7 笔。</li>
<li><b>用 R 算账</b>：同样涨 25%，止损 3% 是约 8R，止损 1.5% 就是约 17R。<b>止损越窄，同样的行情能赚的 R 越多</b>。</li></ul>"""),
            ("图表和扫描", """<ul>
<li><b>只用三样东西</b>：EMA 9 / 21 / 50（后来加了 150，所有周期都用这一组）；AVWAP（锚定成交量加权均价，从指定的某一天开始，按成交量算平均价）；成交额（股价 × 成交量，看成交了多少钱，不看成交了多少股）。另外盯 ADR。</li>
<li><b>TradingView 强势股扫描</b>：市值 1 亿美元以上、成交额 5000 万美元以上、近一周波动率 3.5% 以上、股价在 21 EMA 上方，按前一天涨幅排序。重点看同一个板块是不是一下冒出好几只。</li>
<li><b>扫出来的先放观察名单</b>：刚涨完当天一般没有买点，等回到均线、波动收窄再找买点。</li>
<li><b>进名单的门槛</b>：ADR 5% 以上，日成交额一般要过 1 亿美元。同板块好几只一起涨，只挑最强、最快、成交额最大的。</li>
<li><b>盘前</b>：再扫一遍跳空股，给 EP 用。</li></ul>"""),
            ("三种买法", """<table class="nt"><thead><tr><th style="width:15%">买法</th><th>条件</th><th>怎么买</th></tr></thead><tbody>
<tr><td><b>① 回调</b><br><span class="sub">2025 年一半以上的单子</span></td>
<td>9 &gt; 21 &gt; 50 EMA 都向上；位置要早（整理后突破，之后的<b>第一次回调</b>最好）；至少回到 9 EMA；几种支撑叠在同一价位最好（均线、AVWAP、前高前低、没补的缺口）；回到 21 EMA 的胜率比 9 EMA 高</td>
<td>开盘后等股价<b>又快又急地砸到支撑、马上拉回</b>（V 型反转），<b>价格一过前一根 K 线的最高点就买</b>，不等这根 K 线走完。开盘头 5 分钟看 1 分钟图，5 分钟到 1 小时看 5 分钟图，1 小时后看 15 分钟图。主要做开盘第一小时，慢慢磨上来的不做</td></tr>
<tr><td><b>② 突破</b></td>
<td>整理 1–2 周以上，最后几天贴着 9 EMA、振幅很小，最好出现内包日（inside day）；股价在 AVWAP 上方；周线横了很久后的第一次突破最好</td>
<td><b>不等冲过整理区上沿</b>，股价一过<b>前一天最高点</b>就买，止损放当天最低点。也可以用开盘区间高点。2025 年这种买法止损常常超过 5%，太宽，所以改为多做回调</td></tr>
<tr><td><b>③ EP</b></td>
<td>盘前花 10–15 分钟扫跳空股；新闻只看标题，知道为什么涨就行，财务数字不看；Qullamaggie 的标准是跳空 10% 以上并且放巨量</td>
<td>2025 年开盘假突破多，所以<b>等它先砸下来</b>（常常跌破开盘区间低点），再在 5 分钟或 15 分钟图上，一根 K 线涨过前一根最高点时买。开盘区间很窄、或者成交量特别大时，仍然试 1 分钟突破</td></tr></tbody></table>
<p class="sub" style="margin-top:8px">AVWAP 的起点一般放在整理区最高的那根 K 线上，有时用放巨量跳空的那一天；放好后前后挪一两天，看哪一根让股价碰得最准。股价先涨过这条线、再回来踩它，就是很好的买点。</p>"""),
            ("止损和仓位", """<ul>
<li><b>下单前先定好止损</b>：这一条从不破例。</li>
<li><b>60–70% 的单子止损放当天最低点</b>：太远就改放触发买入那根 K 线、或它前一根的最低点。</li>
<li><b>止损上限</b>：不超过这只股票 ADR 的一半，最多 5%。<b>实际上超过 3% 的他基本就不做</b>，等下一个买点。</li>
<li><b>挂单</b>：买进后马上挂止损单。被打掉以后，形态还在就可以再买。</li>
<li><b>仓位倒着算</b>：每笔亏到止损约损失账户的 0.5%。例如 1 万美元账户，风险 50 美元，止损距离 2.5%，就买 2000 美元（占账户 20%）。</li>
<li><b>单笔仓位</b>：多数在 25–30%，小盘股约 20% 或更低。</li>
<li><b>风险随战绩调整</b>：最近不顺就调低，连续赚钱、有了利润垫就调高。</li></ul>"""),
            ("卖出", """<ul>
<li><b>第一批</b>：至少涨到 3–5R，并且在 1 小时图上离均线很远时才卖，每次只卖约 15%。2025 年的大赢家，第一批多半在 15R 以上才卖。</li>
<li><b>移到保本</b>：涨 2–3 天后，等日线 9 EMA 升到买入价上方，把止损移到成本价。</li>
<li><b>剩下的跟日线 9 EMA</b>：美股收盘是香港凌晨，他等不到收盘，所以提前在 9 EMA 下方挂止损单（一般放在前面某根 K 线最低点），随着均线往上挪。</li>
<li><b>再减一些的情况</b>：股价比 9 EMA 高出 15–20%，或者大涨后突然放巨量。</li>
<li><b>看大盘调整卖多少</b>：大盘刚从大跌里走出来时，头一两笔多卖；大盘已经连涨几个月时，多卖甚至全卖。</li></ul>"""),
            ("三笔实例", """<table class="nt"><thead><tr><th>股票</th><th>买法</th><th>买入 / 止损</th><th>结果</th></tr></thead><tbody>
<tr><td><b>AMPX</b><br><span class="sub">2025 年 9 月</span></td><td>回调</td><td>AVWAP 从 8 月 8 日财报那根 K 线开始算，和 9 EMA、21 EMA 挤在一起，支撑区 7.40–7.50；开盘第一分钟砸到 7.42、第二分钟拉回，7.57 买入，止损 1.98%</td><td>先卖 10%，赚 24R；剩下的赚 23R。他说卖早了，之后又涨了 40%</td></tr>
<tr><td><b>SOFI</b><br><span class="sub">2024 年 11 月</span></td><td>突破</td><td>前一天高点 11.13，开盘六七分钟突破，11.16 买入，止损 10.94（1.97%）</td><td>先卖 1/8，赚 6R；剩下的在收盘跌破 9 EMA 后卖，赚 19R</td></tr>
<tr><td><b>Planet Labs</b><br><span class="sub">2025 年 9 月</span></td><td>EP</td><td>跳空 18%，开盘先冲到 8.22 又砸破开盘价（假突破）；等一根 5 分钟 K 线横住，突破它的高点 7.53 时买入，止损放这根 K 线最低点下方（2.38%）</td><td>当天涨 48%；分两批卖，赚 23R 和 27R</td></tr></tbody></table>
<p>另外，IONQ 他被止损了很多次才做成，最后一笔赚了约 27R，“抵得上前面 30 次止损”。</p>"""),
            ("什么时候少做", """<ol>
<li><b>自己的单子最重要</b>：连续被止损就降低每笔风险，连亏一串就先停一两天。</li>
<li><b>看指数</b>：QQQ 和 IWM 回到向上的 9 EMA、21 EMA 上方，最适合出手；指数连涨几周没回调，就不再大量开新仓。</li>
<li><b>看观察名单的健康度</b>：把名单分强、中、弱三档（股价在 50 EMA 上方、50 EMA 又在 150 EMA 上方算强）。从强档往下掉的股票越来越多，说明行情在变差。</li></ol>
<p class="warnbox"><b>他自己的教训</b>：2025 年 11 月底账户已经涨了 1358%。12 月行情来回震荡，他做多被止损就改做空、做空被止损又改做多，回撤了 26.6%，全年成绩落到 969.8%。他说那个月 85 笔交易里，将近一半根本不该做。</p>"""),
        ]),
}

# Martin 的实操案例：价格来自视频，日线来自 Yahoo；卖出价视频只给了 R，按“买入价 + R × 每股风险”倒推，均落在当天真实高低点之间
MARTIN_CASES = [
    dict(sym="AMPX", name="Amprius Technologies", sub="电池公司", method="① 回调", date="2025 年 9 月",
         chart=dict(start="2025-06-01", end="2025-11-01", avwap="2025-08-08",
                    marks=[dict(date="2025-09-11", price=7.57, kind="buy", label="买 7.57"),
                           dict(date="2025-09-18", price=11.17, kind="sell", label="卖 10% · 24R"),
                           dict(date="2025-09-24", price=11.02, kind="sell", label="卖 90% · 23R", dy=16)],
                    stop=dict(price=7.42, **{"from": "2025-09-11"}, to="2025-09-24", label="止损 7.42"),
                    notes=[dict(date="2025-08-08", label="8/8 财报冲高 9.66（AVWAP 起点）"),
                           dict(date="2025-09-08", label="9/8 站回 AVWAP", dy=14)]),
         why=["趋势向上：从 5 月的两块多涨到 8 月 8 日的 9.66。",
              "8 月 8 日是财报后放巨量冲高回落的一根 K 线，之后回落整理了将近 5 周。他把 AVWAP（紫色虚线）的起点就放在 8 月 8 日。",
              "9 月 8 日股价站回 AVWAP 上方，三天后回来踩它。这时 9 EMA、21 EMA 和 AVWAP 挤在同一个价位，几种支撑叠在一起。",
              "开盘前看好的支撑区：7.40–7.50。"],
         entry="9 月 11 日高开 4%，开在 7.68；开盘第 1 分钟就砸到 7.42，正好掉进支撑区；第 2 分钟马上拉回（V 型反转），他在约 7.57 买入。",
         stop="7.42：刚砸出来的最低点（当天日线最低 7.41），距离 1.98%，每股风险约 0.15 美元（1R）。",
         exits=["9 月 18 日股价涨过 11 美元，先卖 10%，约 11.17，赚 24R。",
                "9 月 24 日股价掉头，剩下 90% 全部卖掉，约 11.02，赚 23R。"],
         result="整笔约 23R。",
         lesson="他说当时大盘已经涨了很久，自己起了疑心，卖早了：卖完以后这只股票又涨了约 40%。"),
    dict(sym="SOFI", name="SoFi Technologies", sub="金融科技", method="② 突破", date="2024 年 11 月",
         chart=dict(start="2024-09-20", end="2025-01-10",
                    marks=[dict(date="2024-11-05", price=11.16, kind="buy", label="买 11.16"),
                           dict(date="2024-11-08", price=12.52, kind="sell", label="卖 1/8 · 6R"),
                           dict(date="2024-12-10", price=15.41, kind="sell", label="卖完 · 19R")],
                    stop=dict(price=10.94, **{"from": "2024-11-05"}, to="2024-11-12", label="止损 10.94"),
                    notes=[dict(date="2024-11-04", label="11/4 高点 11.13"),
                           dict(date="2024-12-09", label="12/9 收盘跌破 9 EMA")]),
         why=["先从 7 美元涨到 11 美元上下，横了一个多星期。",
              "最后三天贴着 9 EMA（蓝线）回落，最高点一天比一天低，波动越收越窄。最后一天（11 月 4 日）最高 11.13。",
              "这时整理区的最高点 11.50 还在头顶，他没有等股价冲过上沿，而是按“前一天最高点”买。"],
         entry="11 月 5 日开盘六七分钟，股价涨过前一天最高点 11.13，他在 11.16 买入。",
         stop="10.94：当天最低点 10.95 下面 1 美分，距离 1.97%，每股风险约 0.22 美元（1R）。",
         exits=["三天后（11 月 8 日）涨到 12.52，卖掉 1/8，赚 6R。",
                "剩下的一直拿着，跟日线 9 EMA。12 月 9 日收盘跌到 9 EMA 下面，第二天盘中一掉头，在 15.41 全部卖掉，赚 19R。"],
         result="整笔约 17R。",
         lesson="止损就放在当天最低点下 1 美分，是“机器人扫盘”最容易打到的位置；他的做法是止损极窄、被扫了形态还在就再买。两种思路的取舍见“止损单如何过滤机器人扫盘”页。"),
    dict(sym="PL", name="Planet Labs", sub="卫星影像", method="③ EP 跳空", date="2025 年 9 月",
         chart=dict(start="2025-07-25", end="2025-11-01",
                    marks=[dict(date="2025-09-08", price=7.53, kind="buy", label="买 7.53"),
                           dict(date="2025-09-23", price=11.67, kind="sell", label="卖 12% · 23R"),
                           dict(date="2025-09-29", price=12.39, kind="sell", label="卖完 · 27R", dy=16)],
                    stop=dict(price=7.35, **{"from": "2025-09-08"}, to="2025-09-15", label="止损 ≈7.35"),
                    notes=[dict(date="2025-09-08", label="9/8 财报跳空 +18%，当天收涨 48%")]),
         why=["9 月 8 日开盘前公布财报，季度收入创新高。",
              "前一天收在 6.53，这天开在 7.70，高开 18%。",
              "开盘头 2 分钟冲到 8.22，接着掉头，3 分钟跌到 7.29，比开盘价还低：这是开盘假突破，不是他的买点。"],
         entry="接下来那根 5 分钟 K 线横住了，最高 7.53；下一根 K 线刚涨过 7.53，他就买入。",
         stop="当天最低点 7.29 离买入价超过 3%，太宽；改放在这根横住 K 线的最低点下面，距离 2.38%（约 7.35）。买完以后股价再没碰过止损。",
         exits=["当天收在 9.66，一天涨了 48%。他拿了三个星期。",
                "9 月 23 日卖掉 12%，约 11.67，赚 23R。",
                "9 月 29 日趁着上涨把剩下的全部卖掉，约 12.39，赚 27R。"],
         result="整笔约 26R。",
         lesson="卖完以后股票又涨了约 30%。EP 的新做法：开盘先冲高再砸破开盘价时不追，等它在 5 分钟图上横住、再涨过前一根 K 线高点才买。"),
    dict(sym="IONQ", name="IonQ", sub="量子计算", method="反复试错", date="2025 年 9 月",
         chart=dict(start="2025-07-25", end="2025-11-01",
                    marks=[dict(date="2025-09-09", price=None, kind="buy", label="9/9 做成")],
                    notes=[]),
         why=["视频里没有给这笔的具体价格，只讲了过程：之前他试了好几次，都被止损打了出来。"],
         entry="2025 年 9 月 9 日终于做成（图上标记的那天）。",
         stop="视频未给出。",
         exits=["视频未给出具体卖点。"],
         result="这一笔赚了约 27R。",
         lesson="他说这样一笔，抵得上前面 30 次止损。这就是胜率只有 22% 还能赚 969% 的原因：亏损每次都很小，赢一次就很大。"),
]


def _cases_html() -> str:
    out = []
    for c in MARTIN_CASES:
        try:
            ch = trade_charts.chart(c["sym"], **c["chart"])
        except Exception as e:  # noqa: BLE001
            ch = f'<p class="sub">日线图暂时无法生成：{html.escape(str(e))}</p>'
        why = "".join(f"<li>{html.escape(x)}</li>" for x in c["why"])
        ex = "".join(f"<li>{html.escape(x)}</li>" for x in c["exits"])
        out.append(f"""<div class="card case" id="case-{c["sym"]}">
<div class="case-h"><span class="tk2">{c["sym"]}</span><b>{html.escape(c["name"])}</b><span class="sub">{html.escape(c["sub"])} · {html.escape(c["date"])}</span><span class="mth">{html.escape(c["method"])}</span></div>
{ch}
<div class="case-g">
  <div><h4>为什么买</h4><ul>{why}</ul></div>
  <div><h4>买入点</h4><p>{html.escape(c["entry"])}</p><h4>止损</h4><p>{html.escape(c["stop"])}</p></div>
  <div><h4>卖出点</h4><ul>{ex}</ul><p class="res">{html.escape(c["result"])}</p></div>
</div>
<p class="lesson">💡 {html.escape(c["lesson"])}</p>
</div>""")
    return ('<p class="sub" style="margin:0 0 10px">图是真实日线（蓝线 EMA 9、橙线 EMA 21、紫色虚线 AVWAP）。买卖价格来自视频；'
            '视频只给了 R 的卖出价，按“买入价 + R × 每股风险”倒推（标“约”），都落在当天真实的最高、最低价之间。'
            '视频里的买点是在 1 分钟 / 5 分钟图上找的，日线图上只能标出是哪一天。</p>' + "".join(out))


COMPARE = """<ul>
<li><b>两个视频的共同点</b>（你的系统基本都有）：大盘过滤、止损放当天最低点、开盘区间高点入场、几天后先卖一部分并把止损移到成本、剩下的跟短期均线、每笔风险约 0.5%。</li>
<li><b>值得调整的地方：止损可以更紧</b>。你现在的规则是止损不超过 1 个 ADR，这是上限。Qullamaggie 理想的止损是 <b>ADR 的 1/3 到 1/2</b>，当天已经涨超过 1 个 ATR 就不追；Martin 的硬上限是 <b>ADR 的一半且最多 5%</b>，实际超过 3% 就放弃。</li>
<li><b>Martin 新增的三样东西</b>：回调买法（等 V 型急跌到支撑、一过前一根 K 线高点就买）；用 AVWAP 找支撑位；EP 等先砸再买（适合开盘假突破多的时期，也就是<a href="anti-ai.html">防止被 AI 洗盘</a>页里提到的情况）。</li></ul>"""

CSS = BASE_CSS + """
main { max-width: 980px; }
.vid { margin-top: 20px; display: grid; grid-template-columns: 320px 1fr; gap: 20px; align-items: center; text-decoration: none; color: var(--ink); }
.vid:hover .vt { color: var(--accent); }
.vid img { width: 100%; border-radius: 10px; display: block; aspect-ratio: 16 / 9; object-fit: cover; background: var(--bg); }
.vid .vt { font-size: 17px; font-weight: 700; line-height: 1.4; }
.vid .vm { margin-top: 8px; font-size: 13px; color: var(--muted); }
.vid .go { display: inline-block; margin-top: 12px; font-size: 13px; font-weight: 650; color: var(--card); background: #c4302b; border-radius: 999px; padding: 6px 14px; }
.lead2 { margin-top: 16px; font-size: 14.5px; line-height: 1.7; border-left: 5px solid var(--accent); }
section.nb { margin-top: 18px; }
section.nb h2 { font-size: 18px; margin: 0 0 8px; }
section.nb .card { font-size: 14px; line-height: 1.7; }
section.nb .card p { margin: 6px 0; }
section.nb ul, section.nb ol { margin: 4px 0; padding-left: 20px; } section.nb li { margin: 6px 0; }
table.nt { margin: 8px 0; font-size: 13.5px; }
table.nt th, table.nt td { white-space: normal; text-align: left !important; vertical-align: top; line-height: 1.6; }
table.nt td.g { color: var(--up); font-weight: 650; } table.nt td.r { color: var(--down); font-weight: 650; }
.warnbox { background: var(--amber-bg); border-radius: 10px; padding: 10px 14px; }
.src { margin-top: 10px; font-size: 12px; color: var(--muted); }
.case { margin-top: 12px; }
.case-h { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.case-h b { font-size: 16px; }
.tk2 { font-weight: 800; color: var(--accent); font-size: 16px; }
.mth { margin-left: auto; font-size: 12px; font-weight: 700; padding: 2px 9px; border-radius: 999px; background: var(--amber-bg); color: var(--amber); }
.case-g { display: grid; grid-template-columns: 1.2fr 1fr 1fr; gap: 16px; margin-top: 6px; font-size: 13.5px; line-height: 1.65; }
.case-g h4 { margin: 4px 0 2px; font-size: 12.5px; color: var(--muted); }
.case-g p { margin: 2px 0 6px; }
.case-g ul { margin: 2px 0; padding-left: 18px; }
.case .res { font-weight: 700; color: var(--up); }
.lesson { margin: 10px 0 0; padding: 8px 12px; border-radius: 8px; background: var(--bg); font-size: 13px; }
@media (max-width: 860px) { .case-g { grid-template-columns: 1fr; } }
@media (max-width: 720px) { .vid { grid-template-columns: 1fr; } }
""" + trade_charts.CSS


def build(key: str, generated: str) -> str:
    v = VIDEOS[key]
    secs = "".join(
        (f'<section class="nb" id="cases"><h2>实操案例详解（附真实日线图）</h2>{_cases_html()}</section>'
         if key == "martin" and t == "三笔实例" else
         f'<section class="nb"><h2>{html.escape(t)}</h2><div class="card">{body}</div></section>')
        for t, body in v["sections"])
    url = html.escape(v["url"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(v["link_text"])}</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>{v["icon"]} {html.escape(v["link_text"])}</h1>
    <p>视频总结：核心内容和实操细节 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<a class="card vid" href="{url}" target="_blank" rel="noopener">
  <img src="https://i.ytimg.com/vi/{v["vid"]}/hqdefault.jpg" alt="视频封面">
  <div>
    <div class="vt">{html.escape(v["title"])}</div>
    <div class="vm">{html.escape(v["channel"])} · {v["duration"]} · {v["date"]} · {v["lang"]}</div>
    <span class="go">▶ 在 YouTube 观看 ↗</span>
  </div>
</a>

<div class="card lead2">{html.escape(v["lead"])}</div>

{secs}

<section class="nb"><h2>和你现在的系统对照</h2><div class="card">{COMPARE}</div></section>
<p class="src">总结依据视频字幕整理{"（英文自动字幕，偶有听写错误，已按上下文理解）" if v["lang"] == "英文" else ""}。仅供学习，不构成投资建议。</p>
</main>
</body>
</html>"""
