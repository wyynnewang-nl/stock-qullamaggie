"""
美股市场页面的数据：13 个行业板块 ETF + 每个板块里符合筛选规则的股票。

  - 板块 ETF：1 / 3 / 6 个月涨跌幅、排名、相对标普强弱、10/20/50/200 日均线
  - 个股：从每日扫描结果里挑（先放“形态合格”的，再用“动量龙头”补到 10 只）
      SMA20/50/200、Pocket Pivot 用已下载的日线自己算
      Inst Own / Inst Trans / Earnings / Volatility / 行业 来自 Finviz 个股页（当天缓存）
      Finviz 拿不到时，行业用纳斯达克的分类兜底
扫描时把候选股算好存到 cache/market-YYYY-MM-DD.json，只重建网页时直接读。
"""
from __future__ import annotations

import html
import json
import re
import time
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yfinance as yf

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
FINVIZ_CACHE = CACHE / "finviz.json"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/130.0 Safari/537.36"}
PER_SECTOR = 10
PP_LOOKBACK = 10            # 最近 10 个交易日内出现过 Pocket Pivot 才标记

# 标准 11 个行业 + 半导体 SMH、生物科技 XBI
SECTORS = [
    ("XLK", "科技"), ("SMH", "半导体"), ("XBI", "生物科技"), ("XLV", "医疗保健"), ("XLF", "金融"),
    ("XLI", "工业"), ("XLE", "能源"), ("XLY", "可选消费"), ("XLP", "必需消费"), ("XLU", "公用事业"),
    ("XLB", "原材料"), ("XLRE", "房地产"), ("XLC", "通信服务"),
]
SECTOR_NOTE = {
    "XLK": "苹果、微软、英伟达等软硬件科技公司", "SMH": "英伟达、台积电、博通等芯片设计与制造",
    "XBI": "中小型生物科技公司，等权重，弹性大", "XLV": "制药、医疗器械、医疗服务",
    "XLF": "银行、保险、券商、支付", "XLI": "航空航天、机械、运输、国防", "XLE": "石油天然气开采与炼化",
    "XLY": "亚马逊、特斯拉、零售、餐饮、汽车", "XLP": "食品饮料、日用品、超市（经济差也有人买）",
    "XLU": "电力、燃气、水务（防御板块）", "XLB": "化工、金属、建材", "XLRE": "房地产信托 REITs",
    "XLC": "谷歌、Meta、奈飞、电信运营商",
}
FINVIZ_SECTOR = {
    "Technology": "XLK", "Healthcare": "XLV", "Financial": "XLF", "Industrials": "XLI", "Energy": "XLE",
    "Consumer Cyclical": "XLY", "Consumer Defensive": "XLP", "Utilities": "XLU", "Basic Materials": "XLB",
    "Real Estate": "XLRE", "Communication Services": "XLC",
}
NASDAQ_SECTOR = {
    "Technology": "XLK", "Health Care": "XLV", "Finance": "XLF", "Industrials": "XLI", "Energy": "XLE",
    "Consumer Discretionary": "XLY", "Consumer Staples": "XLP", "Utilities": "XLU", "Basic Materials": "XLB",
    "Real Estate": "XLRE", "Telecommunications": "XLC",
}


def sector_keys(sector: str, industry: str, source: str) -> list[str]:
    m = FINVIZ_SECTOR if source == "finviz" else NASDAQ_SECTOR
    keys = [m[sector]] if sector in m else []
    ind = (industry or "").lower()
    if "semiconductor" in ind:
        keys.append("SMH")
    if "biotechnology" in ind and (source == "finviz" or sector == "Health Care"):
        keys.append("XBI")
    return keys


# ---------- 板块 ETF ----------
def sector_overview() -> dict:
    syms = [s for s, _ in SECTORS] + ["SPY"]
    df = yf.download(syms, period="1y", group_by="ticker", auto_adjust=True, progress=False)
    spy = df["SPY"]["Close"].dropna()
    ret = lambda c, n: float(c.iloc[-1] / c.iloc[-1 - n] - 1)  # noqa: E731
    spy_r = {n: ret(spy, n) for n in (21, 63, 126)}
    rows = []
    for sym, cn in SECTORS:
        try:
            c = df[sym]["Close"].dropna()
        except KeyError:
            continue
        if len(c) < 210:
            continue
        r = dict(sym=sym, cn=cn, note=SECTOR_NOTE.get(sym, ""), close=float(c.iloc[-1]),
                 chg1d=float(c.iloc[-1] / c.iloc[-2] - 1), date=str(c.index[-1].date()),
                 r1m=ret(c, 21), r3m=ret(c, 63), r6m=ret(c, 126))
        r["rs1m"], r["rs3m"] = r["r1m"] - spy_r[21], r["r3m"] - spy_r[63]
        for n in (10, 20, 50, 200):
            ma = c.rolling(n).mean()
            r[f"sma{n}"] = float(ma.iloc[-1])
            r[f"above{n}"] = bool(c.iloc[-1] > ma.iloc[-1])
            r[f"up{n}"] = bool(ma.iloc[-1] > ma.iloc[-6])       # 和一周前比
        rows.append(r)
    for key in ("r1m", "r3m"):
        for i, r in enumerate(sorted(rows, key=lambda x: x[key], reverse=True), 1):
            r[f"rank_{key}"] = i
    for r in rows:
        if r["above20"] and r["above50"] and r["rank_r1m"] <= 4:
            r["verdict"], r["vcolor"] = "领涨板块：在 20/50 日线上方，近 1 个月排名前 4", "green"
        elif r["above50"] and r["above20"]:
            r["verdict"], r["vcolor"] = "偏强：站在 20/50 日线上方", "green"
        elif not r["above50"] and not r["above20"]:
            r["verdict"], r["vcolor"] = "弱势：在 20/50 日线下方，暂时别在这个板块找突破", "red"
        else:
            r["verdict"], r["vcolor"] = "震荡：均线方向不一致", "yellow"
    return dict(rows=rows, spy=spy_r, date=str(spy.index[-1].date()))


# ---------- 个股指标 ----------
def pocket_pivot(d: pd.DataFrame) -> str:
    """最近 PP_LOOKBACK 天里最近一次 Pocket Pivot 的日期；没有返回空字符串。

    条件：当天收阳（收盘 > 开盘且 > 前一天收盘），成交量大于前 10 个交易日里任何一个下跌日的成交量，
    且当天价格在 10 日或 20 日均线附近（±3% 以内，或当天最低价碰到均线）——即横盘整理中贴着均线放量上攻。
    """
    o, l, c, v = (d[k].to_numpy(dtype=float) for k in ("Open", "Low", "Close", "Volume"))
    n = len(c)
    if n < 40:
        return ""
    found = ""
    for i in range(n - PP_LOOKBACK, n):
        if not (c[i] > o[i] and c[i] > c[i - 1]):
            continue
        downs = [v[j] for j in range(i - 10, i) if c[j] < c[j - 1]]
        if not downs or v[i] <= max(downs):
            continue
        s10, s20 = c[i - 9:i + 1].mean(), c[i - 19:i + 1].mean()
        near = min(abs(c[i] / s10 - 1), abs(c[i] / s20 - 1)) <= 0.03 or l[i] <= max(s10, s20) <= c[i] * 1.0
        if near:
            found = str(d.index[i].date())
    return found


def stock_metrics(d: pd.DataFrame) -> dict:
    c, h, l = (d[k].to_numpy(dtype=float) for k in ("Close", "High", "Low"))
    out = dict(close=float(c[-1]))
    for n in (20, 50, 200):
        if len(c) >= n:
            out[f"sma{n}"] = float(c[-n:].mean())
            out[f"above{n}"] = bool(c[-1] > out[f"sma{n}"])
        else:
            out[f"sma{n}"], out[f"above{n}"] = None, None
    rng = h / l - 1
    out["vol_w_calc"] = float(np.mean(rng[-5:]) * 100)
    out["vol_m_calc"] = float(np.mean(rng[-21:]) * 100)
    out["pp_date"] = pocket_pivot(d)
    return out


# ---------- Finviz ----------
def _load_fv() -> dict:
    try:
        return json.loads(FINVIZ_CACHE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _field(txt: str, label: str) -> str:
    m = re.search(r"\|" + re.escape(label) + r"\|([^|]*)\|", txt)
    return m.group(1).strip() if m else ""


def _fields(txt: str, label: str, k: int) -> list[str]:
    """标签后面连续的 k 个非空值（有的格子里有两个数）。"""
    i = txt.find("|" + label + "|")
    if i < 0:
        return []
    vals = [x.strip() for x in txt[i + len(label) + 2:].split("|")[:12]]
    return [x for x in vals if x][:k]


FV_EXTRA = ("eps_qq", "sales_qq", "eps_surp", "sales_surp", "insider_own", "insider_trans",
            "shs_float", "short_float", "short_ratio", "beta", "ipo")
FV_NEW_KEY = "short_float"   # 旧缓存没有这个键 → 当天也要重抓一次


def finviz_one(sym: str) -> dict | None:
    r = requests.get(f"https://finviz.com/quote.ashx?t={sym}&p=d", headers=UA, timeout=30)
    if r.status_code != 200:
        return None
    s = r.text
    sec = re.search(r'f=sec_[^"]*"[^>]*title="([^"]+)"', s)
    ind = re.search(r'f=industry_[^"]*"[^>]*title="([^"]+)"', s)
    txt = re.sub(r"\|+", "|", re.sub(r"<[^>]+>", "|", s))
    vol = _field(txt, "Volatility").split()
    surp = _fields(txt, "EPS/Sales Surpr.", 2)      # 页面上是两个数：EPS 超预期 %、营收超预期 %
    return dict(date=str(date.today()), sector=html.unescape(sec.group(1).strip()) if sec else "",
                industry=html.unescape(ind.group(1).strip()) if ind else "",
                inst_own=_field(txt, "Inst Own"), inst_trans=_field(txt, "Inst Trans"),
                earnings=_field(txt, "Earnings"),
                vol_w=vol[0] if len(vol) > 0 else "", vol_m=vol[1] if len(vol) > 1 else "",
                # 2026-12-20 新增：基本面催化剂和筹码（含义和阈值见 reliability.html 第五节、首页候选表下的明细）
                eps_qq=_field(txt, "EPS Q/Q"), sales_qq=_field(txt, "Sales Q/Q"),
                eps_surp=surp[0] if len(surp) > 0 else "", sales_surp=surp[1] if len(surp) > 1 else "",
                insider_own=_field(txt, "Insider Own"), insider_trans=_field(txt, "Insider Trans"),
                shs_float=_field(txt, "Shs Float"), short_float=_field(txt, "Short Float"),
                short_ratio=_field(txt, "Short Ratio"), beta=_field(txt, "Beta"), ipo=_field(txt, "IPO"))


def finviz_many(symbols: list[str], delay: float = 0.4) -> dict:
    cache = _load_fv()
    today = str(date.today())
    fails = 0
    for i, s in enumerate(symbols):
        if cache.get(s, {}).get("date") == today and FV_NEW_KEY in cache[s]:
            continue
        try:
            got = finviz_one(s)
        except Exception:  # noqa: BLE001
            got = None
        if got:
            cache[s] = got
            fails = 0
        else:
            fails += 1
            if fails >= 5:                      # 连续失败多半被限流，停下来用旧缓存
                print("  Finviz 连续失败，停止请求，用缓存", flush=True)
                break
        time.sleep(delay)
        if i % 25 == 0:
            FINVIZ_CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    FINVIZ_CACHE.parent.mkdir(exist_ok=True)
    FINVIZ_CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return cache


def nasdaq_sectors() -> dict:
    try:
        r = requests.get("https://api.nasdaq.com/api/screener/stocks?tableonly=true&download=true",
                         headers={**UA, "Accept": "application/json"}, timeout=40)
        return {row["symbol"].replace("/", "-"): (row.get("sector", ""), row.get("industry", ""))
                for row in r.json()["data"]["rows"]}
    except Exception as e:  # noqa: BLE001
        print(f"  纳斯达克行业分类获取失败：{e}")
        return {}


# ---------- 扫描时调用：挑候选、算指标、存缓存 ----------
ALL_FILE = CACHE / "market-all.json"


def compact_all(data: dict, names: dict, exch: dict) -> dict:
    """全部股票的精简指标，给“我的关注”用（跌出候选的股票也能每天更新）。
    每只：[名称, 收盘, 今日, 1 个月, 3 个月, SMA20, SMA50, SMA200, Pocket Pivot 日期, 周波动, 月波动, 交易所]"""
    last = pd.Series({s: d.index[-1].date() for s, d in data.items()})
    day = last.mode()[0]
    r2 = lambda x: None if x is None else round(float(x), 2)  # noqa: E731
    out = {}
    for s, d in data.items():
        if last[s] != day or len(d) < 64:
            continue
        c = d["Close"].to_numpy(dtype=float)
        try:
            m = stock_metrics(d)
        except Exception:  # noqa: BLE001
            continue
        out[s] = [names.get(s, "")[:48], r2(c[-1]), round(c[-1] / c[-2] - 1, 4), round(c[-1] / c[-22] - 1, 4),
                  round(c[-1] / c[-64] - 1, 4), r2(m["sma20"]), r2(m["sma50"]), r2(m["sma200"]), m["pp_date"],
                  r2(m["vol_w_calc"]), r2(m["vol_m_calc"]), exch.get(s, "")]
    res = dict(day=str(day), stocks=out)
    ALL_FILE.write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return res


def load_all() -> dict:
    try:
        return json.loads(ALL_FILE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return dict(day="", stocks={})


def load_finviz() -> dict:
    return _load_fv()


def prepare(day: str, data: dict, setups: pd.DataFrame, liq: pd.DataFrame, names: dict, tv_url,
            exch: dict | None = None) -> dict:
    try:
        compact_all(data, names, exch or {})
    except Exception as e:  # noqa: BLE001
        print(f"  全部股票精简数据失败：{e}", flush=True)
    lead = liq[liq.leader].copy()
    cand = {}
    for r in setups.itertuples():
        cand[r.symbol] = dict(symbol=r.symbol, setup=True, rank=float(r.score), r1m=float(r.r1m), r3m=float(r.r3m),
                              adr=float(r.adr), chg1d=float(r.chg1d))
    for r in lead.sort_values("p_mom", ascending=False).itertuples():
        if r.symbol not in cand:
            cand[r.symbol] = dict(symbol=r.symbol, setup=False, rank=float(r.p_mom) - 100, r1m=float(r.r1m),
                                  r3m=float(r.r3m), adr=float(r.adr), chg1d=float(r.chg1d))
    syms = list(cand)
    fv = finviz_many(syms)
    nq = None
    out = []
    for s in syms:
        if s not in data:
            continue
        c = cand[s]
        c.update(stock_metrics(data[s]))
        c["name"] = names.get(s, "")
        c["tv_url"] = tv_url(s)
        f = fv.get(s)
        if f and f.get("sector"):
            c.update({k: f.get(k, "") for k in ("inst_own", "inst_trans", "earnings", "vol_w", "vol_m",
                                                 "sector", "industry") + FV_EXTRA})
            c["keys"] = sector_keys(f["sector"], f["industry"], "finviz")
        else:
            if nq is None:
                nq = nasdaq_sectors()
            sec, ind = nq.get(s, ("", ""))
            c.update(sector=sec, industry=ind, inst_own="", inst_trans="", earnings="", vol_w="", vol_m="")
            c["keys"] = sector_keys(sec, ind, "nasdaq")
        out.append(c)
    res = dict(day=day, generated=datetime.now().strftime("%Y-%m-%d %H:%M"), stocks=out)
    (CACHE / f"market-{day}.json").write_text(json.dumps(res, ensure_ascii=False, default=str), encoding="utf-8")
    return res


def sector_label(sym: str, fallback: str = "") -> dict:
    """个股所属行业：中文板块名 + ETF 代码 + 细分行业（来自 Finviz 缓存；没有时用 Yahoo 的 "sector / industry"）。"""
    f = _load_fv().get(sym) or {}
    sec, ind, src = f.get("sector", ""), f.get("industry", ""), "finviz"
    if not sec and fallback and "/" in fallback:
        sec, ind = (x.strip() for x in fallback.split("/", 1))
        sec = {"Financial Services": "Financial"}.get(sec, sec)
    cn_of = dict(SECTORS)
    keys = sector_keys(sec, ind, src)
    names = [cn_of[k] for k in keys if k in cn_of]
    return dict(key=keys[0] if keys else "", keys=keys, cn=" / ".join(names) or (sec if sec and sec != "?" else ""),
                tags=[(cn_of[k], k) for k in keys if k in cn_of],
                text=" / ".join(f"{cn_of[k]} {k}" for k in keys if k in cn_of),
                industry=ind if ind and ind != "?" else "")


def load_latest() -> dict | None:
    files = sorted(CACHE.glob("market-20*.json"))
    if not files:
        return None
    return json.loads(files[-1].read_text(encoding="utf-8"))


def by_sector(mk: dict) -> dict[str, list[dict]]:
    out = {s: [] for s, _ in SECTORS}
    for c in (mk or {}).get("stocks", []):
        for k in c.get("keys", []):
            if k in out:
                out[k].append(c)
    for k in out:
        out[k] = sorted(out[k], key=lambda c: (not c["setup"], -c["rank"]))[:PER_SECTOR]
    return out


def earnings_info(s: str) -> tuple[str, int | None]:
    """'Nov 17 AMC' → ('Nov 17 AMC', 距今天数)。Finviz 不带年份：按离今天最近的那一年算。"""
    m = re.match(r"([A-Z][a-z]{2})\s+(\d{1,2})", s or "")
    if not m:
        return s or "", None
    today = date.today()
    best = None
    for y in (today.year - 1, today.year, today.year + 1):
        try:
            d = datetime.strptime(f"{m.group(1)} {m.group(2)} {y}", "%b %d %Y").date()
        except ValueError:
            continue
        if best is None or abs((d - today).days) < abs((best - today).days):
            best = d
    return s, (best - today).days if best else None
