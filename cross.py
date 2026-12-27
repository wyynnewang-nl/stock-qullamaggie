"""
交叉股票：林奇基本面名单 × Qullamaggie 动量扫描，两种方法同时看中的股票。

分三级（每天随扫描计算，存 cache/cross-YYYY-MM-DD.json）：
  ★★ 双重合格：在林奇名单里，同时动量形态合格（大涨后贴着均线收紧整理）
  ★  动量龙头：在林奇名单里，1/3/6 个月涨幅排进全市场前 3%，但形态还不够紧
  候补：      在林奇名单里，1/3/6 个月涨幅排进前 15%，并且站在 50 日线和 200 日线上方，最可能是下一批交叉
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
LYNCH = CACHE / "lynch.json"
WATCH_PCTL = 85        # 候补：动量百分位门槛

TIERS = {
    "both": dict(rank=0, badge="★★ 双重合格", note="基本面过硬 + 动量形态合格：好公司正处在好买点附近"),
    "leader": dict(rank=1, badge="★ 动量龙头", note="基本面过硬 + 涨幅排全市场前 3%，等它收紧整理出买点"),
    "watch": dict(rank=2, badge="候补", note="基本面过硬 + 走势比大多数股票强，站在 50/200 日线上方"),
}


def _f(x):
    try:
        x = float(x)
        return None if pd.isna(x) else x
    except (TypeError, ValueError):
        return None


def compute(day: str, setups: pd.DataFrame, liq: pd.DataFrame, data: dict, tv_url) -> dict | None:
    if not LYNCH.exists():
        return None
    ly = json.loads(LYNCH.read_text(encoding="utf-8"))
    L = {r["symbol"]: r for r in ly["rows"]}
    lq = liq.set_index("symbol")
    st = setups.set_index("symbol")
    items = []
    for sym, r in L.items():
        if sym not in lq.index:
            continue
        q = lq.loc[sym]
        d = data.get(sym)
        sma200 = float(d["Close"].rolling(200).mean().iloc[-1]) if d is not None and len(d) >= 200 else None
        close = float(q.close)
        p_mom = float(q.p_mom)
        if sym in st.index:
            tier = "both"
        elif bool(q.leader):
            tier = "leader"
        elif p_mom >= WATCH_PCTL and close > q.sma50 and (sma200 is None or close > sma200):
            tier = "watch"
        else:
            continue
        it = dict(
            symbol=sym, tier=tier, name=r.get("name", ""), sector=r.get("sector", ""), industry=r.get("industry", ""),
            typ=r.get("typ", ""), lynch_score=_f(r.get("score")), peg=_f(r.get("peg")), pe=_f(r.get("pe")),
            rev_cagr=_f(r.get("rev_cagr")), ni_cagr=_f(r.get("ni_cagr")), gm=_f(r.get("gm")), acc=r.get("acc", ""),
            close=close, chg1d=_f(q.chg1d), r1m=_f(q.r1m), r3m=_f(q.r3m), r6m=_f(q.r6m), p_mom=p_mom,
            adr=_f(q.adr), dist_hi=_f(q.dist_hi), sma20=_f(q.sma20), sma50=_f(q.sma50), sma200=sma200,
            tv_url=tv_url(sym),
        )
        if tier == "both":
            s = st.loc[sym]
            it.update(entry=_f(s.entry), stop=_f(s.stop), risk_pct=_f(s.risk_pct), tight=_f(s.tight),
                      q_rank=int((setups.score > s.score).sum()) + 1, q_total=len(setups))
        items.append(it)
    items.sort(key=lambda x: (TIERS[x["tier"]]["rank"], -x["p_mom"]))
    try:
        import lynch_market
        mk = lynch_market.compute(ly["rows"])
        market = dict(iron=mk["iron"]["state"], stage=mk["stage"], transition=mk["transition"]) if mk else None
    except Exception:  # noqa: BLE001
        market = None
    res = dict(day=day, data_date=str(liq.last_date.iloc[0]) if "last_date" in liq else day,
               generated=datetime.now().strftime("%Y-%m-%d %H:%M"), lynch_date=ly.get("date"),
               n_lynch=len(L), n_setups=len(setups), items=items, market=market)
    (CACHE / f"cross-{day}.json").write_text(json.dumps(res, ensure_ascii=False, default=str), encoding="utf-8")
    return res


def load_latest() -> dict | None:
    files = sorted(CACHE.glob("cross-*.json"))
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else None
