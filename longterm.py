"""
长期视角的两个模块（和动量选股分开，给底仓/定投用）：

  1. 稳健底仓：纳指 ETF + 10 只值得长期持有的大公司，看估值（PE）、股息率、和 10/20/50/200 日均线的位置
  2. 大盘深跌预警：几个主要指数跌破 200 日线、或从一年高点回撤 ≥15% 时提示

名单和阈值都在下面，可以直接改。
"""
from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

INFO_CACHE = Path(__file__).resolve().parent / "cache" / "info.json"
INFO_KEYS = ("shortName", "quoteType", "trailingPE", "forwardPE", "trailingEps", "dividendRate", "sector", "industry")


def get_info(sym: str) -> dict:
    """公司资料（PE、股息、行业）。Yahoo 限流时重试，还不行就用上次成功拿到的缓存。"""
    try:
        cache = json.loads(INFO_CACHE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        cache = {}
    for wait in (0, 4):
        time.sleep(wait)
        try:
            info = yf.Ticker(sym).info or {}
        except Exception:  # noqa: BLE001
            info = {}
        if len(info) > 20:                      # 被限流时只会返回几个空字段
            keep = {k: info.get(k) for k in INFO_KEYS}
            cache[sym] = dict(date=str(date.today()), **keep)
            try:
                INFO_CACHE.parent.mkdir(exist_ok=True)
                INFO_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
            except Exception:  # noqa: BLE001
                pass
            return dict(info, _cached=None)
    if sym in cache:
        return dict(cache[sym], _cached=cache[sym].get("date"))
    return {}


def trailing_dividend(sym: str) -> float:
    """过去 12 个月的常规股息（剔除特别股息：比中位数高 2 倍以上的那次不算）。"""
    try:
        dv = yf.Ticker(sym).dividends
    except Exception:  # noqa: BLE001
        return 0.0
    if not len(dv):
        return 0.0
    last = dv[dv.index >= dv.index[-1] - pd.Timedelta(days=360)]
    med = float(last.median())
    regular = last[last <= 2 * med]
    return float(regular.iloc[-1] * len(regular)) if len(regular) else 0.0

# ---------- 1. 稳健底仓（代码, 中文名, 交易所, 一句话理由） ----------
CORE = [
    ("QQQ", "纳指 100 ETF", "NASDAQ", "一次买下纳斯达克最大的 100 家公司，比单只股票分散；荷兰券商买欧洲版 EQQQ / CNDX"),
    ("MSFT", "微软", "NASDAQ", "云计算 Azure + Office，订阅收入稳定，现金流极强"),
    ("AAPL", "苹果", "NASDAQ", "全球最强消费品牌之一，大量回购"),
    ("GOOGL", "谷歌 Alphabet", "NASDAQ", "搜索广告 + YouTube + 云，护城河深"),
    ("BRK-B", "伯克希尔 B", "NYSE", "巴菲特的公司，本身就是一篮子优质企业，不分红"),
    ("V", "Visa", "NYSE", "全球刷卡网络，收过路费的生意，利润率极高"),
    ("JPM", "摩根大通", "NYSE", "美国最大银行，经营稳健，持续分红"),
    ("JNJ", "强生", "NYSE", "医药 + 医疗器械，连续 60 多年提高股息"),
    ("PG", "宝洁", "NYSE", "日用品（帮宝适、汰渍、吉列），经济差也有人买"),
    ("KO", "可口可乐", "NYSE", "巴菲特长期持有，连续 60 多年提高股息"),
    ("COST", "Costco", "NASDAQ", "会员制超市，续费率 90%+，增长稳"),
]

# ---------- 2. 大盘指数（Yahoo 代码, 名称, 对应可买的 ETF, TradingView 代码） ----------
INDICES = [
    ("^GSPC", "标普 500", "SPY / VOO", "SP:SPX"),
    ("^NDX", "纳斯达克 100", "QQQ", "NASDAQ:NDX"),
    ("^DJI", "道琼斯工业", "DIA", "DJ:DJI"),
    ("^RUT", "罗素 2000（小盘股）", "IWM", "TVC:RUT"),
    ("^AEX", "荷兰 AEX", "IAEX", "EURONEXT:AEX"),
]
MAIN_INDEX = "^GSPC"      # 整体股市状态以标普 500 为准
ALERT_DRAWDOWN = -0.15    # 回撤 ≥15% 报警

# 回撤分级：(下限, 标签, 颜色)
DD_LEVELS = [
    (-0.05, "正常波动", "up"),
    (-0.10, "小幅回调（跌 5–10%）", "amber"),
    (-0.15, "修正（已跌超 10%）", "amber"),
    (-0.20, "深度回调（已跌超 15%）", "down"),
    (-9.99, "熊市（已跌超 20%）", "down"),
]

MAS = (10, 20, 50, 200)


def pe_level(pe: float | None) -> tuple[str, str]:
    if pe is None or not np.isfinite(pe):
        return "无数据", ""
    if pe <= 0:
        return "亏损", "down"
    if pe < 15:
        return "偏低", "up"
    if pe < 25:
        return "正常", ""
    if pe < 40:
        return "偏高", "amber"
    return "很高", "down"


def div_level(y: float) -> tuple[str, str]:
    if y <= 0:
        return "不分红", ""
    if y < 0.01:
        return "低", ""
    if y < 0.03:
        return "中等", ""
    if y < 0.06:
        return "高", "up"
    return "很高，警惕", "amber"


def dd_level(dd: float) -> tuple[str, str]:
    for floor, label, color in DD_LEVELS:
        if dd > floor:
            return label, color
    return DD_LEVELS[-1][1], DD_LEVELS[-1][2]


def _ma_info(c: pd.Series) -> dict:
    out = {}
    for n in MAS:
        ma = c.rolling(n).mean()
        out[f"sma{n}"] = float(ma.iloc[-1])
        out[f"vs{n}"] = float(c.iloc[-1] / ma.iloc[-1] - 1)
    ma200 = c.rolling(200).mean()
    out["up200"] = bool(ma200.iloc[-1] > ma200.iloc[-21])  # 和一个月前比
    out["below200"] = out["vs200"] < 0
    # 最近 5 天内刚跌破 / 刚站上 200 日线
    above = (c > ma200).iloc[-6:]
    out["cross200"] = "刚跌破" if (above.iloc[:-1].any() and not above.iloc[-1]) else (
        "刚站上" if (not above.iloc[:-1].all() and above.iloc[-1]) else "")
    return out


def _download(symbols: list[str]) -> pd.DataFrame:
    # 不做分红复权：股息率要用真实股价算
    return yf.download(symbols, period="2y", group_by="ticker", auto_adjust=False, progress=False)


def core_holdings() -> list[dict]:
    syms = [s for s, *_ in CORE]
    df = _download(syms)
    rows = []
    for sym, cn, exch, why in CORE:
        try:
            c = df[sym]["Close"].dropna()
        except KeyError:
            continue
        if len(c) < 210:
            continue
        price = float(c.iloc[-1])
        info = get_info(sym)
        pe = info.get("trailingPE")
        if pe is None and info.get("trailingEps"):
            pe = price / info["trailingEps"]
        fpe = info.get("forwardPE")
        rate = info.get("dividendRate") or 0.0          # 每股年股息（美元）
        if not rate:  # ETF 没有这个字段（或资料拿不到），用过去 12 个月的常规分红
            rate = trailing_dividend(sym)
        dy = rate / price if price else 0.0
        r = dict(sym=sym, cn=cn, name=info.get("shortName", ""), exch=exch, why=why, info_date=info.get("_cached"),
                 close=price, chg1d=float(c.iloc[-1] / c.iloc[-2] - 1),
                 pe=float(pe) if pe else None, fpe=float(fpe) if fpe else None,
                 div_rate=float(rate), div_yield=float(dy),
                 off_high=float(price / c.iloc[-252:].max() - 1), **_ma_info(c))
        r["pe_label"], r["pe_color"] = pe_level(r["pe"])
        r["div_label"], r["div_color"] = div_level(dy)
        rows.append(r)
    return rows


def index_alerts() -> dict:
    df = _download([s for s, *_ in INDICES])
    rows = []
    for sym, cn, etf, tv in INDICES:
        try:
            c = df[sym]["Close"].dropna()
        except KeyError:
            continue
        if len(c) < 210:
            continue
        hi = float(c.iloc[-252:].max())
        dd = float(c.iloc[-1] / hi - 1)
        r = dict(sym=sym, cn=cn, etf=etf, tv=tv, close=float(c.iloc[-1]),
                 chg1d=float(c.iloc[-1] / c.iloc[-2] - 1), date=str(c.index[-1].date()),
                 high=hi, high_date=str(c.iloc[-252:].idxmax().date()), drawdown=dd, **_ma_info(c))
        r["dd_label"], r["dd_color"] = dd_level(dd)
        r["warn"] = []
        if r["below200"]:
            r["warn"].append(f"{r['cross200'] or '已'}跌破 200 日线")
        if dd <= ALERT_DRAWDOWN:
            r["warn"].append(f"从高点回撤 {abs(dd) * 100:.1f}%")
        rows.append(r)

    main = next((r for r in rows if r["sym"] == MAIN_INDEX), rows[0] if rows else None)
    warned = [r for r in rows if r["warn"]]
    n_below = sum(r["below200"] for r in rows)
    if main is None:
        return dict(rows=rows, warned=warned, summary="指数数据缺失", color="", level="")

    if main["drawdown"] <= -0.20:
        level, color = "熊市", "down"
    elif main["drawdown"] <= ALERT_DRAWDOWN or main["below200"]:
        level, color = "深跌预警", "down"
    elif main["drawdown"] <= -0.10:
        level, color = "修正", "amber"
    elif main["drawdown"] <= -0.05 or n_below:
        level, color = "小幅回调", "amber"
    else:
        level, color = "健康", "up"

    summary = (f"标普 500 收 {main['close']:,.2f}，距一年高点 {main['drawdown'] * 100:.1f}%，属于{main['dd_label'].split('（')[0]}；"
               f"{'在 200 日线下方' if main['below200'] else '在 200 日线上方'} {abs(main['vs200']) * 100:.1f}%，"
               f"200 日线{'向上' if main['up200'] else '向下'}。{len(rows)} 个指数里 {n_below} 个在 200 日线下方。")
    advice = {
        "健康": "长期趋势向上。底仓照常持有，定投照常进行，不需要做什么。",
        "小幅回调": "正常波动，每年都会发生几次。底仓不用动。",
        "修正": "跌超 10% 的修正平均一两年就有一次，多数几个月内收复。别恐慌卖出底仓；手上有闲钱可以考虑小额分批买入。",
        "深跌预警": "大盘跌破 200 日线或回撤超 15%，市场进入弱势。动量交易应空仓观望；底仓不追加杠杆，"
                    "按计划分批（比如每跌 5% 买一份）而不是一次性抄底。",
        "熊市": "回撤超 20%，进入熊市。历史上熊市平均持续约一年，但长期看都收复了。底仓坚持定投，"
                "千万别借钱加仓；动量交易空仓。",
    }[level]
    return dict(rows=rows, warned=warned, summary=summary, advice=advice, color=color, level=level)


def alert_text(idx: dict, core: list[dict]) -> str:
    """给 macOS 通知用的一行文字；没有需要提醒的就返回空字符串。"""
    parts = [f"{r['cn']} {'、'.join(r['warn'])}" for r in idx["warned"]]
    crossed = [r["sym"] for r in core if r["cross200"] == "刚跌破"]
    if crossed:
        parts.append(f"底仓 {'/'.join(crossed)} 刚跌破 200 日线")
    return "；".join(parts)


# ---------- Markdown ----------
def to_markdown(core: list[dict], idx: dict) -> list[str]:
    f = lambda x: f"{x * 100:+.1f}%"  # noqa: E731
    L = ["", f"## 稳健底仓 {len(core)} 只（长期持有）", "",
         "| 代码 | 公司 | 收盘 | PE | 股息率 | 距10日线 | 距20日线 | 距50日线 | 距200日线 | 200日线 |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in core:
        pe = f"{r['pe']:.1f}（{r['pe_label']}）" if r["pe"] else r["pe_label"]
        dy = f"{r['div_yield'] * 100:.2f}%（{r['div_label']}）"
        flag = "⚠ 跌破" if r["below200"] else "✓ 上方"
        L.append(f"| {r['sym']} | {r['cn']} | {r['close']:.2f} | {pe} | {dy} | {f(r['vs10'])} | {f(r['vs20'])} | "
                 f"{f(r['vs50'])} | {f(r['vs200'])} | {flag} |")
    L += ["", "> PE：<15 偏低，15–25 正常，25–40 偏高，>40 很高（成长股常年偏高，最好和它自己的历史比）。"
          "股息率：<1% 低，1–3% 中等，3–6% 高，>6% 很高要警惕（可能是股价暴跌造成的）。",
          "", "## 大盘深跌预警", "",
          f"**整体股市：{idx['level']}。** {idx['summary']} {idx.get('advice', '')}", "",
          "| 指数 | 代码 | ETF | 收盘 | 距一年高点 | 10日线 | 20日线 | 50日线 | 200日线 | 状态 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in idx["rows"]:
        ma = lambda n: f"{r[f'sma{n}']:,.0f}（{f(r[f'vs{n}'])}）"  # noqa: E731
        st = "⚠ " + "、".join(r["warn"]) if r["warn"] else r["dd_label"]
        L.append(f"| {r['cn']} | {r['sym']} | {r['etf']} | {r['close']:,.2f} | {f(r['drawdown'])} | "
                 f"{ma(10)} | {ma(20)} | {ma(50)} | {ma(200)} | {st} |")
    L.append("\n> 预警条件：跌破 200 日线，或从一年最高收盘价回撤 ≥15%。回撤分级：<5% 正常波动，5–10% 小幅回调，"
             "10–15% 修正，15–20% 深度回调，≥20% 熊市。")
    return L
