"""历史交易案例图：真实日线 K 线 + EMA 9/21 + 可选 AVWAP + 买入 / 止损 / 卖出标注，输出内联 SVG。

日线数据第一次下载后缓存到 cache/charts/，之后不再联网（历史数据不会变）。
"""
from __future__ import annotations

import html
import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
CHART_CACHE = ROOT / "cache" / "charts"


def _load(sym: str, start: str, end: str) -> pd.DataFrame:
    CHART_CACHE.mkdir(parents=True, exist_ok=True)
    f = CHART_CACHE / f"{sym}_{start}_{end}.json"
    if f.exists():
        d = pd.read_json(f, orient="split")
    else:
        import yfinance as yf
        pre = (date.fromisoformat(start) - timedelta(days=90)).isoformat()   # 多拿 3 个月算均线
        d = yf.download(sym, start=pre, end=end, auto_adjust=False, progress=False)
        d.columns = [c[0] if isinstance(c, tuple) else c for c in d.columns]
        d = d[["Open", "High", "Low", "Close", "Volume"]].dropna()
        d.to_json(f, orient="split", date_format="iso")
    d.index = pd.to_datetime(d.index).tz_localize(None)
    return d


def chart(sym: str, start: str, end: str, marks: list[dict], avwap: str | None = None,
          stop: dict | None = None, notes: list[dict] | None = None) -> str:
    """marks: [{date, price, kind: buy|sell|info, label}]；stop: {price, from, to, label}；notes: [{date, label}]（顶部事件）"""
    raw = _load(sym, start, end)
    raw["ema9"] = raw["Close"].ewm(span=9, adjust=False).mean()
    raw["ema21"] = raw["Close"].ewm(span=21, adjust=False).mean()
    if avwap:
        a = raw.loc[raw.index >= pd.Timestamp(avwap)]
        tp = (a["High"] + a["Low"] + a["Close"]) / 3
        raw.loc[a.index, "avwap"] = (tp * a["Volume"]).cumsum() / a["Volume"].cumsum()
    d = raw.loc[raw.index >= pd.Timestamp(start)].copy()
    n = len(d)
    W, PH, VH, GAP, L, R, T = 900, 270, 64, 10, 8, 50, 22
    slot = (W - L - R) / n
    bw = max(slot * 0.62, 1.5)
    cols = ["High", "Low", "ema9", "ema21"] + (["avwap"] if avwap else [])
    vals = pd.concat([d[c].dropna() for c in cols])
    extra = [m["price"] for m in marks if m.get("price")] + ([stop["price"]] if stop else [])
    pmin, pmax = min([float(vals.min())] + extra) * 0.97, max([float(vals.max())] + extra) * 1.04
    y = lambda p: T + (pmax - p) / (pmax - pmin) * (PH - T)  # noqa: E731
    vmax = d["Volume"].max() * 1.05
    vy = lambda v: PH + GAP + VH - v / vmax * VH  # noqa: E731
    xi = {ts.date().isoformat(): i for i, ts in enumerate(d.index)}
    cx = lambda i: L + slot * (i + 0.5)  # noqa: E731

    def idx(ds: str) -> int:
        if ds in xi:
            return xi[ds]
        later = [i for k, i in xi.items() if k >= ds]
        return later[0] if later else n - 1

    out = []
    # 价格刻度（右侧）
    step = _nice_step((pmax - pmin) / 5)
    p = (int(pmin / step) + 1) * step
    while p < pmax:
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(p):.1f}" y2="{y(p):.1f}" class="grid"/>'
                   f'<text x="{W - R + 4}" y="{y(p) + 3:.1f}" class="ax">{p:g}</text>')
        p += step
    # 月份刻度
    last_m = None
    for i, ts in enumerate(d.index):
        if ts.month != last_m:
            out.append(f'<text x="{cx(i):.1f}" y="{PH + GAP + VH + 14}" class="ax" text-anchor="middle">{ts.month}月</text>')
            last_m = ts.month
    if stop:
        i0, i1 = idx(stop["from"]), idx(stop["to"])
        out.append(f'<line x1="{cx(i0) - slot:.1f}" x2="{cx(i1) + slot:.1f}" y1="{y(stop["price"]):.1f}" y2="{y(stop["price"]):.1f}" class="stopl"/>'
                   f'<text x="{cx(i1) + slot + 3:.1f}" y="{y(stop["price"]) + 3:.1f}" class="lb stopt">{html.escape(stop["label"])}</text>')
    for name, cls in (("ema21", "e21"), ("ema9", "e9")) + ((("avwap", "av"),) if avwap else ()):
        s = d[name]
        pts = " ".join(f"{cx(i):.1f},{y(v):.1f}" for i, v in enumerate(s) if pd.notna(v))
        out.append(f'<polyline points="{pts}" class="{cls}" fill="none"/>')
    for i, (ts, r) in enumerate(d.iterrows()):
        up = r["Close"] >= r["Open"]
        col = "var(--up)" if up else "var(--down)"
        top, bot = y(max(r["Open"], r["Close"])), y(min(r["Open"], r["Close"]))
        out.append(f'<line x1="{cx(i):.1f}" x2="{cx(i):.1f}" y1="{y(r["High"]):.1f}" y2="{y(r["Low"]):.1f}" stroke="{col}" stroke-width="1"/>'
                   f'<rect x="{cx(i) - bw / 2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(bot - top, 1):.1f}" fill="{col}"/>'
                   f'<rect x="{cx(i) - bw / 2:.1f}" y="{vy(r["Volume"]):.1f}" width="{bw:.1f}" height="{PH + GAP + VH - vy(r["Volume"]):.1f}" fill="{col}" opacity=".45"/>')
    for nt in notes or []:
        i = idx(nt["date"])
        ny = T - 8 + nt.get("dy", 0)
        out.append(f'<line x1="{cx(i):.1f}" x2="{cx(i):.1f}" y1="{T - 4}" y2="{PH}" class="evl"/>'
                   f'<text x="{cx(i) + 3:.1f}" y="{ny}" class="lb ev">{html.escape(nt["label"])}</text>')
    for m in marks:
        i = idx(m["date"])
        x = cx(i)
        hi, lo = d["High"].iloc[i], d["Low"].iloc[i]
        if m["kind"] == "buy":
            yy = y(lo) + 6
            out.append(f'<path d="M{x:.1f},{yy:.1f} l-6,11 h12 z" class="mk-buy"/>'
                       f'<text x="{x:.1f}" y="{yy + 23:.1f}" class="lb buy" text-anchor="middle">{html.escape(m["label"])}</text>')
            if m.get("price"):
                out.append(f'<circle cx="{x:.1f}" cy="{y(m["price"]):.1f}" r="3.2" class="dot-buy"/>')
        elif m["kind"] == "sell":
            yy = y(hi) - 6
            dy = m.get("dy", 0)
            out.append(f'<path d="M{x:.1f},{yy:.1f} l-6,-11 h12 z" class="mk-sell"/>'
                       f'<text x="{x:.1f}" y="{yy - 15 - dy:.1f}" class="lb sell" text-anchor="middle">{html.escape(m["label"])}</text>')
            if m.get("price"):
                out.append(f'<circle cx="{x:.1f}" cy="{y(m["price"]):.1f}" r="3.2" class="dot-sell"/>')
    out.append(f'<line x1="{L}" x2="{W - R}" y1="{PH + GAP / 2}" y2="{PH + GAP / 2}" class="grid"/>')
    legend = ('<span class="lg"><i class="l9"></i>EMA 9</span><span class="lg"><i class="l21"></i>EMA 21</span>'
              + ('<span class="lg"><i class="lav"></i>AVWAP</span>' if avwap else "")
              + '<span class="lg"><i class="lst"></i>止损</span><span class="lg">▲ 买入 ▼ 卖出 · 日线</span>')
    return (f'<div class="tchart"><svg viewBox="0 0 {W} {PH + GAP + VH + 20}" role="img" aria-label="{html.escape(sym)} 日线图">'
            + "".join(out) + f'</svg><div class="tlegend">{legend}</div></div>')


def _nice_step(x: float) -> float:
    for s in (0.1, 0.2, 0.25, 0.5, 1, 2, 2.5, 5, 10, 20, 25, 50, 100):
        if s >= x:
            return s
    return 100


CSS = """
.tchart { margin: 10px 0 4px; }
.tchart svg { width: 100%; height: auto; display: block; background: var(--bg); border-radius: 10px; }
.tchart .grid { stroke: var(--line); stroke-width: 1; }
.tchart .ax { font-size: 10px; fill: var(--muted); }
.tchart .e9 { stroke: #2f6fe4; stroke-width: 1.6; }
.tchart .e21 { stroke: #e08a00; stroke-width: 1.6; }
.tchart .av { stroke: #9b51e0; stroke-width: 1.6; stroke-dasharray: 5 3; }
.tchart .stopl { stroke: var(--down); stroke-width: 1.4; stroke-dasharray: 4 3; }
.tchart .evl { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 2 3; }
.tchart .lb { font-size: 11px; font-weight: 700; }
.tchart .buy { fill: var(--up); } .tchart .sell { fill: #2f6fe4; } .tchart .stopt { fill: var(--down); } .tchart .ev { fill: var(--muted); font-weight: 600; }
.tchart .mk-buy, .tchart .dot-buy { fill: var(--up); } .tchart .mk-sell, .tchart .dot-sell { fill: #2f6fe4; }
.tchart .dot-buy, .tchart .dot-sell { stroke: var(--card); stroke-width: 1.2; }
.tlegend { display: flex; flex-wrap: wrap; gap: 12px; font-size: 11.5px; color: var(--muted); margin-top: 4px; }
.tlegend i { display: inline-block; width: 16px; height: 0; border-top: 2px solid; margin-right: 4px; vertical-align: middle; }
.tlegend .l9 { border-color: #2f6fe4; } .tlegend .l21 { border-color: #e08a00; } .tlegend .lav { border-color: #9b51e0; border-top-style: dashed; }
.tlegend .lst { border-color: var(--down); border-top-style: dashed; }
"""
