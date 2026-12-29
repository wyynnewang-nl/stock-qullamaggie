"""交易计划 agent：从当天 10 只候选里挑 3–5 只，按账户资金算出买多少股、什么时候买、什么时候卖多少。

规则全部来自 notes/trading-agent/特征与规则规格.md（括号里是规格编号），A 级规则写死，不让排序去“权衡”：
- 大盘状态决定做不做、每笔冒多大风险（B1、P6、M6）
- 财报 14 天内不开新仓（E1）；突破已失败的不做
- 止损 = 程序草稿止损取冷门价（X1），宽度 > 1 个 ADR 不做（P4）
- 股数 = 每笔风险金额 ÷ 每股风险（P2），单只 ≤ 25%（小市值 ≤ 20%）（P3），几只加起来不超过现金（G8）
- 同一细分行业最多 2 只（G3）；生物医药风险减半（R6）
- 佣金 + 换汇 ≤ 风险金额的 10%（P5）
输出只是参考，先在模拟盘照着执行 30 笔再考虑真钱。
"""
from __future__ import annotations

import math
from datetime import date, datetime, time as dtime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from stops_page import BAD_LAST_DIGITS, cold_price

# ---------- 账户参数（改这里） ----------
ACCOUNT_USD = 5000.0      # 账户总资金（美元）
RISK_PCT = 0.5            # 绿灯时每笔风险占账户 %（P1）
MAX_POS_PCT = 25.0        # 单只仓位上限 %（P3）
SMALL_CAP_POS_PCT = 20.0  # 市值 < 20 亿美元时的单只上限 %（R1）
N_MIN, N_MAX = 3, 5       # 每批做几只
MAX_TOTAL_RISK_PCT = 3.0  # 所有持仓风险合计上限 %（G1，建议值）
MAX_PER_INDUSTRY = 2      # 同一细分行业最多几只（G3）
EARN_BLOCK_DAYS = 14      # 距财报 ≤ 14 天不开新仓（E1）
COMMISSION_PER_ORDER = 0.40   # 盈透 Pro Tiered 实际约 $0.40/单（A2）
ORDERS_PER_TRADE = 3          # 买 1 次 + 分批卖 2 次
LIMIT_ADD_PCT = 0.5           # stop-limit 的限价比触发价最多高 0.5%（B4）
FAST_ADR = 5.5                # ADR ≥ 5.5% 算“快票”，剩余仓位按 10 日线走；否则按 20 日线（X4）
BIOTECH_WORDS = ("Biotechnology", "Drug Manufacturers", "Pharmaceutical")

NY, NL = ZoneInfo("America/New_York"), ZoneInfo("Europe/Amsterdam")
# 纽交所休市日和提前收盘日（E4）。每年底补下一年
NYSE_HOLIDAYS = {
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03",
    "2026-09-07", "2026-11-26", "2026-12-25",
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05",
    "2027-09-06", "2027-11-25", "2027-12-24",
}
NYSE_EARLY_CLOSE = {"2026-11-27", "2026-12-24", "2027-11-26"}   # 13:00 收盘

REGIME_RULES = {
    # 大盘状态 → (每笔风险 %, 今天最多开几只, 说明)
    "fast": (RISK_PCT, N_MAX, "绿灯（刚重新站上 10 / 20 日线）：按计划做，最强的先做"),
    "go": (RISK_PCT, N_MAX, "绿灯：按计划做"),
    "caution": (RISK_PCT / 2, 2, "黄灯：每笔风险减半到 0.25%，只做排名最前的 2 只，其余等转绿"),
    "wait": (0.0, 0, "红灯：不开新仓。下面的计划只用来模拟盘练习"),
}


# ---------- 时间 ----------
def _is_session(d: date) -> bool:
    return d.weekday() < 5 and d.isoformat() not in NYSE_HOLIDAYS


def next_session(data_date: str, today: date | None = None) -> date:
    """数据日之后的下一个美股交易日；如果它已经过去，就用今天起的第一个交易日。"""
    d = max(date.fromisoformat(data_date) + timedelta(days=1), today or date.today())
    while not _is_session(d):
        d += timedelta(days=1)
    return d


def trading_days(start: date, n: int) -> list[date]:
    out, d = [], start
    while len(out) < n:
        if _is_session(d):
            out.append(d)
        d += timedelta(days=1)
    return out


def nl_time(d: date, hh: int, mm: int) -> str:
    """美东时间 → 荷兰时间（自动处理两边夏令时不同步的几周，E5）。"""
    t = datetime.combine(d, dtime(hh, mm), tzinfo=NY).astimezone(NL)
    return t.strftime("%H:%M")


def session_times(d: date) -> dict:
    early = d.isoformat() in NYSE_EARLY_CLOSE
    close_h = 13 if early else 16
    return dict(
        open=nl_time(d, 9, 30), orh5=nl_time(d, 9, 35), calm=nl_time(d, 10, 0),
        close=nl_time(d, close_h, 0), check=nl_time(d, close_h - 1, 50), early=early,
    )


# ---------- 选股 + 仓位 ----------
def _cold_up(x: float) -> float:
    """x 往上最近的冷门价（分位尾数不是 0/1/5/8/9）。"""
    c = math.ceil(x * 100)
    while c % 10 in BAD_LAST_DIGITS:
        c += 1
    return c / 100


def initial_stop(entry: float, lo5: float, adr: float) -> tuple[float, str]:
    """近 5 日低点下方 0.3–0.5% 的冷门价；如果这样超过 1 个 ADR，就用入场价下方 1 个 ADR 往上的冷门价（X1、P4）。"""
    floor = entry * (1 - adr / 100)
    st = cold_price(lo5)
    if st >= floor:
        return st, "近 5 日低点下方"
    return _cold_up(floor), "1 个 ADR 上限"

def _num(v, default=float("nan")) -> float:
    try:
        x = float(v)
        return x if not math.isnan(x) else default
    except (TypeError, ValueError):
        return default


def plan(top: pd.DataFrame, regime: dict, data_date: str, today: date | None = None) -> dict:
    sess = next_session(data_date, today)
    state = regime.get("overall", "wait")
    crash = regime.get("mom_crash")
    risk_pct_today, n_today, regime_note = REGIME_RULES.get(state, REGIME_RULES["wait"])
    if crash and risk_pct_today:
        risk_pct_today /= 2
        regime_note += "；动量崩盘风险期，风险再减半（M6）"
    rows, skipped, per_ind = [], [], {}
    for r in top.sort_values("score", ascending=False).to_dict("records"):
        sym = r["symbol"]
        entry, stop0, adr = _num(r["entry"]), _num(r["stop"]), _num(r["adr"])
        ind = str(r.get("fv_industry") or r.get("sector") or "")
        earn = str(r.get("earn_next") or "")
        why = []
        if earn and earn != "nan":
            days = (date.fromisoformat(earn[:10]) - sess).days
            if 0 <= days <= EARN_BLOCK_DAYS:
                why.append(f"{days} 天后出财报（≤{EARN_BLOCK_DAYS} 天不开新仓）")
        if r.get("bo_state") == "failed":
            why.append("突破后又跌回箱体（假突破）")
        stop, stop_src = initial_stop(entry, _num(r.get("lo5"), stop0), adr)
        dist = (entry - stop) / entry * 100
        if dist > adr + 0.01:
            why.append(f"止损距离 {dist:.1f}% 超过 1 个 ADR（{adr:.1f}%）")
        if per_ind.get(ind, 0) >= MAX_PER_INDUSTRY:
            why.append(f"同行业（{ind}）已经选了 {MAX_PER_INDUSTRY} 只")
        biotech = any(w in ind for w in BIOTECH_WORDS)
        small = _num(r.get("mcap"), 1e12) < 2e9
        risk_usd = ACCOUNT_USD * RISK_PCT / 100 * (0.5 if biotech else 1)
        per_share = entry - stop
        cap_pct = SMALL_CAP_POS_PCT if small else MAX_POS_PCT
        cap_usd = ACCOUNT_USD * cap_pct / 100
        shares = int(min(risk_usd // per_share if per_share > 0 else 0, cap_usd // entry))
        if not why and shares < 1:
            why.append(f"每股风险 ${per_share:.2f} 已超过单笔风险 ${risk_usd:.0f}，1 股都买不了")
        fee = COMMISSION_PER_ORDER * ORDERS_PER_TRADE
        if not why and fee > 0.10 * shares * per_share:
            why.append(f"佣金约 ${fee:.1f}，超过这笔风险的 10%（股数太少）")
        if why or len(rows) >= N_MAX:
            if why:
                skipped.append(dict(symbol=sym, name=r.get("name") or sym, why="；".join(why)))
            continue
        if sum(x["risk_usd"] for x in rows) + shares * per_share > ACCOUNT_USD * MAX_TOTAL_RISK_PCT / 100:
            skipped.append(dict(symbol=sym, name=r.get("name") or sym, why=f"总风险会超过账户的 {MAX_TOTAL_RISK_PCT:.0f}%"))
            continue
        per_ind[ind] = per_ind.get(ind, 0) + 1
        rows.append(dict(
            symbol=sym, name=r.get("name") or sym, url=r.get("tv_url") or "", industry=ind, score=_num(r["score"]),
            close=_num(r["close"]), entry=entry, limit=entry * (1 + LIMIT_ADD_PCT / 100), stop=stop, stop_pct=dist, stop_src=stop_src,
            adr=adr, shares=shares, risk_usd=shares * per_share, pos_usd=shares * entry, biotech=biotech, small=small,
            cap_pct=cap_pct, fast=adr >= FAST_ADR, sma10=_num(r.get("sma10")), sma20=_num(r.get("sma20")),
            earn=earn[:10] if earn and earn != "nan" else "", short=_num(r.get("fv_short_float"), 0) * 100,
            bo_state=r.get("bo_state") or "", fee=fee,
        ))
    # 现金约束：几只同时成交也不能超过账户（现金账户不加杠杆，G8）。超了就按比例缩股数
    total = sum(x["pos_usd"] for x in rows)
    if total > ACCOUNT_USD:
        k = ACCOUNT_USD / total
        for x in rows:
            x["shares"] = int(x["shares"] * k)
            x["pos_usd"], x["risk_usd"] = x["shares"] * x["entry"], x["shares"] * (x["entry"] - x["stop"])
    # 今天按大盘状态能做几只、风险多大
    for i, x in enumerate(rows):
        x["today"] = i < n_today
        scale = risk_pct_today / RISK_PCT if RISK_PCT else 0
        x["shares_today"] = int(x["shares"] * scale) if x["today"] else 0
        x["fee_pct"] = x["fee"] / x["risk_usd"] * 100 if x["risk_usd"] else 0
        rt = x["shares_today"] * (x["entry"] - x["stop"])
        x["fee_pct_today"] = x["fee"] / rt * 100 if rt else 0
        _sells(x)
    days = trading_days(sess, 6)
    return dict(
        session=sess, data_date=data_date, state=state, regime_note=regime_note, risk_pct_today=risk_pct_today,
        n_today=min(n_today, len(rows)), rows=rows, skipped=skipped, times=session_times(sess),
        days=days, enough=len(rows) >= N_MIN,
        totals=dict(pos=sum(x["pos_usd"] for x in rows), risk=sum(x["risk_usd"] for x in rows),
                    pos_today=sum(x["shares_today"] * x["entry"] for x in rows),
                    risk_today=sum(x["shares_today"] * (x["entry"] - x["stop"]) for x in rows)),
    )


def _sells(x: dict) -> None:
    """分批卖出的股数：第 3–5 天先卖约 1/3，剩下的跟踪均线（X3、X4）。"""
    for key in ("shares", "shares_today"):
        n = x[key]
        part = 0 if n < 2 else max(1, round(n / 3))
        x[f"{key}_part1"], x[f"{key}_rest"] = part, n - part
    x["trail"] = "10 日线" if x["fast"] else "20 日线"
    x["trail_val"] = x["sma10"] if x["fast"] else x["sma20"]
