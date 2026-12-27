"""道氏理论 · 波浪理论 · 杯柄 · VCP · Weinstein 四阶段图解：reports/theories.html（主页面底部链接打开）。

原图是 Google AI 生成的三张图（文字有乱码），存在 notes/google-ai/。这里的图由程序重画，K 线是按形态设定的示意数据。
画图工具沿用 boxes_page 的 Chart。
"""
from __future__ import annotations

import html
import math

import numpy as np

from boxes_page import CSS as BOX_CSS, MA20C, MA50C, Chart, _ohlc, _w

CSS = BOX_CSS + """
.diag { display: block; width: 100%; height: auto; }
.diag .ax { stroke: var(--muted); stroke-width: 1.2; }
.diag .up { stroke: var(--up); stroke-width: 3; fill: none; stroke-linecap: round; }
.diag .dn { stroke: var(--down); stroke-width: 3; fill: none; stroke-linecap: round; }
.diag .pt-up { fill: var(--up); } .diag .pt-dn { fill: var(--down); }
.diag .lb { font-size: 13px; font-weight: 700; fill: var(--ink); }
.diag .lb-s { font-size: 11.5px; fill: var(--muted); }
.diag .lb-up { font-size: 12.5px; font-weight: 700; fill: var(--up); }
.diag .lb-dn { font-size: 12.5px; font-weight: 700; fill: var(--down); }
.diag .tide { stroke: var(--accent); stroke-width: 2.4; stroke-dasharray: 8 6; fill: none; }
.diag .wave { stroke: #e0a526; stroke-width: 3; fill: none; }
.diag .ripple { stroke: var(--ink); stroke-width: 1.3; fill: none; opacity: .75; }
.diag .zone { fill: var(--amber); fill-opacity: .12; }
.chart .tl { stroke: var(--accent); stroke-width: 1.6; stroke-dasharray: 6 4; fill: none; }
.chart .wl { font-size: 16px; font-weight: 800; }
.chart .wl.u { fill: var(--up); } .chart .wl.d { fill: var(--down); }
.chart .phase { font-size: 13px; font-weight: 700; }
.chart .ph-u { fill: var(--up); } .chart .ph-d { fill: var(--down); } .chart .ph-a { fill: var(--amber); }
table.tf td.st { font-weight: 700; white-space: nowrap; }
.tw { overflow-x: auto; }
.three { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 14px; }
.letters { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 8px; margin-top: 6px; }
.letters div { background: var(--bg); border-radius: 10px; padding: 8px 12px; font-size: 13.5px; line-height: 1.5; }
.letters b { display: inline-block; width: 22px; height: 22px; line-height: 22px; text-align: center; border-radius: 6px;
  background: var(--accent); color: var(--card); margin-right: 6px; }
.rule { font-size: 13.5px; }
.lead a, .cap a { color: var(--accent); }
@media (max-width: 900px) { .three { grid-template-columns: 1fr; } }
"""


# ---------- 示意数据 ----------
def _path(points, rng, noise=0.6, round_segs=()):
    """按关键点 (第几根, 价格) 连出收盘价；round_segs 里的段用余弦插值（圆底）。"""
    out = []
    for k in range(len(points) - 1):
        (i0, p0), (i1, p1) = points[k], points[k + 1]
        for i in range(i0, i1):
            t = (i - i0) / (i1 - i0)
            if k in round_segs:
                t = (1 - math.cos(math.pi * t)) / 2
            out.append(p0 + (p1 - p0) * t)
    out.append(points[-1][1])
    c = np.array(out) + rng.normal(0, noise, len(out))
    for i, p in points:  # 关键点不加噪声
        c[i] = p
    return c


def _vol(spec, n, rng):
    """spec = [(到第几根为止, 量的倍数), ...]"""
    v, start = np.zeros(n), 0
    for end, m in spec:
        v[start:end + 1] = m * rng.uniform(0.82, 1.18, end + 1 - start)
        start = end + 1
    return v


def _data(points, vspec, seed, noise, wick, round_segs=()):
    rng = np.random.RandomState(seed)
    c = _path(points, rng, noise, round_segs)
    v = _vol(vspec, len(c), rng)
    o, h, l, c, v = _ohlc(list(c), list(v), [wick] * len(c), rng)
    return dict(o=o, h=h, l=l, c=c, v=v, vma=np.array([np.mean(v[max(0, i - 19):i + 1]) for i in range(len(v))]))


def _seg(ch, i0, p0, i1, p1, cls):
    ch.back.append(f'<line x1="{ch.x(i0):.1f}" y1="{ch.y(p0):.1f}" x2="{ch.x(i1):.1f}" y2="{ch.y(p1):.1f}" class="{cls}"/>')


# ---------- 道氏理论：两张线图 ----------
def dow_zigzag_svg() -> str:
    W, H = 560, 300
    pts = [(40, 250, "HL1"), (110, 160, "HH1"), (160, 205, "HL2"), (230, 110, "HH2"), (280, 160, "HL3"), (350, 55, "HH3"),
           (410, 175, "跌破前低"), (460, 125, "LH"), (520, 235, "LL")]
    out = [f'<svg viewBox="0 0 {W} {H}" class="diag" role="img" aria-label="道氏理论：高点抬高、低点抬高与趋势反转">',
           f'<line x1="20" y1="{H - 20}" x2="{W - 10}" y2="{H - 20}" class="ax"/><line x1="20" y1="10" x2="20" y2="{H - 20}" class="ax"/>',
           f'<rect x="372" y="10" width="{W - 382}" height="{H - 30}" rx="8" class="zone"/>']
    for k in range(len(pts) - 1):
        (x0, y0, _), (x1, y1, _) = pts[k], pts[k + 1]
        cls = "up" if k < 5 else "dn"
        out.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" class="{cls}"/>')
    # 虚线：低点连线、高点连线
    out.append('<polyline points="40,250 160,205 280,160" fill="none" stroke="var(--up)" stroke-dasharray="4 4" stroke-width="1.2"/>')
    out.append('<polyline points="110,160 230,110 350,55" fill="none" stroke="var(--up)" stroke-dasharray="4 4" stroke-width="1.2"/>')
    out.append('<line x1="280" y1="160" x2="430" y2="160" stroke="var(--down)" stroke-dasharray="4 4" stroke-width="1.2"/>')
    for k, (x, y, lab) in enumerate(pts):
        up = k <= 5
        out.append(f'<circle cx="{x}" cy="{y}" r="5" class="{"pt-up" if up else "pt-dn"}"/>')
        peak = lab.startswith("HH") or lab == "LH"
        dy = -12 if peak else 22
        out.append(f'<text x="{x}" y="{y + dy}" text-anchor="middle" class="{"lb-up" if up else "lb-dn"}">{lab}</text>')
    out.append('<text x="200" y="40" text-anchor="middle" class="lb-up">上升趋势：HH、HL 一个比一个高</text>')
    out.append('<text x="463" y="32" text-anchor="middle" class="lb-dn">趋势反转</text>')
    out.append('<text x="463" y="50" text-anchor="middle" class="lb-s">跌破前低 → 出现 LH、LL</text>')
    out.append("</svg>")
    return "".join(out)


def dow_tiers_svg() -> str:
    W, H = 560, 300
    xs = np.arange(0, 521, 2)
    tide = 255 - xs * 0.33
    wave = tide - 30 * np.sin(xs / 52)
    rng = np.random.RandomState(3)
    ripple = wave - 7 * np.sin(xs / 6.5) + rng.normal(0, 1.6, len(xs))
    pl = lambda ys: " ".join(f"{x + 25:.0f},{y:.1f}" for x, y in zip(xs, ys))  # noqa: E731
    out = [f'<svg viewBox="0 0 {W} {H}" class="diag" role="img" aria-label="道氏理论三级趋势：潮汐、波浪、涟漪">',
           f'<line x1="20" y1="{H - 20}" x2="{W - 10}" y2="{H - 20}" class="ax"/><line x1="20" y1="10" x2="20" y2="{H - 20}" class="ax"/>',
           f'<polyline points="{pl(ripple)}" class="ripple"/>',
           f'<polyline points="{pl(wave)}" class="wave"/>',
           f'<polyline points="{pl(tide)}" class="tide"/>',
           '<text x="40" y="36" class="lb" fill="var(--accent)"><tspan fill="var(--accent)">━ ━ 大趋势（潮汐）</tspan></text>',
           '<text x="40" y="54" class="lb-s">主要趋势，一年以上，有时数年，决定牛熊</text>',
           '<text x="40" y="78" class="lb"><tspan fill="#e0a526">━━ 中级调整（波浪）</tspan></text>',
           '<text x="40" y="96" class="lb-s">次级趋势，几周到几个月，回撤主趋势涨幅的 1/3–2/3</text>',
           '<text x="40" y="120" class="lb">─ 日常波动（涟漪）</text>',
           '<text x="40" y="138" class="lb-s">小趋势，几天到三周以内，大多是噪音</text>',
           "</svg>"]
    return "".join(out)


# ---------- 波浪理论 ----------
def elliott_svg() -> str:
    P = [(0, 100), (10, 118), (16, 108), (32, 150), (40, 138), (50, 162), (58, 142), (64, 152), (76, 126), (84, 136)]
    d = _data(P, [(10, 1.1), (16, 0.65), (32, 1.8), (40, 0.65), (50, 1.15), (58, 1.3), (64, 0.75), (76, 1.6), (84, 0.9)],
              seed=5, noise=0.9, wick=1.6)
    ch = Chart(d, 92, 182, PH=420, VH=110, PADR=74)
    ch.grid(10)
    # 推动浪 / 调整浪的背景区和标题
    ch.back.append(f'<rect x="{ch.x(0) - ch.slot / 2:.1f}" y="4" width="{ch.x(50) - ch.x(0) + ch.slot:.1f}" height="{ch.PH - 8}" rx="6" fill="var(--up)" fill-opacity=".05"/>')
    ch.back.append(f'<rect x="{ch.x(51) - ch.slot / 2:.1f}" y="4" width="{ch.x(84) - ch.x(51) + ch.slot:.1f}" height="{ch.PH - 8}" rx="6" fill="var(--down)" fill-opacity=".05"/>')
    ch.text(ch.x(4), 24, "推动浪 1-2-3-4-5", "phase ph-u", anchor="start")
    ch.text(ch.x(83), 24, "调整浪 A-B-C", "phase ph-d", anchor="end")
    # 浪的骨架线
    for k in range(len(P) - 1):
        (i0, p0), (i1, p1) = P[k], P[k + 1]
        _seg(ch, i0, p0, i1, p1, "tl")
    # 第 4 浪不能跌进第 1 浪顶部：画一条参考虚线
    ch.hline(118, 10, 46, "edge", "第 1 浪顶 118：第 4 浪低点不能跌破", anchor="end", dx=0, dy=-6)
    ch.candles()
    ch.line(d["vma"], "var(--muted)", vol=True, width=1.4)
    labels = [(10, 118, "①", "u", -12), (16, 108, "②", "u", 26), (32, 150, "③", "u", -12), (40, 138, "④", "u", 26),
              (50, 162, "⑤", "u", -12), (58, 142, "Ⓐ", "d", 26), (64, 152, "Ⓑ", "d", -12), (76, 126, "Ⓒ", "d", 26)]
    for i, p, t, k, dy in labels:
        yy = ch.y(d["h"][i] if dy < 0 else d["l"][i]) + dy
        ch.text(ch.x(i), yy, t, f"wl {k}")
    ch.note(ch.x(5), ch.y(110), ch.x(0), ch.y(134), "① 浪：建仓启动", ["少数人先买，量温和放大"], "buy")
    ch.note(ch.x(16), ch.y(106.5), ch.x(16) + 14, ch.y(102.5), "② 浪：缩量回踩", ["不跌破 ① 浪起点"], "info")
    ch.note(ch.x(24), ch.y(130), ch.x(6), ch.y(176), "③ 浪：主升浪", ["通常最强最长、量最大", "规则：不能是 1、3、5 里最短的"], "buy")
    ch.note(ch.x(40), ch.y(136), ch.x(31), ch.y(132.5), "④ 浪：横盘整理 / 回吐", ["低点不碰 ① 浪顶（不重叠）"], "info")
    ch.note(ch.x(50), ch.y(d["h"][50]) - 30, ch.x(50) - 120, ch.y(181), "⑤ 浪：冲顶背离", ["价格新高、量比 ③ 浪小（量价背离）"], "warn")
    ch.note(ch.x(64), ch.y(d["h"][64]) - 30, ch.x(64) - 10, ch.y(176), "Ⓑ 浪：反弹诱多", ["看似重新上涨，其实是多头陷阱"], "warn")
    ch.note(ch.x(76), ch.y(d["l"][76]) + 34, ch.x(55), ch.y(121), "Ⓒ 浪：加速杀跌", ["恐慌盘涌出，量放大，调整收尾"], "sell")
    ch.note(ch.x(26), ch.vy(d["v"][26]), ch.x(26) - 210, ch.PH + ch.GAP + 6, "③ 浪放量爆发", [], "buy")
    ch.note(ch.x(46), ch.vy(d["v"][46]), ch.x(42), ch.PH + ch.GAP + 6, "⑤ 浪量比 ③ 浪小", [], "warn")
    ch.note(ch.x(72), ch.vy(d["v"][72]), ch.x(72) - 160, ch.PH + ch.GAP + 6, "Ⓒ 浪恐慌放量", [], "sell")
    return ch.svg("艾略特波浪 5 浪推动 + 3 浪调整示意图")


# ---------- 杯柄 ----------
def cup_svg() -> str:
    P = [(0, 78), (8, 100), (28, 76), (48, 99), (54, 92), (58, 98.5), (59, 104), (70, 116)]
    d = _data(P, [(8, 1.3), (16, 1.15), (28, 0.8), (40, 0.7), (48, 1.0), (54, 0.45), (58, 0.5), (59, 2.3), (70, 1.3)],
              seed=9, noise=0.7, wick=1.2, round_segs=(1, 2))
    d["h"][49:59] = np.minimum(d["h"][49:59], 99.4)
    d["l"][49:59] = np.maximum(d["l"][49:59], 91.2)
    ch = Chart(d, 64, 120, PH=380, VH=110, PADR=74)
    ch.grid(10)
    # 杯形参考弧
    pts = " ".join(f"{ch.x(i):.1f},{ch.y(100 - 24 * math.sin(math.pi * (i - 8) / 40)) + 18:.1f}" for i in range(8, 49))
    ch.back.append(f'<polyline points="{pts}" class="tl"/>')
    ch.hline(99.6, 34, 66, "edge", "买点：柄部最高点 + 0.10", dy=-6)
    ch.rect(49, 58, 0, 0, "hl", vol=True)
    ch.rect(49, 58, 91, 99.5, "hl")
    ch.candles()
    ch.line(d["vma"], "var(--muted)", vol=True, width=1.4)
    ch.note(ch.x(8), ch.y(d["h"][8]), ch.x(0), ch.y(114), "左杯沿", ["之前已经涨了 30% 以上"], "info")
    ch.note(ch.x(28), ch.y(74.5), ch.x(22), ch.y(71.5), "杯身：圆底，不是尖 V", ["回撤 12%–33%，7–65 周"], "info")
    ch.note(ch.x(48), ch.y(d["h"][48]), ch.x(30), ch.y(116), "右杯沿", ["回到接近左杯沿的高度"], "info")
    ch.note(ch.x(55), ch.y(91), ch.x(46), ch.y(87.5), "杯柄：向下漂移、缩量", ["回撤 8%–12%，在杯子上半部"], "warn")
    ch.note(ch.x(59), ch.y(d["h"][59]) - 2, ch.x(59) - 20, ch.y(119.5), "突破买入点（Pivot）", ["放量突破柄部高点"], "buy")
    ch.note(ch.x(59), ch.vy(d["v"][59]), ch.x(59) - 230, ch.PH + ch.GAP + 6, "突破量比均量高 40%–50% 以上", [], "buy")
    ch.note(ch.x(53), ch.vy(d["v"][53]), ch.x(30), ch.PH + ch.GAP + 44, "柄部成交量枯竭", [], "warn")
    return ch.svg("O'Neil 杯柄形态示意图")


# ---------- VCP ----------
def vcp_svg() -> str:
    P = [(0, 72), (6, 100), (16, 75), (26, 97), (33, 85.4), (40, 95), (45, 89.3), (49, 94), (55, 93.6), (56, 99.5), (66, 112)]
    d = _data(P, [(6, 1.4), (16, 1.3), (26, 1.0), (33, 0.85), (40, 0.7), (45, 0.55), (55, 0.35), (56, 2.4), (66, 1.4)],
              seed=4, noise=0.6, wick=1.1)
    d["h"][49:56] = np.minimum(d["h"][49:56], 94.9)
    d["l"][49:56] = np.maximum(d["l"][49:56], 92.4)
    for i, p in ((6, 100), (26, 97), (40, 95)):
        d["h"][i] = p
    for i, p in ((16, 75), (33, 85.4), (45, 89.3)):
        d["l"][i] = p
    ch = Chart(d, 62, 116, PH=380, VH=110, PADR=74)
    ch.grid(10)
    _seg(ch, 6, 100, 56, 94.2, "tl")
    _seg(ch, 16, 75, 56, 93.0, "tl")
    ch.hline(95.1, 40, 66, "edge", "买点：最后一次收缩的高点", anchor="end", dx=0, dy=16)
    ch.rect(49, 55, 92.2, 95.0, "hl")
    ch.rect(45, 55, 0, 0, "hl", vol=True)
    ch.candles()
    ch.line(d["vma"], "var(--muted)", vol=True, width=1.4)
    for (ih, ph), (il, pl), lab, dx in (((6, 100), (16, 75), "T1：−25%", -14), ((26, 97), (33, 85.4), "T2：−12%", -8),
                                        ((40, 95), (45, 89.3), "T3：−6%", -6)):
        ch.text(ch.x(il) + 14, ch.y(pl) + 40, lab, "phase ph-d")
    ch.note(ch.x(52), ch.y(95.2), ch.x(37), ch.y(111), "收缩到极致 / 低风险提前买区", ["Tightness / Cheat area：振幅很小"], "warn")
    ch.note(ch.x(56), ch.y(d["h"][56]) - 2, ch.x(56) + 4, ch.y(88), "突破买入点（Pivot）", ["放量突破收缩高点"], "buy")
    ch.note(ch.x(0), ch.y(80), ch.x(0), ch.y(70.5), "前面先有一段大涨", [], "info")
    ch.note(ch.x(52), ch.vy(d["v"][52]), ch.x(20), ch.PH + ch.GAP + 36, "成交量枯竭（Volume dry-up）", [], "warn")
    ch.note(ch.x(56), ch.vy(d["v"][56]), ch.x(56) + 16, ch.PH + ch.GAP + 6, "放量突破", [], "buy")
    return ch.svg("Minervini VCP 波动收缩形态示意图")


# ---------- Weinstein 四阶段（周线）----------
W_WARM = 30  # 前面 30 周只用来算 30 周线，不画


def weinstein_data():
    rng = np.random.RandomState(11)
    P = [(-30, 55), (-15, 49), (0, 45),
         (4, 41.5), (9, 47.4), (14, 42), (19, 47.7), (24, 41.3), (29, 46.6), (34, 42.4), (39, 47.6), (42, 46.6),
         (43, 51.5), (50, 58), (56, 66.5), (60, 61.5), (64, 57.5), (70, 70), (76, 83), (80, 92),
         (84, 99), (88, 88), (92, 97.5), (96, 86.5), (100, 98.5), (104, 87), (107, 96), (111, 86.5),
         (113, 80), (117, 72.5), (121, 83.5), (125, 74), (130, 67), (135, 63), (139, 60)]
    P = [(i + W_WARM, p) for i, p in P]
    c = _path(P, rng, noise=0.7)
    n = len(c)
    V = [(42, 0.55), (43, 2.7), (56, 1.35), (64, 0.62), (80, 1.25), (112, 1.65), (139, 1.0)]
    v = np.r_[rng.uniform(0.8, 1.2, W_WARM), _vol([(e, m) for e, m in V], n - W_WARM, rng)]
    for i in (7 + W_WARM, 22 + W_WARM):   # 第 1 阶段偶尔放量
        v[i] *= 1.9
    o, h, l, c, v = _ohlc(list(c), list(v), list(np.asarray(c) * 0.03), rng)
    ma = np.array([np.mean(c[max(0, i - 29):i + 1]) for i in range(n)])
    vma = np.array([np.mean(v[max(0, i - 9):i + 1]) for i in range(n)])
    sl = slice(W_WARM, n)
    d = dict(o=o[sl], h=h[sl], l=l[sl], c=c[sl], v=v[sl], ma=ma[sl], vma=vma[sl])
    # 箱体边界画整齐：第 1 阶段 41–48.3，第 3 阶段 85.6–99.6
    d["h"][:43] = np.minimum(d["h"][:43], 48.2)
    d["l"][:43] = np.maximum(d["l"][:43], 40.6)
    d["l"][81:113] = np.maximum(d["l"][81:113], 85.7)
    d["h"][81:113] = np.minimum(d["h"][81:113], 99.5)
    return d


def weinstein_svg() -> str:
    d = weinstein_data()
    ch = Chart(d, 34, 112, PH=440, VH=120, PADR=78)
    ch.grid(10)
    stages = [(0, 42, "第 1 阶段：筑底", "var(--muted)", "phase", "均线走平，箱体震荡：观望不买"),
              (43, 80, "第 2 阶段：上升", "var(--up)", "phase ph-u", "均线向上，放量突破：买入持有"),
              (81, 112, "第 3 阶段：做头", "var(--amber)", "phase ph-a", "均线走平，高位宽幅震荡：分批卖"),
              (113, ch.n - 1, "第 4 阶段：下跌", "var(--down)", "phase ph-d", "均线向下：不抄底")]
    for i0, i1, t, col, cls, sub in stages:
        x0, x1 = ch.x(i0) - ch.slot / 2, ch.x(i1) + ch.slot / 2
        ch.back.append(f'<rect x="{x0:.1f}" y="4" width="{x1 - x0:.1f}" height="{ch.PH - 8}" rx="6" fill="{col}" fill-opacity=".06"/>')
        if i0:
            ch.back.append(f'<line x1="{x0:.1f}" x2="{x0:.1f}" y1="4" y2="{ch.H}" stroke="{col}" stroke-opacity=".5" stroke-dasharray="3 4"/>')
        ch.text((x0 + x1) / 2, 24, t, cls)
        ch.text((x0 + x1) / 2, 40, sub, "edgelbl")
    ch.hline(48.3, 0, 46, "edge", "阻力 48.3", dy=-6)
    ch.hline(40.5, 0, 42, "edge", "支撑 40.5", dy=15)
    ch.hline(99.6, 81, 112, "edge", "阻力 99.6", anchor="end", dx=0, dy=-6)
    ch.hline(85.6, 81, 117, "stopl", "第 3 阶段支撑 85.6", anchor="start", dx=0, dy=15)
    ch.line(d["ma"], "#e0a526", width=2.6)
    ch.line(d["vma"], "var(--muted)", vol=True, width=1.4)
    ch.candles()
    ch.front.append(f'<text x="{ch.x(66):.1f}" y="{ch.y(d["ma"][66]) + 22:.1f}" class="lg" fill="#e0a526" font-weight="700">30 周均线（≈150 日线）</text>')
    ch.endlabel(d["vma"], "var(--muted)", "10 周均量", vol=True, dy=-12)
    k3 = next(i for i in range(81, 113) if d["c"][i] < d["ma"][i])
    ch.note(ch.x(43), ch.y(d["h"][43]) - 2, ch.x(10), ch.y(76), "买点 ①：放量突破阻力",
            ["同时站上 30 周线，均线开始拐头向上", "止损放在箱体里、30 周线下方"], "buy")
    ch.note(ch.x(64), ch.y(d["l"][64]) + 2, ch.x(61), ch.y(46), "买点 ②：缩量回踩不破（加仓）",
            ["回到突破位或 30 周线附近又转强", "第一次回踩最好，越往后越不可靠"], "buy")
    ch.note(ch.x(k3), ch.y(d["c"][k3]), ch.x(39), ch.y(105.3), "卖点 ①：第 3 阶段收盘跌破 30 周线",
            ["冲高无力、均线走平：先卖一半，收紧止损"], "warn")
    ch.note(ch.x(113), ch.y(d["c"][113]), ch.x(82), ch.y(66), "卖点 ②：跌破第 3 阶段支撑",
            ["进入第 4 阶段：剩下的全部卖出"], "sell")
    ch.note(ch.x(121), ch.y(d["h"][121]) + 2, ch.x(108), ch.y(50), "反抽 30 周线不过",
            ["没卖的最后离场机会，不是买点"], "sell")
    ch.note(ch.x(43), ch.vy(d["v"][43]), ch.x(18), ch.PH + ch.GAP + 6, "突破周的量 ≥ 前几周均量 2 倍", [], "buy")
    ch.note(ch.x(20), ch.vy(d["v"][20]), ch.x(2), ch.PH + ch.GAP + 50, "筑底时量低迷", [], "info")
    ch.note(ch.x(62), ch.vy(d["v"][62]), ch.x(54), ch.PH + ch.GAP + 76, "回踩缩量", [], "info")
    ch.note(ch.x(95), ch.vy(d["v"][95]), ch.x(72), ch.PH + ch.GAP + 6, "高位放量、价格涨不动", [], "warn")
    ch.note(ch.x(127), ch.vy(d["v"][127]), ch.x(114), ch.PH + ch.GAP + 6, "下跌不需要放量", [], "sell")
    return ch.svg("Weinstein 四阶段示意图（周线 + 30 周均线）")


W_TABLE = [
    ("第 1 阶段 筑底", "走平", "在均线上下来回，箱体震荡", "低迷，偶尔放量", "观望。加进观察名单，标好阻力位"),
    ("第 2 阶段 上升", "拐头向上", "在均线上方，高点低点不断抬高", "上涨放量、回调缩量；突破周 ≥ 2 倍", "唯一的买入阶段：突破买、第一次回踩加仓"),
    ("第 3 阶段 做头", "走平", "在均线上下宽幅震荡，跌破又收回", "高位放大，价格涨不上去", "不开新仓。持仓先卖一半、止损收紧到均线下"),
    ("第 4 阶段 下跌", "向下", "在均线下方，反弹到均线就被打回", "不需要放量也会一直跌", "不碰、不抄底。剩下的全部卖出"),
]


# ---------- 五合一：5 步看盘流程（日线）----------
F_WARM = 200   # 前 200 根只用来算 200 日线
MA200C = "#9b8ae0"


def five_data():
    rng = np.random.RandomState(21)
    P = [(-200, 30), (-100, 38), (0, 50),
         (12, 55), (20, 58), (28, 63.5), (38, 71.6),            # 第 2 阶段上涨
         (48, 61), (60, 71.2), (68, 65.6), (78, 70.8), (85, 68.8), (89, 70.5), (91, 68.4), (93, 70.2),  # VCP 底
         (95, 73.4), (104, 81), (110, 86.5), (116, 82), (119, 88), (128, 96.5), (136, 101), (141, 98.5),
         (144, 99.5), (147, 93.5), (149, 92)]
    P = [(i + F_WARM, p) for i, p in P]
    c = _path(P, rng, noise=0.45)
    n = len(c)
    V = [(37, 1.0), (48, 1.15), (60, 0.85), (68, 0.75), (78, 0.6), (90, 0.42), (91, 0.5), (93, 0.45), (94, 0.45),
         (95, 2.5), (104, 1.4), (110, 1.2), (116, 0.7), (119, 1.6), (136, 1.2), (149, 1.3)]
    v = np.r_[rng.uniform(0.8, 1.2, F_WARM), _vol(V, n - F_WARM, rng)]
    o, h, l, c, v = _ohlc(list(c), list(v), list(np.asarray(c) * 0.018), rng)
    ma = lambda k: np.array([np.mean(c[max(0, i - k + 1):i + 1]) for i in range(n)])  # noqa: E731
    vma = np.array([np.mean(v[max(0, i - 49):i + 1]) for i in range(n)])
    sl = slice(F_WARM, n)
    d = dict(o=o[sl], h=h[sl], l=l[sl], c=c[sl], v=v[sl], ma20=ma(20)[sl], ma50=ma(50)[sl], ma200=ma(200)[sl], vma=vma[sl])
    # 三次收缩的高低点画整齐；Spring：盘中跌破第 3 次收缩低点约 1.5%，收盘收回
    for i, p in ((38, 71.9), (60, 71.4), (78, 71.0)):
        d["h"][i] = p
    d["h"][79:95] = np.minimum(d["h"][79:95], 70.9)
    for i, p in ((48, 61.0), (68, 65.4), (85, 68.6)):
        d["l"][i] = p
    d["l"][86:95] = np.maximum(d["l"][86:95], 68.7)
    d["o"][91], d["c"][91], d["l"][91], d["h"][91] = 69.2, 69.6, 67.6, 69.9
    return d


def five_svg() -> str:
    d = five_data()
    ch = Chart(d, 36, 106, PH=460, VH=120, PADR=96)
    ch.grid(10)
    ch.rect(38, 94, 60, 72.3, "box")
    for (ih, ph), (il, pl), lab in (((38, 71.9), (48, 61.0), "① −15%"), ((60, 71.4), (68, 65.4), "② −8%"),
                                    ((78, 71.0), (85, 68.6), "③ −3%")):
        ch.text(ch.x(il), ch.y(pl) + 18, lab, "phase ph-d")
    ch.text(ch.x(38) + 4, ch.y(72.3) - 7, "③ 找结构：蓄力箱体 / VCP（回调一次比一次浅）", "boxlbl", anchor="start")
    ch.hline(70.95, 78, 100, "edge")
    ch.rect(86, 94, 0, 0, "hl", vol=True)
    stop = 67.6 * 0.996
    ch.hline(stop, 89, 124, "stopl", "止损：Spring 低点下方 0.3–0.5%", anchor="end", dx=0, dy=15)
    ch.line(d["ma200"], MA200C, width=2.2)
    ch.line(d["ma50"], MA50C, width=2.2)
    ch.line(d["ma20"], MA20C, width=2.2)
    ch.line(d["vma"], MA50C, vol=True, width=1.5)
    ch.candles()
    for key, col, t in (("ma20", MA20C, "20 日线"), ("ma50", MA50C, "50 日线"), ("ma200", MA200C, "200 日线")):
        ch.front.append(f'<text x="{ch.W - ch.PADR + 34:.1f}" y="{ch.y(d[key][-1]) + 4:.1f}" class="lg" fill="{col}" font-weight="700">{t}</text>')
    ch.endlabel(d["vma"], MA50C, "50 日均量", vol=True, dy=-12)
    # ① 不在图上：画一个没有引线的说明框
    t1, s1 = "① 看大势：先看 QQQ / SPY（不在这张图上）", "指数在向上的均线上方才做；红灯空仓"
    bw = max(_w(t1, 12.5), _w(s1, 11.5)) + 18
    ch.front.append(f'<g class="k-info"><rect x="{ch.x(0):.1f}" y="{ch.y(104):.1f}" width="{bw:.1f}" height="44" rx="7" class="nb"/>'
                    f'<text x="{ch.x(0) + 9:.1f}" y="{ch.y(104) + 20:.1f}" class="nt">{t1}</text>'
                    f'<text x="{ch.x(0) + 9:.1f}" y="{ch.y(104) + 36:.1f}" class="ns">{s1}</text></g>')
    ch.note(ch.x(22), ch.y(d["ma200"][22]), ch.x(6), ch.y(92), "② 定阶段：第 2 阶段",
            ["价格在 150 / 200 日线上方，200 日线向上", "比大盘强（RS 线向上）"], "info")
    ch.note(ch.x(91), ch.y(67.6), ch.x(58), ch.y(57), "④ 可选：Spring 假跌破",
            ["盘中跌破收缩低点 1–2%，当天收回"], "warn")
    ch.note(ch.x(95), ch.y(d["h"][95]) - 2, ch.x(66), ch.y(86), "④ 扣扳机：突破买入",
            ["放量突破最后一次收缩的高点（灰色虚线）"], "buy")
    ch.note(ch.x(119), ch.y(d["l"][119]) + 2, ch.x(100), ch.y(60.5), "⑤ 赚了才加仓（金字塔）",
            ["回踩 20 日线后再次转强；加的量比第一笔小", "加之前先把第一笔止损移到成本"], "buy")
    ch.note(ch.x(147), ch.y(d["c"][147]) + 3, ch.x(122), ch.y(78), "⑤ 卖剩下的",
            ["Q：收盘跌破 10 / 20 日线", "持有几个月的才用 50 日线"], "sell")
    ch.note(ch.x(100), ch.y(d["h"][100]) - 2, ch.x(78), ch.y(100), "⑤ 涨 3–5 天先卖 1/3–1/2",
            ["止损移到成本"], "sell")
    ch.note(ch.x(89), ch.vy(d["v"][89]), ch.x(42), ch.PH + ch.GAP + 8, "箱体末端缩量 < 50 日均量一半", [], "warn")
    ch.note(ch.x(95), ch.vy(d["v"][95]), ch.x(97), ch.PH + ch.GAP + 6, "突破日量 ≥ 50 日均量 1.5 倍（越大越好）", [], "buy")
    return ch.svg("五合一看盘流程示意图：大势、阶段、结构、扳机、风控")


FIVE_STEPS = [
    ("① 看大势", "Livermore（思想）", "指数在 50 日和 200 日线上、50 日线向上；绿灯满仓、黄灯轻仓、红灯空仓",
     "Livermore 那个年代不用均线，他的贡献是“顺着阻力最小的方向”。“满仓”不适合小资金",
     "QQQ 在向上的 10 / 20 日线上方 = 绿灯（更快）；200 日线和回撤做深跌预警。绿灯也按每笔 0.5–1% 风险定仓位"),
    ("② 定阶段", "Weinstein + Minervini", "价格在 150 / 200 日线上，200 日线向上，RS 跑赢大盘 85% 以上",
     "这几条其实是 Minervini 的趋势模板（Trend Template）。RS 门槛：Minervini ≥70，O'Neil ≥80，85 没有出处",
     "1 / 3 / 6 个月涨幅任一项进前 3%（约 97 分位，比 85 严）+ 候选名下的 Weinstein 阶段标签 + RS_SPY / RS_QQQ 两列"),
    ("③ 找结构", "Darvas + Minervini", "VCP 回调 15% → 8% → 3%，末端量缩到 50 日均量一半以下",
     "数字是举例，不是规定；“一半以下”是经验值（C 级）",
     "排序里的紧致度（10 日振幅 ÷ ADR）和量缩（5 日均量 ÷ 50 日均量）"),
    ("④ 扣扳机", "Wyckoff + 突破", "可以等 Spring 假跌破；美东 10:00 后突破箱顶，量 ≥ 50 日均量 1.5 倍",
     "Spring 是可选的额外买点，不是“最高优先级”。等到 10:00（荷兰 16:00）能躲开盘噪音，但会买得更高，和 Q 的做法不同",
     "Q：突破开盘区间高点（1 / 5 / 60 分钟）就买。量比列 ≥2×（对比前 20 日均量）标绿"),
    ("⑤ 控生死", "Livermore（加仓）+ 风控", "1.5% 缓冲止损、单笔亏损 ≤1%；赚了金字塔加仓；跌破 50 日线分批离场",
     "1.5% 缓冲比本项目宽 3–5 倍；50 日线是持有几个月的做法",
     "止损在当天最低点下方 0.3–0.5% 冷门价、不超过 1 个 ADR；每笔风险 0.5%（前 30 笔）；3–5 天卖 1/3–1/2，剩下的收盘跌破 10 / 20 日线走"),
]


CANSLIM = [
    ("C", "当季每股收益大增（Current earnings）"),
    ("A", "年度收益持续增长（Annual earnings）"),
    ("N", "新产品、新管理层、股价创新高（New）"),
    ("S", "供求：流通股数、成交量（Supply & demand）"),
    ("L", "领涨股，不买落后股（Leader or laggard）"),
    ("I", "机构认同、机构在买（Institutional sponsorship）"),
    ("M", "大盘方向（Market direction）"),
]

SUMMARY = [
    ("道氏理论（Dow）", "高点、低点一个比一个高 = 上升趋势", "潮汐 / 波浪 / 涟漪三级趋势", "顺着大趋势做；趋势没被破坏前，不轻易说见顶"),
    ("波浪理论（Elliott）", "5 浪推动 + 3 浪调整", "群众心理和情绪的周期", "参与主升 3 浪，防 C 浪杀跌；数浪很主观，只当参考"),
    ("欧奈尔（O'Neil）", "杯柄等底部形态 + CAN SLIM", "U 形杯身 + 柄部缩量 + 放量突破买点", "基本面选股 + 形态突破，抓强势股的主升段"),
    ("温斯坦（Weinstein）", "四阶段：筑底 → 上升 → 做头 → 下跌", "30 周线的方向 + 价格在线上还是线下 + 突破量", "只在第 2 阶段买，第 3 阶段减仓，第 4 阶段不碰"),
    ("米勒维尼（Minervini）", "VCP 波动收缩形态", "2–4 次越来越小的回调 + 成交量枯竭", "在阻力最小的地方突破买入，止损近、盈亏比高"),
]


def build(generated: str) -> str:
    letters = "".join(f"<div><b>{k}</b>{html.escape(v)}</div>" for k, v in CANSLIM)
    ft = "".join(f'<tr><td class="st">{a}</td><td>{b}</td><td>{c}</td><td>{e}</td><td>{f}</td></tr>' for a, b, c, e, f in FIVE_STEPS)
    wt = "".join(f'<tr><td class="st">{a}</td><td>{b}</td><td>{c}</td><td>{e}</td><td>{f}</td></tr>' for a, b, c, e, f in W_TABLE)
    summ = "".join(f"<tr><td>{a}</td><td>{html.escape(b)}</td><td>{html.escape(c)}</td><td>{html.escape(e)}</td></tr>" for a, b, c, e in SUMMARY)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>道氏理论 · 波浪理论 · 杯柄 · VCP · 四阶段 · 五合一图解</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>📈 道氏理论 · 波浪理论 · 杯柄 · VCP · 四阶段 · 五合一图解</h1>
    <p>从“什么是趋势”到“在哪里买”：五套经典方法的核心图形，以及把它们串起来的 5 步流程 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<section class="blk">
  <h2>一、道氏理论（Dow Theory）：趋势怎么定义</h2>
  <p class="lead">技术分析的源头，来自查尔斯·道（Charles Dow）19 世纪末的文章。核心只有一句：上升趋势就是高点不断抬高、低点也不断抬高。</p>
  <div class="two" style="margin-top:0">
    <div class="card"><h3>1. 高点抬高、低点抬高</h3>{dow_zigzag_svg()}
      <ul class="rule">
        <li><b>上升趋势</b>：不断创出更高的高点（HH，Higher High），回调低点也不破前低、一个比一个高（HL，Higher Low）。</li>
        <li><b>反转信号</b>：跌破前一个低点，HL 不再抬高；接着出现更低的高点（LH，Lower High）和更低的低点（LL，Lower Low）。</li>
      </ul></div>
    <div class="card"><h3>2. 三级趋势：潮汐、波浪、涟漪</h3>{dow_tiers_svg()}
      <ul class="rule">
        <li><b>大趋势（潮汐，Primary）</b>：一年以上，有时数年，决定牛市还是熊市。</li>
        <li><b>中级调整（波浪，Secondary）</b>：逆着大趋势的回调或反弹，几周到几个月，通常回撤上一段主趋势涨幅的 <b>1/3–2/3</b>。</li>
        <li><b>日常波动（涟漪，Minor）</b>：几天到三周以内，大多是噪音，不用来判断方向。</li>
      </ul></div>
  </div>
  <p class="cap">和本项目的关系：首页“大盘环境”看 QQQ 在不在向上的 10 / 20 日线之上，相当于看中级趋势；“大盘深跌预警”看 200 日线和回撤，相当于看大趋势。</p>
</section>

<section class="blk">
  <h2>二、波浪理论（Elliott Wave）：5 浪推动 + 3 浪调整</h2>
  <p class="lead">艾略特（Ralph Nelson Elliott）1930 年代提出：市场情绪像海浪一样有节奏，一个完整周期是 5 浪上涨 + 3 浪调整。</p>
  <div class="card chart-card"><div class="chart-wrap">{elliott_svg()}</div>
    <p class="cap">示意图，K 线是按形态设定的数据，不是真实股票。虚线是浪的骨架，灰线是 20 日均量。</p></div>
  <div class="two">
    <div class="card"><h3>三条硬规则（违反就说明数错了）</h3><ol>
      <li>② 浪的低点不能跌破 ① 浪的起点。</li>
      <li>③ 浪不能是 ①、③、⑤ 三个推动浪里最短的（通常是最长、最猛的）。</li>
      <li>④ 浪的低点不能跌进 ① 浪的价格区间（不能和 ① 浪顶重叠）。</li>
    </ol></div>
    <div class="card"><h3>实际怎么用</h3><ul>
      <li><b>数浪很主观</b>：同一张图不同人数法不同，事后才看得清。只用来提醒自己“涨了很多浪，可能到后段了”。</li>
      <li><b>⑤ 浪的警告</b>：价格创新高，但成交量、动量比 ③ 浪弱（背离），是该收紧止损的时候。</li>
      <li><b>Qullamaggie 不数浪</b>：他只看动量、整理和突破。本项目的买卖规则不用波浪理论。</li>
    </ul></div>
  </div>
</section>

<section class="blk">
  <h2>三、欧奈尔（William O'Neil）：杯柄形态 + CAN SLIM</h2>
  <p class="lead">O'Neil 研究了历史上的大牛股，在《笑傲股市》（How to Make Money in Stocks）里总结出杯柄等底部形态，并把选股条件归纳成 CAN SLIM。完整笔记见 <a href="canslim.html">📘 O'Neil CAN SLIM 笔记</a>。</p>
  <div class="card chart-card"><div class="chart-wrap">{cup_svg()}</div>
    <p class="cap">示意图，K 线是按形态设定的数据，不是真实股票。虚线弧 = 杯形，橙色虚框 = 柄部和柄部缩量。</p></div>
  <div class="card" style="margin-top:14px"><h3>CAN SLIM 选股七条（要同时满足）</h3><div class="letters">{letters}</div></div>
</section>

<section class="blk">
  <h2>四、米勒维尼（Mark Minervini）：VCP 波动收缩形态</h2>
  <p class="lead">Minervini 是 1997 年美国投资冠军赛（US Investing Championship）冠军。他把杯柄、箱体这些底部细化成 VCP（Volatility Contraction Pattern）：每次回调的幅度一次比一次小，量也越来越少，最后在阻力最小的地方突破。</p>
  <div class="card chart-card"><div class="chart-wrap">{vcp_svg()}</div>
    <p class="cap">示意图，K 线是按形态设定的数据，不是真实股票。两条虚线是收敛的高点线和低点线。</p></div>
  <div class="two">
    <div class="card"><h3>看什么</h3><ul>
      <li><b>回调一次比一次浅</b>：例如 −25% → −12% → −6%。常见 2–4 次收缩。</li>
      <li><b>成交量一次比一次少</b>：最后一段几乎没人卖（Volume dry-up）。</li>
      <li><b>买点</b>：放量突破最后一次收缩的高点（Pivot）；止损放在最后一次收缩的低点下面，所以很近。</li>
    </ul></div>
    <div class="card"><h3>和 Qullamaggie 的关系</h3><ul>
      <li>Q 的“大涨后缩量横盘、振幅越来越窄”和 VCP 是同一个意思。</li>
      <li>首页候选的排序里有<b>紧致度</b>（10 日振幅 ÷ ADR）和<b>量缩</b>（5 日均量 ÷ 50 日均量），就是在量化“收缩”和“枯竭”。</li>
      <li>入场时 Q 用盘中开盘区间高点，Minervini 用 Pivot 价；止损都放在最近的低点，原则相同。</li>
    </ul></div>
  </div>
</section>

<section class="blk" id="weinstein">
  <h2>五、温斯坦（Stan Weinstein）：四阶段分析</h2>
  <p class="lead">Weinstein 在 1988 年的《Secrets for Profiting in Bull and Bear Markets》里，用<b>周线和 30 周均线</b>把一只股票的一生分成四个阶段。最大的用处是一眼看出“现在该不该碰”：只在第 2 阶段买，第 3 阶段开始卖，第 4 阶段坚决不碰。</p>
  <div class="card chart-card"><div class="chart-wrap">{weinstein_svg()}</div>
    <p class="cap">示意图，每根 K 线是一周，数据按形态设定，不是真实股票。黄线 = 30 周均线（约等于 150 日线），灰线 = 10 周均量。</p></div>
  <div class="card" style="margin-top:14px"><h3>四个阶段怎么认</h3>
    <div class="tw"><table class="tf"><thead><tr><th>阶段</th><th>30 周线</th><th>价格</th><th>成交量</th><th>怎么做</th></tr></thead><tbody>{wt}</tbody></table></div></div>
  <div class="two">
    <div class="card"><h3>原图没写、但 Weinstein 很看重的</h3><ul>
      <li><b>相对强度（RS）</b>：突破时股票要比大盘强（他用 Mansfield RS，股价 ÷ 标普 500 的比值线在零轴上方、向上）。RS 弱的第 2 阶段突破容易失败。首页候选表的 RS_SPY / RS_QQQ 两列就是看这个。</li>
      <li><b>板块和大盘也要在第 2 阶段</b>：他是“先看大盘，再看板块，最后看个股”。首页候选名下的“同行业 N 只走强”标签可以当作板块是否在动的参考。</li>
      <li><b>突破前上方没有大套牢区</b>：突破价上面很近就有前高（很多人等着解套）的，涨不远。</li>
    </ul></div>
    <div class="card"><h3>和本项目的关系</h3><ul>
      <li>首页候选名下的<b>“第 N 阶段”标签</b>就是按这套方法自动算的：用 150 日线代替 30 周线，看股价在线上还是线下、均线 20 天里涨跌有没有超过 1%。</li>
      <li>候选本来就按“在均线上方、均线向上”筛过，所以大多是第 2 阶段。<b>出现第 3 阶段或带问号的</b>，说明可能在做头或趋势在变，宁可跳过。</li>
      <li>Qullamaggie 看日线、拿几天到几周，比 Weinstein 快得多。四阶段用来<b>过滤</b>（不在第 2 阶段的不做），买卖点还是按 Q 的规则。</li>
    </ul></div>
  </div>
</section>

<section class="blk" id="five">
  <h2>六、“五合一”看盘流程：把几套方法串成 5 步</h2>
  <p class="lead">把 Livermore、Weinstein、Darvas、Minervini、Wyckoff 的要点按下单顺序排成 5 步：看大势 → 定阶段 → 找结构 → 扣扳机 → 控生死。顺序本身很有用，但原图里有几个数字和本项目已经定好的规则不一样，下面的表逐条对照，<b>以本项目的规则为准</b>。达瓦斯箱体和 Spring 的详细图解见 <a href="boxes.html">📦 箱体 + Spring 图解</a>。</p>
  <div class="card chart-card"><div class="chart-wrap">{five_svg()}</div>
    <p class="cap">示意图，日线，数据按形态设定，不是真实股票。黄线 = 20 日线，蓝线 = 50 日线，紫线 = 200 日线；成交量里的蓝线 = 50 日均量。</p></div>
  <div class="card" style="margin-top:14px"><h3>5 步对照：原图的标准 vs 本项目怎么做</h3>
    <div class="tw"><table class="tf"><thead><tr><th>步骤</th><th>来自谁</th><th>原图的“通关标准”</th><th>核对</th><th>本项目怎么做</th></tr></thead><tbody>{ft}</tbody></table></div>
    <p class="cap">原图说“全满足才买”。这一点是对的：5 步是层层过滤，前一步不过就不用看后一步，尤其第 ① 步红灯时，后面再漂亮也不做。</p></div>
</section>

<section class="blk">
  <h2>七、五套方法对比</h2>
  <div class="card"><table class="tf"><thead><tr><th>方法</th><th>核心</th><th>看什么</th><th>实战怎么用</th></tr></thead><tbody>{summ}</tbody></table>
    <p class="cap">每套理论的警示信号、注意事项和参考价值（A–D 级）汇总在 <a href="reliability.html#theories">⚖️ 参数可靠度分级 · 第四节</a>。</p></div>
</section>

<section class="blk">
  <h2>核对时发现的问题</h2>
  <div class="card diff"><ol>
    <li><b>原图乱码</b>：两张图里很多中文是乱码（如“缩量回踩”“冲顶背离”“加速杀跌”“行业龙头”），本页按原意重写，图由程序重画。</li>
    <li><b>道氏理论的小趋势</b>：原图写“持续数天至日内”。道氏理论的原意是几天到三周以内，已改。</li>
    <li><b>第 ③ 浪</b>：原图写“最强 / 最长的浪”。波浪理论的硬规则是“③ 浪不能是最短的”，最长只是常见情况，已改。</li>
    <li><b>CAN SLIM 的字母</b>：原图第一行写了“L 行业关系”，第二行又有“L 行业龙头”，重复了。正确是七个字母各一条，L = 领涨股还是落后股，见上面第三节。</li>
    <li><b>“欧奈尔吸收达瓦斯箱体思维，发明杯柄形态”</b>：没有出处。O'Neil 是从历史大牛股的走势里总结、推广了杯柄形态，本页不写“发明”和“吸收达瓦斯”。</li>
    <li><b>VCP 收缩次数</b>：原图写“2–4 次”，是常见情况；Minervini 书里的例子从 2 次到 6 次都有，不是硬规定。</li>
    <li><b>四阶段图（第三张原图）：用的是日线</b>。原图画的是日 K 线、“50 日均量线”，标题写“30 周 / 150 日均线”。Weinstein 本人看的是<b>周线</b>，突破量是和前几周的平均周量比。本页按周线重画，150 日线只是近似。</li>
    <li><b>四阶段图的卖点</b>：原图把“跌破 30 周线”放在第 4 阶段反弹之后，当作最后的卖点。按 Weinstein 的原意，第 3 阶段跌破 30 周线就该先卖一部分、收紧止损；<b>跌破第 3 阶段的支撑、进入第 4 阶段时全部卖出</b>；第 4 阶段反弹到均线下方是没卖的人最后的机会，不是买点。本页按这个顺序标。</li>
    <li><b>“主力吸筹”</b>：原图第 1 阶段写“主力吸筹”。这是推测，图上看不出来是谁在买，本页改成中性的“箱体震荡、观望”。</li>
    <li><b>四阶段图漏了相对强度（RS）</b>：Weinstein 买第 2 阶段突破时要求 RS 向上、板块也强，原图的表格没写，本页补在图下面。</li>
    <li><b>五合一图（第四张原图）乱码</b>：“移动止盈”“金字塔加仓”“第五步”几个标注框里有乱码，本页按原意重写。</li>
    <li><b>五合一图：第 ① 步挂在 Livermore 名下</b>。Livermore 活跃在 1900–1930 年代，不用 50 / 200 日线；“指数在 50 / 200 日线上方”是 O'Neil、Minervini 年代的做法。他的贡献是“顺着阻力最小的方向”和“赚了才加仓”。原图还写“绿灯满仓干”，和每笔 0.5–1% 风险的规则冲突，本页不采用。</li>
    <li><b>五合一图：第 ② 步的标准其实来自 Minervini</b>。“价格在 150 / 200 日线上、200 日线向上”是 Minervini 的趋势模板；Weinstein 本人用 30 周线和 Mansfield RS。“RS 跑赢 85%”没有出处：Minervini 要求 ≥70，O'Neil 要求 ≥80。</li>
    <li><b>五合一图：Spring 写成“最高优先级”</b>。Wyckoff 的 Spring 是可选的额外买点，很多好的突破前面没有 Spring，不需要等它。</li>
    <li><b>五合一图：“美东 10:00 后突破”</b>。这是躲开盘噪音的一种过滤（荷兰时间约 16:00，夏令时切换的几周是 15:00），代价是买得更高；Qullamaggie 是在开盘区间高点一突破就买。两种做法都有人用，本项目按 Q 的。</li>
    <li><b>五合一图：止损和离场</b>。原图写“1.5% 缓冲止损”“跌破 50 日线分批止盈”。本项目已统一为“最低点下方 0.3–0.5% 冷门价、不超过 1 个 ADR”（见止损页），离场用 10 / 20 日线；50 日线适合持有几个月的 O'Neil / Minervini 式持股。单笔亏损原图写 ≤1%，本项目前 30 笔实盘 ≤0.5%。</li>
    <li><b>波浪理论的实战一栏</b>：两张原图写法不一样（“右侧确认交易”和乱码的“左侧建仓……逃顶”），本页统一成“参与主升 3 浪，防 C 浪杀跌”，并注明数浪很主观。</li>
  </ol>
  <p class="src">来源：Google AI 模式生成的四张图（2026-12），原图存在 notes/google-ai/（道氏波浪-原图.png、道氏波浪杯柄VCP-原图.png、温斯坦四阶段-原图.png、五合一框架-原图.png）。</p></div>
</section>

<footer>仅供学习，不构成投资建议。</footer>
</main>
</body>
</html>"""


if __name__ == "__main__":
    from datetime import datetime
    from pathlib import Path
    Path(__file__).with_name("reports").joinpath("theories.html").write_text(
        build(datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
