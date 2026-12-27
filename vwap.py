"""免费算 AVWAP / 区间成交均价（VWAP），数据来自 yfinance（Yahoo Finance）。

用法：
  .venv/bin/python vwap.py IONQ 2026-11-03              # 从 11-03 开盘锚定到现在的 AVWAP
  .venv/bin/python vwap.py IONQ 2026-11-03 2026-11-14   # 11-03 到 11-14（含）这段的成交均价
  .venv/bin/python vwap.py IONQ 2026-11-03 --daily      # 强制用日线近似

数据粒度自动选择（Yahoo 免费数据的回看上限）：
  起点在 7 天内   → 1 分钟 K 线（最准，接近券商 / TradingView 的数）
  起点在 60 天内  → 5 分钟 K 线
  起点在 730 天内 → 60 分钟 K 线
  更早            → 日线，用 (最高+最低+收盘)/3 × 成交量 近似，误差一般在 1% 以内
只算常规交易时段（不含盘前盘后），和 TradingView 默认的 VWAP 口径一致。
"""
import argparse
import sys
from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf


def pick_interval(start: pd.Timestamp, daily: bool) -> str:
    if daily:
        return "1d"
    age = (pd.Timestamp.now().normalize() - start).days
    if age <= 6:
        return "1m"
    if age <= 58:
        return "5m"
    if age <= 728:
        return "60m"
    return "1d"


def vwap(sym: str, start: str, end: str | None = None, daily: bool = False) -> dict:
    s = pd.Timestamp(start)
    e = pd.Timestamp(end) + timedelta(days=1) if end else None
    iv = pick_interval(s, daily)
    df = yf.Ticker(sym).history(start=s, end=e, interval=iv, prepost=False, auto_adjust=False)
    df = df[df["Volume"] > 0]
    if df.empty:
        raise SystemExit(f"{sym} 在 {start} 之后没有数据（休市日或代码错误？）")
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    cum = (tp * df["Volume"]).cumsum() / df["Volume"].cumsum()
    daily_avwap = cum.groupby(df.index.date).last()
    return {
        "sym": sym.upper(), "interval": iv, "vwap": float(cum.iloc[-1]),
        "last": float(df["Close"].iloc[-1]), "first": df.index[0], "lastbar": df.index[-1],
        "shares": int(df["Volume"].sum()), "by_day": daily_avwap,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="免费算 AVWAP / 区间成交均价")
    ap.add_argument("symbol")
    ap.add_argument("start", help="锚点日期 YYYY-MM-DD（比如突破日、财报跳空日、波段低点）")
    ap.add_argument("end", nargs="?", help="结束日期（含），不写就算到最新")
    ap.add_argument("--daily", action="store_true", help="强制用日线近似")
    a = ap.parse_args()
    r = vwap(a.symbol, a.start, a.end, a.daily)
    label = {"1m": "1 分钟 K 线", "5m": "5 分钟 K 线", "60m": "60 分钟 K 线", "1d": "日线近似"}[r["interval"]]
    title = "区间成交均价" if a.end else "AVWAP（锚定到最新）"
    fmt = "%Y-%m-%d" if r["interval"] == "1d" else "%Y-%m-%d %H:%M"
    print(f"{r['sym']} {title}：${r['vwap']:.2f}   数据：{label}，"
          f"{r['first']:%Y-%m-%d} → {r['lastbar']:{fmt}}，共 {r['shares']:,} 股")
    diff = (r["last"] / r["vwap"] - 1) * 100
    where = "上方" if diff >= 0 else "下方"
    who = "赚钱" if diff >= 0 else "亏钱"
    if a.end:
        print(f"区间最后收盘 ${r['last']:.2f}，在区间均价{where} {abs(diff):.1f}%（到区间结束时，这段时间买进的人平均是{who}的）")
    else:
        print(f"最新价 ${r['last']:.2f}，在 AVWAP {where} {abs(diff):.1f}%（这段时间买进的人平均是{who}的）")
    if len(r["by_day"]) > 1:
        print("\n每天收盘时的 AVWAP：")
        for d, v in r["by_day"].items():
            print(f"  {d}  ${v:.2f}")


if __name__ == "__main__":
    sys.exit(main())
