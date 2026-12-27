"""
交易铁律上方的四个参数：市场广度（MMFI / MMTH）+ 宏观资金松紧（US10Y / DXY）。

MMFI / MMTH 在 Yahoo 上没有，用每天扫描下载的全部美股自己算：
  MMFI ≈ 收盘价在 50 日均线上方的股票占比，MMTH ≈ 在 200 日均线上方的占比。
扫描时算出最近约 80 个交易日的序列存到 cache/breadth.csv，只重建网页时直接读。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parent
BREADTH = ROOT / "cache" / "breadth.csv"
KEEP_DAYS = 80


# ---------- 市场广度 ----------
def compute_breadth(data: dict[str, pd.DataFrame], data_date) -> pd.DataFrame:
    closes = pd.concat({s: d["Close"] for s, d in data.items()}, axis=1)
    closes = closes[closes.index.date <= data_date]
    out = {}
    for n, key in ((50, "mmfi"), (200, "mmth")):
        ma = closes.rolling(n, min_periods=n).mean()
        valid = ma.notna() & closes.notna()
        cnt = valid.sum(axis=1)
        pct = ((closes > ma) & valid).sum(axis=1) / cnt.replace(0, np.nan) * 100
        out[key] = pct.where(cnt >= 1000)          # 样本太少的早期日子不要
        out[f"n_{key}"] = cnt
    df = pd.DataFrame(out).dropna(subset=["mmfi"]).tail(KEEP_DAYS)
    df.index = df.index.date
    df.index.name = "date"
    return df


def save_breadth(df: pd.DataFrame) -> None:
    BREADTH.parent.mkdir(exist_ok=True)
    df.round(2).to_csv(BREADTH)


def load_breadth() -> pd.DataFrame | None:
    if not BREADTH.exists():
        return None
    df = pd.read_csv(BREADTH, parse_dates=["date"]).set_index("date")
    df.index = df.index.date
    return df


def _series(s: pd.Series) -> dict:
    s = s.dropna()
    return dict(dates=[pd.Timestamp(d).strftime("%m-%d") for d in s.index], values=[round(float(v), 2) for v in s.values])


def mmfi_level(cur: float, low60: float, index_up: bool) -> tuple[str, str]:
    if low60 < 20 and cur > 50:
        return "转强信号：从 20% 以下回升并突破 50%", "green"
    if cur >= 50:
        return "多数股票在涨", "green"
    if cur >= 40:
        return "中性", "yellow"
    if cur < 20:
        return "极度超卖，等回升过 50%", "red"
    if index_up:
        return "指数在涨但多数股票弱：少数巨头撑场，别重仓", "red"
    return "偏弱，多数股票在 50 日线下", "orange"


def mmth_level(cur: float) -> tuple[str, str]:
    if cur >= 55:
        return "长期健康牛市", "green"
    if cur >= 40:
        return "中性 / 过渡", "yellow"
    if cur >= 25:
        return "偏弱", "orange"
    return "熊市特征", "red"


def breadth_gauges(regime: dict) -> dict:
    df = load_breadth()
    if df is None or df.empty:
        return dict(mmfi=None, mmth=None)
    spy = next((r for r in regime.get("rows", []) if r["sym"] == "SPY"), None)
    index_up = bool(spy and spy["above20"] and spy["up20"])
    f = df["mmfi"].dropna()
    cur = float(f.iloc[-1])
    low60 = float(f.tail(60).min())
    chg5 = cur - float(f.iloc[-6]) if len(f) > 5 else 0.0
    label, color = mmfi_level(cur, low60, index_up)
    mmfi = dict(value=cur, chg5=chg5, low60=low60, label=label, color=color, n=int(df["n_mmfi"].iloc[-1]),
                date=str(f.index[-1]), guides=[20, 50], **_series(f.tail(60)))
    mmth = None
    t = df["mmth"].dropna()
    if len(t):
        cur_t = float(t.iloc[-1])
        label, color = mmth_level(cur_t)
        mmth = dict(value=cur_t, chg5=cur_t - float(t.iloc[-6]) if len(t) > 5 else 0.0, label=label, color=color,
                    n=int(df["n_mmth"].iloc[-1]), date=str(t.index[-1]), guides=[55], **_series(t.tail(60)))
    return dict(mmfi=mmfi, mmth=mmth)


# ---------- 宏观资金松紧 ----------
def us10y_level(chg_bp: float) -> tuple[str, str]:
    if chg_bp >= 40:
        return "大幅飙升，高估值股承压", "red"
    if chg_bp >= 15:
        return "上行，成长股有压力", "orange"
    if chg_bp > -15:
        return "平稳", "green"
    return "下行，利好科技成长股", "green"


def dxy_level(chg: float) -> tuple[str, str]:
    if chg >= 0.03:
        return "暴涨，抽紧全球流动性", "red"
    if chg >= 0.015:
        return "走强，压制科技巨头海外利润", "orange"
    if chg > -0.015:
        return "横盘", "green"
    return "走弱，利好美股", "green"


def macro_gauges() -> dict:
    out = dict(us10y=None, dxy=None)
    try:
        df = yf.download(["^TNX", "DX-Y.NYB"], period="6mo", group_by="ticker", auto_adjust=False, progress=False)
    except Exception as e:  # noqa: BLE001
        print(f"  美债 / 美元指数获取失败：{e}")
        return out
    for key, sym in (("us10y", "^TNX"), ("dxy", "DX-Y.NYB")):
        try:
            c = df[sym]["Close"].dropna()
        except KeyError:
            continue
        if len(c) < 25:
            continue
        cur, prev20 = float(c.iloc[-1]), float(c.iloc[-21])
        ma50 = float(c.tail(50).mean())
        if key == "us10y":
            chg = (cur - prev20) * 100                     # 基点
            label, color = us10y_level(chg)
        else:
            chg = cur / prev20 - 1
            label, color = dxy_level(chg)
        out[key] = dict(value=cur, chg20=chg, ma50=ma50, label=label, color=color, date=str(c.index[-1].date()),
                        guides=[], **_series(c.tail(60)))
    return out


def gauges(regime: dict) -> dict:
    return {**breadth_gauges(regime), **macro_gauges()}


def to_markdown(g: dict) -> list[str]:
    p = []
    if g.get("mmfi"):
        p.append(f"MMFI {g['mmfi']['value']:.0f}%（{g['mmfi']['label']}）")
    if g.get("mmth"):
        p.append(f"MMTH {g['mmth']['value']:.0f}%（{g['mmth']['label']}）")
    if g.get("us10y"):
        p.append(f"US10Y {g['us10y']['value']:.2f}%（1 个月 {g['us10y']['chg20']:+.0f}bp，{g['us10y']['label']}）")
    if g.get("dxy"):
        p.append(f"DXY {g['dxy']['value']:.1f}（1 个月 {g['dxy']['chg20'] * 100:+.1f}%，{g['dxy']['label']}）")
    return [f"> 广度与宏观：{' · '.join(p)}", ""] if p else []
