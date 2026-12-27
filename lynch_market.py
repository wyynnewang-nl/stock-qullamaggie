"""
林奇晴雨表 + 大盘铁律：给林奇基本面页面用，每天随扫描刷新。

晴雨表：把市场归到林奇的四个阶段（熊市恐慌 / 牛市初期 / 牛市中后期 / 牛市狂热），每个阶段一组可核对的条件；
       四个都不完全满足时，标成“调整/过渡期”，并指出最接近哪一个。
铁律：  只看标普 500 和纳指 100 当下在 20/50 日线之上还是之下、均线向上还是向下，
       决定能不能用 Kullamägi 的突破 / EP 买点去买林奇名单里的公司。
"""
from __future__ import annotations

import pandas as pd
import yfinance as yf

INDEX = {"^GSPC": "标普", "^NDX": "纳指"}

STAGES = [
    dict(id=1, icon="📉", name="熊市恐慌期", sub="泥沙俱下",
         feature="好股票和烂股票一起暴跌，市场极度悲观",
         action="积极捡便宜（买打折好货）",
         detail="把平时嫌贵、买不下手的高增长好公司（高估值的医疗、消费、科技龙头），趁暴跌分批低吸建仓。"),
    dict(id=2, icon="🌱", name="牛市初期", sub="复苏启动",
         feature="经济数据刚见底，机构资金开始回流",
         action="重仓周期反转与快速增长股",
         detail="此时市盈率普遍较低，是买入中小市值快速增长股、享受“业绩 + 估值双升”的最佳窗口。"),
    dict(id=3, icon="☀️", name="牛市中后期", sub="稳步主升",
         feature="业绩持续兑现，市场情绪乐观",
         action="严格执行换股纪律",
         detail="卖掉已经达到目标、PEG 超过 1.5 的老股票，把资金换到还没涨透、估值更合理的滞涨优质股上。"),
    dict(id=4, icon="🍸", name="牛市狂热期", sub="鸡尾酒会阶段",
         feature="身边不炒股的人都在谈论股票，题材股满天飞，优质股估值普遍泡沫化",
         action="被动收缩防御",
         detail="发现根本找不到合理估值的股票可买时，逐步兑现高估值成长股的利润，转向高股息蓝筹或保留部分现金等待。"),
]

TRANSITION = dict(
    action="不慌、不追，准备购物清单",
    detail="林奇说过，10% 以上的回调平均每一两年就有一次，没人能预测。好公司不因为大盘跌就卖；"
           "把名单里最想要的好公司和目标价列好、留足现金。真到泥沙俱下（阶段 ①）时分批大举买入，"
           "现在最多对 PEG < 1 的好公司小批量试探。",
)


def _index_stats(df: pd.DataFrame, sym: str) -> dict | None:
    try:
        c = df[sym]["Close"].dropna()
    except KeyError:
        return None
    if len(c) < 260:
        return None
    ma = {n: c.rolling(n).mean() for n in (20, 50, 200)}
    w = c.iloc[-252:]
    dd_ser = w / w.cummax() - 1
    trough = dd_ser.idxmin()
    r = dict(sym=sym, cn=INDEX[sym], close=float(c.iloc[-1]), date=str(c.index[-1].date()),
             dd=float(c.iloc[-1] / w.max() - 1), max_dd=float(dd_ser.min()), trough=str(trough.date()),
             rebound=float(c.iloc[-1] / w.loc[trough] - 1),
             days_since_trough=int(len(w.loc[trough:]) - 1))
    for n in (20, 50, 200):
        r[f"vs{n}"] = float(c.iloc[-1] / ma[n].iloc[-1] - 1)
        r[f"sma{n}"] = float(ma[n].iloc[-1])
    r["up20"] = bool(ma[20].iloc[-1] > ma[20].iloc[-6])     # 和一周前比
    r["up50"] = bool(ma[50].iloc[-1] > ma[50].iloc[-6])
    r["up200"] = bool(ma[200].iloc[-1] > ma[200].iloc[-21])  # 和一个月前比
    return r


def _pool_stats(df: pd.DataFrame, rows: list[dict]) -> dict:
    below50, n = [], 0
    for r in rows:
        try:
            c = df[r["symbol"]]["Close"].dropna()
        except KeyError:
            continue
        if len(c) < 60:
            continue
        n += 1
        if c.iloc[-1] < c.rolling(50).mean().iloc[-1]:
            below50.append(r["symbol"])
    pegs = [r["peg"] for r in rows if r.get("peg")]
    return dict(n=n, below50=below50, below50_share=len(below50) / n if n else None,
                peg15_share=sum(p <= 1.5 for p in pegs) / len(pegs) if pegs else None,
                peg1=sum(p <= 1.0 for p in pegs), n_peg=len(pegs))


def _ck(ok, text):
    return dict(ok=bool(ok), text=text)


def _pct(x, signed=True):
    return "—" if x is None else (f"{x * 100:+.1f}%" if signed else f"{x * 100:.0f}%")


def classify(ix: dict, pool: dict, vix: float | None, fng: float | None, mmfi: float | None) -> dict:
    spx, ndx = ix["^GSPC"], ix["^NDX"]
    worst = min((spx, ndx), key=lambda r: r["dd"])
    deep = min((spx, ndx), key=lambda r: r["max_dd"])
    vt = f"{vix:.1f}" if vix is not None else "—"
    ft = f"{fng:.0f}" if fng is not None else "—"
    mt = f"{mmfi:.0f}%" if mmfi is not None else "—"
    b50 = pool.get("below50_share")
    p15 = pool.get("peg15_share")

    c1 = [
        _ck(worst["dd"] <= -0.15, f"指数从高点回撤 ≥15%（{worst['cn']} {_pct(worst['dd'])}）"),
        _ck((vix or 0) >= 30 or (fng is not None and fng <= 25), f"恐慌：VIX ≥30 或恐惧贪婪 ≤25（现 {vt} / {ft}）"),
        _ck(b50 is not None and b50 >= 0.6, f"泥沙俱下：林奇名单 ≥60% 跌破 50 日线（现 {_pct(b50, False)}）"),
        _ck(mmfi is not None and mmfi <= 25, f"市场广度 MMFI ≤25%（现 {mt}）"),
    ]
    c2 = [
        _ck(deep["max_dd"] <= -0.15 and deep["days_since_trough"] <= 190,
            f"近 9 个月内跌过 ≥15%（{deep['cn']}最深 {_pct(deep['max_dd'])}，{deep['trough']}）"),
        _ck(deep["rebound"] >= 0.10, f"从低点反弹 ≥10%（现 {_pct(deep['rebound'])}）"),
        _ck(spx["vs50"] > 0 and spx["up50"], f"标普重新站上 50 日线且 50 日线向上（{_pct(spx['vs50'])}）"),
        _ck(mmfi is not None and mmfi >= 50, f"广度修复：MMFI ≥50%（现 {mt}）"),
    ]
    c3 = [
        _ck(spx["vs200"] > 0 and spx["up200"], f"标普在向上的 200 日线上方（{_pct(spx['vs200'])}）"),
        _ck(spx["dd"] > -0.10, f"标普回撤 <10%（现 {_pct(spx['dd'])}）"),
        _ck(fng is not None and 40 <= fng < 75, f"情绪乐观但不疯：恐惧贪婪 40–75（现 {ft}）"),
        _ck(p15 is not None and p15 >= 0.25, f"还有合理估值好股：名单 PEG ≤1.5 占 ≥25%（现 {_pct(p15, False)}）"),
    ]
    c4 = [
        _ck(spx["dd"] > -0.05, f"标普贴近新高，回撤 <5%（现 {_pct(spx['dd'])}）"),
        _ck(spx["vs200"] >= 0.12, f"远离 200 日线 ≥12%（现 {_pct(spx['vs200'])}）"),
        _ck((fng is not None and fng >= 75) or (vix is not None and vix <= 13), f"极度贪婪：恐惧贪婪 ≥75 或 VIX ≤13（现 {ft} / {vt}）"),
        _ck(p15 is not None and p15 < 0.25, f"找不到合理估值：名单 PEG ≤1.5 不到 25%（现 {_pct(p15, False)}）"),
    ]
    checks = {1: c1, 2: c2, 3: c3, 4: c4}
    ok = {k: sum(c["ok"] for c in v) for k, v in checks.items()}

    stage, transition = None, False
    if c1[0]["ok"] and ok[1] >= 3:
        stage = 1
    elif ok[2] == 4:
        stage = 2
    elif c4[0]["ok"] and ok[4] >= 3:
        stage = 4
    elif c3[0]["ok"] and c3[1]["ok"]:
        stage = 3
    if stage is None:                       # 都不完全满足：调整 / 过渡期，找最接近的
        transition = True
        falling = spx["vs50"] < 0 and not spx["up50"]
        near = max(checks, key=lambda k: (ok[k] / len(checks[k]), k == 1 and falling))
        stage = near
    return dict(stage=stage, transition=transition, checks=checks, ok=ok)


def iron_rule(ix: dict) -> dict:
    per = []
    for sym in ("^GSPC", "^NDX"):
        r = ix[sym]
        up = r["vs20"] > 0 and r["vs50"] > 0 and r["up20"] and r["up50"]
        down = r["vs20"] < 0 and r["vs50"] < 0 and not r["up20"] and not r["up50"]
        chips = [
            _ck(r["vs20"] > 0, f"20 日线{'上方' if r['vs20'] > 0 else '下方'} {_pct(r['vs20'])}"),
            _ck(r["vs50"] > 0, f"50 日线{'上方' if r['vs50'] > 0 else '下方'} {_pct(r['vs50'])}"),
            _ck(r["up20"], f"20 日线{'向上' if r['up20'] else '向下'}"),
            _ck(r["up50"], f"50 日线{'向上' if r['up50'] else '向下'}"),
        ]
        per.append(dict(sym=sym, cn=r["cn"], state="up" if up else ("down" if down else "mixed"), chips=chips))
    states = [p["state"] for p in per]
    overall = "up" if all(s == "up" for s in states) else ("down" if "down" in states else "mixed")
    return dict(state=overall, per=per)


def picks(stage: int, transition: bool, rows: list[dict], pool: dict) -> tuple[str, list[str]]:
    """当前阶段先从名单里看哪几只。"""
    if not rows:
        return "", []
    if stage == 1 or (transition and stage in (1, 3)):
        sel = sorted([r for r in rows if (r.get("pe") or 0) >= 30], key=lambda r: -(r.get("ni_cagr") or 0))[:6]
        return "平时嫌贵的高增长好公司（PE ≥30、利润增速最高），跌下来时优先低吸：", [r["symbol"] for r in sel]
    if stage == 2:
        sel = [r for r in rows if (r.get("mcap") or 0) < 10e9 and r.get("typ") in ("快速增长型", "超高速")][:6]
        return "中小市值（<100 亿美元）快速增长股，享受业绩 + 估值双升：", [r["symbol"] for r in sel]
    if stage == 3:
        sel = sorted([r for r in rows if r.get("peg") and r["peg"] <= 1.0], key=lambda r: r["peg"])[:6]
        return "估值更合理的换股目标（PEG ≤1）；手里 PEG >1.5 的老股票考虑换掉：", [r["symbol"] for r in sel]
    sel = [r for r in rows if (r.get("div") or 0) >= 0.015][:6]
    return "名单里有分红的公司（股息率 ≥1.5%），其余以兑现利润、留现金为主：", [r["symbol"] for r in sel]


def compute(rows: list[dict]) -> dict | None:
    import macro
    import sentiment
    syms = list(INDEX) + [r["symbol"] for r in rows]
    df = yf.download(syms, period="2y", group_by="ticker", auto_adjust=True, threads=True, progress=False)
    ix = {s: _index_stats(df, s) for s in INDEX}
    if not all(ix.values()):
        return None
    pool = _pool_stats(df, rows)
    try:
        vix = (sentiment.vix() or {}).get("value")
    except Exception:  # noqa: BLE001
        vix = None
    try:
        fng = (sentiment.fear_greed() or {}).get("value")
    except Exception:  # noqa: BLE001
        fng = None
    try:
        b = macro.load_breadth()
        mmfi = float(b["mmfi"].dropna().iloc[-1]) if b is not None and len(b) else None
    except Exception:  # noqa: BLE001
        mmfi = None
    cl = classify(ix, pool, vix, fng, mmfi)
    hint, sel = picks(cl["stage"], cl["transition"], rows, pool)
    return dict(ix=ix, pool=pool, vix=vix, fng=fng, mmfi=mmfi, date=ix["^GSPC"]["date"],
                iron=iron_rule(ix), pick_hint=hint, picks=sel, **cl)
