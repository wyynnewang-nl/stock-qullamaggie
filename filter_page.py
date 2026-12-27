"""5 秒快速过滤劣质突破：reports/filter5.html（主页面底部链接打开）。

上半部分是 5 项检查清单；下半部分用每日扫描算好的指标，对当天 10 只候选自动体检（近似判断，最后仍要看图）。
"""
from __future__ import annotations

import html

import pandas as pd

from market_page import CSS as BASE_CSS
from signals_page import candle_svg

CHECKS = [
    dict(sec="第 1 秒", what="看均线方向", part="10 / 20 / 50 日均线",
         ok="三条均线呈多头向上排列（10 在最上，20 在中间，50 在最下，且均线明显向上倾斜）。",
         bad="均线向下发散、像麻花一样缠绕在一起，或者股价还在 50 日均线下方。"),
    dict(sec="第 2 秒", what="看前一波涨幅", part="左侧上涨波段",
         ok="整理之前必须有一段干脆利落的放量暴涨（1–3 个月内涨幅至少 30%–100%+，说明有大资金强力介入）。",
         bad="左侧是缓慢阴跌、死鱼横盘，或者涨得磕磕绊绊（涨一天跌两天）。"),
    dict(sec="第 3 秒", what="看回踩深度", part="整理期间的最低点",
         ok="暴涨后的横盘回踩紧贴 10 日或 20 日均线，整个整理期回撤幅度不超过前一波涨幅的 1/3。",
         bad="暴涨完直接暴跌吐回一半以上涨幅，有效跌破 20 日均线甚至砸向 50 日均线。"),
    dict(sec="第 4 秒", what="看 K 线收敛", part="最近 3–5 天的 K 线",
         ok="越靠近突破点，K 线实体越来越小、上下影线变短（波动率收窄，像被压紧的弹簧）。",
         bad="最近几天还在上蹿下跳，出现长上影线（说明一涨就有套牢盘砸盘）或大阴线。"),
    dict(sec="第 5 秒", what="看成交量变化", part="底部成交量柱",
         ok="上涨时放出明显高柱（放量），横盘整理时成交量明显萎缩，最好出现“地量”小柱子。",
         bad="整理期间成交量依然很大且阴线放量（说明机构正在趁横盘偷偷出货）。"),
]

# ---------- 实操中最容易踩坑的 2 个“假突破”视觉特征 ----------
TRAPS = [
    dict(id="v", title="“V 型深蹲后直接突破”（没有右肩停顿）",
         text="股价前几天刚大跌 15%，随后连续 3 天大阳线直接拉回前高准备突破——这种走势消耗了太多多头体力，"
              "一到前高阻力位极易遭到解套盘抛售而冲高回落。健康的突破在接近前高时，必须在阻力线下方横盘停顿 2–4 天消化浮筹再冲。",
         auto="最近 15 个交易日内从高点跌了 ≥15%，触底后 8 天内拉回到前高 5% 以内，中间在阻力线下方停顿不到 2 天。",
         bad=dict(name="V 型无停顿", candles=[(80, 81, 78, 79.5), (79.5, 80, 74, 75), (75, 75.5, 69, 70), (70, 70.5, 66, 67),
                                          (67, 72, 66.5, 71.5), (71.5, 76, 71, 75.5), (75.5, 80.5, 75, 80)],
                  vol=[30, 45, 55, 60, 50, 55, 65], avg=45, hl=[4, 5, 6], hline=[(81, "前高 / 阻力")]),
         good=dict(name="有右肩停顿", candles=[(80, 81, 78, 79.5), (79.5, 80, 74, 75), (75, 75.5, 69, 70), (70, 70.5, 66, 67),
                                           (67, 72, 66.5, 71.5), (71.5, 76, 71, 75.5), (75.5, 78, 75, 77), (77, 78.5, 76, 77.5),
                                           (77.5, 78.2, 76.5, 77.2), (77.5, 84, 77, 83.5)],
                   vol=[30, 45, 55, 60, 50, 55, 30, 22, 20, 72], avg=42, hl=[6, 7, 8, 9], hline=[(81, "前高 / 阻力")]),
         bad_cap="跌 17% 后三根大阳线直冲前高：多头体力耗尽，前高套牢盘一解套就砸",
         good_cap="反弹到阻力线下方先横 3 天、缩量消化浮筹，再放量突破"),
    dict(id="ov", title="“上方有密集历史套牢区”（Overhead Supply）",
         text="把日线图缩小看过去 1–2 年：如果这只股票在当前价格上方不远处（比如高 5%–10% 的位置）有一个巨大的历史顶部横盘区，"
              "说明上面套牢了大量急于回本的资金，突破后很难走远。最理想的突破是“创数月甚至历史新高”，上方没有任何套牢盘阻力。",
         auto="过去 2 年（不含最近 3 个月）里，收盘价落在“现价到现价 +15%”区间的交易日超过 20 天；接近 2 年新高的不算。",
         bad=dict(name="上方有套牢区", candles=[(88, 92, 87, 91), (91, 92, 88, 89), (89, 91, 87, 90), (90, 90.5, 82, 83), (83, 84, 76, 77),
                                            (77, 78, 72, 73), (73, 77, 72, 76.5), (76.5, 80, 76, 79.5), (79.5, 83, 79, 82.5)],
                  vol=[50, 45, 48, 70, 60, 55, 40, 45, 60], avg=50, hl=[8], zone=(87, 92, "历史顶部横盘区（套牢盘）")),
         good=dict(name="创新高", candles=[(60, 63, 59, 62), (62, 66, 61, 65), (65, 68, 64, 66), (66, 67, 63, 64), (64, 67, 63.5, 66.5),
                                        (66.5, 68, 65.5, 67.5), (67.5, 74, 67, 73.5)],
                   vol=[40, 45, 38, 30, 28, 25, 75], avg=38, hl=[6], hline=[(68.2, "数月 / 历史最高点")]),
         bad_cap="刚涨到前一个大顶下方 5–10%：上面的人等着回本卖出，突破后很难走远",
         good_cap="突破的是数月甚至历史新高：上方没有套牢盘，阻力最小"),
]


def fake_flags(symbols: list[str]) -> dict:
    """对每只股票判断两个假突破警示：V 型无停顿、上方套牢区。"""
    import yfinance as yf
    if not symbols:
        return {}
    df = yf.download(list(symbols), period="2y", group_by="ticker", auto_adjust=True, progress=False)
    out = {}
    for sym in symbols:
        try:
            d = df[sym].dropna(subset=["Close"]) if len(symbols) > 1 else df.dropna(subset=["Close"])
        except KeyError:
            continue
        if len(d) < 130:
            continue
        c, h, l = d["Close"].to_numpy(float), d["High"].to_numpy(float), d["Low"].to_numpy(float)
        n = len(c)
        # V 型：最近 30 根里（不含最后 2 根）的高点 → 之后的最低点
        base = n - 30
        hi_i = base + int(h[base:n - 2].argmax())
        H = h[hi_i]
        tr_i = hi_i + int(l[hi_i:].argmin())
        drop = l[tr_i] / H - 1
        since = n - 1 - tr_i
        after = c[tr_i + 1:n - 1]                      # 触底后、今天之前
        pause = int(((after >= 0.93 * H) & (after < H)).sum())
        v = bool(drop <= -0.15 and since <= 8 and n - 1 - hi_i <= 15 and c[-1] >= 0.95 * H and pause < 2)
        if v:
            v_txt = f"{drop * 100:.0f}% 深蹲后 {since} 天拉回前高附近，只停顿 {pause} 天"
        elif drop > -0.15:
            v_txt = f"近期最大回撤 {drop * 100:.0f}%，不是 V 型急拉"
        elif c[-1] < 0.95 * H:
            v_txt = f"回撤 {drop * 100:.0f}% 后还没拉回前高（距前高 {(c[-1] / H - 1) * 100:.0f}%）"
        elif pause >= 2:
            v_txt = f"回撤 {drop * 100:.0f}% 后已在阻力线下停顿 {pause} 天，属于健康"
        else:
            v_txt = f"回撤 {drop * 100:.0f}% 发生在 {since} 天前，不算急拉"
        # 上方套牢区：2 年内（不含最近 63 天）收盘在 [现价, 现价×1.15] 的天数
        price = c[-1]
        hist = c[max(0, n - 504):n - 63]
        hi2 = float(c[max(0, n - 504):].max())
        near_high = price >= hi2 * 0.98
        supply = int(((hist >= price) & (hist <= price * 1.15)).sum())
        ov = bool(supply >= 20 and not near_high)
        ov_txt = ("接近 / 创 2 年新高，上方没有套牢盘" if near_high else
                  f"上方 0–15% 有 {supply} 天历史成交，2 年高点 {hi2:.2f}（在上方 {hi2 / price * 100 - 100:.0f}%）")
        out[sym] = dict(v=v, v_txt=v_txt, ov=ov, ov_txt=ov_txt)
    return out


# 自动体检的近似规则（写在页面上，方便核对）
AUTO_RULES = [
    "10 日线 > 20 日线 > 50 日线，50 日线比 10 天前高，收盘在 50 日线上方",
    "1 个月或 3 个月涨幅 ≥ 30%",
    "从 63 日高点的回撤 ≤ 前一波涨幅的 1/3，且收盘没有跌破 20 日线超过 2%",
    "最近 5 天的总振幅 ≤ 1.6 个 ADR（5 天加起来只相当于一天半的正常波动），或比最近 10 天的振幅明显收窄（≤ 75%）",
    "最近 5 天平均成交量 ≤ 50 日均量的 85%（整理时缩量）",
]


def _f(r, k):
    v = r.get(k)
    try:
        v = float(v)
        return None if pd.isna(v) else v
    except (TypeError, ValueError):
        return None


def auto_check(r: dict) -> list[tuple[bool, str]]:
    c, s10, s20, s50 = _f(r, "close"), _f(r, "sma10"), _f(r, "sma20"), _f(r, "sma50")
    rising = str(r.get("sma50_rising")).lower() in ("true", "1")
    r1m, r3m, dh = _f(r, "r1m") or 0, _f(r, "r3m") or 0, _f(r, "dist_hi") or 0
    rg5, rg10, vd, adr = _f(r, "range5"), _f(r, "range10"), _f(r, "vol_dry"), _f(r, "adr")
    out = []
    ok1 = None not in (c, s10, s20, s50) and s10 > s20 > s50 and rising and c > s50
    out.append((ok1, "10>20>50 且 50 日线向上" if ok1 else "均线没有多头排列，或 50 日线没向上"))
    best = max(r1m, r3m)
    out.append((best >= 0.30, f"最大涨幅 {best * 100:.0f}%（1 月 {r1m * 100:+.0f}% / 3 月 {r3m * 100:+.0f}%）"))
    run = (1 + r3m) / (1 + dh) - 1 if (1 + dh) > 0 else 0       # 3 个月前到 63 日高点的涨幅（近似前一波）
    depth = -dh
    ok3 = run > 0 and depth <= run / 3 and c is not None and s20 is not None and c >= s20 * 0.98
    out.append((ok3, f"回撤 {depth * 100:.0f}%，前一波约 {run * 100:.0f}%" + ("" if c is None or s20 is None or c >= s20 * 0.98 else "，已跌破 20 日线")))
    ok4 = rg5 is not None and rg10 is not None and rg10 > 0 and (
        (adr and rg5 <= 1.6 * adr) or rg5 <= 0.75 * rg10)
    out.append((bool(ok4), f"5 日振幅 {rg5:.1f}% = {rg5 / adr:.1f} 个 ADR（10 日 {rg10:.1f}%）"
                if rg5 is not None and rg10 is not None and adr else "数据缺失"))
    ok5 = vd is not None and vd <= 0.85
    out.append((ok5, f"近 5 日量是 50 日均量的 {vd:.2f} 倍" if vd is not None else "数据缺失"))
    return out


CSS = BASE_CSS + """
main { max-width: 1100px; }
.sig-svg { width: 240px; height: auto; display: block; background: var(--bg); border-radius: 10px; }
.sig-svg .hlb { fill: var(--amber-bg); opacity: .7; }
.sig-svg .hl-line { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 4 3; }
.sig-svg .avg-line { stroke: var(--ink); stroke-width: 1.2; stroke-dasharray: 3 3; opacity: .8; }
.sig-svg .sep { stroke: var(--line); stroke-width: 1; }
.sig-svg .lbl { font-size: 9px; fill: var(--muted); }
.sig-svg .zone { fill: var(--down-bg); opacity: .9; }
.legend { font-size: 11px; color: var(--muted); margin-top: 4px; } .avg-key { color: var(--ink); }
.lead { margin-top: 20px; font-size: 15px; border-left: 5px solid var(--accent); }
.lead b { color: var(--accent); }
.steps { margin-top: 16px; display: grid; gap: 10px; }
.step { display: grid; grid-template-columns: 110px 1fr 1fr; gap: 14px; align-items: stretch; padding: 14px 16px; }
.step .s { font-size: 20px; font-weight: 800; color: var(--accent); line-height: 1.1; }
.step .w { font-size: 14px; font-weight: 700; margin-top: 4px; }
.step .p { font-size: 12px; color: var(--muted); margin-top: 2px; }
.step .ok, .step .bad { border-radius: 10px; padding: 10px 12px; font-size: 13.5px; line-height: 1.6; }
.step .ok { background: var(--up-bg); } .step .bad { background: var(--down-bg); }
.step .ok b { color: var(--up); } .step .bad b { color: var(--down); }
.step b { display: block; font-size: 12px; margin-bottom: 2px; }
h2.sec { font-size: 18px; margin: 32px 0 6px; }
.sec-note { margin: 0 0 10px; font-size: 13px; color: var(--muted); }
.lt { display: inline-block; min-width: 22px; text-align: center; font-size: 15px; cursor: help; }
.score { font-weight: 800; font-variant-numeric: tabular-nums; }
.score.full { color: var(--up); } .score.low { color: var(--down); }
td.name { white-space: normal; min-width: 180px; }
@media (min-width: 761px) { .tbl td .sub { display: none; } .tbl td .score + .sub { display: block; } .tbl td { text-align: center; } .tbl th { text-align: center; } .tbl td.name, .tbl th:nth-child(2) { text-align: left; } }
.rules { margin: 10px 0 0; padding-left: 20px; font-size: 12.5px; color: var(--muted); } .rules li { margin: 2px 0; }
.links { margin-top: 24px; display: flex; flex-wrap: wrap; gap: 8px; }
.traps { display: grid; gap: 14px; }
.trap { display: grid; grid-template-columns: auto 1fr; gap: 20px; align-items: start; }
.trap .pics { display: grid; grid-template-columns: 240px 240px; gap: 12px; }
.trap figure { margin: 0; }
.trap figcaption { font-size: 12px; margin-top: 4px; line-height: 1.5; }
.trap .pbad figcaption b { color: var(--down); } .trap .pgood figcaption b { color: var(--up); }
.trap h3 { margin: 0 0 6px; font-size: 16px; }
.trap .tx { font-size: 14px; line-height: 1.7; margin: 0; }
.trap .au { margin-top: 10px; font-size: 12.5px; color: var(--muted); }
.warn { font-size: 15px; cursor: help; }
@media (max-width: 1060px) { .trap { grid-template-columns: 1fr; } }
@media (max-width: 560px) { .trap .pics { grid-template-columns: 1fr; } .trap .pics .sig-svg { width: 100%; max-width: 360px; } }
@media (max-width: 760px) { .step { grid-template-columns: 1fr; } }
"""


def build(top: pd.DataFrame | None, generated: str, data_date: str = "") -> str:
    steps = "".join(
        f'<div class="card step"><div><div class="s">{c["sec"]}</div><div class="w">{html.escape(c["what"])}</div>'
        f'<div class="p">检查部位：{html.escape(c["part"])}</div></div>'
        f'<div class="ok"><b>合格标准（绿灯 ✅）</b>{html.escape(c["ok"])}</div>'
        f'<div class="bad"><b>劣质信号（红灯 ❌ — 立刻跳过）</b>{html.escape(c["bad"])}</div></div>' for c in CHECKS)

    rows = ""
    try:
        flags = fake_flags(list(top.symbol)) if top is not None and len(top) else {}
    except Exception:  # noqa: BLE001
        flags = {}
    if top is not None and len(top):
        for i, r in enumerate(top.to_dict("records"), 1):
            res = auto_check(r)
            n = sum(ok for ok, _ in res)
            fl = flags.get(r["symbol"])
            if fl:
                warn = (f'<td data-l="V 型无停顿"><span class="warn" title="{html.escape(fl["v_txt"])}">{"⚠️" if fl["v"] else "—"}</span>'
                        f'<span class="sub">{html.escape(fl["v_txt"])}</span></td>'
                        f'<td data-l="上方套牢区"><span class="warn" title="{html.escape(fl["ov_txt"])}">{"⚠️" if fl["ov"] else "—"}</span>'
                        f'<span class="sub">{html.escape(fl["ov_txt"])}</span></td>')
                n_warn = int(fl["v"]) + int(fl["ov"])
            else:
                warn, n_warn = '<td data-l="V 型无停顿">?</td><td data-l="上方套牢区">?</td>', 0
            lights = "".join(f'<td data-l="{CHECKS[k]["sec"]} {CHECKS[k]["what"]}"><span class="lt" title="{html.escape(t)}">{"✅" if ok else "❌"}</span>'
                             f'<span class="sub">{html.escape(t)}</span></td>' for k, (ok, t) in enumerate(res))
            url = html.escape(str(r.get("tv_url") or f"https://www.tradingview.com/chart/?symbol={r['symbol']}"))
            reds = "、".join(CHECKS[k]["sec"].replace("第 ", "").replace(" 秒", "") for k, (ok, _) in enumerate(res) if not ok)
            verdict = (("全部绿灯，但有假突破警示" if n_warn else "全部绿灯，打开图确认") if n == 5
                       else f"跳过 · 第 {reds} 秒红灯")
            rows += (f'<tr><td class="rank">{i}</td><td class="name"><a href="{url}" target="_blank" rel="noopener">'
                     f'{html.escape(str(r.get("name") or r["symbol"]))}</a><span class="tk">{r["symbol"]}</span></td>'
                     f'{lights}{warn}<td data-l="结果"><span class="score {"full" if n == 5 else ("low" if n <= 3 else "")}">{n}/5</span>'
                     f'<span class="sub">{verdict}</span></td>'
                     f'<td class="act"><a class="view" href="{url}" target="_blank" rel="noopener">查看 ↗</a></td></tr>')
    table = (f'<div class="card tbl"><table><thead><tr><th>#</th><th>名称 / 代码</th>'
             + "".join(f'<th>{c["sec"]}<br>{html.escape(c["what"])}</th>' for c in CHECKS)
             + f'<th>⚠ V 型<br>无停顿</th><th>⚠ 上方<br>套牢区</th><th>结果</th><th></th></tr></thead><tbody>{rows}</tbody></table></div>') if rows else \
        '<p class="sec-note">今天还没有扫描结果。</p>'

    traps = "".join(
        f'<div class="card trap" id="{t["id"]}"><div class="pics">'
        f'<figure class="pbad">{candle_svg(t["bad"])}<figcaption><b>❌ 危险</b> {html.escape(t["bad_cap"])}</figcaption></figure>'
        f'<figure class="pgood">{candle_svg(t["good"])}<figcaption><b>✅ 健康</b> {html.escape(t["good_cap"])}</figcaption></figure></div>'
        f'<div><h3>{i}. {html.escape(t["title"])}</h3><p class="tx">{html.escape(t["text"])}</p>'
        f'<p class="au">程序自动警示（下方体检表的 ⚠ 列）：{html.escape(t["auto"])}</p></div></div>'
        for i, t in enumerate(TRAPS, 1))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>5 秒过滤劣质突破</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>5 秒快速过滤劣质突破</h1>
    <p>打开图表后按顺序扫一眼，<b>必须同时满足 5 项</b>，任何一项亮红灯就跳过 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<div class="card lead"><b>必须同时满足 5 项</b>：均线方向 → 前一波涨幅 → 回踩深度 → K 线收敛 → 成交量变化。一项不合格就不用再往下看了。</div>

<div class="steps">{steps}</div>

<h2 class="sec">实操中最容易踩坑的 2 个“假突破”视觉特征</h2>
<p class="sec-note">刷图时如果看到以下两种画面，哪怕前面条件再好也要高度警惕：</p>
<div class="traps">{traps}</div>

<h2 class="sec">今日 10 只自动体检</h2>
<p class="sec-note">用每天扫描算好的指标，对首页 10 只候选按上面 5 项自动打灯（数据截至美股 {html.escape(str(data_date))} 收盘）。
这是近似判断：长上影线、大阴线、“放量”暴涨这些细节程序看不全，<b>5/5 的也要打开图表再确认一遍</b>。鼠标移到灯上看具体数字。</p>
{table}
<details class="card" style="margin-top:12px"><summary style="cursor:pointer;font-size:13px;font-weight:650">程序怎么判断每一项</summary>
<ol class="rules">{"".join(f"<li>{html.escape(x)}</li>" for x in AUTO_RULES)}</ol></details>

<div class="links">
  <a class="btn" href="signals.html">🕯 看盘信号</a>
  <a class="btn" href="anti-ai.html">🛡 防止被 AI 洗盘</a>
</div>

<footer>仅供学习，不构成投资建议。</footer>
</main>
</body>
</html>"""
