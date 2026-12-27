"""
林奇晴雨表各时期的“操作建议”：每个时期 4 类股票，配置逻辑 + 历史案例 / 现实方向，
能用数据核对的类别，自动从林奇名单 / 稳健底仓里找出现在符合的股票。

时期 key："tr" = 调整 / 过渡期，1–4 = 林奇晴雨表四个阶段。
"""
from __future__ import annotations

# 稳健底仓（longterm.CORE）里按类别分
CORE_CONSUMER = ["KO", "PG", "COST"]
CORE_HEALTH = ["JNJ"]
CORE_DIVIDEND_FIN = ["JPM", "KO", "PG", "JNJ"]
CORE_STALWART = ["MSFT", "AAPL", "GOOGL", "V", "COST", "KO", "PG", "JNJ"]

STRATEGIES = {
    "tr": dict(
        title="市场调整期的 4 大“高仓位”避风港",
        intro="大盘回调但还没到泥沙俱下：仓位往抗跌、有股息托底的公司集中，同时盯住被错杀的真成长股。",
        alloc="参考仓位框架（示例，按自己的风险承受能力调整，不是林奇原话）：避风港 1–3 类合计 50–70%；被错杀的真成长股 10–20%，分 3 批买；"
              "现金 20–30%，留给进入 ① 熊市恐慌期后大举捡便宜。",
        rows=[
            dict(cat="稳定增长型消费股（Stalwarts）",
                 logic_t="抗衰退“压舱石”",
                 logic="无论股市怎么跌，人们每天还是要喝饮料、吃零食、用日用品、去平价超市买菜，业绩不受宏观波动影响，下跌幅度远小于大盘。",
                 case="历史重仓：可口可乐（KO）、宝洁（PG）、沃尔玛（WMT）。",
                 dir="具备强大品牌定价权、现金流极其稳定的日常必需消费品及折扣零售龙头。",
                 match="core_consumer",
                 buy="等股息率高于它自己过去几年的平均、或市盈率回到历史均值以下时，分 2–3 批买；已经涨到 52 周新高的不追。",
                 exit="涨了 30–50%（林奇对稳定增长型的规则），或晴雨表转入 ② 牛市初期时，卖出一部分换成快速增长股。",
                 trap="营收连续两年不增长、只靠涨价撑利润（销量在掉）的品牌；借钱回购、负债快速上升的公司。",
                 cands="consumer"),
            dict(cat="刚需医疗与制药股",
                 logic_t="人口与刚需驱动",
                 logic="治病吃药不能等大盘涨了再买，医疗需求具有极强的刚性，且大型药企通常拥有高毛利和稳定分红。",
                 case="历史重仓：默沙东（MRK）、辉瑞（PFE）、礼来（LLY）。",
                 dir="拥有专利壁垒、现金流充沛的成熟制药巨头及刚需医疗耗材公司。",
                 match="health",
                 buy="优先选畅销产品多、研发管线丰富、不依赖单一药物的公司，分批买入。",
                 exit="估值回到 PEG > 2，或晴雨表转入 ② 牛市初期时减仓，换回成长股。",
                 trap="专利悬崖：核心药物 2–3 年内专利到期、又没有接班产品的；单一产品占营收一半以上的小药企，不算避风港。",
                 cands="health"),
            dict(cat="高股息公用事业与区域金融股",
                 logic_t="以股息当“安全垫”",
                 logic="股价下跌时，股息率反而被动升高；只要公司盈利稳定、分红有保障，高股息会吸引长线资金托底。",
                 case="历史重仓：区域性商业银行、储贷机构、电力与燃气公用事业公司。",
                 dir="资产负债表干净、低市盈率、高分红覆盖率的公用事业及稳健型金融股。",
                 match="dividend",
                 buy="股息率 3–6%、派息率（分红 ÷ 利润）公用事业 < 80%、银行 < 60%，而且多年没有削减过分红。",
                 exit="利率明显上行时公用事业会承压（债券收益率变得更有吸引力）；股价涨到股息率低于自身历史均值时，换到别的品种。",
                 trap="股息率 > 8% 往往是“股息陷阱”：股价暴跌把股息率推高，接下来很可能削减分红。区域银行还要看商业地产贷款占比和存款是否在流失。",
                 cands="income"),
            dict(cat="被大盘错杀的“真成长股”（逆向捡便宜）",
                 logic_t="趁泥沙俱下打折买入",
                 logic="大盘逼近 200 日线时，机构为了应付赎回往往会无差别抛售中小盘好股票，导致其 PEG 跌破 1。"
                       "林奇会卖掉抗跌蓝筹，逆向吸纳这些基本面毫无损伤的成长股。",
                 case="操作铁律：必须满足“营收与利润增速未减速 + 账面净现金充足（无债务危机）”，否则绝不抄底。",
                 dir="程序自动核对：PEG < 1、最近一季营收增速不低于 3 年平均的 80%、最近一季 EPS 增长、每股现金 > 每股负债、股价已回调。",
                 match="crushed",
                 buy="铁律逆风时不追突破，只分 3 批低吸：例如跌到 200 日线附近买第一批，再跌约 10% 买第二批，恐慌加剧（VIX > 30）时买第三批；每只合计不超过总资金的 5%。",
                 exit="买入理由消失就卖：下一季财报营收增速明显放缓，或者开始借钱。不要因为股价继续跌就慌着卖。",
                 trap="只是“便宜”、但增速已经在掉的公司（PEG 低是因为市场预期它会变差）；亏损、靠融资活着的小盘股。",
                 cands="crushed"),
        ]),
    1: dict(
        title="熊市恐慌期的 4 张“捡便宜”清单",
        intro="好公司和烂公司一起被抛售，是林奇眼里一生难得几次的打折季。分 3–4 批买，每批之间留出时间和价格空间。",
        rows=[
            dict(cat="被错杀的快速增长股（Fast Growers）",
                 logic_t="最大的收益来自这里",
                 logic="基本面没变、只是跟着大盘被砍的成长股，PEG 会跌到 1 以下甚至 0.5。林奇说股灾是买入机会而不是灾难：只要公司本身没出问题，下跌只是打折。",
                 case="1987 年股灾：林奇管理的麦哲伦基金一周内大跌，他事后反复强调，崩盘时应该买进被错杀的好公司，而不是跟着卖。",
                 dir="名单里营收增速没放缓、手握净现金、PEG < 1 的快速增长型公司。",
                 match="crushed"),
            dict(cat="平时嫌贵的行业龙头（稳定增长型打折）",
                 logic_t="难得的好价格",
                 logic="可口可乐这类公司平时市盈率常年 20 倍以上，很少便宜。熊市把它们打到合理甚至低估的价位，是建长期底仓的窗口。",
                 case="林奇书中稳定增长型的典型：可口可乐、宝洁、百时美施贵宝这类大而稳的公司，涨 30–50% 就可以换到另一只打折的同类股。",
                 dir="稳健底仓名单里跌破 200 日线的龙头；高增长但平时 PE ≥30 的好公司。",
                 match="high_pe_growth"),
            dict(cat="困境反转股（Turnarounds）",
                 logic_t="活下来就是几倍",
                 logic="熊市会把陷入困境但有救的公司打到极低。一旦危机解除，回报往往最大；前提是现金和融资能撑过最坏的时候。",
                 case="克莱斯勒：1980 年代初濒临破产，靠政府贷款担保活下来，林奇在 1982 年前后重仓，是他最成功的投资之一。",
                 dir="问题可以修复（不是整个行业在消亡）、现金够撑 2 年以上的公司。仓位要小，程序无法自动判断，需要自己研究。",
                 match=None),
            dict(cat="资产隐蔽股（Asset Plays）",
                 logic_t="股价低于家底",
                 logic="恐慌时市场只看情绪不看资产：股价可能跌到低于公司手里的现金、土地、品牌或子公司股权的价值。",
                 case="林奇书中的资产型公司：手握大量土地、现金、专利或其他公司股权，但股价远低于这些资产价值。",
                 dir="市值接近甚至低于净现金或账面价值、几乎没有负债的公司。程序无法自动判断，需要自己翻资产负债表。",
                 match=None),
        ]),
    2: dict(
        title="牛市初期的 4 个进攻方向",
        intro="经济数据刚见底、机构资金回流，市盈率普遍还低。这是业绩和估值一起涨的窗口，铁律转为顺风后，可以用突破 / EP 买点积极介入。",
        rows=[
            dict(cat="周期反转股（Cyclicals）",
                 logic_t="PE 高时买，PE 低时卖",
                 logic="经济见底时周期股利润最差，市盈率看起来很高甚至亏损，这恰恰是买点；等利润创新高、市盈率变低时，往往已经接近顶部。",
                 case="1982 年美国经济复苏前后，林奇大量买入福特、沃尔沃等汽车股，随复苏大涨。",
                 dir="汽车、航空、化工、钢铁、半导体设备等行业里，库存消化完、订单开始回升的龙头。",
                 match="cyclical"),
            dict(cat="中小市值快速增长股",
                 logic_t="十倍股的诞生地",
                 logic="利润年增 20–50% 的小公司，在牛市初期同时享受业绩增长和估值修复（市盈率从低位回升），涨幅最大。",
                 case="林奇书中的快速增长股：Taco Bell、La Quinta 汽车旅馆、Dunkin' Donuts 等，在复制扩张期涨了很多倍。",
                 dir="名单里市值 < 100 亿美元、利润年增 20% 以上的快速增长型公司。",
                 match="fast_small"),
            dict(cat="利率敏感的金融股",
                 logic_t="降息 + 信贷回暖先受益",
                 logic="复苏初期通常伴随降息和贷款需求回升，银行、储贷、房贷和券商最先受益；林奇偏爱低市盈率、经营保守的储贷机构。",
                 case="房利美（Fannie Mae）是林奇 1980 年代最大的赢家之一；他也长期偏爱区域性储贷机构。",
                 dir="资产质量好、市盈率低、分红稳定的区域银行、保险、券商。",
                 match="financial"),
            dict(cat="熊市里买入的困境反转股",
                 logic_t="兑现最大涨幅",
                 logic="熊市里活下来的反转股，在复苏期营收回升、利润转正，股价涨幅通常最猛。这时要确认营收真的在回升，而不是只靠省成本。",
                 case="克莱斯勒在 1982 年之后随着车市复苏和新车型成功，股价涨了很多倍。",
                 dir="熊市里买入、现在营收和订单已经回升的公司：继续持有；营收仍下滑的，及时止损。",
                 match=None),
        ]),
    3: dict(
        title="牛市中后期的 4 条换股纪律",
        intro="业绩持续兑现、情绪乐观。不再大举新买，重点是卖掉涨透的、换成还没涨的，让组合一直保持“合理估值”。",
        rows=[
            dict(cat="稳定增长型：涨 30–50% 就换",
                 logic_t="在同类股之间轮动",
                 logic="林奇对稳定增长型的规则：这类公司不会翻十倍，涨了 30–50% 就获利了结，换到基本面同样好、还没涨的同类公司，反复轮动。",
                 case="林奇在书中描述过在多只稳定增长股之间轮换，每次赚一段，累积起来收益可观。",
                 dir="稳健底仓 / 名单里涨幅大、市盈率明显高于自身历史水平的稳定增长股。",
                 match="stalwart"),
            dict(cat="快速增长型：故事没变就拿着",
                 logic_t="别拔鲜花浇杂草",
                 logic="林奇最反对的就是卖掉涨得好的、留下跌的。快速增长股只要扩张还在继续、增速没放缓，就继续持有；卖出信号是增速放缓、扩张饱和、PEG > 1.5–2。",
                 case="林奇持有 Taco Bell、La Quinta 等公司多年，直到它们的扩张故事讲完。",
                 dir="名单里 PEG ≤ 1 且营收增速没放缓的公司：继续持有或加仓。",
                 match="peg_low"),
            dict(cat="PEG > 1.5 的老股票：卖掉换股",
                 logic_t="估值透支就离场",
                 logic="当市盈率远高于增速（PEG > 1.5），未来几年的增长已经被价格提前买走了。卖掉，把钱换到还没涨透、估值更合理的滞涨优质股上。",
                 case="林奇的卖出原则：股价超过合理价值、或买入理由（“故事”）变了，就卖。",
                 dir="名单里 PEG > 1.5 的公司，是换股的“卖出”候选；PEG ≤ 1 的是“买入”候选。",
                 match="peg_high"),
            dict(cat="周期股：利润最好时离场",
                 logic_t="低 PE 是陷阱",
                 logic="周期股利润创新高、市盈率看起来最便宜的时候，往往就是周期顶部。林奇提醒这时候要卖，而不是被低市盈率吸引去买。",
                 case="林奇多次提醒：汽车、钢铁等周期股在景气高点的低市盈率，是最常见的价值陷阱。",
                 dir="名单里“周期型”标签的公司，利润已经创新高的逐步减仓。",
                 match="cyclical"),
        ]),
    4: dict(
        title="牛市狂热期的 4 步防守",
        intro="林奇的“鸡尾酒会理论”：连不炒股的人都在给你推荐股票时，市场离顶部不远了。找不到合理估值的股票，就该收缩。",
        rows=[
            dict(cat="分批兑现高估值成长股",
                 logic_t="PEG > 2 就是在赌",
                 logic="估值泡沫化时，增长再快也撑不住价格。PEG 超过 2、人人都在讨论的股票，分批卖出锁定利润。",
                 case="林奇“鸡尾酒会四阶段”的最后一段：派对上的人都来给你推荐股票，而且你还真想去买。",
                 dir="名单里 PEG > 2 的公司，优先分批兑现。",
                 match="peg_bubble"),
            dict(cat="转向高股息蓝筹 / 缓慢增长型",
                 logic_t="股息托底",
                 logic="增长慢但分红稳的公司，在泡沫破裂时跌得少，还有股息收入。林奇把这类叫“缓慢增长型”，主要用来防守和收息。",
                 case="林奇书中的缓慢增长型：公用事业、大型成熟公司，买它们是为了股息。",
                 dir="股息率 ≥ 3%、分红覆盖率高、负债低的公用事业、必需消费和稳健金融龙头。",
                 match="dividend3"),
            dict(cat="保留部分现金等待",
                 logic_t="现金就是期权",
                 logic="找不到合理估值的股票时，不必硬买。现金在下一次调整或熊市恐慌时，就是捡便宜的弹药。",
                 case="林奇对个人投资者的建议：找不到你觉得有吸引力的公司，就把钱放在银行，直到找到为止。",
                 dir="把卖出所得放进高息货币基金或短期国债，等晴雨表回到调整期或 ① 熊市恐慌期再分批投入。",
                 match=None),
            dict(cat="只买“无聊”的低估公司",
                 logic_t="被冷落的地方才有便宜货",
                 logic="狂热期资金都在追热门题材，被冷落的无聊行业反而还在合理价位。林奇最喜欢名字普通、业务无聊、华尔街不关注的公司。",
                 case="林奇“完美股票”的特征第一条：名字听起来很无聊；业务也无聊，甚至让人倒胃口。",
                 dir="市盈率低于大盘、增长稳定、分析师覆盖少的细分行业龙头（垃圾处理、殡葬、工业耗材之类）。名单里市盈率 ≤ 20 的可以先看。",
                 match="low_pe"),
        ]),
}


def matches(key: str | None, rows: list[dict], pool: dict) -> tuple[list[str], list[str]]:
    """返回 (林奇名单里符合的, 稳健底仓里符合的)。"""
    if not key:
        return [], []
    below50 = set(pool.get("below50") or [])

    def not_decel(r):
        rc, sq = r.get("rev_cagr"), r.get("sales_q")
        return rc is not None and sq is not None and sq >= 0.8 * rc

    def cyc(r):
        return r.get("typ") == "周期型"

    def net_cash(r):
        c, b, de = r.get("cash_ps"), r.get("book_ps"), r.get("debt_eq")
        return c is not None and b is not None and de is not None and c > de * b

    if key == "core_consumer":
        return [], CORE_CONSUMER
    if key == "health":
        sel = [r["symbol"] for r in rows if r.get("sector") == "医疗保健"]
        return sel[:6], CORE_HEALTH
    if key in ("dividend", "dividend3"):
        th = 0.03 if key == "dividend3" else 0.02
        sel = sorted([r for r in rows if (r.get("div") or 0) >= th], key=lambda r: -(r.get("div") or 0))
        return [r["symbol"] for r in sel][:6], CORE_DIVIDEND_FIN
    if key == "low_pe":
        sel = sorted([r for r in rows if r.get("pe") and r["pe"] <= 20 and not cyc(r)], key=lambda r: r["pe"])
        return [r["symbol"] for r in sel][:6], []
    if key == "financial":
        return [r["symbol"] for r in rows if r.get("sector") == "金融"][:6], ["JPM", "BRK-B", "V"]
    if key == "crushed":
        sel = [r for r in rows if r.get("peg") and r["peg"] < 1 and not_decel(r) and (r.get("eps_q") or 0) > 0 and not cyc(r)
               and net_cash(r) and (r["symbol"] in below50 or (r.get("off_high") or 0) <= -0.15)]
        return [r["symbol"] for r in sorted(sel, key=lambda r: r["peg"])][:6], []
    if key == "high_pe_growth":
        sel = sorted([r for r in rows if (r.get("pe") or 0) >= 30], key=lambda r: -(r.get("ni_cagr") or 0))
        return [r["symbol"] for r in sel][:6], ["MSFT", "COST", "V"]
    if key == "fast_small":
        sel = [r for r in rows if (r.get("mcap") or 0) < 10e9 and r.get("typ") in ("快速增长型", "超高速")]
        return [r["symbol"] for r in sel][:6], []
    if key == "cyclical":
        return [r["symbol"] for r in rows if r.get("typ") == "周期型"][:6], []
    if key == "stalwart":
        return [r["symbol"] for r in rows if r.get("typ") == "稳定增长型"][:6], CORE_STALWART[:4]
    if key == "peg_low":
        sel = sorted([r for r in rows if r.get("peg") and r["peg"] <= 1.0 and not_decel(r) and not cyc(r)], key=lambda r: r["peg"])
        return [r["symbol"] for r in sel][:6], []
    if key == "peg_high":
        sel = sorted([r for r in rows if r.get("peg") and r["peg"] > 1.5], key=lambda r: -r["peg"])
        return [r["symbol"] for r in sel][:6], []
    if key == "peg_bubble":
        sel = sorted([r for r in rows if r.get("peg") and r["peg"] > 2.0], key=lambda r: -r["peg"])
        return [r["symbol"] for r in sel][:6], []
    return [], []
