"""O'Neil CAN SLIM 笔记：reports/canslim.html（主页面底部链接打开）。

内容整理自 William J. O'Neil《How to Make Money in Stocks》第 4 版（2009）及其中文读书笔记：
CAN SLIM 七个条件、底部形态与买点、卖出规则、大盘判断（派发日 / 跟进日）、
和 Qullamaggie 方法的对照、21 个常见错误、下单前自检勾选框。每天自动带入大盘开关状态。
"""
from __future__ import annotations

from pitfalls_page import CSS as PF_CSS, JS as PF_JS
from winrate_page import _market

LETTERS = [
    dict(k="C", title="当期季度盈利与营收", en="Current Quarterly Earnings", tag="最重要的单项",
         std=["最近季度每股收益（EPS）<b>同比</b>增长 ≥25%（和去年同一季比，不和上一季比，避开季节性）；最好最近 2–3 个季度都达标，牛市龙头常见 40%–500%",
              "<b>增速加快</b>比绝对数更关键：几乎每只大牛股启动前 10 个季度内都出现过盈利加速（如 15% 突然跳到 40%–50%）",
              "营收同比 ≥25%，或最近 3 个季度营收增速在加快；税后利润率在或接近历史最高，并在同行里靠前",
              "1952–2001 年 600 只大牛股：四分之三在大涨前最近季度 EPS 平均增长超过 70%"],
         trap="只看“创纪录营收”不看 EPS；只看净利润总额（增发会稀释每股收益）；把卖地产之类的一次性收益算进去。"
              "Waste Management 1998 年盈利 24%→75%→268%，营收却只增 5%，几个月从 50 美元跌到 15 美元：靠砍成本撑出来的盈利不持久。"
              "连续两个季度增速掉三分之二（如 100%→30%）是警讯。",
         use="首页暂不显示财报数据。买前自己查 Yahoo Finance 个股页的 Financials → Quarterly。"),
    dict(k="A", title="年度盈利增长", en="Annual Earnings Increases", tag="确认不是昙花一现",
         std=["近 3 年每年 EPS 都增长，年增速 25%–50% 以上（1980–2000 年大牛股早期中位数 36%）",
              "净资产收益率（ROE）≥17%，优秀成长股 25%–50%",
              "分析师对明年的一致预期也向上（只是参考，实际公布的才是事实）",
              "新股没有 3 年记录：看最近 5–6 个季度盈利大增、营收增得更快。困境反转股：连续两个季度强劲恢复，滚动 12 个月盈利接近新高"],
         trap="迷信低市盈率。大牛股启动时市盈率多在 25–50 倍，上涨中还会再扩张 60%–115%；同行里市盈率最低的，往往是盈利记录最差的。"
              "EPS 从 6 美元跌到 3 美元再回到 4 美元，“同比 +33%”其实是弱。",
         use="同上。Yahoo Finance 的 Statistics 页可以看 ROE。"),
    dict(k="N", title="新产品、新管理层、新高", en="New Products, New Management, New Highs", tag="买在新高附近",
         std=["1880–2008 年的大牛股，95% 以上至少有一个“新”：改变生活方式的新产品或服务、新管理层、行业新变化（短缺、涨价、新技术）",
              "买点：从<b>正确的底部</b>放量突破、刚创新高的那一刻",
              "“大悖论”：大众觉得太高太险的往往继续涨，看着便宜的往往继续跌；新高榜上的股票倾向继续涨，新低榜上的倾向继续跌"],
         trap="“低买高卖”；只要创新高就买（必须是从正确底部突破的新高）；在买点上方 5%–10% 以外追高，正常回调一来就被 8% 止损洗出去。",
         use="首页候选都贴近高点，“买点 / 止损”列给出突破价。"),
    dict(k="S", title="供给与需求", en="Supply and Demand", tag="看成交量",
         std=["突破当天成交量至少比平均高 40%–50%，大突破常见 +100% 甚至几倍",
              "底部低点和柄部最后几周缩量（抛压耗尽）；形态里放量上涨的周多于放量下跌的周",
              "加分项：管理层持股多、公司在公开市场回购（中小公司回购 10% 算大规模）、负债率低或逐年下降"],
         trap="缩量突破；过度拆股（3 拆 1、4 拆 1）后容易见顶，大牛股里只有 18% 在大涨前一年拆过股；Qualcomm 1999 年 12 月 4 拆 1 后不久见顶。",
         use='首页“成交量”列；盘中突破量够不够，用<a href="winrate.html#calc">成功率页的成交量计算器</a>。'),
    dict(k="L", title="领涨股还是落后股", en="Leader or Laggard", tag="只买第一名",
         std=["只买强势行业里最好的 1–3 只：盈利增速、ROE、利润率、营收增速、股价表现都排第一",
              "RS 评级（过去 12 个月涨幅在全市场的排名，1–99）≥80–85；1952 年以来大牛股首次突破时平均 87，真正的大赢家突破前常在 90 以上",
              "大盘回调时跌得少的是好股（成长股回调一般是大盘的 1.5–2.5 倍，超过就要警惕）；大盘见底后最先创新高的几乎都是真龙头，头 3–4 周是理想买入期",
              "弱市日大盘大跌、个股却放量逆势上涨，是强烈的领涨信号"],
         trap="买“同情股”（同行业更便宜的二线股）；买 RS 40–60 的票；在下跌中买“好公司”。"
              "Cisco 2000 年从 82 美元跌到 50 美元时被认为便宜，后来跌到 8 美元，再没回到 50。",
         use="首页候选已按 1/3/6 个月涨幅全市场前 3% 筛过，相当于 RS 评级 97 以上；RS_SPY / RS_QQQ 两列看最近 3 个月是否还在跑赢指数。"),
    dict(k="I", title="机构持股", en="Institutional Sponsorship", tag="有人在买，但别太挤",
         std=["至少有几家机构持有，最近几个季度持有家数在增加",
              "最好有一两家近期业绩好的基金在最近一季<b>新建仓</b>（新仓比老仓位更说明问题）",
              "机构持股也是流动性：你要卖的时候有人接"],
         trap="完全没有机构（专业人士研究过后放弃了）；“过度持有”：几乎所有机构都买了再进去，熊市里会变成巨大抛压（2008 年 AIG 有 3600 多家机构持有，从 100 多美元跌到 0.5 美元）。"
              "券商推荐、分析师评级不算机构持股。",
         use="首页暂无数据。Yahoo Finance 的 Holders 页可以看机构持股比例和前十大持有者；13F 每季度更新，约滞后 6 周。"),
    dict(k="M", title="大盘方向", en="Market Direction", tag="错了这一条，前六条白费", market=True,
         std=["前六条都对，只要大盘转跌，四分之三的股票会跟着跌",
              "每天看 3–4 个主要指数（标普 500、纳指、道指、纽交所综指）的价格和成交量：数派发日找顶部，等跟进日确认底部（见第四节）",
              "大钱在新牛市的头一两年赚到；两年后再出现放量滞涨，可能是下一轮熊市的开始"],
         trap="相信“无法择时”；用经济数据、利率决定买卖（股市领先经济，熊市常在经济还在下行时就结束）；跟进日之后不分好坏乱买。",
         use='首页“大盘环境”用均线判断（Qullamaggie 铁律 1）；派发日的定义见<a href="signals.html">看盘信号页</a>，目前不自动统计。'),
]

PATTERNS = [
    ("杯柄", "7–65 周，多数 3–6 个月", "杯 12%–33%；柄 8%–12%",
     "之前已涨 ≥30%；杯底圆（U 形）不是尖 V；柄在整个形态上半部、10 周线之上，向下漂移、最后缩量", "柄部最高点"),
    ("无柄杯", "同杯柄", "同杯柄", "失败率比杯柄略高，但仍可成功", "杯左侧高点"),
    ("碟柄", "比杯柄更长", "比杯柄更浅", "像浅碟子，其余要求同杯柄", "柄部最高点"),
    ("双底（W）", "一般 ≥7 周", "—", "第二个底和第一个持平或略破 1–2 点（洗盘）；没破的“近似双底”容易失败", "W 中间峰的高点（有柄则看柄顶）"),
    ("平底", "≥5–6 周", "≤10%–15%", "通常在杯柄 / 双底突破、涨了 20% 以上之后出现，是错过第一次突破的二次上车机会", "平台高点"),
    ("方框", "4–7 周", "约 10%–15%", "出现在杯柄或双底之后，方正规整", "方框高点"),
    ("高位紧旗", "先 4–8 周涨 100%–120%，再横盘 3–5 周", "横盘回撤 10%–25%", "最强也最难判断，一个牛市里只有几只", "旗形高点"),
    ("叠底", "—", "—", "熊市后期，强势股突破后被大盘压住，在旧底之上再筑一个底；熊市结束后常率先创新高", "上层底部的高点"),
    ("上升底", "例：Boeing 13 周、Redman 11 周", "三次 10%–20% 回调", "出现在上涨中途，每次回调的低点都比上一次高", "最后一次回调后的高点"),
]

BAD_BASES = [
    "底部只有 1–3 周（高位紧旗、平底、方框之外，可靠的底部至少 7–8 周）",
    "宽、松、深：回撤超过大盘跌幅的 2.5 倍；跌了 50% 以上的，突破后常在买点上方 5%–15% 失败",
    "柄在形态下半部，或跌破 10 周线；柄部低点一个比一个高（楔形上行），没完成洗盘",
    "从杯底 V 形直冲新高，没有柄",
    "第 3、第 4 个底部（“第三次很少是魅力”，第四阶段底部约 80% 会失败）",
    "RS 线在下降；放量下跌的周多于放量上涨的周；每周振幅很大（一直在大众注视之下）",
    "上方有近期套牢盘（两年以上的套牢区阻力较小）",
    "熊市里的突破：大多数会失败。问题不在方法，在时机",
]

TOP_SIGNS = [
    "涨了几个月后，出现整段行情里<b>最大的单日涨幅</b>或<b>最大的单日成交量</b>",
    "<b>衰竭缺口</b>：远离底部后跳空高开并守住（前一天收 50 美元，第二天开在 52 美元以上）",
    "<b>抛物线急拉</b>：周线连涨 2–3 周，或日线 8 天里涨 7 天、10 天里涨 8 天，周振幅是几个月来最大的",
    "周线“铁轨”：两根并排的长竖线，放巨量却没有进展",
    "长期上涨后<b>放量滞涨</b>；缩量创新高；连续几天收在当日最低价附近",
    "拆股后一两周又急拉 25%–50%；股价高于 200 日线 70%–100% 以上（作者少用）",
    "跌破至少连了三个低点、跨几个月的上升趋势线；放巨量跌破关键支撑",
    "收盘跌破 10 周线，之后 8–9 周都收不回来；长期上涨后 200 日线拐头向下",
    "季度盈利增速连续两个季度大幅放缓；RS 评级跌破 70；同行业没有其他股票确认（“独行侠”）",
    "人人都在谈、上了杂志封面、利好满天飞时：大资金需要有人接盘",
]

COMPARE = [
    ("选股依据", "基本面（EPS、营收、ROE）+ 底部形态", "只看价格和成交量：1/3/6 个月涨幅全市场前 3%"),
    ("形态时间", "长：底部至少 7–8 周（平底 5 周）", "短：几天到几周的收窄整理、旗形"),
    ("买点", "柄部高点 / 底部高点，离买点 >5% 不追", "突破近 5 日高点或开盘区间高点，离开 1 个 ADR 不追"),
    ("止损", "固定：买价下方 7%–8%，熊市 3%", "当天最低点，不超过 1 个 ADR"),
    ("止盈", "+20%–25% 卖；1–3 周就涨 20% 的拿满 8 周", "3–5 天后卖 1/3–1/2，剩下的跟 10 / 20 日线"),
    ("加仓", "首笔后涨 2%–3% 再加更小的仓（金字塔）", "通常一次建仓，靠仓位大小控制风险"),
    ("看大盘", "派发日、跟进日（指数价量）", "QQQ / SPY 的 10、20 日线"),
    ("股价", "不买 15 美元以下；大牛股多从 30 美元以上的底部启动", "本项目过滤 5 美元以下和成交额太小的"),
    ("持股数", "2 万–20 万美元账户 4–5 只；百万以上也不超过 6–7 只", "同时持有几只，每笔风险 0.25%–1% 账户"),
]

SAME = ["在新高附近买，绝不抄底、绝不向下摊平", "突破要放量", "只买相对强度最高的领涨股",
        "小亏就走，让赚钱的票多拿", "大盘不好就空仓，先保住本金", "买之前就写好止损和卖出规则"]

MISTAKES21 = [
    "亏损还小时死扛，等它变成大亏（7%–8% 无条件止损）",
    "在下跌途中买（Xerox 1999 年 34 美元新低时买，一年后 6 美元）",
    "向下摊平，而不是向上加仓",
    "不会看图，不敢买从扎实底部创新高的股票",
    "选股标准太低，买盈利、营收、ROE 都可疑的四流股票",
    "没有判断大盘见顶、见底的具体规则",
    "有规则却不执行",
    "只研究买什么，不知道什么时候卖",
    "不懂优质公司和机构持股的重要性",
    "买一大堆低价股，不买少量高价股（5 美元股票 0.25 美元的价差就是 5%）",
    "听消息、传闻、拆股公告、电视专家买股票",
    "因为股息或低市盈率选二流股票",
    "想赚快钱，不做准备",
    "买自己熟悉的老名字",
    "分不清好建议和坏建议",
    "赚一点就跑，亏的却一直拿着（应该反过来）",
    "太在意税和佣金，为了长期资本利得拿太久",
    "为了快速致富去炒期权、期货",
    "总挂限价单斤斤计较，错过该卖的时机",
    "该决定时犹豫不决",
    "不客观，凭喜好和希望而不是看市场",
]

PRECHECK = [
    "大盘处于确认的上升趋势：已经出现跟进日，近 25 个交易日派发日少于 4–5 个",
    "最近季度 EPS 同比 ≥25%，而且增速在加快",
    "最近季度营收同比 ≥25%（或连续 3 个季度在加快）",
    "近 3 年每年 EPS 都增长，ROE ≥17%",
    "有新产品、新管理层或行业新变化",
    "是行业里最强的 1–3 只之一，同行业至少还有一只也很强",
    "RS 评级 ≥80（首页候选已满足）",
    "从至少 7 周的正确底部突破（平底 5 周、高位紧旗除外），不是第 3、第 4 个底",
    "突破当天成交量比平均高 40%–50% 以上",
    "现价离买点不超过 5%",
    "最近几个季度机构持有家数在增加",
    "止损价已写好：买价下方不超过 7%–8%",
    "卖出规则已写好：+20%–25% 止盈；1–3 周就涨 20% 的拿满 8 周",
]

CSS = PF_CSS + """
.ltr { flex: none; width: 34px; height: 34px; border-radius: 9px; background: var(--accent); color: var(--card); display: grid; place-items: center; font-size: 18px; font-weight: 800; }
.flt .en { font-size: 12.5px; font-weight: 400; color: var(--muted); }
.mist ul.std { margin: 4px 0 8px; padding-left: 20px; } .mist ul.std li { font-size: 14px; line-height: 1.7; margin: 4px 0; }
table.pt.pat td:first-child { white-space: nowrap; }
.lst { margin: 0; padding-left: 20px; } .lst li { margin: 6px 0; font-size: 14px; line-height: 1.65; }
.same { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.same span { background: var(--up-bg); color: var(--up); font-size: 13px; font-weight: 600; padding: 3px 10px; border-radius: 999px; }
details.m21 summary { cursor: pointer; font-weight: 700; font-size: 15px; }
details.m21 ol { margin: 10px 0 0; padding-left: 24px; } details.m21 li { margin: 5px 0; font-size: 14px; line-height: 1.6; }
.math { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; }
.math div { background: var(--down-bg); border-radius: 8px; padding: 6px 4px; text-align: center; font-size: 12px; line-height: 1.5; }
.math span { display: block; color: var(--muted); } .math b { color: var(--down); font-size: 13.5px; }
"""

JS = (PF_JS.replace("✓ 全部打勾，可以下单（止损单和买单一起挂）", "✓ 全部打勾，符合 CAN SLIM，可以下单")
      .replace('"还有 " + (cbs.length - n) + " 项没打勾：不下单"', '"还有 " + (cbs.length - n) + " 项没打勾：不符合 CAN SLIM"'))


def _letters(mk: str) -> str:
    out = ""
    for d in LETTERS:
        std = "".join(f"<li>{x}</li>" for x in d["std"])
        out += (f'<div class="card flt mist" id="{d["k"].lower()}"><h3><span class="ltr">{d["k"]}</span>{d["title"]}'
                f'<span class="en">{d["en"]}</span><span class="tg">{d["tag"]}</span></h3>'
                f'<p class="rule"><span class="lab">标准</span></p><ul class="std">{std}</ul>'
                f'<p class="trap"><span class="lab">常见误区</span>{d["trap"]}</p>'
                + (mk if d.get("market") else "")
                + f'<p class="use">在本项目里：{d["use"]}</p></div>')
    return out


def build(regime: dict | None, generated: str, breadth50: float | None = None) -> str:
    mk = _market(regime, breadth50).replace(
        "最多用第 6 条的试探仓。", '最多用小仓位试探（见<a href="winrate.html#f6">提高成功率第 6 条</a>）。')
    if mk:
        mk = mk.replace("<b>今天的状态</b>", "<b>今天的状态（按首页均线规则，不是派发日）</b>")
    pat = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td></tr>" for a, b, c, d, e in PATTERNS)
    bad = "".join(f"<li>{x}</li>" for x in BAD_BASES)
    tops = "".join(f"<li>{x}</li>" for x in TOP_SIGNS)
    cmp_ = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in COMPARE)
    same = "".join(f"<span>✓ {x}</span>" for x in SAME)
    m21 = "".join(f"<li>{x}</li>" for x in MISTAKES21)
    pre = "".join(f'<label><input type="checkbox">{x}</label>' for x in PRECHECK)
    math = "".join(f"<div><span>亏 {a}%</span><b>涨 {b}%</b></div>"
                   for a, b in ((8, 9), (20, 25), (25, 33), (33, 50), (50, 100)))

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>O'Neil CAN SLIM 笔记</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>O'Neil CAN SLIM 笔记</h1>
    <p>整理自《How to Make Money in Stocks》第 4 版（William J. O'Neil，2009） · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<div class="card core">
  <p>O'Neil 研究了 1880–2008 年 1000 多只超级牛股，发现它们在大涨<b>之前</b>有七个共同特征，取首字母叫 <b>CAN SLIM</b>。核心就三句话：<b>只买盈利和营收都在加速增长的行业龙头；在它从正确的底部放量突破、接近新高时买；跌到买价下方 7%–8% 无条件卖。</b></p>
  <p>Qullamaggie 的方法可以看作 CAN SLIM 里“N、S、L、M”四条的短线版：不看财报，只看价量。两边的共同点比不同点多（见第五节）。</p>
  <div class="warn"><b>别混用两套卖出规则</b><br>
  O'Neil 的止损是固定 7%–8%、止盈 20%–25%；Qullamaggie 的止损是当天最低点、3–5 天先卖一部分。每一笔下单前选定一套，写下来照做，中途不换。</div>
</div>

<h2 class="sec">一、CAN SLIM 七个条件</h2>
<p class="sec-note">七条要同时满足。IBD 的 EPS / RS / 综合评级要付费，本页把它们换成了可以自己查的原始数字。</p>
{_letters(mk)}

<h2 class="sec" id="bases">二、底部形态与买点</h2>
<p class="sec-note">80%–90% 的底部形态是大盘调整造成的。看的是价量“正常还是异常”。</p>
<div class="card tbl"><table class="pt pat"><thead><tr><th>形态</th><th>时长</th><th>回撤</th><th>要点</th><th>买点</th></tr></thead><tbody>{pat}</tbody></table></div>
<div class="two" style="margin-top:12px">
  <div class="card"><h3>买点纪律</h3><ul class="lst">
    <li>等股价涨到买点再买，<b>提前买往往太早</b>：股票可能根本到不了突破点</li>
    <li>买点上方 <b>5%</b> 以外不追：追高很容易撞上下一次回调，被 8% 止损洗出</li>
    <li>突破当天成交量要比平均高 <b>40%–50%</b> 以上</li>
    <li>柄部和底部低点附近应出现一两周<b>成交量枯竭</b>，周线收盘价一周比一周<b>紧</b></li>
    <li>跟进日之后的 13 周里，头 3–4 周出现的突破最好</li>
  </ul></div>
  <div class="card"><h3>容易失败的形态</h3><ul class="lst">{bad}</ul></div>
</div>

<h2 class="sec" id="sell">三、卖出规则</h2>
<div class="two">
  <div class="card"><h3>🛑 止损：小亏就走</h3><ul class="lst">
    <li>跌到买价下方 <b>7%–8%</b> 无条件卖，没有例外；熟练者平均亏损控制在 5%–6%；熊市里收紧到 3%–4%</li>
    <li>在正确买点买的票，很少会跌 8%。真跌到了，要么选错了，要么大盘在转弱</li>
    <li><b>不向下摊平</b>。加仓只在首笔赚钱后：涨 2%–3% 再加一笔更小的，离买点超过 5% 不再加</li>
    <li>管理得好的组合，不会有拿了 6 个月以上的亏损股</li>
    <li>卖掉后股票又涨回来，不代表卖错：止损就像买保险，没出险不等于保费白交</li>
  </ul>
  <p style="margin:10px 0 4px;font-size:12.5px;color:var(--muted)">亏损越大，回本越难：</p><div class="math">{math}</div></div>
  <div class="card"><h3>💰 止盈：在上涨中卖</h3><ul class="lst">
    <li>涨 <b>20%–25%</b>，趁还在上涨时卖。三次 20% 复利就超过 70%</li>
    <li><b>例外</b>：突破后 1–3 周内就涨了 20% 的，至少拿满 <b>8 周</b>。这种往往是最强的票，可能翻倍；突破后 80% 的股票会在第 2–6 周回调，拿满 8 周正好穿过第一次回调</li>
    <li>已经接近 +20% 的票，绝不能让它跌回亏损</li>
    <li>涨 15% 以上就开始想清楚在哪里、按什么规则卖</li>
    <li>不要紧贴股价一路上移止损，会在正常回调里被扫掉</li>
    <li>买后 13 周还没动静，可能是选错了（前提是没先碰到止损）</li>
  </ul></div>
</div>
<div class="card flt"><h3>见顶信号：出现这些考虑卖出</h3><ul class="lst">{tops}</ul></div>

<h2 class="sec" id="m">四、判断大盘：派发日与跟进日</h2>
<div class="two">
  <div class="card"><h3>📉 派发日 → 找顶部</h3><ul class="lst">
    <li>指数跌超过 <b>0.2%</b>，且成交量比前一天大；或者放量却几乎不涨（滞涨）</li>
    <li>4–5 周里出现 <b>4–5 个</b>，大盘基本要转跌；一个指数反复出现就够，不用等所有指数</li>
    <li>见顶后第一次反弹失败的样子：第 3–5 天缩量上涨、涨幅很小、收复不到跌幅的一半，出现时应进一步卖出</li>
    <li>2000 年 3 月纳指：3 月 7 日放量收低、3 月 10 日冲高回落滞涨、3 月 14 日放量跌 4%……两周多出现五个派发日，确认顶部</li>
  </ul></div>
  <div class="card"><h3>📈 跟进日 → 确认底部</h3><ul class="lst">
    <li>先有反弹尝试：指数某天收高（盘中或前一天还在跌）</li>
    <li>从反弹<b>第 4 天</b>起，等一个主要指数<b>放量大涨</b>：成交量高于前一天、多数情况下高于平均。最有力的常在第 4–7 天（1998 年 10 月是第 5 天，+2.1%）</li>
    <li>要有“爆发、果断”的感觉，勉强涨 1.5% 不算</li>
    <li><b>没有跟进日，就从来没有新牛市</b>；但有了跟进日也可能失败，它只是“可以开始买优质突破股”的许可</li>
  </ul></div>
</div>
<p class="sec-note" style="margin-top:10px">利率、经济数据、看跌/看涨比、涨跌线都只能当辅助；美联储连续三次加息常对应熊市开端，但不该当作首要指标。</p>

<h2 class="sec" id="vs">五、O'Neil 和 Qullamaggie 对照</h2>
<div class="card tbl"><table class="pt"><thead><tr><th></th><th>O'Neil CAN SLIM</th><th>Qullamaggie（首页的做法）</th></tr></thead><tbody>{cmp_}</tbody></table>
<div class="same">{same}</div></div>
<p class="sec-note" style="margin-top:10px">注意 RS 的口径：书里的 RS 评级是 12 个月涨幅在全市场的百分位排名（1–99）；首页的 RS_SPY / RS_QQQ 是个股 ÷ 指数的比值走势，看的是最近 3 个月相对指数的方向。</p>

<h2 class="sec" id="mistakes">六、投资者最常犯的 21 个错误</h2>
<div class="card"><details class="m21"><summary>展开 21 条（第 13 章）</summary><ol>{m21}</ol></details></div>

<h2 class="sec" id="check">七、CAN SLIM 下单前自检</h2>
<div class="card pre" id="pre"><h3 style="margin:0 0 6px;font-size:15px">逐条打勾<button type="button" id="pre-reset">清空</button></h3>
  {pre}
  <div class="st n" id="pre-st"></div>
</div>

<footer>仅供学习，不构成投资建议。内容是对原书第 4 版的归纳，数字是作者对历史牛股的统计，不是保证；书中 IBD 评级为付费数据，本项目没有接入。</footer>
</main>
{JS}
</body>
</html>"""


if __name__ == "__main__":
    from datetime import datetime
    from pathlib import Path
    out = Path(__file__).parent / "reports" / "canslim.html"
    out.write_text(build(None, datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
    print(f"已写入 {out}")
