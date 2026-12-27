#!/usr/bin/env python3
"""
彼得·林奇式基本面选股：从全美股里挑 20–30 只营收和利润持续增长、毛利高、现金流健康、
负债低、估值合理、并且有机构开始建仓迹象的公司。结果：reports/lynch.html

三步漏斗：
  1. Finviz 筛选器全市场初筛（服务器端过滤，几十次请求拿到约 200 只）
  2. Yahoo 年报逐年核对“持续增长”：营收连年增长、净利润为正且持续增长、自由现金流连年为正、
     负债低、存货不比营收涨得快
  3. 打分排序：成长 30 + 质量/壁垒 25 + 现金流 15 + 估值 15 + 机构建仓 15，取前 30

基本面一季度才变一次，每周六跑一次就够（run.sh 里安排好了）。
用法：  .venv/bin/python lynch.py              # 完整跑（约 4–6 分钟，年报有 7 天缓存）
        .venv/bin/python lynch.py --page-only  # 只用缓存重建网页
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yfinance as yf

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
REPORTS = ROOT / "reports"
FUND_CACHE = CACHE / "fundamentals.json"
RESULT = CACHE / "lynch.json"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/130.0 Safari/537.36"}

# ---------- 参数（可调） ----------
# 第 1 步 Finviz 初筛：市值 >3 亿美元、5 年营收年增 >10%、最近一季营收同比 >5% 且 EPS 同比为正、毛利率 >40%、负债/权益 <1
# （“持续增长”留给第 2 步用年报逐年核对，这里放宽一点，不让一个平淡的季度把好公司挡在门外）
FINVIZ_FILTERS = "cap_smallover,fa_sales5years_o10,fa_salesqoq_o5,fa_epsqoq_pos,fa_grossmargin_o40,fa_debteq_u1"
# 第 2 步硬标准
MIN_NI_CAGR = 0.10          # 净利润 3 年复合增速 ≥10%
MAX_NI_DOWN_YEARS = 1       # 最多允许 1 年利润下滑（且最近一年必须增长）
MIN_FCF_CONVERSION = 0.6    # 3 年自由现金流合计 ≥ 净利润合计的 60%（利润是真金白银）
MAX_DEBT_EQ = 0.5           # 负债/权益 ≤0.5（林奇偏好资产负债表干净）
INV_SLACK = 0.10            # 存货增速最多比营收增速快 10 个百分点
INV_MATERIAL = 0.05         # 存货占营收 ≥5% 才检查（软件公司那点存货不算数）
TOP_N = 30
FUND_MAX_AGE_DAYS = 7

SECTOR_CN = {
    "Technology": "科技", "Healthcare": "医疗保健", "Financial": "金融", "Industrials": "工业", "Energy": "能源",
    "Consumer Cyclical": "可选消费", "Consumer Defensive": "必需消费", "Utilities": "公用事业",
    "Basic Materials": "原材料", "Real Estate": "房地产", "Communication Services": "通信服务",
}


# ---------- 1. Finviz 初筛 ----------
def _parse_rows(s: str) -> list[dict]:
    rows = []
    for chunk in re.split(r'<div class="fv-table_row"', s)[1:]:
        cells = {}
        for p in re.split(r"(?=<div aria-colindex=)", chunk):
            if not p.startswith("<div aria-colindex="):
                continue
            end = p.find(">")
            tag = p[:end]
            m = re.search(r'data-column-id="([^"]+)"', tag)
            if not m or "gridcell" not in tag:
                continue
            if m.group(1) == "ticker":
                t = re.search(r'data-ticker="([^"]+)"', tag)
                cells["ticker"] = t.group(1) if t else ""
                continue
            cells[m.group(1)] = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", p[end + 1:])).split())
        if cells.get("ticker"):
            rows.append(cells)
    return rows


def _num(v) -> float | None:
    if v is None:
        return None
    v = str(v).replace(",", "").strip()
    if v in ("", "-"):
        return None
    mult = 1.0
    if v.endswith("%"):
        v, mult = v[:-1], 0.01
    elif v[-1:] in "KMBT":
        mult = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}[v[-1]]
        v = v[:-1]
    try:
        return float(v) * mult
    except ValueError:
        return None


def finviz_screen(filters: str = FINVIZ_FILTERS, label: str = "Finviz") -> pd.DataFrame:
    cols_a = ",".join(str(i) for i in range(0, 36))
    cols_b = "1," + ",".join(str(i) for i in range(36, 80))
    base = f"https://finviz.com/screener.ashx?v=152&f={filters}"
    a_rows, b_rows, total, start = [], [], None, 1
    while total is None or start <= total:
        for cols, sink in ((cols_a, a_rows), (cols_b, b_rows)):
            for attempt in range(3):
                r = requests.get(f"{base}&c={cols}&r={start}", headers=UA, timeout=30)
                if r.status_code == 200:
                    break
                time.sleep(5 * (attempt + 1))
            else:
                raise RuntimeError(f"Finviz 请求失败 {r.status_code}")
            if total is None:
                m = re.search(r"#1 / (\d+) Total", r.text)
                total = int(m.group(1)) if m else 0
            sink += _parse_rows(r.text)
            time.sleep(0.8)
        print(f"  {label} {min(start + 19, total)}/{total}", file=sys.stderr)
        start += 20
    if not a_rows:
        return pd.DataFrame()
    a = pd.DataFrame(a_rows).drop_duplicates("ticker").set_index("ticker")
    b = pd.DataFrame(b_rows).drop_duplicates("ticker").set_index("ticker")
    df = a.merge(b, left_index=True, right_index=True, how="left", suffixes=("", "_b"))
    text_cols = {"company", "sector", "industry", "country", "earningsDate", "ipoDate", "index", "optionable", "row"}
    for c in df.columns:
        if c not in text_cols:
            df[c] = df[c].map(_num)
    return df.reset_index()


# ---------- 2. 年报核对 ----------
def _row(df: pd.DataFrame, *names) -> list[float | None]:
    for n in names:
        if n in df.index:
            return [None if pd.isna(x) else float(x) for x in df.loc[n].tolist()]
    return []


def fetch_fundamentals(sym: str) -> dict | None:
    t = yf.Ticker(sym)
    inc, cf, bs = t.income_stmt, t.cashflow, t.balance_sheet
    if inc is None or inc.empty or "Total Revenue" not in inc.index:
        return None
    inc = inc[sorted(inc.columns)]
    cf = cf[sorted(cf.columns)] if cf is not None and not cf.empty else pd.DataFrame()
    bs = bs[sorted(bs.columns)] if bs is not None and not bs.empty else pd.DataFrame()
    keep = [c for c in inc.columns if not pd.isna(inc.loc["Total Revenue", c])][-4:]
    inc = inc[keep]
    cf = cf.reindex(columns=keep) if not cf.empty else cf
    bs = bs.reindex(columns=keep) if not bs.empty else bs
    fcf = _row(cf, "Free Cash Flow") if not cf.empty else []
    if not fcf or all(x is None for x in fcf):
        ocf, capex = _row(cf, "Operating Cash Flow"), _row(cf, "Capital Expenditure")
        fcf = [o + c if o is not None and c is not None else o for o, c in zip(ocf, capex)] if ocf else []
    return dict(
        date=str(date.today()), fy=[str(c.date()) for c in keep],
        rev=_row(inc, "Total Revenue"), gp=_row(inc, "Gross Profit"),
        ni=_row(inc, "Net Income Common Stockholders", "Net Income"),
        fcf=fcf, inv=_row(bs, "Inventory") if not bs.empty else [],
    )


def load_fundamentals(symbols: list[str]) -> dict:
    try:
        cache = json.loads(FUND_CACHE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        cache = {}
    today = date.today()
    fails = 0
    for i, s in enumerate(symbols):
        c = cache.get(s)
        if c and (today - date.fromisoformat(c["date"])).days < FUND_MAX_AGE_DAYS:
            continue
        try:
            got = fetch_fundamentals(s)
            fails = 0
        except Exception as e:  # noqa: BLE001
            got = None
            fails += 1
            print(f"  {s} 年报失败：{type(e).__name__}", file=sys.stderr)
            if fails >= 8:
                print("  Yahoo 连续失败，可能被限流，先用已有缓存", file=sys.stderr)
                break
            time.sleep(3)
        if got:
            cache[s] = got
        time.sleep(0.25)
        if i % 20 == 0:
            print(f"  年报 {i + 1}/{len(symbols)}", file=sys.stderr)
            FUND_CACHE.write_text(json.dumps(cache), encoding="utf-8")
    FUND_CACHE.write_text(json.dumps(cache), encoding="utf-8")
    return cache


def _cagr(a: float, b: float, years: int) -> float | None:
    if a is None or b is None or a <= 0 or b <= 0 or years <= 0:
        return None
    return (b / a) ** (1 / years) - 1


def check(f: dict, fv: dict) -> dict:
    """逐条核对硬标准，返回各项结果和衍生指标。"""
    rev, ni, gp, fcf, inv = f["rev"], f["ni"], f["gp"], f["fcf"], f["inv"]
    out = dict(fy=f["fy"], rev=rev, ni=ni, fcf=fcf)
    n = len(rev)
    ok_data = n >= 3 and all(x is not None for x in rev) and len(ni) == n and all(x is not None for x in ni)
    out["ok_data"] = ok_data
    if not ok_data:
        return out
    years = n - 1
    out["rev_up"] = all(rev[i] > rev[i - 1] for i in range(1, n))
    downs = sum(ni[i] <= ni[i - 1] for i in range(1, n))
    out["ni_cagr"] = _cagr(ni[0], ni[-1], years)
    out["rev_cagr"] = _cagr(rev[0], rev[-1], years)
    out["ni_ok"] = (all(x > 0 for x in ni) and ni[-1] > ni[-2] and downs <= MAX_NI_DOWN_YEARS
                    and (out["ni_cagr"] or 0) >= MIN_NI_CAGR)
    f3 = [x for x in fcf[-3:] if x is not None]
    ni3 = sum(ni[-3:])
    out["fcf_conv"] = sum(f3) / ni3 if len(f3) == 3 and ni3 > 0 else None
    out["fcf_ok"] = len(f3) == 3 and all(x > 0 for x in f3) and (out["fcf_conv"] or 0) >= MIN_FCF_CONVERSION
    out["fcf_margin"] = f3[-1] / rev[-1] if f3 else None
    de = fv.get("debtEq")
    out["debt_ok"] = de is not None and de <= MAX_DEBT_EQ
    gms = [g / r for g, r in zip(gp, rev) if g is not None and r]
    out["gm_list"] = gms
    out["gm_stable"] = len(gms) >= 3 and (max(gms) - min(gms)) <= 0.10 and gms[-1] >= np.mean(gms) - 0.03
    out["inv_ok"] = True
    if len(inv) >= 2 and inv[-1] and inv[-2] and inv[-2] > 0 and inv[-1] / rev[-1] >= INV_MATERIAL:
        inv_g, rev_g = inv[-1] / inv[-2] - 1, rev[-1] / rev[-2] - 1
        out["inv_g"], out["inv_ok"] = inv_g, inv_g <= rev_g + INV_SLACK
    return out


# ---------- 3. 机构建仓迹象 + 打分 ----------
def price_signals(symbols: list[str]) -> dict:
    df = yf.download(symbols, period="1y", group_by="ticker", auto_adjust=True, threads=True, progress=False)
    out = {}
    for s in symbols:
        try:
            d = df[s].dropna(subset=["Close"]) if len(symbols) > 1 else df.dropna(subset=["Close"])
        except KeyError:
            continue
        if len(d) < 220:
            continue
        c, v = d["Close"], d["Volume"]
        sma200 = c.rolling(200).mean()
        chg = c.diff().iloc[-50:]
        vv = v.iloc[-50:]
        up, dn = vv[chg > 0].sum(), vv[chg < 0].sum()
        out[s] = dict(
            close=float(c.iloc[-1]), above200=bool(c.iloc[-1] > sma200.iloc[-1]),
            up200=bool(sma200.iloc[-1] > sma200.iloc[-21]), ud=float(up / dn) if dn else None,
            r6m=float(c.iloc[-1] / c.iloc[-127] - 1), off_high=float(c.iloc[-1] / c.iloc[-252:].max() - 1),
        )
    return out


CYCLICAL_WORDS = ("gold", "silver", "copper", "steel", "aluminum", "oil", "gas", "coal", "uranium", "mining",
                  "metals", "chemicals", "auto", "airline", "shipping", "marine", "trucking", "semiconductor equipment")


def lynch_type(ni_cagr: float | None, sector: str = "", industry: str = "") -> tuple[str, str]:
    ind = (industry or "").lower()
    if sector in ("Basic Materials", "Energy") or any(w in ind for w in CYCLICAL_WORDS):
        return "周期型", ("利润跟着商品价格或行业周期走，不是靠壁垒。林奇提醒：周期股在利润最好、PE 最低的时候"
                       "往往已经接近顶部，要看周期位置，不能只看增长")
    g = ni_cagr or 0
    if g > 0.50:
        return "超高速", "利润年增 >50%：可能是真爆发，也可能是前几年利润基数低（一次性亏损、减值）。林奇提醒这么快的增速很难长期维持，点“财务”看逐年利润"
    if g >= 0.20:
        return "快速增长型", "林奇最爱的一类：利润年增 20–50%，十倍股多出自这里"
    return "稳定增长型", "利润年增 10–20%，大而稳，跌下来时是好的防守仓位"


# ---------- 调整期避风港：全市场筛选 ----------
HAVEN_SCREENS = {
    # 稳定增长型消费股：必需消费、市值 >100 亿、有分红、5 年 EPS 正增长、ROE >15%
    "consumer": "sec_consumerdefensive,cap_largeover,fa_div_pos,fa_eps5years_pos,fa_roe_o15",
    # 刚需医疗与制药：医疗保健、市值 >100 亿、盈利、毛利率 >50%、净利率 >10%、有分红（排除还在烧钱扩张的生物科技）
    "health": "sec_healthcare,cap_largeover,fa_pe_profitable,fa_grossmargin_o50,fa_netmargin_o10,fa_div_pos",
    # 高股息：美国公用事业（市值 >20 亿、股息率 >3%）+ 美国区域银行（市值 >20 亿、股息率 >3%、PE <15）
    "util": "sec_utilities,cap_midover,fa_div_o3,geo_usa",
    "bank": "ind_banksregional,cap_midover,fa_div_o3,fa_pe_u15,geo_usa",
}
HAVEN_N = 6


def _rk(s: pd.Series, asc: bool = True) -> pd.Series:
    return s.rank(pct=True, ascending=asc).fillna(0.5)


def _haven_items(df: pd.DataFrame) -> list[dict]:
    out = []
    for r in df.to_dict("records"):
        r = {k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in r.items()}
        out.append(dict(
            symbol=r["ticker"], name=r.get("company", ""), industry=r.get("industry", ""), mcap=r.get("marketCap"),
            pe=r.get("PE"), peg=r.get("PEG"), div=r.get("dividendYield"), payout=r.get("payoutRatio"),
            eps5y=r.get("eps5Years"), eps_next=r.get("epsYoY1"), roe=r.get("roe"), beta=r.get("beta"),
            vs200=r.get("sma200"), off_high=r.get("high52w"), gm=r.get("grossMargin"), nm=r.get("netMargin"),
        ))
    return out


def havens() -> dict:
    got = {}
    for key, f in HAVEN_SCREENS.items():
        try:
            got[key] = finviz_screen(f, label=f"避风港 {key}")
        except Exception as e:  # noqa: BLE001
            print(f"  避风港 {key} 失败：{e}", file=sys.stderr)
            got[key] = pd.DataFrame()
    res = {}
    c = got["consumer"]
    if not c.empty:
        c = c.assign(score=_rk(c["eps5Years"]) + _rk(c["roe"]) + _rk(c["dividendYield"]) + _rk(c["beta"], False) + _rk(c["PE"], False))
        res["consumer"] = _haven_items(c.sort_values("score", ascending=False).head(HAVEN_N))
    h = got["health"]
    if not h.empty:
        h = h.assign(score=_rk(h["epsYoY1"]) + _rk(h["grossMargin"]) + _rk(h["dividendYield"]) + _rk(h["PEG"], False) + _rk(h["beta"], False))
        res["health"] = _haven_items(h.sort_values("score", ascending=False).head(HAVEN_N))
    inc = []
    for key, max_payout, n in (("util", 0.80, 3), ("bank", 0.60, 3)):
        d = got[key]
        if d.empty:
            continue
        d = d[(d["payoutRatio"].fillna(9) <= max_payout) & (d["dividendYield"].fillna(0) <= 0.08) & (d["PE"].fillna(99) < 25)]
        if d.empty:
            continue
        d = d.assign(score=_rk(d["dividendYield"]) + _rk(d["payoutRatio"], False) + _rk(d["PE"], False) + _rk(d["beta"], False))
        inc += _haven_items(d.sort_values("score", ascending=False).head(n))
    res["income"] = inc
    return res


def run() -> dict:
    print("1/4 Finviz 初筛…", file=sys.stderr)
    fv = finviz_screen()
    funnel = [("Finviz 初筛（全美股）", len(fv))]
    fvd = {r["ticker"]: r for r in fv.to_dict("records")}

    print("2/4 年报核对…", file=sys.stderr)
    funds = load_fundamentals(list(fvd))
    checks = {s: check(funds[s], fvd[s]) for s in fvd if s in funds}
    steps = [
        ("年报数据齐全", lambda c: c["ok_data"]),
        ("营收连续 3 年增长", lambda c: c["rev_up"]),
        ("净利润为正、持续增长（3 年复合 ≥10%）", lambda c: c["ni_ok"]),
        ("自由现金流连续 3 年为正", lambda c: c["fcf_ok"]),
        (f"负债/权益 ≤ {MAX_DEBT_EQ}", lambda c: c["debt_ok"]),
        ("存货没有比营收涨得快", lambda c: c["inv_ok"]),
    ]
    alive = set(checks)
    for label, fn in steps:
        alive = {s for s in alive if fn(checks[s])}
        funnel.append((label, len(alive)))

    print(f"3/4 价格与机构信号（{len(alive)} 只）…", file=sys.stderr)
    px = price_signals(sorted(alive)) if alive else {}

    rows = []
    for s in alive:
        f, c, p = fvd[s], checks[s], px.get(s, {})
        it = f.get("instTrans")
        pts = sum([(it or 0) > 0, (it or 0) > 0.02, (p.get("ud") or 0) > 1.1, bool(p.get("above200") and p.get("up200"))])
        acc = "强" if pts >= 3 else ("有" if pts == 2 else "弱")
        typ, typ_note = lynch_type(c["ni_cagr"], f.get("sector", ""), f.get("industry", ""))
        div = f.get("dividendYield") or 0
        pe = f.get("PE")
        g = f.get("estLTGrowth") or c["ni_cagr"] or 0
        lynch_ratio = (g * 100 + div * 100) / pe if pe and pe > 0 else None
        rows.append(dict(
            symbol=s, name=f.get("company", ""), sector=SECTOR_CN.get(f.get("sector", ""), f.get("sector", "")),
            industry=f.get("industry", ""), country=f.get("country", ""), mcap=f.get("marketCap"),
            price=p.get("close") or f.get("price"), pe=pe, fpe=f.get("forwardPE"), peg=f.get("PEG"),
            lynch_ratio=lynch_ratio, div=div,
            rev_cagr=c["rev_cagr"], ni_cagr=c["ni_cagr"], sales_q=f.get("salesQoQ"), eps_q=f.get("epsQoQ"),
            est_g=f.get("estLTGrowth"),
            gm=f.get("grossMargin") or (c["gm_list"][-1] if c["gm_list"] else None), gm_list=c["gm_list"],
            gm_stable=c["gm_stable"], om=f.get("operMargin"), roic=f.get("roi"), roe=f.get("roe"),
            fcf_margin=c["fcf_margin"], fcf_conv=c["fcf_conv"], debt_eq=f.get("debtEq"),
            cash_ps=f.get("cashPerShare"), book_ps=f.get("book"),
            inst_own=f.get("instOwn"), inst_trans=it, insider_trans=f.get("insiderTrans"),
            ud=p.get("ud"), above200=p.get("above200"), up200=p.get("up200"), r6m=p.get("r6m"),
            off_high=p.get("off_high"), acc=acc, acc_pts=pts, typ=typ, typ_note=typ_note,
            earnings=f.get("earningsDate", ""), fy=c["fy"], rev=c["rev"], ni=c["ni"],
        ))

    if rows:
        d = pd.DataFrame(rows)
        pr = lambda col, asc=True: d[col].rank(pct=True, ascending=asc).fillna(0.5)  # noqa: E731
        d["s_growth"] = 12 * pr("rev_cagr") + 12 * pr("ni_cagr") + 6 * pr("sales_q")
        d["s_quality"] = 8 * pr("gm") + 5 * d["gm_stable"].astype(float) + 8 * pr("roic") + 4 * pr("om")
        d["s_cash"] = 8 * pr("fcf_margin") + 7 * pr("fcf_conv").clip(upper=1)
        d["s_value"] = 15 * pr("peg", asc=False)
        d["s_inst"] = 7 * pr("inst_trans") + 5 * pr("ud") + 3 * (d["above200"].fillna(False) & d["up200"].fillna(False)).astype(float)
        d["score"] = d[["s_growth", "s_quality", "s_cash", "s_value", "s_inst"]].sum(axis=1)
        d = d.sort_values("score", ascending=False)
        rows = json.loads(d.head(TOP_N).to_json(orient="records"))
    funnel.append((f"打分排序，取前 {TOP_N}", len(rows)))

    print("   调整期避风港筛选…", file=sys.stderr)
    hv = havens()
    res = dict(date=str(date.today()), generated=datetime.now().strftime("%Y-%m-%d %H:%M"),
               funnel=funnel, rows=rows, passed=len(alive), havens=hv,
               params=dict(filters=FINVIZ_FILTERS, min_ni_cagr=MIN_NI_CAGR, max_debt_eq=MAX_DEBT_EQ,
                           min_fcf_conv=MIN_FCF_CONVERSION))
    RESULT.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    return res


def write_page(res: dict) -> Path:
    import lynch_page
    import screener
    try:
        u = screener.load_universe()
        exch = dict(zip(u.symbol, u.exchange))
    except Exception:  # noqa: BLE001
        exch = {}
    for r in res["rows"] + [x for v in (res.get("havens") or {}).values() for x in v]:
        r["tv_url"] = screener.tv_url(r["symbol"], exch.get(r["symbol"], ""))
    try:
        import lynch_market
        mk = lynch_market.compute(res["rows"])
    except Exception as e:  # noqa: BLE001
        print(f"  林奇晴雨表数据失败：{e}", file=sys.stderr)
        mk = None
    path = REPORTS / "lynch.html"
    path.write_text(lynch_page.build(res, mk), encoding="utf-8")
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page-only", action="store_true")
    args = ap.parse_args()
    CACHE.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    t0 = time.time()
    res = json.loads(RESULT.read_text(encoding="utf-8")) if args.page_only else run()
    print("4/4 写网页…", file=sys.stderr)
    path = write_page(res)
    print(f"完成，{len(res['rows'])} 只，用时 {time.time() - t0:.0f}s → {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
