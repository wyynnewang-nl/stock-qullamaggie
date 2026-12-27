"""相对强度 RS_SPY / RS_QQQ：个股收盘价 ÷ SPY（或 QQQ）收盘价，看个股相对大盘是在走强还是走弱。

RS 线 = 个股收盘 ÷ 基准收盘，取最近 63 个交易日（约 3 个月），起点归一为 100 画缩略图。
判断（20 个交易日 ≈ 1 个月）：
  走强（绿）  ：RS 近 20 日上升（跑赢大盘）
  走弱（橙）  ：RS 近 20 日下跌，但不到 10%
  特别弱（红）：RS 近 20 日下跌超过 10%，或 RS 创 63 日新低
（RS 是否在 21 日均线之上只写在悬停说明里，作参考）
成分股：标普 500 / 纳指 100 名单来自维基百科，缓存 7 天（cache/index-members.json）。
RS 结果按数据日期缓存（cache/rs-YYYY-MM-DD.json），--page-only 重建时不用重新下载。
"""
from __future__ import annotations

import io
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

ROOT = Path(__file__).parent
CACHE = ROOT / "cache"
MEMBERS = CACHE / "index-members.json"
WIKI_UA = {"User-Agent": "mamahuhu-stock-screener/1.0 (personal study; python-requests)"}  # 维基百科要求注明用途
WINDOW, LOOK, MA, BAD = 63, 20, 21, -0.10


def _wiki(url: str, col: str) -> list[str]:
    t = requests.get(url, headers=WIKI_UA, timeout=40).text
    for tb in pd.read_html(io.StringIO(t)):
        if col in [str(c) for c in tb.columns] and len(tb) >= 90:
            return sorted({str(x).strip().replace(".", "-") for x in tb[col] if str(x).strip()})
    raise ValueError(f"{url} 里没找到成分股表")


def members() -> dict:
    """{"spx": [...], "ndx": [...], "date": "..."}；下载失败用旧缓存。"""
    try:
        old = json.loads(MEMBERS.read_text(encoding="utf-8"))
        if (datetime.now() - datetime.fromisoformat(old["date"])).days < 7:
            return old
    except Exception:  # noqa: BLE001
        old = {}
    try:
        new = dict(spx=_wiki("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", "Symbol"),
                   ndx=_wiki("https://en.wikipedia.org/wiki/List_of_NASDAQ-100_companies", "Ticker"),
                   date=datetime.now().isoformat(timespec="minutes"))
        CACHE.mkdir(exist_ok=True)
        MEMBERS.write_text(json.dumps(new), encoding="utf-8")
        return new
    except Exception:  # noqa: BLE001
        return old or dict(spx=[], ndx=[], date="")


def _one(stock: pd.Series, bench: pd.Series) -> dict | None:
    d = pd.concat([stock, bench], axis=1).dropna()
    if len(d) < WINDOW:
        return None
    rs = (d.iloc[:, 0] / d.iloc[:, 1]).iloc[-WINDOW:]
    line = rs / rs.iloc[0] * 100
    r20 = float(rs.iloc[-1] / rs.iloc[-1 - LOOK] - 1)
    above = bool(rs.iloc[-1] >= rs.iloc[-MA:].mean())
    low = bool(rs.iloc[-1] <= rs.min())
    state = "bad" if (r20 <= BAD or low) else ("up" if r20 > 0 else "weak")
    return dict(v=[round(float(x), 2) for x in line], r20=round(r20 * 100, 1), r63=round(float(line.iloc[-1] - 100), 1),
                above=above, low=low, state=state)


def compute(symbols: list[str], data_date: str) -> dict:
    """{sym: {"spy": {...}, "qqq": {...}, "in_spx": bool, "in_ndx": bool}}"""
    f = CACHE / f"rs-{data_date}.json"
    syms = list(dict.fromkeys(symbols))
    try:
        old = json.loads(f.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        old = {}
    if all(s in old for s in syms):
        return {s: old[s] for s in syms}
    px = yf.download(syms + ["SPY", "QQQ"], period="9mo", auto_adjust=True, progress=False, threads=True)["Close"]
    if data_date:
        px = px[px.index <= pd.Timestamp(data_date)]
    m = members()
    spx, ndx = set(m.get("spx", [])), set(m.get("ndx", []))
    out = dict(old)                            # 和已有缓存合并，不覆盖
    for s in syms:
        if s not in px:
            continue
        out[s] = dict(spy=_one(px[s], px["SPY"]), qqq=_one(px[s], px["QQQ"]), in_spx=s in spx, in_ndx=s in ndx)
    try:
        CACHE.mkdir(exist_ok=True)
        f.write_text(json.dumps(out), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    return {s: out[s] for s in syms if s in out}


LABEL = {"up": "走强", "weak": "走弱", "bad": "特别弱"}


def cell(r: dict | None, bench: str, flag: bool) -> str:
    """表格单元格：缩略图 + 近 20 日变化；flag=True 时右上角插小红旗。"""
    if not r:
        return f'<td class="rs" data-l="RS_{bench}">—</td>'
    v, W, H = r["v"], 72, 24
    lo, hi = min(v + [100]), max(v + [100])
    hi = hi if hi > lo else lo + 1
    pts = " ".join(f"{i / (len(v) - 1) * W:.1f},{H - 2 - (x - lo) / (hi - lo) * (H - 4):.1f}" for i, x in enumerate(v))
    base = H - 2 - (100 - lo) / (hi - lo) * (H - 4)
    why = (f"相对 {bench}：近 20 个交易日 {r['r20']:+.1f}%，近 3 个月 {r['r63']:+.1f}%；"
           f"RS {'在' if r['above'] else '跌破'} 21 日均线{'；创 3 个月新低' if r['low'] else ''} → {LABEL[r['state']]}")
    fl = (f'<span class="rs-flag" title="属于{"纳指 100" if bench == "QQQ" else "标普 500"}成分股">🚩</span>' if flag else "")
    return (f'<td class="rs" data-l="RS_{bench}"><div class="rs-box rs-{r["state"]}" title="{why}">{fl}'
            f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" aria-hidden="true">'
            f'<line x1="0" x2="{W}" y1="{base:.1f}" y2="{base:.1f}" class="rs-b"/>'
            f'<polyline points="{pts}" class="rs-l"/></svg>'
            f'<span class="rs-n">{r["r20"]:+.0f}% · {LABEL[r["state"]]}</span></div></td>')


CSS = """
td.rs { padding-top: 6px; padding-bottom: 6px; }
.rs-box { position: relative; display: inline-flex; flex-direction: column; align-items: center; gap: 1px; padding: 3px 6px 2px; border-radius: 8px; }
.rs-box svg { display: block; overflow: visible; }
.rs-b { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 2 2; opacity: .6; }
.rs-l { fill: none; stroke-width: 1.8; stroke-linejoin: round; }
.rs-n { font-size: 11px; font-weight: 700; white-space: nowrap; }
.rs-up { background: var(--up-bg); } .rs-up .rs-l { stroke: var(--up); } .rs-up .rs-n { color: var(--up); }
.rs-weak { background: var(--amber-bg); } .rs-weak .rs-l { stroke: var(--amber); } .rs-weak .rs-n { color: var(--amber); }
.rs-bad { background: var(--down-bg); } .rs-bad .rs-l { stroke: var(--down); } .rs-bad .rs-n { color: var(--down); }
.rs-flag { position: absolute; top: -7px; right: -7px; font-size: 12px; line-height: 1; }
"""
