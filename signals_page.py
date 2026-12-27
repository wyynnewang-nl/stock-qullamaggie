"""看盘信号图鉴：reports/signals.html（主页面底部链接打开）。

每个信号一张用代码画的示意图（K 线 + 成交量 + 均量线 + 均线），配核心特征、最佳位置、成交量验证、怎么用、什么时候不算。
颜色和 TradingView 默认一致：绿 = 收盘高于开盘，红 = 收盘低于开盘。
"""
from __future__ import annotations

import html

from market_page import CSS as BASE_CSS

PINK, CYAN = "#e75ba1", "#1aa3b8"

# K 线：(开, 高, 低, 收)；vol：成交量；avg：均量线；hl：高亮的 K 线序号；
# ma：[(颜色, 名称, [每根K线的均线值])]；hline：[(价格, 文字)]；vline：成交量区的虚线 (值, 文字)
SIGNALS = [
    # ---------------- 底部 / 回踩买入信号 ----------------
    dict(id="probe", group="buy", name="红色十字长下影线", sub="放量探底测试", count="1 根",
         where="回调到粉色均线（较长周期均线）附近",
         feature="盘中砸穿均线、留下很长的下影线，收盘拉回开盘价附近，几乎收成十字星；成交量约为前一天的两倍",
         action="盘中一度向下砸穿了粉色均线，留下了一根很长的下影线，但收盘时被买盘硬生生拉回到开盘价附近（几乎收成十字星）。",
         volume="底部对应的红色成交量柱大幅高出黑色均量线（约两倍于前一天），说明在向下砸盘的过程中，有庞大资金在低位全盘接走了抛盘——这就是我们前面说的“算法盘中刺穿均线扫损，机构在底部张网接货”。",
         use="它只是“有人接货”的迹象，还不是买点。等第二天确认（例如下一张的放量阳线反包），止损放在这根下影线最低点下方再留缓冲。",
         fail="如果是缩量的长下影，或者第二天又跌破下影线最低点，说明没人真正在接，信号作废。同类形态：锤子线（实体在上端、下影线是实体 2 倍以上）。",
         candles=[(74, 75, 69, 70), (70, 71, 65, 66), (66, 67, 61, 62), (62, 63, 59.5, 60), (60, 61, 45, 59.3)],
         vol=[30, 34, 32, 36, 72], avg=35, hl=[4],
         ma=[(PINK, "粉色均线", [52, 52.5, 53, 53.5, 54]), (CYAN, "青色均线", [66, 65.5, 65, 64, 63])]),
    dict(id="engulf", group="buy", name="绿色大阳线", sub="放量阳线反包（看涨吞没）", count="2 根",
         where="紧接在探底十字星 / 长下影线之后，均线支撑处",
         feature="大阳线实体完全吞没前一天的整根 K 线，并站上上方均线；成交量比前一天更大",
         action="次日股价直接在粉色均线处获得支撑，随后一路高歌猛进，收出一根实体极长的绿色大阳线，把前一天十字星的整个实体和上影线完全吞没，并一举站稳在上方青色均线之上。",
         volume="底部对应的绿色成交量柱比前一天更高（量增价涨），确认了多头资金主动进攻的真实性。",
         use="这是“探底 + 反包”组合的确认信号。按铁律顺风时，可以在第二天突破这根大阳线高点时介入，止损放在大阳线最低点或前一天下影线低点下方。",
         fail="反包当天缩量、或者收盘只吞没实体没站上均线，力度不够。大盘逆风时，反包后再跌回去的情况很常见。",
         candles=[(74, 75, 69, 70), (70, 71, 65, 66), (66, 67, 61, 62), (62, 63, 59.5, 60), (60, 61, 45, 59.3), (59.5, 74, 55, 73.5)],
         vol=[30, 34, 32, 36, 72, 88], avg=38, hl=[4, 5],
         ma=[(PINK, "粉色均线", [52, 52.5, 53, 53.5, 54, 54.5]), (CYAN, "青色均线", [66, 65.5, 65, 64, 63, 62.5])]),
    dict(id="piercing", group="buy", name="刺透形态", sub="Piercing Line", count="2 根",
         where="回调踩到 20 日或 50 日均线时",
         feature="低开高走大绿线，收盘吃掉前一日红线 50% 以上",
         volume="第二天的绿柱最好高于前一天的红柱，说明低开之后有资金主动买回去。",
         use="比反包弱一级（没有完全吞没）。最好等第三天继续上涨确认，再按突破前一天高点介入。",
         fail="收盘没超过前一天红线实体的一半，只能算“插入线”，力度不够；在下跌趋势中途出现（没碰到均线支撑）也不可靠。",
         candles=[(78, 79, 74, 75), (75, 76, 71, 72), (71.5, 72, 63, 64), (61, 68.8, 60, 68.5)],
         vol=[35, 32, 45, 58], avg=38, hl=[2, 3],
         ma=[(CYAN, "20 日线", [62.5, 62.8, 63.1, 63.4])]),
    dict(id="morning", group="buy", name="早晨之星", sub="Morning Star", count="3 根",
         where="连续下跌后的支撑位附近",
         feature="大红线 + 缩量小十字星 + 放量大绿线",
         volume="中间的十字星一定要缩量（卖盘衰竭），第三根绿线要明显放量（买盘接力）。",
         use="第三根绿线收盘深入第一根红线实体一半以上更可靠。介入点是突破第三根绿线高点，止损在十字星最低点下方。",
         fail="第三根绿线缩量，或者十字星当天放巨量（可能是还有大量卖盘），都要打折扣。",
         candles=[(80, 81, 76, 77), (77, 78, 73, 74), (74, 74.5, 62, 63), (61, 62, 59, 60.5), (61.5, 73, 61, 72.5)],
         vol=[34, 36, 55, 18, 62], avg=36, hl=[2, 3, 4],
         ma=[(PINK, "50 日线", [58, 58.3, 58.6, 58.9, 59.2])]),
    # ---------------- 整理 / 突破前信号 ----------------
    dict(id="inside", group="setup", name="内包日（孕线）", sub="Inside Day", count="2 根",
         where="阶梯式平台横盘整理的末端",
         feature="第二天高低点完全被前一天包住，且成交量大幅萎缩",
         volume="成交量越小越好，说明多空都没人愿意动，“弹簧被压紧”。",
         use="Qullamaggie 式的低风险入场点：价格突破内包日的高点就买，止损放在内包日最低点下方。风险非常小。",
         fail="如果出现在下跌趋势中、或者内包日放量，就只是普通的犹豫，没有突破意义。",
         candles=[(64, 70, 63, 69), (69, 71, 65, 66), (66, 70, 64, 68), (67, 73, 66, 72.5), (70, 72, 68, 69.5)],
         vol=[40, 35, 38, 50, 16], avg=38, hl=[3, 4],
         ma=[(CYAN, "10 日线", [63, 64, 65, 66, 67])], hline=[(73, "内包母线高点")]),
    dict(id="pocket", group="setup", name="口袋支点", sub="Pocket Pivot", count="单日 + 对比",
         where="平台突破前的箱体中上部",
         feature="箱体内部收绿，成交量大于过去 10 天所有下跌日最大量",
         volume="把过去 10 个交易日里所有收跌那天的成交量找出来，今天的量要大于其中最大的一个。",
         use="说明机构在箱体内部提前建仓，是“突破之前的突破”。可以小仓位提前介入，止损在当天最低点下方；主页面美股市场页的“Pocket Pivot”一栏就是程序自动找的这个信号。",
         fail="出现在 50 日线下方、或者股价已经远离 10 日线（涨太多）时不算。",
         candles=[(70, 71, 65, 66), (66, 68, 62, 63), (63, 67, 61, 66), (66, 69, 64, 65), (65, 68, 63, 67), (66, 67, 62, 63), (63, 71.5, 62.5, 71)],
         vol=[30, 40, 25, 35, 28, 38, 55], avg=34, hl=[6],
         ma=[(CYAN, "10 日线", [65, 65, 65, 65.2, 65.3, 65.4, 65.6])], hline=[(72, "箱体上沿")], vline=(40, "下跌日最大量")),
    dict(id="vdu", group="setup", name="缩量回踩", sub="Volume Dry-Up", count="2–5 根",
         where="强势股上涨后回踩 10 / 20 日线",
         feature="小实体 K 线回落到均线，成交量萎缩到均量线的一半左右",
         volume="回踩时越缩量越好：没人愿意在这里卖，说明筹码稳定。",
         use="趋势中最常见的加仓 / 入场位置：缩量回踩到均线后，第一根重新放量上涨的 K 线就是信号，止损在均线下方。",
         fail="回踩时放量下跌（红柱高于均量线），是有人在出货，不是缩量回踩。",
         candles=[(60, 66, 59, 65), (65, 71, 64, 70), (70, 72, 67, 68), (68, 69, 66, 67), (67, 68, 65.5, 67.5)],
         vol=[50, 55, 30, 20, 14], avg=38, hl=[2, 3, 4],
         ma=[(CYAN, "10 日线", [58, 61, 63.5, 65.5, 66.5])]),
    dict(id="breakout", group="setup", name="放量突破", sub="Breakout Day", count="1 根",
         where="横盘 2–8 周、振幅越来越小的平台上沿",
         feature="大阳线收盘站上平台高点、收在当天高位，成交量至少是均量的 1.5–2 倍",
         volume="突破当天的量是关键：放量说明机构在真金白银地买，缩量突破很容易失败。",
         use="Qullamaggie 突破的标准买点：开盘区间高点被突破时介入（AI 时代建议等开盘 15 分钟后确认），止损当天最低点，不超过 1 个 ADR。",
         fail="收盘回落到平台内、留下长上影，就是假突破（见下面卖出信号）。",
         candles=[(66, 71, 65, 70), (70, 72, 67, 68), (68, 71.5, 66, 70), (70, 72, 68, 69), (69.5, 80, 69, 79.5)],
         vol=[30, 28, 25, 22, 70], avg=32, hl=[4],
         ma=[(CYAN, "10 日线", [64, 65, 66, 67, 68])], hline=[(72, "平台高点")]),
    dict(id="ep", group="setup", name="跳空缺口追击", sub="Episodic Pivot", count="1 根",
         where="财报大超预期、重大利好当天，最好之前没怎么涨过",
         feature="跳空高开 10% 以上，当天成交量是均量的 3 倍以上，收在当天中上部",
         volume="量越大越好，常见 5–10 倍：说明所有人都被迫重新给这家公司定价。",
         use="当天开盘区间高点被突破时介入，止损当天最低点。缺口下沿是之后的重要支撑。",
         fail="高开低走、收在当天下半部，或者缺口在几天内被回补，说明利好被卖掉了。",
         candles=[(50, 53, 48, 52), (52, 54, 50, 51), (51, 53, 49, 52.5), (66, 76, 65, 75)],
         vol=[20, 18, 22, 110], avg=22, hl=[3],
         ma=[(CYAN, "10 日线", [49, 49.5, 50, 51])]),
    # ---------------- 卖出 / 警示信号（补充）----------------
    dict(id="upthrust", group="sell", name="放量长上影", sub="射击之星 / 冲高回落", count="1 根",
         where="连续上涨之后的高位",
         feature="盘中大幅冲高，收盘回到开盘价附近或更低，上影线是实体的 2 倍以上，成交量放大",
         volume="放量冲高回落 = 高位有人在大量卖给追涨的人。",
         use="持仓时先卖一部分锁定利润，剩下的止损上移到这根 K 线的最低点下方。",
         fail="缩量的小上影只是正常的盘中波动，不用紧张。",
         candles=[(60, 66, 59, 65), (65, 72, 64, 71), (71, 78, 70, 77), (78, 88, 76.5, 77)],
         vol=[40, 45, 50, 85], avg=42, hl=[3],
         ma=[(CYAN, "10 日线", [58, 61, 64, 67])]),
    dict(id="bear-engulf", group="sell", name="看跌吞没", sub="Bearish Engulfing", count="2 根",
         where="上涨末端、或反弹到压力位",
         feature="大红线实体完全吞没前一天的绿线，放量",
         volume="红柱高于前一天的绿柱，说明卖方完全占了上风。",
         use="持仓减仓；没持仓的不要在这里买。收盘跌破 10 日线就按规则卖出剩余部分。",
         fail="出现在长期上涨中第一次回调、且缩量时，可能只是正常回踩。",
         candles=[(62, 68, 61, 67), (67, 73, 66, 72), (73, 76, 72.5, 75.5), (76.5, 77, 66, 67)],
         vol=[40, 42, 35, 80], avg=42, hl=[2, 3],
         ma=[(CYAN, "10 日线", [60, 63, 66, 68])]),
    dict(id="evening", group="sell", name="黄昏之星", sub="Evening Star", count="3 根",
         where="连续上涨后的高位",
         feature="大绿线 + 高位小星线 + 放量大红线，是早晨之星的反面",
         volume="第三根红线放量，最好收盘深入第一根绿线实体一半以上。",
         use="见顶警示：先卖 1/3–1/2，剩余仓位止损上移到成本价或星线低点下方。",
         fail="第三根红线缩量、没深入第一根绿线实体，力度有限。",
         candles=[(62, 68, 61, 67), (67, 78, 66.5, 77.5), (79, 81, 78, 79.5), (78.5, 79, 67, 68)],
         vol=[40, 55, 30, 70], avg=42, hl=[1, 2, 3],
         ma=[(CYAN, "10 日线", [60, 63, 66, 68.5])]),
    dict(id="churn", group="sell", name="放量滞涨", sub="Churning", count="1–2 根",
         where="大涨之后的高位",
         feature="成交量巨大，但 K 线实体很小、价格几乎没涨",
         volume="量很大、价不动：大量换手说明有人在高位把筹码倒给追涨的人。",
         use="减仓信号。之后如果出现放量下跌，就清掉剩余仓位。",
         fail="刚突破平台、第一次放量时的小幅震荡不算，要在已经大涨一段之后才算。",
         candles=[(60, 67, 59, 66), (66, 73, 65, 72), (72, 75, 70.5, 72.8), (72.5, 74.5, 70, 71)],
         vol=[40, 45, 95, 80], avg=45, hl=[2, 3],
         ma=[(CYAN, "10 日线", [58, 61, 64.5, 67])]),
    dict(id="ma-break", group="sell", name="收盘跌破均线", sub="10 / 20 日线止盈", count="1 根",
         where="持仓中，已经卖掉第一批之后",
         feature="日线收盘落到 10 日线（快票）或 20 日线下方，最好伴随放量",
         volume="放量跌破更确定；缩量刺破但收盘收回，就是洗盘（看收盘价防洗盘）。",
         use="Qullamaggie 的剩余仓位卖出规则：收盘跌破就在当天尾盘或第二天开盘卖出。",
         fail="盘中跌破、收盘又站回去的，不算。",
         candles=[(72, 74, 70, 73), (73, 74, 69, 70), (70, 71, 67, 68), (68, 68.5, 62, 62.5)],
         vol=[30, 35, 40, 65], avg=38, hl=[3],
         ma=[(CYAN, "10 日线", [69.5, 70, 70.3, 70.2])]),
    dict(id="failed", group="sell", name="假突破", sub="Failed Breakout", count="2 根",
         where="平台突破后 1–3 天内",
         feature="突破平台高点后，很快收盘跌回平台里面，经常伴随放量",
         volume="跌回平台那天放量，说明突破时追进去的人在被迫止损。",
         use="立刻止损离场，不要等“它会再上去”。这正是 AI 洗盘最常见的套路，所以要等开盘 15 分钟确认、看收盘价。",
         fail="只是回踩到平台高点附近、收盘仍守在上方，是正常的回测，不是假突破。",
         candles=[(66, 71, 65, 70), (70, 72, 67, 69), (69, 74.5, 68.5, 74), (73.5, 74, 66, 67)],
         vol=[28, 25, 45, 70], avg=32, hl=[2, 3],
         ma=[(CYAN, "10 日线", [65, 66, 67, 68])], hline=[(72, "平台高点")]),
    dict(id="distribution", group="sell", name="派发日", sub="Distribution Day（看指数）", count="多日累计",
         where="标普 500 / 纳指指数图上",
         feature="指数下跌 0.2% 以上，且成交量高于前一天；25 个交易日内累计 4–5 个派发日",
         volume="指数放量下跌 = 机构在整体卖出。单独一天不说明问题，要数累计次数。",
         use="25 天内出现 4–5 个派发日，说明大盘上涨可能到头，减少新开仓、收紧止损，配合首页铁律一起看。",
         fail="成交量比前一天低的下跌日不算派发日；派发日过了 25 个交易日就不再计数。",
         candles=[(70, 72, 69, 71.5), (71.5, 72, 69, 69.5), (69.5, 71, 69, 70.5), (70.5, 71, 67.5, 68)],
         vol=[50, 70, 45, 75], avg=55, hl=[1, 3],
         ma=[(CYAN, "20 日线", [69, 69.3, 69.5, 69.7])]),
]

GROUPS = [
    ("buy", "一、底部 / 回踩买入信号", "出现在均线支撑或下跌末端，说明有资金在低位接货。都要等确认，不是看到就买。"),
    ("setup", "二、整理与突破信号", "Qullamaggie 突破体系的核心：先缩量收紧，再放量突破。"),
    ("sell", "三、卖出 / 警示信号（补充）", "买入只是一半，知道什么时候走同样重要。持仓中看到这些，按规则减仓或离场。"),
]
GROUP_TAG = {"buy": ("买入", "y"), "setup": ("入场", "y"), "sell": ("警示", "n")}


def candle_svg(s: dict) -> str:
    W, PH, VH, GAP, PAD = 240, 118, 42, 10, 6
    cs = s["candles"]
    n = len(cs)
    slot = (W - 2 * PAD) / n
    bw = slot * 0.5
    vals = [v for c in cs for v in (c[1], c[2])] + [v for _, _, line in s.get("ma", []) for v in line] + \
           [h for h, _ in s.get("hline", [])] + list((s.get("zone") or (None, None, ""))[:2] if s.get("zone") else [])
    pmin, pmax = min(vals) - 3, max(vals) + 3
    y = lambda p: PAD + (pmax - p) / (pmax - pmin) * (PH - 2 * PAD)  # noqa: E731
    vmax = max(s["vol"] + [s["avg"], (s.get("vline") or (0,))[0]]) * 1.12
    vy = lambda v: PH + GAP + VH - v / vmax * VH  # noqa: E731
    cx = lambda i: PAD + slot * (i + 0.5)  # noqa: E731
    out = []
    hl = s.get("hl", [])
    if hl:
        x0, x1 = cx(min(hl)) - slot * 0.48, cx(max(hl)) + slot * 0.48
        out.append(f'<rect x="{x0:.1f}" y="0" width="{x1 - x0:.1f}" height="{PH + GAP + VH}" rx="6" class="hlb"/>')
    if s.get("zone"):
        zl, zh, zlabel = s["zone"]
        out.append(f'<rect x="{PAD}" y="{y(zh):.1f}" width="{W - 2 * PAD}" height="{y(zl) - y(zh):.1f}" class="zone"/>'
                   f'<text x="{PAD + 3}" y="{y(zh) + 10:.1f}" class="lbl">{html.escape(zlabel)}</text>')
    for price, label in s.get("hline", []):
        out.append(f'<line x1="{PAD}" x2="{W - PAD}" y1="{y(price):.1f}" y2="{y(price):.1f}" class="hl-line"/>'
                   f'<text x="{PAD + 2}" y="{y(price) - 3:.1f}" class="lbl">{html.escape(label)}</text>')
    for color, label, line in s.get("ma", []):
        pts = " ".join(f"{cx(i):.1f},{y(v):.1f}" for i, v in enumerate(line))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round"/>')
    for i, (o, h, l, c) in enumerate(cs):
        up = c >= o
        col = "var(--up)" if up else "var(--down)"
        op = "1" if (not hl or i in hl) else ".42"
        top, bot = y(max(o, c)), y(min(o, c))
        out.append(f'<g opacity="{op}"><line x1="{cx(i):.1f}" x2="{cx(i):.1f}" y1="{y(h):.1f}" y2="{y(l):.1f}" stroke="{col}" stroke-width="1.6"/>'
                   f'<rect x="{cx(i) - bw / 2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(bot - top, 1.8):.1f}" fill="{col}" rx="1"/></g>')
        vt = vy(s["vol"][i])
        out.append(f'<rect x="{cx(i) - bw / 2:.1f}" y="{vt:.1f}" width="{bw:.1f}" height="{PH + GAP + VH - vt:.1f}" fill="{col}" opacity="{".85" if op == "1" else ".35"}"/>')
    out.append(f'<line x1="{PAD}" x2="{W - PAD}" y1="{vy(s["avg"]):.1f}" y2="{vy(s["avg"]):.1f}" class="avg-line"/>')
    if s.get("vline"):
        v, label = s["vline"]
        out.append(f'<line x1="{PAD}" x2="{W - PAD}" y1="{vy(v):.1f}" y2="{vy(v):.1f}" class="hl-line"/>'
                   f'<text x="{W - PAD - 2}" y="{vy(v) - 3:.1f}" class="lbl" text-anchor="end">{html.escape(label)}</text>')
    out.append(f'<line x1="0" x2="{W}" y1="{PH + GAP / 2}" y2="{PH + GAP / 2}" class="sep"/>')
    legend = " · ".join(f'<span style="color:{c}">━</span> {html.escape(lb)}' for c, lb, _ in s.get("ma", []))
    svg = (f'<svg viewBox="0 0 {W} {PH + GAP + VH}" class="sig-svg" role="img" aria-label="{html.escape(s["name"])} 示意图">'
           + "".join(out) + "</svg>")
    return svg + f'<div class="legend">{legend}{" · " if legend else ""}<span class="avg-key">┄</span> 均量线</div>'


CSS = BASE_CSS + """
.intro-card { margin-top: 20px; font-size: 13.5px; }
.intro-card ul { margin: 6px 0 0; padding-left: 18px; } .intro-card li { margin: 3px 0; }
.sum { margin-top: 16px; }
.sum table td, .sum table th { white-space: normal; }
.sum td:nth-child(3), .sum td:nth-child(4) { text-align: left; }
.sum th:nth-child(3), .sum th:nth-child(4) { text-align: left; }
.sum a { color: var(--ink); font-weight: 650; text-decoration: none; } .sum a:hover { color: var(--accent); }
.dir { display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 6px; }
.dir.y { background: var(--up-bg); color: var(--up); } .dir.n { background: var(--down-bg); color: var(--down); }
.grp { margin-top: 32px; }
.grp > h2 { font-size: 19px; margin: 0 0 4px; }
.grp > p { margin: 0 0 12px; color: var(--muted); font-size: 13.5px; }
.sigs { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }
.sig { display: grid; grid-template-columns: 240px 1fr; gap: 16px; align-items: start; scroll-margin-top: 16px; }
.sig-svg { width: 240px; height: auto; display: block; background: var(--bg); border-radius: 10px; }
.sig-svg .hlb { fill: var(--amber-bg); opacity: .7; }
.sig-svg .hl-line { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 4 3; }
.sig-svg .avg-line { stroke: var(--ink); stroke-width: 1.2; stroke-dasharray: 3 3; opacity: .8; }
.sig-svg .sep { stroke: var(--line); stroke-width: 1; }
.sig-svg .lbl { font-size: 9px; fill: var(--muted); }
.sig-svg .zone { fill: var(--down-bg); opacity: .9; }
.legend { font-size: 11px; color: var(--muted); margin-top: 4px; }
.avg-key { color: var(--ink); }
.sig h3 { margin: 0; font-size: 16px; }
.sig .en { color: var(--muted); font-size: 12.5px; margin-left: 4px; }
.sig .meta { margin: 4px 0 8px; font-size: 12px; color: var(--muted); }
.sig dl { margin: 0; font-size: 13px; line-height: 1.6; }
.sig dt { font-weight: 700; font-size: 12px; margin-top: 6px; }
.sig dt.v { color: var(--accent); } .sig dt.u { color: var(--up); } .sig dt.f { color: var(--down); }
.sig dd { margin: 0; }
@media (max-width: 1100px) { .sigs { grid-template-columns: 1fr; } }
@media (max-width: 720px) { .sum tr { grid-template-columns: 1fr 1fr; } .sum td.wide { order: 3; } }
@media (max-width: 560px) { .sig { grid-template-columns: 1fr; } .sig-svg { width: 100%; max-width: 360px; } }
"""


def _card(s: dict) -> str:
    tag, cls = GROUP_TAG[s["group"]]
    dl = f'<dt>核心特征</dt><dd>{html.escape(s["feature"])}</dd>'
    if s.get("action"):
        dl += f'<dt>动作解析</dt><dd>{html.escape(s["action"])}</dd>'
    dl += f'<dt class="v">成交量验证</dt><dd>{html.escape(s["volume"])}</dd>'
    dl += f'<dt class="u">怎么用</dt><dd>{html.escape(s["use"])}</dd>'
    dl += f'<dt class="f">什么时候不算</dt><dd>{html.escape(s["fail"])}</dd>'
    return (f'<article class="card sig" id="{s["id"]}"><div>{candle_svg(s)}</div><div>'
            f'<h3>{html.escape(s["name"])}<span class="en">{html.escape(s["sub"])}</span></h3>'
            f'<div class="meta"><span class="dir {cls}">{tag}</span> · {html.escape(s["count"])} · 最佳位置：{html.escape(s["where"])}</div>'
            f'<dl>{dl}</dl></div></article>')


def build(generated: str) -> str:
    rows = "".join(
        f'<tr><td class="name"><a href="#{s["id"]}">{html.escape(s["name"])}</a><span class="sub">{html.escape(s["sub"])}</span></td>'
        f'<td data-l="K 线数量">{html.escape(s["count"])}</td><td class="wide" data-l="核心特征">{html.escape(s["feature"])}</td>'
        f'<td class="wide" data-l="最佳出现位置">{html.escape(s["where"])}</td>'
        f'<td data-l="方向"><span class="dir {GROUP_TAG[s["group"]][1]}">{GROUP_TAG[s["group"]][0]}</span></td></tr>' for s in SIGNALS)
    groups = "".join(
        f'<section class="grp"><h2>{html.escape(t)}</h2><p>{html.escape(d)}</p><div class="sigs">'
        + "".join(_card(s) for s in SIGNALS if s["group"] == g) + "</div></section>" for g, t, d in GROUPS)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>看盘信号</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>看盘信号</h1>
    <p>常用 K 线 + 成交量信号图鉴 · {len(SIGNALS)} 个 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<div class="card intro-card">
  <b>怎么看这些示意图</b>
  <ul>
    <li>颜色和 TradingView 默认一致：<b style="color:var(--up)">绿色</b> = 收盘高于开盘，<b style="color:var(--down)">红色</b> = 收盘低于开盘。浅黄色底 = 信号所在的 K 线。</li>
    <li>下方是成交量柱，黑色虚线是均量线。<span style="color:{PINK}">粉色</span> / <span style="color:{CYAN}">青色</span>是均线，对应你 TradingView 图上的均线（粉色画的是周期较长的那条）。</li>
    <li>单根 K 线信号要同时看三样：<b>位置</b>（是不是在均线支撑或平台上沿）、<b>成交量</b>（有没有放量 / 缩量配合）、<b>大盘</b>（首页铁律是顺风还是逆风）。三者一致才可靠。</li>
  </ul>
</div>

<div class="card tbl sum"><table><thead><tr>
  <th>形态名称</th><th>K 线数量</th><th>核心特征</th><th>最佳出现位置</th><th>方向</th>
</tr></thead><tbody>{rows}</tbody></table></div>

{groups}

<footer>仅供学习，不构成投资建议。示意图是为了说明形态画的，真实走势不会这么标准。</footer>
</main>
</body>
</html>"""
