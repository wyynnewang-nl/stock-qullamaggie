#!/usr/bin/env python3
"""
Qullamaggie 风格的每日选股扫描（美股）。

流程：
  1. 从 nasdaqtrader.com 拉全部美股普通股代码（剔除 ETF、权证、优先股等）
  2. 用 yfinance 下载近 1 年日线
  3. 流动性 + 波动性过滤（价格、成交额、ADR）
  4. 找动量龙头：1/3/6 个月涨幅排在全市场前 3%
  5. 在龙头里找"突破前整理"形态：贴着上升均线、靠近高点、振幅收窄、量缩
  6. 另列 Episodic Pivot（消息/财报跳空 ≥10% 且放巨量）
  7. 输出 reports/YYYY-MM-DD.md + candidates CSV，追加 history.csv

用法：  .venv/bin/python screener.py            # 正常跑
        .venv/bin/python screener.py --limit 300  # 只扫前 300 个代码，测试用
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import time
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yfinance as yf

import longterm
import rates
import sentiment
import climate
import macro
import journal
import journal_page
import market
import market_page
import cross
import cross_page
import webpage

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
CACHE = ROOT / "cache"
EARN_CACHE = CACHE / "earnings.json"
HISTORY = REPORTS / "history.csv"

# ---------- 参数（可调） ----------
MIN_PRICE = 5.0            # 美元
MIN_DOLLAR_VOL = 5e6       # 20 日平均成交额
MIN_AVG_VOL = 200_000      # 20 日平均成交量（股）
MIN_ADR = 4.0              # 20 日平均日内振幅 %（Q 偏好 >5%）
LEADER_PCTL = 97           # 1/3/6 月涨幅任一项排进前 3%
MAX_DIST_FROM_HIGH = -0.15 # 距 63 日高点不超过 15%
TOP_N = 10
EP_MIN_GAP = 0.10          # EP 跳空 ≥10%
EP_MIN_VOL_MULT = 3.0      # EP 当日量 ≥ 3 倍均量
CHUNK = 250

BAD_NAME_WORDS = (
    "warrant", "right", " unit", "units", "preferred", "notes due", "debenture",
    "depositary share representing", "% ", "acquisition corp", "trust preferred",
)


# nasdaqtrader 交易所代码 → TradingView 前缀
TV_EXCHANGE = {"N": "NYSE", "A": "AMEX", "P": "AMEX", "Z": "BATS", "V": "IEX"}


# 自己账号里存好指标（10/20/50 日线、成交量等）的图表布局 ID；链接带不了指标，只能靠布局
TV_LAYOUT = "w3sfFSJt"


def tv_url(symbol: str, exchange: str = "") -> str:
    """TradingView 图表链接：打开自己的布局 + 日线；带交易所前缀避免同名代码跳错。BRK-B → BRK.B"""
    s = symbol.replace("-", ".")
    layout = f"{TV_LAYOUT}/" if TV_LAYOUT else ""
    return f"https://www.tradingview.com/chart/{layout}?symbol={exchange + '%3A' if exchange else ''}{s}&interval=D"


# ---------- 1. 股票池 ----------
def load_universe() -> pd.DataFrame:
    urls = {
        "nasdaq": "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt",
        "other": "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt",
    }
    frames = []
    for kind, url in urls.items():
        txt = requests.get(url, timeout=30).text
        df = pd.read_csv(io.StringIO(txt), sep="|")
        df = df[~df.iloc[:, 0].astype(str).str.startswith("File Creation")]
        if kind == "nasdaq":
            df = df.rename(columns={"Symbol": "symbol", "Security Name": "name"})
            df["exchange"] = "NASDAQ"
        else:
            df = df.rename(columns={"ACT Symbol": "symbol", "Security Name": "name"})
            df["exchange"] = df["Exchange"].map(TV_EXCHANGE).fillna("")
        df = df[(df["ETF"] == "N") & (df["Test Issue"] == "N")]
        frames.append(df[["symbol", "name", "exchange"]])
    u = pd.concat(frames).dropna()
    u["symbol"] = u["symbol"].astype(str)
    u = u[~u["symbol"].str.contains(r"[\$\^]")]
    u["symbol"] = u["symbol"].str.replace(".", "-", regex=False)  # BRK.B -> BRK-B
    low = u["name"].str.lower()
    mask = np.ones(len(u), dtype=bool)
    for w in BAD_NAME_WORDS:
        mask &= ~low.str.contains(w, regex=False).to_numpy()
    u = u[mask].drop_duplicates("symbol")
    u["name"] = u["name"].str.replace(
        r"\s*[-,]?\s*(Class [A-Z]\s*)?(Common|Ordinary|American Depositary|ADS|Shares of Beneficial).*$",
        "", regex=True, case=False)
    return u.reset_index(drop=True)


# ---------- 2. 下载 ----------
def download(symbols: list[str]) -> dict[str, pd.DataFrame]:
    out: dict[str, pd.DataFrame] = {}
    for i in range(0, len(symbols), CHUNK):
        batch = symbols[i : i + CHUNK]
        for attempt in range(3):
            try:
                df = yf.download(
                    batch, period="1y", interval="1d", group_by="ticker",
                    auto_adjust=True, threads=True, progress=False,
                )
                break
            except Exception as e:  # noqa: BLE001
                print(f"  批次 {i} 失败（{e}），重试…", file=sys.stderr)
                time.sleep(5 * (attempt + 1))
        else:
            continue
        for s in batch:
            try:
                d = df[s] if isinstance(df.columns, pd.MultiIndex) else df
                d = d.dropna(subset=["Close"])
                if len(d) >= 130:
                    out[s] = d
            except KeyError:
                pass
        print(f"  已下载 {min(i + CHUNK, len(symbols))}/{len(symbols)}，有效 {len(out)}", file=sys.stderr)
    return out


# ---------- 3. 指标 ----------
def metrics(sym: str, d: pd.DataFrame) -> dict | None:
    o, h, l, c, v = (d[k].to_numpy(dtype=float) for k in ("Open", "High", "Low", "Close", "Volume"))
    if np.any(l[-20:] <= 0):
        return None
    adr = (np.mean(h[-20:] / l[-20:]) - 1) * 100
    avg_vol = np.mean(v[-20:])
    dvol = np.mean(c[-20:] * v[-20:])
    sma = lambda n, off=0: np.mean(c[len(c) - n - off : len(c) - off])  # noqa: E731
    sma10, sma20, sma50 = sma(10), sma(20), sma(50)
    sma50_prev = sma(50, 10)
    hi63 = np.max(h[-63:])
    lo10, hi10 = np.min(l[-10:]), np.max(h[-10:])
    lo5, hi5 = np.min(l[-5:]), np.max(h[-5:])
    vol50 = np.mean(v[-51:-1])
    return dict(
        symbol=sym,
        close=c[-1],
        chg1d=c[-1] / c[-2] - 1,
        r1m=c[-1] / c[-22] - 1,
        r3m=c[-1] / c[-64] - 1,
        r6m=c[-1] / c[-127] - 1,
        adr=adr,
        avg_vol=avg_vol,
        dvol=dvol,
        sma10=sma10, sma20=sma20, sma50=sma50,
        sma50_rising=sma50 > sma50_prev,
        dist_hi=c[-1] / hi63 - 1,
        range10=(hi10 - lo10) / c[-1] * 100,
        range5=(hi5 - lo5) / c[-1] * 100,
        hi5=hi5, lo5=lo5, lo10=lo10,
        ext10=(c[-1] / sma10 - 1) * 100,
        vol_dry=np.mean(v[-5:]) / vol50 if vol50 else np.nan,
        gap=o[-1] / c[-2] - 1,
        vol_mult=v[-1] / vol50 if vol50 else np.nan,
        close_pos=(c[-1] - l[-1]) / (h[-1] - l[-1]) if h[-1] > l[-1] else 0.5,
        dvol_today=c[-1] * v[-1],
        vol_today=v[-1],
        last_date=d.index[-1].date(),
        **breakout_checks(o, h, l, c, v),
    )


def weinstein_stage(c) -> str:
    """Weinstein 四阶段（用 150 日线近似 30 周线）。数据不够时返回空串。
    2 = 站上 30 周线且均线向上；4 = 在下方且均线向下；均线走平时，之前涨过算 3（做头），否则算 1（筑底）。"""
    if len(c) < 211:
        return ""
    ma = lambda off: float(np.mean(c[len(c) - 150 - off: len(c) - off]))  # noqa: E731
    now, m20, m60 = ma(0), ma(20), ma(60)
    slope = now / m20 - 1
    if c[-1] > now and slope > 0.01:
        return "2"
    if c[-1] < now and slope < -0.01:
        return "4"
    if abs(slope) <= 0.01:
        return "3" if now / m60 - 1 > 0.05 else "1"
    return "2?" if c[-1] > now else "4?"   # 价格和均线方向不一致：过渡期


def smoothness(c, n: int = 126) -> dict:
    """上涨是否平滑（Da, Gurun & Warachka 2014 “frog in the pan”）：
    过去约半年里上涨日占比、下跌日占比。同样涨幅，靠很多小阳线慢慢涨上去的，之后更能继续涨；
    靠少数几天跳空拉上去的，动量更容易消失。fip = 涨跌方向 ×（下跌日占比 − 上涨日占比），越负越平滑。"""
    if len(c) < n + 1:
        return dict(up_days=np.nan, dn_days=np.nan, fip=np.nan)
    r = c[-n:] / c[-n - 1:-1] - 1
    up, dn = float(np.mean(r > 0)), float(np.mean(r < 0))
    return dict(up_days=up, dn_days=dn, fip=float(np.sign(c[-1] / c[-n - 1] - 1) * (dn - up)))


def breakout_checks(o, h, l, c, v) -> dict:
    """候选表里“真假突破”5 列（含义见 breakout.html 和表头 ⓘ）。"""
    n = len(c)
    vol20 = np.mean(v[-21:-1])
    out = dict(
        vol_r20=v[-1] / vol20 if vol20 else np.nan,     # 今天量 ÷ 前 20 日均量（不含今天）
        d10=c[-1] / np.mean(c[-10:]) - 1,               # 收盘离 10 日线
        d20=c[-1] / np.mean(c[-20:]) - 1,               # 收盘离 20 日线
        gap_state="none", gap_ago=np.nan, gap_pct=np.nan,
        bo_state="none", bo_days=np.nan, bo_level=np.max(h[-20:]), bo_ago=np.nan,
        max1d=float(np.max(c[-21:] / c[-22:-1] - 1)),   # 近 21 天最大单日涨幅（彩票型股票提醒）
        stage=weinstein_stage(c),
        **smoothness(c),
    )
    # 缺口：近 20 个交易日里最近一次“开盘高于前一天最高价、且比前收高 ≥2%”的跳空
    for j in range(n - 1, max(n - 21, 0), -1):
        if o[j] > h[j - 1] and o[j] / c[j - 1] - 1 >= 0.02:
            low_since = np.min(l[j:])
            out.update(gap_ago=n - 1 - j, gap_pct=o[j] / c[j - 1] - 1,
                       gap_state="open" if low_since > h[j - 1] else ("partial" if low_since > c[j - 1] else "filled"))
            break
    # 突破：收盘高于“前 20 天最高价”（箱顶）。找最近 60 天里最近一次从箱体里第一次收上去的那天
    piv = lambda t: np.max(h[t - 20 : t])  # noqa: E731
    for t in range(n - 1, max(n - 61, 21), -1):
        if c[t] > piv(t) and c[t - 1] <= piv(t - 1):
            lvl = piv(t)
            below = np.nonzero(c[t:] < lvl)[0]
            if c[-1] < lvl:
                state, days = "failed", 0
            elif len(below):
                state, days = "reclaim", n - 1 - (t + below[-1])
            else:
                state, days = "held", n - t
            out.update(bo_state=state, bo_days=days, bo_level=lvl, bo_ago=n - 1 - t)
            break
    return out


# ---------- 4/5. 筛选打分 ----------
def screen(m: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    liq = m[(m.close >= MIN_PRICE) & (m.dvol >= MIN_DOLLAR_VOL) & (m.avg_vol >= MIN_AVG_VOL)].copy()
    for k in ("r1m", "r3m", "r6m"):
        liq[f"p_{k}"] = liq[k].rank(pct=True) * 100
    liq["p_mom"] = liq[["p_r1m", "p_r3m", "p_r6m"]].max(axis=1)
    liq["leader"] = liq["p_mom"] >= LEADER_PCTL

    s = liq[
        liq.leader
        & (liq.adr >= MIN_ADR)
        & (liq.close > liq.sma20)
        & (liq.sma20 > liq.sma50)
        & liq.sma50_rising
        & (liq.close >= liq.sma10 * 0.98)               # 贴着 10 日线
        & (liq.dist_hi >= MAX_DIST_FROM_HIGH)
        & (liq.ext10 <= 1.5 * liq.adr)                  # 还没涨飞
    ].copy()

    # 紧致度：10 日振幅 / ADR，越小越紧（典型旗形 ≈ 2–3）
    s["tight"] = s.range10 / s.adr
    pr = lambda x, asc=True: x.rank(pct=True, ascending=asc)  # noqa: E731
    s["score"] = 100 * (
        0.35 * pr(s[["p_r1m", "p_r3m", "p_r6m"]].mean(axis=1))
        + 0.25 * pr(s.tight, asc=False)
        + 0.15 * pr(s.dist_hi)
        + 0.15 * pr(s.vol_dry, asc=False)
        + 0.10 * pr(s.adr)
    )
    s = s.sort_values("score", ascending=False)
    # 交易计划草稿：突破 5 日高点买入；止损取 5 日低点与"入场价 − 1×ADR"中较近者
    s["entry"] = s.hi5 * 1.001
    s["stop"] = np.maximum(s.lo5, s.entry * (1 - s.adr / 100))
    s["risk_pct"] = (s.entry - s.stop) / s.entry * 100

    ep = m[
        (m.gap >= EP_MIN_GAP) & (m.vol_mult >= EP_MIN_VOL_MULT)
        & (m.close >= MIN_PRICE) & (m.dvol_today >= 1e7) & (m.close_pos >= 0.5)
    ].sort_values("vol_mult", ascending=False)
    return s, ep, liq


INDEX_NAMES = {"QQQ": "纳斯达克 100", "IWM": "罗素 2000（小盘股）", "SPY": "标普 500"}

STATES = {
    "fast": dict(icon="🚀", label="需要快速入场", light="🟢",
                 advice="纳指刚重新站上 10 日线和 20 日线，新一轮上涨的头几天往往是龙头突破最赚钱的时候。"
                        "Q 在这个阶段会果断出手：从最强、整理最紧的候选里挑 3–5 只，突破就买，每笔风险 0.5–1%。"),
    "go": dict(icon="🟢", label="值得入场", light="🟢",
               advice="纳指在向上的 10 日线和 20 日线之上，突破成功率高。按正常仓位做突破，每笔风险 0.5–1%，"
                      "已有持仓继续拿，跌破 10/20 日线再走。"),
    "caution": dict(icon="🟡", label="谨慎，轻仓试探", light="🟡",
                    advice="信号混合：指数在部分均线之上、部分之下，或者均线还没拐头。只做最强、最紧的 1–2 只，"
                           "仓位减半，每笔风险 0.25%，等指数重新站稳 10/20 日线再加码。"),
    "wait": dict(icon="🔴", label="空仓休息", light="🔴",
                 advice="纳指跌破了 20 日和 50 日线（或 10 日和 20 日线），这时候突破很容易失败。按铁律直接空仓，不用真钱硬做，"
                        "把时间用来复盘、建观察名单。等指数重新站上 10/20 日线（尤其是 10 日线拐头向上）再动手。"),
}


def _index_state(r: dict) -> str:
    if not r["above20"] and not r["above50"]:   # 铁律 1：跌破 20 日和 50 日线 → 空仓
        return "wait"
    if r["above10"] and r["above20"]:
        if r["fresh"]:
            return "fast"
        return "go" if (r["up10"] and r["up20"]) else "caution"
    if not r["above10"] and not r["above20"]:
        return "wait"
    return "caution"


def market_regime(syms=("QQQ", "IWM", "SPY")) -> dict:
    rows = []
    # 网络刚恢复时 Yahoo 偶尔返回空数据：最多试 3 次，还不行就报一个看得懂的错（run.sh 会整体重试）
    for attempt in range(3):
        df = yf.download(list(syms), period="1y", group_by="ticker", auto_adjust=True, progress=False)
        if all(s in df.columns.get_level_values(0) and df[s]["Close"].dropna().size >= 60 for s in syms):
            break
        time.sleep(30)
    else:
        raise RuntimeError(f"指数 {', '.join(syms)} 日线下载失败（多半是没网或 Yahoo 限流）")
    for s in syms:
        c = df[s]["Close"].dropna()
        s10, s20, s50 = (c.rolling(n).mean() for n in (10, 20, 50))
        below20_recent = (c.iloc[-6:-1] < s20.iloc[-6:-1]).any()  # 前 5 天里有收在 20 日线下
        r = dict(
            sym=s, name=INDEX_NAMES.get(s, s), close=c.iloc[-1], chg1d=c.iloc[-1] / c.iloc[-2] - 1,
            sma10=s10.iloc[-1], sma20=s20.iloc[-1], sma50=s50.iloc[-1],
            above10=c.iloc[-1] > s10.iloc[-1], above20=c.iloc[-1] > s20.iloc[-1], above50=c.iloc[-1] > s50.iloc[-1],
            up10=s10.iloc[-1] > s10.iloc[-2], up20=s20.iloc[-1] > s20.iloc[-2],
            off_high=c.iloc[-1] / c.iloc[-252:].max() - 1,
        )
        r["fresh"] = bool(r["above10"] and r["above20"] and below20_recent)
        r["state"] = _index_state(r)
        r["light"] = STATES[r["state"]]["light"]
        r["rising"] = r["up10"] and r["up20"]
        rows.append(r)

    # 以纳指为准（Q 主要看 QQQ），小盘股 IWM 做确认：纳指好而小盘股差，就降一级
    # 铁律 1：QQQ 和 SPY 的 10/20 日线都多头向上才积极出手；QQQ 走坏就空仓。小盘股 IWM 太弱也降一级
    q = next(r for r in rows if r["sym"] == "QQQ")
    spy = next((r for r in rows if r["sym"] == "SPY"), q)
    iwm = next((r for r in rows if r["sym"] == "IWM"), q)
    crash = None
    for s in ("QQQ", "SPY"):  # 动量崩盘风险期：近 6 个月内从一年高点跌了 ≥20%，现在已从低点反弹 ≥10%
        c = df[s]["Close"].dropna()
        lo_i = int(np.argmin(c.iloc[-126:].to_numpy())) + len(c) - 126
        hi = c.iloc[:lo_i + 1].max()
        dd, bounce = c.iloc[lo_i] / hi - 1, c.iloc[-1] / c.iloc[lo_i] - 1
        if dd <= -0.20 and bounce >= 0.10:
            crash = dict(sym=s, dd=float(dd), bounce=float(bounce), low_date=str(c.index[lo_i].date()),
                         days=len(c) - 1 - lo_i)
            break
    overall = q["state"]
    if overall in ("fast", "go") and (spy["state"] not in ("fast", "go") or iwm["state"] == "wait"):
        overall = "caution"
    return dict(rows=rows, overall=overall, rule1=rule1_status(q, spy), mom_crash=crash)


def rule1_status(q: dict, spy: dict) -> dict:
    """铁律 1 今天的结论。"""
    if not q["above20"] and not q["above50"]:
        return dict(color="down", verdict="空仓休息，只练图",
                    why=f"QQQ 收 {q['close']:.2f}，已跌破 20 日线（{q['sma20']:.2f}）和 50 日线（{q['sma50']:.2f}）。")
    bull = lambda r: r["above10"] and r["above20"] and r["up10"] and r["up20"]  # noqa: E731
    if bull(q) and bull(spy):
        return dict(color="up", verdict="可以积极出手",
                    why="QQQ 和 SPY 都站在向上的 10 日、20 日线之上。")
    bad = [f"{r['sym']} " + "、".join(
        t for t, ok in ((f"在 10 日线下", not r["above10"]), (f"在 20 日线下", not r["above20"]),
                        ("10 日线向下", not r["up10"]), ("20 日线向下", not r["up20"])) if ok)
        for r in (q, spy) if not bull(r)]
    return dict(color="amber", verdict="均线没有多头向上，忍住不动",
                why="；".join(bad) + "。图形再漂亮也不买，等 10/20 日线重新多头向上。")


def describe_index(r: dict) -> str:
    pos = lambda above, name, val: f"在{name}（{val:.2f}）{'上方' if above else '下方'}"  # noqa: E731
    dirs = f"10 日线{'向上' if r['up10'] else '向下'}、20 日线{'向上' if r['up20'] else '向下'}"
    s = (f"{r['sym']} 收 {r['close']:.2f}（{r['chg1d'] * 100:+.1f}%），"
         f"{pos(r['above10'], '10 日线', r['sma10'])}、{pos(r['above20'], '20 日线', r['sma20'])}、"
         f"{pos(r['above50'], '50 日线', r['sma50'])}；{dirs}；距一年高点 {r['off_high'] * 100:.1f}%。")
    if r["fresh"]:
        s += "最近几天刚重新站上 20 日线。"
    return s


def earnings_of(sym: str) -> dict:
    """下次财报日。公司没公布时，按上次财报 + 91 天（季度）预估。"""
    today = datetime.now().date()
    dates, failed = [], True
    for wait in (0, 5, 15):                    # 大批量下载后 Yahoo 偶尔返回 401（Invalid Crumb），等一下再试
        time.sleep(wait)
        try:
            dates = sorted((yf.Ticker(sym).calendar or {}).get("Earnings Date") or [])
            failed = False
            break
        except Exception:  # noqa: BLE001
            continue
    try:
        cache = json.loads(EARN_CACHE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        cache = {}
    if failed or not dates:                    # 还是拿不到：用上次成功查到、而且还没过期的日期
        old = cache.get(sym)
        if old and old.get("earn_next", "") >= str(today):
            return {k: old[k] for k in ("earn_next", "earn_est", "earn_last")}
        return dict(earn_next="", earn_est=False, earn_last="")
    future = [d for d in dates if d >= today]
    past = [d for d in dates if d < today]
    if future:
        out = dict(earn_next=str(future[0]), earn_est=False, earn_last=str(past[-1]) if past else "")
    else:
        last = past[-1]
        nxt = last + pd.Timedelta(days=91)
        while nxt < today:  # 数据太旧时往后推
            nxt += pd.Timedelta(days=91)
        out = dict(earn_next=str(nxt), earn_est=True, earn_last=str(last))
    cache[sym] = out
    try:
        EARN_CACHE.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    return out


MCAP_CACHE = CACHE / "mcap.json"


def add_caps(top: pd.DataFrame) -> pd.DataFrame:
    """市值（美元），Yahoo 拉取，缓存 7 天。失败的留空。"""
    try:
        cache = json.loads(MCAP_CACHE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        cache = {}
    today = date.today()
    out = []
    for s in top.symbol:
        c = cache.get(s)
        if c and (today - date.fromisoformat(c["d"])).days < 7:
            out.append(c["v"])
            continue
        try:
            v = float(yf.Ticker(s).fast_info["marketCap"] or "nan")
        except Exception:  # noqa: BLE001
            v = float("nan")
        if v == v:
            cache[s] = dict(d=today.isoformat(), v=v)
        out.append(v)
    MCAP_CACHE.write_text(json.dumps(cache), encoding="utf-8")
    top = top.copy()
    top["mcap"] = out
    return top


def _fv_num(x) -> float:
    """Finviz 文本 → 数字：'12.5%' → 0.125，'40.78M' → 4.078e7，'-' → nan。"""
    x = str(x or "").strip().replace(",", "")
    if not x or x == "-":
        return float("nan")
    mult = {"%": 0.01, "K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}.get(x[-1], 1)
    try:
        return float(x[:-1] if mult != 1 else x) * mult
    except ValueError:
        return float("nan")


def add_fund(top: pd.DataFrame) -> pd.DataFrame:
    """基本面催化剂和筹码（Finviz 个股页，当天缓存）：季度 EPS / 营收同比、财报超预期、内部人和机构、流通股、做空、Beta、上市日期。"""
    fv = market.finviz_many(top.symbol.tolist())
    rows = []
    for s in top.symbol:
        f = fv.get(s) or {}
        row = {f"fv_{k}": _fv_num(f.get(k)) for k in market.FV_EXTRA if k != "ipo"}
        row["fv_inst_trans"] = _fv_num(f.get("inst_trans"))
        try:
            row["fv_ipo"] = datetime.strptime(f.get("ipo", ""), "%b %d, %Y").date().isoformat()
        except ValueError:
            row["fv_ipo"] = ""
        row["fv_industry"] = f.get("industry", "")
        rows.append(row)
    e = pd.DataFrame(rows, index=top.index)
    return pd.concat([top.drop(columns=e.columns, errors="ignore"), e], axis=1)


def add_peers(top: pd.DataFrame) -> pd.DataFrame:
    """同行业今天还有几只在龙头名单里（行业动量）。名单 = 美股市场页的候选（1/3/6 个月涨幅前 3% 的龙头 + 形态候选），
    行业用 Finviz 的细分行业（Industry），比大板块（Sector）更能说明是不是整个行业在动。"""
    mk = market.load_latest() or {}
    by_ind: dict[str, list[str]] = {}
    for x in mk.get("stocks", []):
        if x.get("industry"):
            by_ind.setdefault(x["industry"], []).append(x["symbol"])
    fv = market.load_finviz()
    n, lst = [], []
    for s in top.symbol:
        ind = (fv.get(s) or {}).get("industry", "")
        peers = [x for x in by_ind.get(ind, []) if x != s] if ind else []
        n.append(len(peers) if ind and mk else np.nan)
        lst.append(" ".join(peers[:8]))
    top = top.copy()
    top["peers_ind"], top["peers_list"] = n, lst
    return top


def add_earnings(top: pd.DataFrame) -> pd.DataFrame:
    e = pd.DataFrame([earnings_of(s) for s in top.symbol], index=top.index)
    return pd.concat([top.drop(columns=e.columns, errors="ignore"), e], axis=1)


def sector_of(sym: str) -> str:
    info = longterm.get_info(sym)
    return f"{info.get('sector') or '?'} / {info.get('industry') or '?'}"


# ---------- 7. 报告 ----------
def streak(sym: str, hist: pd.DataFrame, today: str) -> str:
    if hist.empty:
        return "新"
    dates = sorted(hist.date.unique())
    dates = [x for x in dates if x != today]
    n = 0
    for dt in reversed(dates):
        if ((hist.date == dt) & (hist.symbol == sym)).any():
            n += 1
        else:
            break
    return "新" if n == 0 else f"第{n + 1}天"


def fmt_pct(x, signed=True):
    return f"{x * 100:+.0f}%" if signed else f"{x * 100:.0f}%"


def write_report(day: str, top: pd.DataFrame, ep: pd.DataFrame, regime, stats: dict, names: dict,
                 core: list | None = None, idx: dict | None = None, rv: tuple | None = None,
                 gauges: dict | None = None) -> Path:
    hist = pd.read_csv(HISTORY) if HISTORY.exists() else pd.DataFrame(columns=["date", "symbol", "score"])
    L = [f"# Qullamaggie 扫描 · {day}", ""]
    L.append(f"> 数据截至美股 {stats['data_date']} 收盘 · 扫描 {stats['scanned']} 只 → 流动性合格 {stats['liquid']} → "
             f"动量龙头 {stats['leaders']} → 形态合格 {stats['setups']}。仅供学习，不构成投资建议。")
    if gauges:
        L += [""] + sentiment.to_markdown(gauges) + climate.to_markdown(climate.classify(idx or {}, regime, gauges))
        try:
            L += macro.to_markdown(macro.gauges(regime))
        except Exception:  # noqa: BLE001
            pass
    L += ["", "## 大盘环境", "", "| 指数 | 收盘 | >10日线 | >20日线 | >50日线 | 10/20日线上行 | 信号 |", "|---|---|---|---|---|---|---|"]
    ok = lambda b: "✓" if b else "✗"  # noqa: E731
    for r in regime["rows"]:
        L.append(f"| {r['sym']} | {r['close']:.2f} | {ok(r['above10'])} | {ok(r['above20'])} | {ok(r['above50'])} | {ok(r['rising'])} | {r['light']} |")
    st = STATES[regime["overall"]]
    L.append(f"\n**环境：{st['icon']} {st['label']}。** {st['advice']}")
    r1 = regime.get("rule1")
    if r1:
        L.append(f"\n**铁律 1 · 看大盘：{r1['verdict']}。** {r1['why']}")
    L += ["", "## 交易铁律", ""] + [f"{i}. **{t}**：{d}" for i, (t, d) in enumerate(webpage.IRON_RULES_TEXT, 1)]

    L += ["", f"## 今日 {len(top)} 只突破候选", "",
          "| # | 代码 | 公司 | 收盘 | 1月 | 3月 | 6月 | ADR | 10日振幅/ADR | 距高点 | 量缩 | 买点 > | 止损 | 风险 | 上榜 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(top.itertuples(), 1):
        link = f"[{r.symbol}](https://www.tradingview.com/chart/?symbol={r.symbol})"
        L.append(
            f"| {i} | {link} | {names.get(r.symbol, '')[:28]} | {r.close:.2f} | {fmt_pct(r.r1m)} | {fmt_pct(r.r3m)} | {fmt_pct(r.r6m)} | "
            f"{r.adr:.1f}% | {r.tight:.1f} | {fmt_pct(r.dist_hi)} | {r.vol_dry:.2f} | {r.entry:.2f} | {r.stop:.2f} | {r.risk_pct:.1f}% | {streak(r.symbol, hist, day)} |"
        )
    L += ["", "### 逐只看", ""]
    for i, r in enumerate(top.itertuples(), 1):
        notes = []
        if r.tight <= 2.5:
            notes.append("整理很紧")
        elif r.tight >= 4:
            notes.append("振幅偏大，等再收窄")
        if r.vol_dry <= 0.7:
            notes.append("量明显缩")
        elif r.vol_dry >= 1.3:
            notes.append("近 5 日放量，留意是不是已经启动")
        if r.dist_hi >= -0.03:
            notes.append("贴近高点")
        if r.close < r.sma10:
            notes.append("略低于 10 日线")
        if r.risk_pct > r.adr + 0.05:
            notes.append("止损距离大于 1 个 ADR，仓位要更小")
        lab = market.sector_label(r.symbol, str(r.sector))
        sec_txt = " · ".join(x for x in (lab["text"] or lab["cn"], lab["industry"]) if x) or r.sector
        L.append(f"**{i}. {r.symbol}** — {names.get(r.symbol, '')} · {sec_txt}  ")
        L.append(f"评分 {r.score:.0f} · {'、'.join(notes) or '形态普通'} · 10/20/50 日线 {r.sma10:.2f} / {r.sma20:.2f} / {r.sma50:.2f}")
        L.append("")

    L += ["## Episodic Pivot（跳空 ≥10% + ≥3 倍量）", ""]
    if ep.empty:
        L.append("今天没有。")
    else:
        L += ["| 代码 | 公司 | 收盘 | 跳空 | 当日涨跌 | 量倍数 | 前 3 月涨幅 |", "|---|---|---|---|---|---|---|"]
        for r in ep.head(8).itertuples():
            link = f"[{r.symbol}](https://www.tradingview.com/chart/?symbol={r.symbol})"
            L.append(f"| {link} | {names.get(r.symbol, '')[:28]} | {r.close:.2f} | {fmt_pct(r.gap)} | {fmt_pct(r.chg1d)} | {r.vol_mult:.1f}× | {fmt_pct(r.r3m)} |")
        L.append("\n> EP 要自己去查催化剂（财报超预期、指引上调、重大合同/FDA 等）。之前没怎么涨过、消息够大的最好。")
    if core is not None and idx is not None:
        L += longterm.to_markdown(core, idx)
    if rv and rv[0]:
        L += rates.to_markdown(rv[0], rv[1], regime)
    try:
        L += journal.to_markdown(journal.summary())
    except Exception as e:  # noqa: BLE001
        print(f"  复盘统计失败：{e}", file=sys.stderr)

    L += ["", "---", "", "**怎么用这张表**：",
          "1. 先看大盘信号，红灯就只看不做。",
          "2. 打开图表逐只看：要的是大涨之后横着走、低点抬高、振幅越来越窄、贴着 10/20 日线。程序只是初筛，不像就划掉。",
          "3. 买点是突破近 5 日高点（Q 实盘用开盘 1/5/60 分钟高点突破）；止损放当天最低点，不超过 1 个 ADR。",
          "4. 每笔只亏账户的 0.5%–1%：仓位 = 账户 × 风险% ÷ (买点 − 止损)。",
          "5. 涨 3–5 天后卖掉 1/3–1/2，止损移到成本；剩下的跌破 10 日线（快的票）或 20 日线收盘就走。",
          ""]
    path = REPORTS / f"{day}.md"
    path.write_text("\n".join(L), encoding="utf-8")
    return path


PARAMS = dict(min_price=MIN_PRICE, min_dvol=MIN_DOLLAR_VOL, leader_pctl=LEADER_PCTL,
              min_adr=MIN_ADR, max_dist=MAX_DIST_FROM_HIGH)


def write_page(day: str, top: pd.DataFrame, regime: dict, stats: dict, names: dict,
               core: list | None = None, idx: dict | None = None, rv: tuple | None = None,
               gauges: dict | None = None) -> None:
    if gauges is None:
        gauges = sentiment.gauges(idx or {})
    try:
        macro_g = macro.gauges(regime)
    except Exception as e:  # noqa: BLE001
        print(f"  广度 / 宏观指标失败：{e}", file=sys.stderr)
        macro_g = {}
    try:  # 相对强度 RS_SPY / RS_QQQ（首页 10 只）
        import rs
        rs_data = rs.compute(top.symbol.tolist(), str(stats.get("data_date", "")))
    except Exception as e:  # noqa: BLE001
        print(f"  相对强度计算失败：{e}", file=sys.stderr)
        rs_data = {}
    page = webpage.build(top, regime, stats, names, STATES, describe_index,
                         datetime.now().strftime("%Y-%m-%d %H:%M"), PARAMS, core, idx, TV_LAYOUT,
                         *(rv or ([], None, ""))[:2], rates_mod=rates, rate_err=(rv or ([], None, ""))[2], gauges=gauges,
                         macro_g=macro_g, rs_data=rs_data)
    (REPORTS / f"{day}.html").write_text(page, encoding="utf-8")
    try:  # 美股市场：行业板块页面（主页面顶部按钮打开）
        mp = market_page.build(market.sector_overview(), market.load_latest(), datetime.now().strftime("%Y-%m-%d %H:%M"),
                               market.load_all(), market.load_finviz(), TV_LAYOUT)
        (REPORTS / "market.html").write_text(mp, encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print(f"  美股市场页面生成失败：{e}", file=sys.stderr)
    try:  # 交叉股票（主页面顶部按钮打开）
        cx = cross.load_latest()
        ly = json.loads((CACHE / "lynch.json").read_text(encoding="utf-8")).get("rows", []) if (CACHE / "lynch.json").exists() else []
        sf = sorted(CACHE.glob("setups-*.csv"))
        setup_syms = pd.read_csv(sf[-1]).symbol.tolist() if sf else []
        cp = cross_page.build(cx, market.load_all(), ly, setup_syms, datetime.now().strftime("%Y-%m-%d %H:%M"), TV_LAYOUT)
        (REPORTS / "cross.html").write_text(cp, encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print(f"  交叉股票页面生成失败：{e}", file=sys.stderr)
    try:  # 防止被 AI 洗盘（主页面底部链接打开）
        import anti_ai_page
        (REPORTS / "anti-ai.html").write_text(anti_ai_page.build(datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
        import breakout_page
        (REPORTS / "breakout.html").write_text(breakout_page.build(datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
        import boxes_page
        (REPORTS / "boxes.html").write_text(boxes_page.build(datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
        import theories_page
        (REPORTS / "theories.html").write_text(theories_page.build(datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
        import reliability_page
        (REPORTS / "reliability.html").write_text(reliability_page.build(datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
        import signals_page
        (REPORTS / "signals.html").write_text(signals_page.build(datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
        import filter_page
        (REPORTS / "filter5.html").write_text(filter_page.build(top, datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                                str(stats.get("data_date", ""))), encoding="utf-8")
        import stops_page
        (REPORTS / "stops.html").write_text(stops_page.build(top, datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                           str(stats.get("data_date", ""))), encoding="utf-8")
        import video_notes_page
        for _k, _v in video_notes_page.VIDEOS.items():
            (REPORTS / _v["file"]).write_text(video_notes_page.build(_k, datetime.now().strftime("%Y-%m-%d %H:%M")),
                                              encoding="utf-8")
        import winrate_page
        (REPORTS / "winrate.html").write_text(winrate_page.build(top, regime, datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                                 str(stats.get("data_date", "")), stats.get("breadth50")),
                                              encoding="utf-8")
        import valuation_page
        (REPORTS / "valuation.html").write_text(valuation_page.build(datetime.now().strftime("%Y-%m-%d %H:%M")),
                                                encoding="utf-8")
        import pitfalls_page
        (REPORTS / "pitfalls.html").write_text(pitfalls_page.build(regime, datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                                   stats.get("breadth50")), encoding="utf-8")
        import canslim_page
        (REPORTS / "canslim.html").write_text(canslim_page.build(regime, datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                                 stats.get("breadth50")), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print(f"  防洗盘页面生成失败：{e}", file=sys.stderr)
    try:  # 交易计划 agent（主页面顶部按钮打开）：从 10 只里挑 3–5 只，算股数和买卖时间
        import planner
        import plan_page
        pl = planner.plan(top, regime, str(stats.get("data_date", day)))
        (REPORTS / "plan.html").write_text(plan_page.build(pl, datetime.now().strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print(f"  交易计划生成失败：{e}", file=sys.stderr)
    try:  # 个人复盘表（主页面顶部按钮打开）
        jp = journal_page.build(journal.summary(), datetime.now().strftime("%Y-%m-%d %H:%M"))
        (REPORTS / "journal.html").write_text(jp, encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print(f"  复盘表生成失败：{e}", file=sys.stderr)
    (REPORTS / "latest.html").write_text(page, encoding="utf-8")


def long_view() -> tuple[list, dict]:
    """稳健底仓 + 大盘深跌预警。出错不影响动量部分。"""
    try:
        return longterm.core_holdings(), longterm.index_alerts()
    except Exception as e:  # noqa: BLE001
        print(f"  长期模块失败：{e}", file=sys.stderr)
        return [], dict(rows=[], warned=[], summary=f"数据获取失败：{e}", advice="", color="", level="无数据")


def rate_view(regime: dict, idx: dict) -> tuple[list, dict | None, str]:
    """央行日程 + 利率影响。网络失败时用已保存的记录。"""
    try:
        recs, err = rates.update_log()
    except Exception as e:  # noqa: BLE001
        print(f"  利率模块失败：{e}", file=sys.stderr)
        recs, err = rates.load_log(), "利率数据更新失败"
    if not recs:
        return [], None, err
    try:
        return recs, rates.impact(recs, regime, idx), err
    except Exception as e:  # noqa: BLE001
        print(f"  利率影响判断失败：{e}", file=sys.stderr)
        return recs, None, err


def page_only() -> None:
    """不重新扫描，用最近一次缓存的结果重建网页（改样式时用）。"""
    latest = sorted(CACHE.glob("stats-*.json"))[-1]
    day = latest.stem.removeprefix("stats-")
    stats = json.loads(latest.read_text(encoding="utf-8"))
    top = pd.read_csv(CACHE / f"top-{day}.csv")
    if "tv_url" not in top:  # 旧缓存没有交易所信息，补上
        u = load_universe()
        exch = dict(zip(u.symbol, u.exchange))
        top["tv_url"] = [tv_url(s, exch.get(s, "")) for s in top.symbol]
        top.to_csv(CACHE / f"top-{day}.csv", index=False)
    if "earn_next" not in top:  # 旧缓存没有财报日，补上
        top = add_earnings(top)
        top.to_csv(CACHE / f"top-{day}.csv", index=False)
    if any(k not in top for k in ("bo_state", "stage", "max1d", "fip")):  # 旧缓存缺真假突破 / 阶段列，重新下载这 10 只补上
        data = download(top.symbol.tolist())
        extra = pd.DataFrame([dict(symbol=s, **breakout_checks(*(d[k].to_numpy(dtype=float) for k in
                                                                  ("Open", "High", "Low", "Close", "Volume"))))
                              for s, d in data.items()])
        top = top.drop(columns=[c for c in extra.columns if c != "symbol" and c in top]).merge(extra, on="symbol", how="left")
        top.to_csv(CACHE / f"top-{day}.csv", index=False)
    if "mcap" not in top:  # 旧缓存没有市值，补上
        top = add_caps(top)
        top.to_csv(CACHE / f"top-{day}.csv", index=False)
    if "fv_short_float" not in top:  # 旧缓存没有基本面 / 筹码字段，补抓这 10 只的 Finviz
        top = add_fund(top)
        top.to_csv(CACHE / f"top-{day}.csv", index=False)
    if "peers_ind" not in top:  # 旧缓存没有同行业走强数，补上
        top = add_peers(top)
        top.to_csv(CACHE / f"top-{day}.csv", index=False)
    names =dict(zip(top.symbol, top.get("name", top.symbol)))
    regime = market_regime()
    core, idx = long_view()
    write_page(day, top, regime, stats, names, core, idx, rate_view(regime, idx))
    print(f"已重建 reports/{day}.html", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--page-only", action="store_true", help="只用缓存重建网页")
    args = ap.parse_args()
    REPORTS.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    if args.page_only:
        return page_only()
    t0 = time.time()

    print("1/4 拉股票池…", file=sys.stderr)
    u = load_universe()
    if args.limit:
        u = u.head(args.limit)
    names = dict(zip(u.symbol, u.name))
    print(f"   {len(u)} 只", file=sys.stderr)

    print("2/4 下载日线…", file=sys.stderr)
    data = download(u.symbol.tolist())

    print("3/4 计算 + 筛选…", file=sys.stderr)
    rows = [r for s, d in data.items() if (r := metrics(s, d))]
    m = pd.DataFrame(rows)
    data_date = m.last_date.mode()[0]
    m = m[m.last_date == data_date]  # 剔除停牌/过期数据
    setups, ep, liq = screen(m)
    try:  # 市场广度 MMFI / MMTH（用全部下载的股票自算）
        macro.save_breadth(macro.compute_breadth(data, data_date))
    except Exception as e:  # noqa: BLE001
        print(f"  市场广度计算失败：{e}", file=sys.stderr)
    top = setups.head(TOP_N).copy()
    top["sector"] = [sector_of(s) for s in top.symbol]
    top["name"] = [names.get(s, "") for s in top.symbol]
    exch = dict(zip(u.symbol, u.exchange))
    top["tv_url"] = [tv_url(s, exch.get(s, "")) for s in top.symbol]
    top = add_earnings(top)
    try:
        top = add_caps(top)
    except Exception as e:  # noqa: BLE001
        print(f"  市值获取失败：{e}", file=sys.stderr)

    day =datetime.now().strftime("%Y-%m-%d")
    setups.to_csv(CACHE / f"setups-{day}.csv", index=False)
    try:  # 美股市场页面的候选股（按行业分组，含 Finviz 机构持股 / 财报 / 波动率）
        print("   行业板块候选股…", file=sys.stderr)
        market.prepare(day, data, setups, liq, names, lambda s: tv_url(s, exch.get(s, "")), exch)
    except Exception as e:  # noqa: BLE001
        print(f"  行业板块候选股失败：{e}", file=sys.stderr)
    try:  # 基本面 / 筹码（Finviz，上一步已缓存）+ 同行业走强数
        top = add_peers(add_fund(top))
    except Exception as e:  # noqa: BLE001
        print(f"  基本面 / 同行业字段失败：{e}", file=sys.stderr)
    try:  # 交叉股票：林奇名单 × 动量扫描
        print("   交叉股票…", file=sys.stderr)
        cross.compute(day, setups, liq, data, lambda s: tv_url(s, exch.get(s, "")))
    except Exception as e:  # noqa: BLE001
        print(f"  交叉股票失败：{e}", file=sys.stderr)
    stats = dict(scanned=len(m), liquid=len(liq), leaders=int(liq.leader.sum()), setups=len(setups), data_date=data_date,
                 breadth50=float((liq.close > liq.sma50).mean() * 100))

    print("4/4 写报告…", file=sys.stderr)
    regime = market_regime()
    core, idx = long_view()
    rv = rate_view(regime, idx)
    g = sentiment.gauges(idx)
    path = write_report(day, top, ep, regime, stats, names, core, idx, rv, g)
    top.to_csv(CACHE / f"top-{day}.csv", index=False)
    (CACHE / f"stats-{day}.json").write_text(json.dumps(stats, default=str), encoding="utf-8")
    write_page(day, top, regime, stats, names, core, idx, rv, g)
    (REPORTS / "alert.txt").write_text(longterm.alert_text(idx, core), encoding="utf-8")

    hist_new = pd.DataFrame({"date": day, "symbol": top.symbol, "score": top.score.round(1)})
    if HISTORY.exists():
        h = pd.read_csv(HISTORY)
        h = pd.concat([h[h.date != day], hist_new])
    else:
        h = hist_new
    h.to_csv(HISTORY, index=False)
    (REPORTS / "latest.md").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"完成，用时 {time.time() - t0:.0f}s → {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
