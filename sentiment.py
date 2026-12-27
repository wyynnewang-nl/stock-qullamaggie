"""
页面顶部的四个“温度计”：VIX 恐慌指数、CNN 恐惧与贪婪指数、标普 500 / 纳指 100 距高点跌幅。

颜色表示“需要关注的程度”：green 不用管 → yellow 留意 → orange 紧张 → red 极端（极度恐慌或极度贪婪）。
"""
from __future__ import annotations

import requests
import yfinance as yf

CNN_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
CNN_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/130.0 Safari/537.36",
    "Accept": "application/json", "Referer": "https://edition.cnn.com/", "Origin": "https://edition.cnn.com",
}
FNG_CN = {"extreme fear": "极度恐惧", "fear": "恐惧", "neutral": "中性", "greed": "贪婪", "extreme greed": "极度贪婪"}


def vix_level(v: float) -> tuple[str, str]:
    if v < 15:
        return "极度平静、乐观", "green"
    if v < 20:
        return "正常", "green"
    if v < 25:
        return "开始紧张", "yellow"
    if v < 30:
        return "明显紧张，下跌调整期", "orange"
    if v < 35:
        return "恐慌", "orange"
    return "极度恐慌，常见阶段底部", "red"


def fng_level(s: float) -> tuple[str, str]:
    if s < 25:
        return "极度恐惧", "red"
    if s < 45:
        return "恐惧", "orange"
    if s <= 55:
        return "中性", "green"
    if s < 75:
        return "贪婪", "yellow"
    return "极度贪婪，绝不追高", "red"


def spx_level(dd: float) -> tuple[str, str]:
    if dd > -0.05:
        return "正常", "green"
    if dd > -0.10:
        return "回调", "yellow"
    if dd > -0.15:
        return "技术性修正", "orange"
    if dd > -0.25:
        return "中长线黄金坑", "red"
    return "几年一遇的大底区", "red"


def ndx_level(dd: float) -> tuple[str, str]:
    if dd > -0.10:
        return "正常波动", "green"
    if dd > -0.15:
        return "回调", "yellow"
    if dd > -0.25:
        return "大回调（科技股常见）", "orange"
    return "深度恐慌区", "red"


def vix() -> dict | None:
    try:
        c = yf.download("^VIX", period="1mo", auto_adjust=False, progress=False)["Close"].dropna().squeeze()
        v, prev = float(c.iloc[-1]), float(c.iloc[-2])
    except Exception as e:  # noqa: BLE001
        print(f"  VIX 获取失败：{e}")
        return None
    label, color = vix_level(v)
    return dict(value=v, chg=v - prev, label=label, color=color, date=str(c.index[-1].date()))


def fear_greed() -> dict | None:
    try:
        j = requests.get(CNN_URL, headers=CNN_HEADERS, timeout=30).json()["fear_and_greed"]
    except Exception as e:  # noqa: BLE001
        print(f"  CNN 恐惧贪婪指数获取失败：{e}")
        return None
    s = float(j["score"])
    label, color = fng_level(s)
    return dict(value=s, label=label, color=color, rating=FNG_CN.get(j.get("rating", ""), j.get("rating", "")),
                prev=j.get("previous_close"), week=j.get("previous_1_week"), month=j.get("previous_1_month"),
                date=str(j.get("timestamp", ""))[:10])


def gauges(idx: dict) -> dict:
    ix = {r["sym"]: r for r in idx.get("rows", [])}
    out = dict(vix=vix(), fng=fear_greed(), spx=None, ndx=None)
    for key, sym, fn in (("spx", "^GSPC", spx_level), ("ndx", "^NDX", ndx_level)):
        r = ix.get(sym)
        if r:
            label, color = fn(r["drawdown"])
            out[key] = dict(value=r["drawdown"], label=label, color=color, below200=r["below200"],
                            vs200=r["vs200"], high=r["high"], high_date=r["high_date"])
    return out


def to_markdown(g: dict) -> list[str]:
    parts = []
    if g["vix"]:
        parts.append(f"VIX {g['vix']['value']:.1f}（{g['vix']['label']}）")
    if g["fng"]:
        parts.append(f"恐惧贪婪 {g['fng']['value']:.0f}（{g['fng']['label']}）")
    for key, name in (("spx", "标普 500"), ("ndx", "纳指 100")):
        r = g[key]
        if r:
            parts.append(f"{name}距高点 {r['value'] * 100:.1f}%（{r['label']}{'，跌破 200 日线' if r['below200'] else ''}）")
    return [f"> 市场温度：{' · '.join(parts)}", ""] if parts else []
