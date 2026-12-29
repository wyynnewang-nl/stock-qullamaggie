"""达瓦斯箱体 + 真假箱体 + 威科夫 Spring 图解：reports/boxes.html（主页面底部链接打开）。

两张示意图由程序画（SVG），文字是网页文字，不会糊、不会乱码；深色 / 浅色模式都能看。
原图（Google AI 生成，文字有乱码）存在 notes/google-ai/。K 线是按形态手工设定的示意数据，不是真实股票。
"""
from __future__ import annotations

import html

import numpy as np

from market_page import CSS as BASE_CSS

CSS = BASE_CSS + """
main { max-width: 1080px; }
section.blk { margin-top: 30px; }
section.blk > h2 { font-size: 20px; margin: 0 0 4px; }
section.blk > .lead { margin: 0 0 12px; color: var(--muted); font-size: 13.5px; }
.chart-card { padding: 12px; }
.chart-wrap { overflow-x: auto; }
.chart { display: block; width: 100%; min-width: 700px; height: auto; }
.chart .grid { stroke: var(--line); stroke-width: 1; }
.chart .sep { stroke: var(--line); stroke-width: 1; }
.chart .axis { font-size: 11px; fill: var(--muted); }
.chart .box { fill: var(--accent); fill-opacity: .07; stroke: var(--accent); stroke-opacity: .55; stroke-width: 1.2; }
.chart .boxlbl { font-size: 13px; font-weight: 700; fill: var(--ink); }
.chart .boxsub { font-size: 11px; fill: var(--muted); }
.chart .edge { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 5 4; }
.chart .edgelbl { font-size: 11.5px; fill: var(--muted); }
.chart .stopl { stroke: var(--down); stroke-width: 1.3; stroke-dasharray: 5 4; }
.chart .hl { fill: var(--amber); fill-opacity: .13; stroke: var(--amber); stroke-opacity: .6; stroke-dasharray: 4 3; }
.chart .lead-line { stroke-width: 1.2; fill: none; }
.chart .nb { stroke-width: 1.2; }
.chart .nt { font-size: 12.5px; font-weight: 700; }
.chart .ns { font-size: 11.5px; fill: var(--ink); }
.chart .k-buy .nb { fill: var(--up-bg); stroke: var(--up); } .chart .k-buy .nt { fill: var(--up); } .chart .k-buy .lead-line { stroke: var(--up); }
.chart .k-sell .nb { fill: var(--down-bg); stroke: var(--down); } .chart .k-sell .nt { fill: var(--down); } .chart .k-sell .lead-line { stroke: var(--down); }
.chart .k-info .nb { fill: var(--card); stroke: var(--muted); } .chart .k-info .nt { fill: var(--ink); } .chart .k-info .lead-line { stroke: var(--muted); }
.chart .k-warn .nb { fill: var(--amber-bg); stroke: var(--amber); } .chart .k-warn .nt { fill: var(--amber); } .chart .k-warn .lead-line { stroke: var(--amber); }
.chart .lg { font-size: 11.5px; }
.chart .box.bad { fill: var(--down); fill-opacity: .05; stroke: var(--down); stroke-opacity: .45; }
.chart .upl, .chart .dnl { fill: none; stroke-width: 1.6; stroke-dasharray: 6 4; }
.chart .upl { stroke: var(--up); } .chart .dnl { stroke: var(--down); }
.gr { display: inline-block; padding: 1px 7px; border-radius: 4px; font-size: 12px; font-weight: 700; background: var(--accent); color: #fff; white-space: nowrap; }
table.tf td.t { color: var(--up); } table.tf td.f { color: var(--down); }
.kou { border-left: 5px solid var(--amber); margin-top: 14px; }
.cap { font-size: 12px; color: var(--muted); margin: 6px 4px 0; }
table.tf { margin-top: 4px; }
table.tf th, table.tf td { text-align: left; vertical-align: top; padding: 9px 10px; border-bottom: 1px solid var(--line); line-height: 1.6; white-space: normal; }
table.tf th { font-size: 12.5px; color: var(--muted); font-weight: 600; }
table.tf td:first-child { font-weight: 650; white-space: nowrap; }
table.tf .s { display: block; font-size: 12.5px; color: var(--muted); }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 14px; }
.two h3 { font-size: 15px; margin: 0 0 8px; }
.card ol, .card ul { margin: 6px 0; padding-left: 20px; } .card li { margin: 5px 0; line-height: 1.6; }
.diff { border-left: 5px solid var(--amber); }
.diff td:nth-child(2) { color: var(--muted); }
.card a { color: var(--accent); }
.src { font-size: 12.5px; color: var(--muted); margin-top: 18px; } .src a { color: var(--accent); }
@media (max-width: 760px) { .two { grid-template-columns: 1fr; } table.tf td:first-child { white-space: normal; } }
"""

UP, DOWN, MA20C, MA50C = "var(--up)", "var(--down)", "#e0a526", "#5aa9e6"


# ---------- 示意数据 ----------
def _ohlc(closes, vols, vol_scale, rng, first_open=None):
    """按收盘序列生成 OHLC：开盘贴着前收，影线按波动幅度随机。"""
    o, h, l = [], [], []
    prev = first_open if first_open is not None else closes[0]
    for c, r in zip(closes, vol_scale):
        op = prev + rng.uniform(-0.25, 0.25) * r
        o.append(op)
        h.append(max(op, c) + abs(rng.normal(0, 0.45)) * r)
        l.append(min(op, c) - abs(rng.normal(0, 0.45)) * r)
        prev = c
    return np.array(o), np.array(h), np.array(l), np.array(closes, float), np.array(vols, float)


def darvas_data():
    rng = np.random.RandomState(7)
    C, V, R = [], [], []

    def seg(cs, vs, r):
        C.extend(cs), V.extend(vs), R.extend([r] * len(cs))

    seg(list(np.linspace(82, 104, 50) + rng.normal(0, 1.0, 50)), list(rng.uniform(0.9, 1.3, 50)), 1.6)  # 预热（不显示）
    seg(list(np.linspace(105, 116, 8) + rng.normal(0, 0.6, 8)), list(rng.uniform(1.1, 1.5, 8)), 1.8)    # 上涨进箱体
    box = 113 + 3.6 * np.sin(np.arange(30) * 0.5) + rng.normal(0, 0.8, 30)
    seg(list(np.clip(box, 109.3, 116.8)), list(rng.uniform(0.75, 1.25, 30)), 1.5)                          # 箱体震荡
    seg([115.0, 114.6, 115.3, 114.9, 115.2, 115.6], list(rng.uniform(0.38, 0.5, 6)), 0.45)                  # 箱体末端收紧、极致缩量
    seg([122.0], [2.5], 0.6)                                                                                # 放量突破
    seg([124.2, 126.4, 127.0], [1.7, 1.35, 1.1], 1.3)
    seg([125.3, 123.4, 121.6, 120.6], [0.62, 0.55, 0.5, 0.48], 0.9)                                         # 缩量回踩，不破箱顶
    seg([123.8], [1.5], 0.8)                                                                                # 再次买入
    trend = np.linspace(125, 142, 22) + 1.3 * np.sin(np.arange(22) * 0.9) + rng.normal(0, 0.5, 22)
    seg(list(trend), list(rng.uniform(0.85, 1.25, 22)), 1.7)
    seg(list(np.linspace(141, 132, 10) + rng.normal(0, 0.5, 10)), list(rng.uniform(1.0, 1.4, 10)), 1.6)
    o, h, l, c, v = _ohlc(C, V, R, rng)
    # 突破日和箱体：箱顶 118 / 箱底 108.5 固定，最高最低不越界
    n_warm, n_lead = 50, 8
    b0, b1 = n_warm + n_lead, n_warm + n_lead + 36
    h[b0:b1] = np.minimum(h[b0:b1], 117.9)
    l[b0:b1] = np.maximum(l[b0:b1], 108.6)
    bo = b1
    o[bo], l[bo], h[bo] = 115.4, 115.1, 122.6
    pb = bo + 4
    l[pb:pb + 4] = np.maximum(l[pb:pb + 4], 118.9)  # 回踩最低也在箱顶之上
    ma = lambda x, k: np.array([np.mean(x[max(0, i - k + 1):i + 1]) if i >= k - 1 else np.nan for i in range(len(x))])  # noqa: E731
    keep = slice(n_warm - 10, None)
    return dict(o=o[keep], h=h[keep], l=l[keep], c=c[keep], v=v[keep], ma20=ma(c, 20)[keep], ma50=ma(c, 50)[keep],
                vma50=ma(v, 50)[keep], box=(10 + n_lead, 10 + n_lead + 35, 108.5, 118.0), bo=10 + n_lead + 36,
                tight=(10 + n_lead + 30, 10 + n_lead + 35))


def spring_data():
    rng = np.random.RandomState(11)
    C, V, R = [], [], []

    def seg(cs, vs, r):
        C.extend(cs), V.extend(vs), R.extend([r] * len(cs))

    box = 106 + 4.2 * np.sin(np.arange(32) * 0.42 + 0.6) + rng.normal(0, 0.7, 32)
    seg(list(np.clip(box, 101.0, 111.2)), list(rng.uniform(0.75, 1.15, 32)), 1.4)   # 吸筹箱体
    seg([104.5, 103.0, 101.6, 100.9], list(rng.uniform(0.6, 0.75, 4)), 1.0)          # 往箱底走、量不大
    seg([98.6], [1.7], 1.2)                                                          # 跌破箱底
    seg([101.6], [2.4], 0.9)                                                         # Spring：刺穿后当天收回
    seg([103.6, 105.4, 107.2, 107.9], [1.3, 1.15, 1.0, 0.9], 1.2)                    # 快速拉回箱体
    seg([106.3, 104.6, 103.1, 102.2, 102.7], [0.5, 0.45, 0.42, 0.4, 0.42], 0.8)      # 二次测试：缩量不破前低
    seg([105.8], [1.9], 0.6)                                                         # 放量阳线启动
    seg([107.4, 109.3, 110.8, 112.0, 115.4], [1.3, 1.25, 1.2, 1.3, 2.0], 1.4)
    seg(list(np.linspace(116.5, 126, 8) + rng.normal(0, 0.8, 8)), list(rng.uniform(1.0, 1.4, 8)), 1.6)
    o, h, l, c, v = _ohlc(C, V, R, rng, first_open=104)
    h[:36] = np.minimum(h[:36], 111.9)
    l[:36] = np.maximum(l[:36], 100.2)
    sp = 37
    o[sp - 1], h[sp - 1], l[sp - 1] = 100.8, 101.1, 98.2
    o[sp], h[sp], l[sp] = 98.9, 102.0, 95.0
    t0 = sp + 5
    l[t0:t0 + 5] = np.maximum(l[t0:t0 + 5], 101.2)
    st = t0 + 5
    o[st], l[st] = 102.6, 102.4
    return dict(o=o, h=h, l=l, c=c, v=v, box=(0, 35, 100.0, 112.0), spring=sp, test=(t0, t0 + 4), start=st,
                vma=np.array([np.mean(v[max(0, i - 19):i + 1]) for i in range(len(v))]))


# ---------- 画图 ----------
def _w(s: str, fs: float) -> float:
    return sum(fs * (0.58 if ord(ch) < 128 else 1.0) for ch in s)


class Chart:
    def __init__(self, d, pmin, pmax, W=1000, PH=380, VH=110, GAP=26, PADL=10, PADR=56):
        self.d, self.W, self.PH, self.VH, self.GAP, self.PADL, self.PADR = d, W, PH, VH, GAP, PADL, PADR
        self.n = len(d["c"])
        self.slot = (W - PADL - PADR) / self.n
        self.pmin, self.pmax = pmin, pmax
        self.vmax = float(np.max(d["v"])) * 1.15
        self.back, self.mid, self.front = [], [], []

    def x(self, i):
        return self.PADL + self.slot * (i + 0.5)

    def y(self, p):
        return 14 + (self.pmax - p) / (self.pmax - self.pmin) * (self.PH - 28)

    def vy(self, v):
        return self.PH + self.GAP + self.VH - v / self.vmax * (self.VH - 6)

    @property
    def H(self):
        return self.PH + self.GAP + self.VH

    def grid(self, step):
        p = np.ceil(self.pmin / step) * step
        while p < self.pmax:
            self.back.append(f'<line x1="{self.PADL}" x2="{self.W - self.PADR}" y1="{self.y(p):.1f}" y2="{self.y(p):.1f}" class="grid"/>'
                             f'<text x="{self.W - self.PADR + 6}" y="{self.y(p) + 4:.1f}" class="axis">{p:.0f}</text>')
            p += step
        self.back.append(f'<line x1="0" x2="{self.W}" y1="{self.PH + self.GAP / 2}" y2="{self.PH + self.GAP / 2}" class="sep"/>'
                         f'<text x="{self.PADL + 2}" y="{self.PH + self.GAP - 4}" class="axis">成交量</text>')

    def candles(self):
        d = self.d
        bw = self.slot * 0.58
        for i in range(self.n):
            up = d["c"][i] >= d["o"][i]
            col = UP if up else DOWN
            top, bot = self.y(max(d["o"][i], d["c"][i])), self.y(min(d["o"][i], d["c"][i]))
            self.mid.append(f'<line x1="{self.x(i):.1f}" x2="{self.x(i):.1f}" y1="{self.y(d["h"][i]):.1f}" y2="{self.y(d["l"][i]):.1f}" stroke="{col}" stroke-width="1.3"/>'
                            f'<rect x="{self.x(i) - bw / 2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(bot - top, 1.5):.1f}" fill="{col}"/>')
            vt = self.vy(d["v"][i])
            self.mid.append(f'<rect x="{self.x(i) - bw / 2:.1f}" y="{vt:.1f}" width="{bw:.1f}" height="{self.H - vt:.1f}" fill="{col}" opacity=".75"/>')

    def line(self, vals, color, vol=False, width=2.2):
        pts = " ".join(f"{self.x(i):.1f},{(self.vy(v) if vol else self.y(v)):.1f}" for i, v in enumerate(vals) if not np.isnan(v))
        self.mid.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>')

    def endlabel(self, vals, color, text, dy=0, vol=False):
        i = self.n - 1
        yy = (self.vy(vals[i]) if vol else self.y(vals[i])) + dy
        self.front.append(f'<text x="{self.W - self.PADR + 6}" y="{yy + 4:.1f}" class="lg" fill="{color}" font-weight="700">{html.escape(text)}</text>')

    def rect(self, i0, i1, lo, hi, cls, vol=False):
        x0, x1 = self.x(i0) - self.slot * 0.5, self.x(i1) + self.slot * 0.5
        if vol:
            y0, y1 = self.PH + self.GAP + 2, self.H
        else:
            y0, y1 = self.y(hi), self.y(lo)
        self.back.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="4" class="{cls}"/>')
        return x0, x1, y0, y1

    def hline(self, price, i0, i1, cls, label="", anchor="start", dx=4, dy=-5, lcls="edgelbl"):
        x0, x1 = self.x(i0), self.x(i1)
        self.back.append(f'<line x1="{x0:.1f}" x2="{x1:.1f}" y1="{self.y(price):.1f}" y2="{self.y(price):.1f}" class="{cls}"/>')
        if label:
            tx = x0 + dx if anchor == "start" else x1 - dx
            self.front.append(f'<text x="{tx:.1f}" y="{self.y(price) + dy:.1f}" class="{lcls}" text-anchor="{anchor}">{html.escape(label)}</text>')

    def text(self, x, y, s, cls, anchor="middle"):
        self.front.append(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{html.escape(s)}</text>')

    def note(self, px, py, bx, by, title, lines, kind="info"):
        """标注框：(px, py) 指向的点，(bx, by) 框左上角。"""
        fs_t, fs_s, pad, lh = 12.5, 11.5, 9, 16
        w = max([_w(title, fs_t)] + [_w(s, fs_s) for s in lines]) + pad * 2
        h = pad * 2 + lh * (1 + len(lines)) - 4
        # 引线连到框上离目标点最近的一点
        ax = min(max(px, bx), bx + w)
        ay = min(max(py, by), by + h)
        out = [f'<g class="k-{kind}">',
               f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{ax:.1f}" y2="{ay:.1f}" class="lead-line"/>',
               f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" class="nb"/>',
               f'<rect x="{bx:.1f}" y="{by:.1f}" width="{w:.1f}" height="{h:.1f}" rx="7" class="nb"/>',
               f'<text x="{bx + pad:.1f}" y="{by + pad + 11:.1f}" class="nt">{html.escape(title)}</text>']
        for k, s in enumerate(lines):
            out.append(f'<text x="{bx + pad:.1f}" y="{by + pad + 11 + lh * (k + 1):.1f}" class="ns">{html.escape(s)}</text>')
        out.append("</g>")
        self.front.append("".join(out))

    def svg(self, label):
        return (f'<svg viewBox="0 0 {self.W} {self.H}" class="chart" role="img" aria-label="{html.escape(label)}">'
                + "".join(self.back + self.mid + self.front) + "</svg>")


def darvas_svg() -> str:
    d = darvas_data()
    ch = Chart(d, 92, 152, PH=420, VH=120, PADR=74)
    ch.grid(10)
    b0, b1, lo, hi = d["box"]
    bo, n = d["bo"], ch.n
    x0, x1, y0, y1 = ch.rect(b0, b1, lo, hi, "box")
    ch.text((x0 + x1) / 2, y0 - 22, "达瓦斯箱体（Darvas Box）", "boxlbl")
    ch.text((x0 + x1) / 2, y0 - 7, "价格在箱顶和箱底之间来回震荡", "boxsub")
    ch.hline(hi, b0, b1, "edge")
    ch.hline(lo, b0, b1, "edge", f"箱底（支撑）{lo:.1f}", dy=15)
    ch.text(x0 + 4, y0 - 7, f"箱顶 {hi:.0f}", "edgelbl", anchor="start")
    t0, t1 = d["tight"]
    ch.rect(t0, t1, 113.6, 116.8, "hl")
    ch.rect(t0, t1, 0, 0, "hl", vol=True)
    ch.hline(115.4, bo - 1, bo + 14, "stopl")
    ch.line(d["ma50"], MA50C)
    ch.line(d["ma20"], MA20C)
    ch.line(d["vma50"], MA50C, vol=True, width=1.6)
    ch.candles()
    ch.endlabel(d["ma20"], MA20C, "20 日线", dy=-6)
    ch.endlabel(d["ma50"], MA50C, "50 日线", dy=6)
    ch.endlabel(d["vma50"], MA50C, "50 日均量", vol=True, dy=-10)
    ch.note(ch.x(t1 - 2), ch.y(117.0), ch.x(31), ch.y(131), "箱体末端：收紧 + 极度缩量",
            ["振幅越来越小，量低于均量线"], "warn")
    ch.note(ch.x(bo), ch.y(d["h"][bo]) - 3, ch.x(36), ch.y(142.5), "入场点 ①：收盘站稳箱顶",
            ["放量突破当天"], "buy")
    pb = bo + 8
    ch.note(ch.x(pb), ch.y(d["h"][pb]) - 3, ch.x(54), ch.y(150), "入场点 ②：缩量回踩不破",
            ["不跌回箱体，再转强时买"], "buy")
    ch.note(ch.x(bo + 7), ch.y(115.4), ch.x(57), ch.y(111.5), "止损：箱顶下方留 ATR 缓冲",
            ["或放 20 日线下方；别正好放在箱顶下 1 分钱"], "sell")
    k = n - 4
    ch.note(ch.x(k), ch.y(d["c"][k]) + 3, ch.x(76), ch.y(150.5), "卖点：跌破 20 日线先卖一批",
            ["跌破 50 日线卖掉剩下的"], "sell")
    m = 77
    ch.note(ch.x(m), ch.y(d["ma20"][m]), ch.x(74), ch.y(103.5), "持有：沿均线追踪",
            ["收盘不破 20 日线就一直拿"], "info")
    ch.note(ch.x(bo), ch.vy(d["v"][bo]), ch.x(bo) + 26, ch.PH + ch.GAP + 4, "突破日成交量 > 50 日均量 1.5 倍（放量确认）", [], "buy")
    ch.note(ch.x(bo + 6), ch.vy(d["v"][bo + 6]), ch.x(bo + 11), ch.PH + ch.GAP + 40, "回踩时缩量", [], "info")
    return ch.svg("达瓦斯箱体示意图")


def spring_svg() -> str:
    d = spring_data()
    ch = Chart(d, 87, 130, PADR=74)
    ch.grid(5)
    b0, b1, lo, hi = d["box"]
    sp, (t0, t1), st = d["spring"], d["test"], d["start"]
    x0, x1, y0, y1 = ch.rect(b0, b1, lo, hi, "box")
    ch.text((x0 + x1) / 2, y0 - 22, "吸筹箱体（Trading Range）", "boxlbl")
    ch.text((x0 + x1) / 2, y0 - 7, "主力在箱体里慢慢买进", "boxsub")
    ch.hline(hi, b0, ch.n - 1, "edge")
    ch.text(x0 + 4, y0 - 7, f"箱顶 {hi:.0f}", "edgelbl", anchor="start")
    ch.hline(lo, b0, ch.n - 1, "edge", f"箱底（支撑）{lo:.0f}", dy=15)
    ch.hline(94.6, sp - 2, ch.n - 1, "stopl")
    ch.rect(t0, t1, 0, 0, "hl", vol=True)
    ch.line(d["vma"], "var(--muted)", vol=True, width=1.4)
    ch.candles()
    ch.endlabel(d["vma"], "var(--muted)", "20 日均量", vol=True, dy=-10)
    ch.note(ch.x(sp), ch.y(95.0) + 2, ch.x(sp) - 270, ch.y(94.2), "Spring 刺穿：机构扫止损、洗出恐慌盘",
            ["跌破箱底，下影线很长"], "warn")
    ch.note(ch.x(sp), ch.y(d["c"][sp]) - 6, ch.x(sp) - 150, ch.y(122.5), "激进买点 ①",
            ["刺穿箱底后当天拉回，", "收盘站回箱底上方"], "buy")
    ch.note(ch.x(sp + 3), ch.y(d["h"][sp + 3]), ch.x(sp + 3) - 30, ch.y(126), "快速拉回箱体",
            ["价格迅速回到箱底上方"], "info")
    ch.note(ch.x(t1 - 1), ch.y(d["l"][t1 - 1]) + 2, ch.x(t1 - 1) + 6, ch.y(93.4), "二次测试（Test）",
            ["缩量回落，不破 Spring 低点"], "warn")
    ch.note(ch.x(st), ch.y(d["c"][st]) - 4, ch.x(st) + 12, ch.y(105.2), "稳健买点 ②（推荐）",
            ["测试后出现放量阳线时买"], "buy")
    ch.note(ch.x(ch.n - 3), ch.y(d["h"][ch.n - 3]), ch.x(ch.n - 3) - 150, ch.y(129.5), "主力拉升，主升浪启动", [], "info")
    ch.text(ch.x(ch.n - 1), ch.y(94.6) - 6, "止损：Spring 最低点下方一点（≈94.6）", "edgelbl", anchor="end")
    ch.note(ch.x(sp), ch.vy(d["v"][sp]), ch.x(sp) - 270, ch.PH + ch.GAP + 8, "跌破时：缩量，或短促放量 + 长下影", [], "warn")
    ch.note(ch.x(t0 + 2), ch.vy(d["v"][t0 + 2]), ch.x(t0 + 2) - 10, ch.PH + ch.GAP + 40, "二次测试：成交量极度萎缩", [], "info")
    ch.note(ch.x(st), ch.vy(d["v"][st]), ch.x(st) + 40, ch.PH + ch.GAP + 8, "启动：成交量放大", [], "buy")
    return ch.svg("威科夫 Spring 示意图")


# ---------- 真假箱体（2026-12-29，原图：notes/google-ai/真假箱体对比-原图.png） ----------
def _keep(o, h, l, c, v, n_warm, show_warm=10, **extra):
    ma = lambda x, k: np.array([np.mean(x[max(0, i - k + 1):i + 1]) if i >= k - 1 else np.nan for i in range(len(x))])  # noqa: E731
    keep = slice(n_warm - show_warm, None)
    return dict(o=o[keep], h=h[keep], l=l[keep], c=c[keep], v=v[keep], ma20=ma(c, 20)[keep], ma50=ma(c, 50)[keep],
                vma50=ma(v, 50)[keep], **extra)


def truebox_data():
    """真箱体：VCP 式三次回撤一次比一次浅，低点抬高，末端缩量，放量突破。"""
    rng = np.random.RandomState(21)
    C, V, R = [], [], []

    def seg(cs, vs, r):
        C.extend(cs), V.extend(vs), R.extend([r] * len(cs))

    seg(list(np.linspace(62, 95, 50) + rng.normal(0, 0.9, 50)), list(rng.uniform(0.9, 1.3, 50)), 1.4)  # 预热（不显示）
    seg(list(np.linspace(96, 100.2, 6) + rng.normal(0, 0.4, 6)), list(rng.uniform(1.2, 1.5, 6)), 1.5)   # 上涨到箱顶
    seg(list(np.linspace(98.6, 89.2, 8) + rng.normal(0, 0.4, 8)), list(rng.uniform(1.1, 1.4, 8)), 1.8)  # 第 1 次回撤
    seg(list(np.linspace(90.0, 99.0, 8) + rng.normal(0, 0.4, 8)), list(rng.uniform(0.8, 1.05, 8)), 1.5)
    seg(list(np.linspace(98.2, 94.0, 5)), list(rng.uniform(0.65, 0.85, 5)), 1.1)                         # 第 2 次回撤
    seg(list(np.linspace(94.8, 99.2, 5)), list(rng.uniform(0.55, 0.75, 5)), 0.9)
    seg([98.4, 97.6, 97.2], [0.5, 0.48, 0.45], 0.55)                                                    # 第 3 次回撤
    seg([97.9, 98.5, 98.8, 98.4, 98.9, 99.1], list(rng.uniform(0.3, 0.4, 6)), 0.3)                      # 末端收紧
    seg([104.2], [2.6], 0.5)                                                                            # 放量突破
    seg([105.8, 107.4, 106.9, 109.2, 110.6], [1.7, 1.35, 1.0, 1.25, 1.15], 1.2)
    o, h, l, c, v = _ohlc(C, V, R, rng)
    nw = 50
    b0, b1, bo = nw + 5, nw + 40, nw + 41          # 箱体从第一个高点到突破前一天
    top, bot = 101.0, 88.0
    h[b0:b1 + 1] = np.minimum(h[b0:b1 + 1], top - 0.2)
    h[b0] = top - 0.25
    o[bo], l[bo], h[bo] = 99.2, 99.0, 104.7
    # 三个回撤低点（逐次抬高）
    lows = {}
    for name, a, b, floor in (("1", nw + 6, nw + 14, bot + 0.6), ("2", nw + 22, nw + 27, 93.2), ("3", nw + 32, nw + 35, 96.6)):
        k = a + int(np.argmin(l[a:b]))
        l[a:b] = np.maximum(l[a:b], floor)
        l[k] = floor
        lows[name] = k
    sw = 10 - nw  # 原坐标 → 显示坐标
    peaks = [b0, nw + 21, nw + 31]
    depth = [l[lows[k]] / h[p] - 1 for k, p in zip("123", peaks)]
    return _keep(o, h, l, c, v, nw, box=(b0 + sw, b1 + sw, bot, top), bo=bo + sw,
                 lows=[lows[k] + sw for k in "123"], depth=depth, tight=(nw + 35 + sw, b1 + sw))


def falsebox_data():
    """假箱体：大涨之后宽幅震荡、不收窄，低点下移，长上影，下跌放量；假突破后放量跌破箱底。"""
    rng = np.random.RandomState(33)
    C, R = [], []
    C.extend(np.linspace(55, 92, 50) + rng.normal(0, 0.9, 50)), R.extend([1.5] * 50)          # 预热（不显示）
    C.extend(np.linspace(93, 100, 5) + rng.normal(0, 0.4, 5)), R.extend([2.0] * 5)             # 冲到高位
    swings = [100.0, 91.5, 100.8, 89.8, 100.4, 88.6, 100.9, 87.6, 100.0]
    for a, b in zip(swings, swings[1:]):
        k = 4 if b < a else 5
        C.extend(list(np.linspace(a, b, k + 1)[1:] + rng.normal(0, 0.7, k))), R.extend([2.4] * k)
    fake = len(C)
    C.extend([99.4]), R.extend([1.0])                                                            # 假突破：冲高回落
    C.extend([97.6, 95.0, 92.4, 89.6]), R.extend([2.0] * 4)
    bd = len(C)
    C.extend([84.0, 82.6, 83.4, 81.0]), R.extend([1.6] * 4)                                       # 放量跌破箱底
    C = np.array(C)
    up = np.r_[True, C[1:] >= C[:-1]]
    V = np.where(up, rng.uniform(0.8, 1.15, len(C)), rng.uniform(1.35, 1.9, len(C)))           # 涨缩量、跌放量
    V[:50] = rng.uniform(0.9, 1.3, 50)
    V[fake], V[bd] = 2.3, 2.8
    o, h, l, c, v = _ohlc(list(C), list(V), R, rng)
    nw = 50
    b0, b1 = nw + 4, fake - 1
    top, bot = 102.0, 86.8
    h[b0:b1 + 1] = np.minimum(h[b0:b1 + 1], top - 0.3)
    l[b0:b1 + 1] = np.maximum(l[b0:b1 + 1], bot + 0.4)
    # 长上影线（冲高被卖）：挑箱体里靠近箱顶的几根
    wick = [i for i in range(b0, b1) if c[i] > 97.5 and c[i] < c[i - 1] + 2][:5]
    for i in wick:
        o[i] = c[i] + rng.uniform(-0.6, 0.6)
        h[i] = top - 0.3
    o[fake], h[fake], l[fake] = 100.6, 106.0, 99.0
    o[bd], h[bd], l[bd] = 88.4, 88.8, 83.4
    sw = 10 - nw
    lows = []
    for a, b in ((nw + 4, nw + 13), (nw + 13, nw + 22), (nw + 22, nw + 31), (nw + 31, nw + 40)):
        lows.append(a + int(np.argmin(l[a:b])) + sw)
    return _keep(o, h, l, c, v, nw, box=(b0 + sw, b1 + sw, bot, top), fake=fake + sw, bd=bd + sw,
                 wick=[i + sw for i in wick], lows=lows)


def _elabel(ch, vals, color, text, dy=0, vol=False):
    """均线名放在价格刻度右边，避开刻度数字。"""
    i = ch.n - 1
    yy = (ch.vy(vals[i]) if vol else ch.y(vals[i])) + dy
    ch.front.append(f'<text x="{ch.W - ch.PADR + 38}" y="{yy + 4:.1f}" class="lg" fill="{color}" font-weight="700">{html.escape(text)}</text>')


def _poly(ch, pts, cls):
    ch.back.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" class="{cls}"/>')


def truebox_svg() -> str:
    d = truebox_data()
    ch = Chart(d, 80, 116, PH=360, VH=110, PADR=110)
    ch.grid(5)
    b0, b1, lo, hi = d["box"]
    bo = d["bo"]
    x0, x1, y0, y1 = ch.rect(b0, b1, lo, hi, "box")
    ch.text((x0 + x1) / 2, y0 - 9, "真箱体：蓄力（VCP 式收紧整理）", "boxlbl")
    ch.hline(hi, b0, ch.n - 1, "edge")
    ch.text(x0 + 4, y0 - 9, f"箱顶（阻力）{hi:.0f}", "edgelbl", anchor="start")
    ch.hline(lo, b0, b1, "edge", f"箱底（支撑）{lo:.0f}", dy=15)
    _poly(ch, [(ch.x(k), ch.y(d["l"][k]) + 6) for k in d["lows"]], "upl")
    t0, t1 = d["tight"]
    ch.rect(t0, t1, 96.2, 100.4, "hl")
    ch.rect(t0, t1, 0, 0, "hl", vol=True)
    ch.line(d["ma50"], MA50C)
    ch.line(d["ma20"], MA20C)
    ch.line(d["vma50"], MA50C, vol=True, width=1.6)
    ch.candles()
    _elabel(ch, d["ma20"], MA20C, "20 日线", dy=-4)
    _elabel(ch, d["ma50"], MA50C, "50 日线", dy=6)
    _elabel(ch, d["vma50"], MA50C, "50 日均量", vol=True, dy=-10)
    dep = " → ".join(f"{x * 100:.0f}%" for x in d["depth"])
    k1, k2, k3 = d["lows"]
    ch.note(ch.x(k2), ch.y(d["l"][k2]) + 2, ch.x(k1) - 10, ch.y(84.6), "低点逐步抬高",
            [f"三次回撤 {dep}，一次比一次浅"], "info")
    ch.note(ch.x(t0 + 2), ch.y(96.2), ch.x(t0) - 30, ch.y(86.6), "箱体末端：K 线又小又密",
            ["振幅收到最小，安静"], "warn")
    ch.note(ch.x(bo), ch.y(d["h"][bo]) - 3, ch.x(bo) - 120, ch.y(115.2), "买点：放量突破箱顶",
            ["收盘站在箱顶上方、靠近最高价"], "buy")
    ch.note(ch.x(t0 + 2), ch.vy(d["v"][t0 + 2]), ch.x(t0) - 250, ch.PH + ch.GAP + 6, "末端极度缩量（远低于均量线）", [], "warn")
    ch.note(ch.x(bo), ch.vy(d["v"][bo]), ch.x(bo) + 22, ch.PH + ch.GAP + 6, "突破日放量", ["≥ 均量 2 倍"], "buy")
    return ch.svg("真箱体示意图")


def falsebox_svg() -> str:
    d = falsebox_data()
    ch = Chart(d, 76, 112, PH=360, VH=110, PADR=110)
    ch.grid(5)
    b0, b1, lo, hi = d["box"]
    fk, bd = d["fake"], d["bd"]
    x0, x1, y0, y1 = ch.rect(b0, b1, lo, hi, "box bad")
    ch.text((x0 + x1) / 2, y0 - 9, "假箱体：高位宽幅震荡（派发嫌疑）", "boxlbl")
    ch.hline(hi, b0, ch.n - 1, "edge")
    ch.text(x0 + 4, y0 - 9, f"箱顶 {hi:.0f}", "edgelbl", anchor="start")
    ch.hline(lo, b0, ch.n - 1, "edge")
    ch.text(x0 + 4, y1 + 15, f"箱底 {lo:.0f}", "edgelbl", anchor="start")
    _poly(ch, [(ch.x(k), ch.y(d["l"][k]) + 6) for k in d["lows"]], "dnl")
    ch.line(d["ma50"], MA50C)
    ch.line(d["ma20"], MA20C)
    ch.line(d["vma50"], MA50C, vol=True, width=1.6)
    ch.candles()
    _elabel(ch, d["ma20"], MA20C, "20 日线", dy=8)
    _elabel(ch, d["ma50"], MA50C, "50 日线", dy=-8)
    _elabel(ch, d["vma50"], MA50C, "50 日均量", vol=True, dy=-10)
    w = d["wick"][1] if len(d["wick"]) > 1 else d["wick"][0]
    ch.note(ch.x(w), ch.y(d["h"][w]), ch.x(w) - 40, ch.y(110.8), "长上影线：冲到箱顶就被卖",
            ["上方卖压重"], "warn")
    ch.note(ch.x(d["lows"][1]), ch.y(d["l"][d["lows"][1]]) + 6, ch.x(b0) - 4, ch.y(80.6), "低点不断下移",
            ["每次回落都比上次低，宽幅震荡不收窄"], "info")
    ch.note(ch.x(fk), ch.y(d["h"][fk]) - 3, ch.x(fk) + 14, ch.y(111.0), "假突破：冲过箱顶又收回",
            ["长上影、收盘回到箱内"], "sell")
    ch.note(ch.x(bd), ch.y(d["l"][bd]) + 3, ch.x(bd) - 230, ch.y(79.4), "放量跌破箱底：离场",
            ["持有的话止损早该触发"], "sell")
    ch.note(ch.x(d["lows"][2]), ch.vy(d["v"][d["lows"][2]]), ch.x(b0) + 10, ch.PH + ch.GAP + 6, "跌放量、涨缩量（派发特征）", [], "warn")
    return ch.svg("假箱体示意图")


# 维度, 真箱体, 假箱体, 本项目里看哪里, 等级
TF_ROWS = [
    ("波动幅度", "从左到右逐渐收窄，末端极安静", "一直宽幅震荡，单日振幅大",
     "排序里的“振幅收窄”（10 日振幅 ÷ ADR，占 25%）", "B"),
    ("低点方向", "低点逐步抬高，站在 20 / 50 日线上", "低点不断下移，频繁跌破 20 日线",
     "均线位置能看到；“低点抬高”还没自动算（规格 S34）", "B"),
    ("末端成交量", "极度缩量，远低于 50 日均量", "持续大量，换手高却不创新高",
     "排序里的“量缩”（5 日均量 ÷ 50 日均量，占 15%）", "B"),
    ("K 线外观", "实体小、影线短", "长上影线、大阴大阳多",
     "看图；“上涨平滑 / 跳跃式上涨”标签可作旁证", "B / C"),
    ("突破当天", "放量长阳突破，收盘站稳箱顶", "盘中刺破箱顶后迅速回落，收回箱内",
     "候选表“收盘位置”“量比”“突破后”（站上 / 重新站上 / 跌回箱体）", "B"),
    ("所处位置（原图没有，本页补充）", "上涨中途的第一、二个整理（第 2 阶段）", "已经大涨很久之后的高位（第 3 阶段）",
     "温斯坦“阶段”；同一个形态出现在哪个阶段，意义完全不同", "B"),
]


DARVAS_ROWS = [
    ("入场时机", "收盘站稳箱顶；或等突破后缩量回踩箱顶不破，再买",
     "① 收盘站稳箱顶时入场；② 突破后缩量回踩、箱顶守住时买入"),
    ("大盘过滤", "大盘在 50 日、200 日均线之上才开仓", "过滤系统性风险，顺着大势开仓"),
    ("成交量", "箱体末端极度缩量 + 突破日成交量大于 50 日均量 1.5 倍", "缩量说明卖盘洗干净了，放量确认突破"),
    ("止损", "结合 ATR（真实波幅）或 20 日均线，留出缓冲空间", "放在箱顶 / 箱底下方，或 20 日线下方，再多留一段 ATR 缓冲"),
    ("持有与卖出", "沿均线追踪，跌破 20 日或 50 日均线分批止盈", "移动止盈，分批减仓离场"),
]

DIFF_ROWS = [
    ("大盘过滤", "指数在 50 日 / 200 日线之上", "QQQ 在向上的 10 / 20 日线之上（更快、更严）"),
    ("突破成交量", "突破日 > 50 日均量 1.5 倍", "开盘 30 分钟相对量 ≥ 2，收盘量 ≥ 20 日均量 2 倍（首页“量比”列）"),
    ("入场", "收盘站稳箱顶，或回踩再买", "盘中突破开盘区间高点就买，不等收盘"),
    ("止损", "箱顶下方或 20 日线下方 + ATR 缓冲", "当天最低点（加 0.3–0.5 ADR 缓冲），总距离 ≤ 1 个 ADR"),
    ("卖出", "跌破 20 日线卖一批，跌破 50 日线清仓", "3–5 天先卖 1/3–1/2，剩下的收盘破 10 日线（快票）或 20 日线走"),
]

TIERS = [
    ("超大盘龙头", "AAPL、MSFT、NVDA、META", "0.3%–0.8%", "流动性很深，买卖价差 1 美分，常在整数位或均线外侧点一下 0.5% 左右就收回"),
    ("中大盘成长股", "CRWD、PLTR、SNOW、APP", "1.0%–2.5%", "动量资金最集中，常在盘前盘后或开盘前 15 分钟做 1.5% 左右的假跌破"),
    ("小盘股 / 生物医药", "市值 < 20 亿美元的题材股", "3%–7% 以上", "订单簿很薄，少量资金就能砸出 5% 以上的坑，触发连锁止损，ATR 常常不够用"),
]


def build(generated: str) -> str:
    drow = "".join(f'<tr><td>{a}</td><td>{html.escape(b)}<span class="s">{html.escape(c)}</span></td></tr>' for a, b, c in DARVAS_ROWS)
    diff = "".join(f"<tr><td>{a}</td><td>{html.escape(b)}</td><td>{html.escape(c)}</td></tr>" for a, b, c in DIFF_ROWS)
    tf = "".join(f'<tr><td>{html.escape(a)}</td><td class="t">{html.escape(b)}</td><td class="f">{html.escape(c)}</td>'
                 f'<td>{html.escape(e)}</td><td><span class="gr">{g}</span></td></tr>' for a, b, c, e, g in TF_ROWS)
    tiers = "".join(f"<tr><td>{a}</td><td>{html.escape(b)}</td><td>{c}</td><td>{html.escape(e)}</td></tr>" for a, b, c, e in TIERS)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>达瓦斯箱体 · 真假箱体 · 威科夫 Spring 图解</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>📦 达瓦斯箱体 · 真假箱体 · 威科夫 Spring 图解</h1>
    <p>箱体的三个问题：箱顶突破时怎么买（达瓦斯），这个箱体是蓄力还是出货（真假箱体），箱底被扫后收回时怎么买（Spring） · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<section class="blk">
  <h2>一、现代改良版达瓦斯箱体（Modern Darvas Box）</h2>
  <p class="lead">原版是尼古拉斯·达瓦斯（Nicolas Darvas）1950 年代的方法：股价在箱体里整理，突破箱顶才买。改良版加了大盘过滤、成交量和均线止盈。</p>
  <div class="card chart-card"><div class="chart-wrap">{darvas_svg()}</div>
    <p class="cap">示意图，K 线是按形态设定的数据，不是真实股票。<span style="color:{MA20C}">━</span> 20 日线 · <span style="color:{MA50C}">━</span> 50 日线 · 橙色虚框 = 箱体末端收紧、缩量。</p></div>
  <div class="two">
    <div class="card"><h3>5 个维度</h3><table class="tf"><tbody>{drow}</tbody></table></div>
    <div class="card diff"><h3>和 Qullamaggie 规则的差别</h3>
      <table class="tf"><thead><tr><th></th><th>改良达瓦斯</th><th>Qullamaggie（本项目在用）</th></tr></thead><tbody>{diff}</tbody></table>
      <p class="cap">两套都是“箱体整理 → 放量突破”，差在确认方式和节奏。达瓦斯版等收盘、用 50 日线，节奏慢，适合没空盯盘；Q 版盘中入场、止损更紧。选一套用，别在一笔交易里混。
      两种确认方式的对比见 <a href="breakout.html">真假突破</a> 页“两套做法”。</p></div>
  </div>
</section>

<section class="blk" id="truefalse">
  <h2>二、真箱体还是假箱体：蓄力 vs 出货</h2>
  <p class="lead">长得都像“箱体”，结局相反：一个是上涨中途在蓄力，等放量突破；一个是大涨之后高位震荡、筹码在换手，最后往下破。区别在波动、低点、成交量、K 线和位置五处。</p>
  <div class="card chart-card"><div class="chart-wrap">{truebox_svg()}</div></div>
  <div class="card chart-card" style="margin-top:12px"><div class="chart-wrap">{falsebox_svg()}</div>
    <p class="cap">两张都是示意图，K 线是按形态设定的数据，不是真实股票。<span style="color:{MA20C}">━</span> 20 日线 · <span style="color:{MA50C}">━</span> 50 日线 · 绿 / 红虚线 = 低点连线 · 橙色虚框 = 末端收紧、缩量。</p></div>
  <div class="card" style="margin-top:14px"><h3 style="font-size:15px;margin:0 0 8px">对比速查表</h3>
    <div class="chart-wrap"><table class="tf"><thead><tr><th>看什么</th><th>真箱体（买）</th><th>假箱体（避开 / 走）</th><th>在本项目里看哪里</th><th>等级</th></tr></thead><tbody>{tf}</tbody></table></div></div>
  <div class="two">
    <div class="card kou"><h3>原图口诀，和需要打的折扣</h3>
      <p style="margin:0 0 6px">“真箱体像睡着的狮子（安静、缩量、收窄），假箱体像发疯的猴子（乱跳、巨量、滞涨）。”方向是对的，但：</p><ul>
      <li><b>“5 秒辨真伪”说过头了</b>。上面五条是概率，不是保证。真箱体放量突破后照样会失败，所以止损必须挂（见 <a href="stops.html">止损页</a>）。</li>
      <li><b>“主力出货”是解释，不是能看到的事实</b>。能看到的只有量和价：跌放量、涨缩量、长上影、低点下移。按这些规则执行，不用猜谁在卖。</li>
      <li><b>突破量的门槛</b>：原图写“≥ 1.5 倍均量”，没有给出处；本项目用量比 ≥ 2 倍（20 日均量）算放量，1.5–2 倍只算略放量。</li>
      <li><b>原图没讲位置</b>：同样的宽幅震荡，在底部（第 1 阶段）可能是筑底，在大涨后（第 3 阶段）才是见顶嫌疑。先看 <a href="theories.html#weinstein">温斯坦四阶段</a>。</li>
    </ul></div>
    <div class="card"><h3>怎么用</h3><ol>
      <li>候选股先过一遍表里前四行，三条以上像“假箱体”就划掉。</li>
      <li>买点只在“突破当天”那一行确认：盘中过箱顶不算数，收盘要站稳、靠近最高价，量要放出来。</li>
      <li>已经买了的，出现“冲过箱顶又收回”或“跌回箱体”（候选表“突破后”变红）：按 <a href="breakout.html">真假突破</a> 页的步骤处理，不要死扛。</li>
      <li>放量跌破箱底，不管之前怎么判断，都离场。</li>
    </ol></div>
  </div>
</section>

<section class="blk">
  <h2>三、威科夫 Spring（弹簧效应）洗盘买点</h2>
  <p class="lead">不预测突破，等机构把箱底下面的止损扫掉、恐慌盘洗出去，价格重新收回箱体时做多。像弹簧往下按一下再弹起来，所以叫 Spring（原图写的“春意盎然”是误译）。</p>
  <div class="card chart-card"><div class="chart-wrap">{spring_svg()}</div>
    <p class="cap">示意图，K 线是按形态设定的数据，不是真实股票。红色虚线 = 止损位，灰线 = 20 日均量，橙色虚框 = 二次测试时的缩量。</p></div>
  <div class="two">
    <div class="card"><h3>有效 Spring 的三个条件（都满足才算洗盘，不是真崩）</h3><ol>
      <li><b>背景偏多</b>：上升趋势中途的整理箱体，或长期下跌后的底部吸筹箱体。不是刚从高位暴跌下来的半山腰。</li>
      <li><b>跌破的样子</b>：缩量小幅刺破（低位没人愿意卖）；或者巨量跌破、但当天就拉回箱底上方收盘，留下长下影线（恐慌盘被全部接走）。</li>
      <li><b>二次测试（Test）</b>：收回箱体后几天内再小幅回落去试低点，<b>不破前低、成交量极度萎缩</b>，说明抛压没了。这一步最关键。</li>
    </ol></div>
    <div class="card"><h3>入场与止损</h3><ul>
      <li><b>激进买点 ①</b>：当天跌破箱底、盘中迅速拉回，收盘稳在箱底上方时买。</li>
      <li><b>稳健买点 ②（推荐）</b>：缩量二次测试不破前低，随后出现放量阳线时买。</li>
      <li><b>止损</b>：Spring 刺出的最低点下方一点，避开整数价。再跌破这个低点，说明护盘失败，无条件走。</li>
      <li><b>本项目的规则照样适用</b>：大盘顺风才做；止损离买点不超过 1 个 ADR；每笔只亏账户的 0.5–1%。</li>
    </ul></div>
  </div>
</section>

<section class="blk">
  <h2>四、不同股票被扫多深</h2>
  <p class="lead">流动性越差、市值越小，算法把箱底 / 箱顶刺穿得越深。下表是 Google AI 给的经验范围，没有出处，当量级看。</p>
  <div class="card"><table class="tf"><thead><tr><th>类型</th><th>例子</th><th>典型刺穿幅度</th><th>特点</th></tr></thead><tbody>{tiers}</tbody></table>
    <p class="cap">表里的幅度比止损页默认的缓冲（最低点下方 0.3%–0.5%）大得多，说明缓冲挡不住所有插针；止损总距离仍以 ≤ 1 个 ADR 为上限，被扫后按真假突破页第 ⑤ 步考虑买回。
    高危时段、和其他说法对不上的地方，见 <a href="anti-ai.html">🛡 防止被 AI 洗盘</a> 第四、五节和“核对时发现的问题”。</p></div>
</section>

<p class="src">箱体和威科夫的警示信号、注意事项和参考价值（A–D 级）汇总在 <a href="reliability.html#theories">⚖️ 参数可靠度分级 · 第四节</a>。<br>来源：Google AI 模式生成的两张图（2026-12），原图存在 notes/google-ai/（达瓦斯箱体-原图.png、威科夫Spring-原图.png），原图里的中文有乱码，这里按原意重写，图由程序重画。真假箱体对比来自 Gemini 生成的图（2026-12-29，真假箱体对比-原图.png），图由程序重画，“所处位置”一行和口诀的折扣是核对后补充的。</p>
<footer>仅供学习，不构成投资建议。</footer>
</main>
</body>
</html>"""


if __name__ == "__main__":
    from datetime import datetime
    from pathlib import Path
    Path(__file__).with_name("reports").joinpath("boxes.html").write_text(
        build(datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
