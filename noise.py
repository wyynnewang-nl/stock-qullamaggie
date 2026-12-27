"""
美股量价两步防骗法则：

① 噪音日期：3/6/9/12 月第三个周五（四巫日）、6 月和 12 月最后一个周五（罗素指数调整日）。
   这些日子成交量被期权期货到期、指数基金调仓机械性放大，量价信号失真。遇到休市就提前到前一个交易日。
② 静候行动：噪音日当天尾盘不冲进去，等接下来 2–3 个交易日确认指数不再创新低、且站稳均线后再行动。

首页按今天前后 1 个月显示噪音日，并对最近一个已过去的噪音日自动核对第 ② 步。
"""
from __future__ import annotations

import html
from datetime import date, timedelta

import pandas as pd

WINDOW_DAYS = 31
CONFIRM_DAYS = 2          # 至少等 2 个交易日
CONFIRM_WINDOW = 14       # 噪音日过去 14 天内才做第 ② 步核对
INDEX = {"^GSPC": "标普 500", "^NDX": "纳指 100"}
WD = "一二三四五六日"


def _third_friday(y: int, m: int) -> date:
    d = date(y, m, 15)                                  # 第三个周五落在 15–21 号
    return d + timedelta(days=(4 - d.weekday()) % 7)


def _last_friday(y: int, m: int) -> date:
    d = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
    return d - timedelta(days=(d.weekday() - 4) % 7)


def _shift(d: date, holidays: set[str]) -> date:
    while d.weekday() >= 5 or str(d) in holidays:
        d -= timedelta(days=1)
    return d


def noise_days(today: date, holidays: list[str]) -> list[dict]:
    hol = set(holidays)
    out = []
    for y in (today.year - 1, today.year, today.year + 1):
        for m in (3, 6, 9, 12):
            out.append(("四巫日", "股指期货、股指期权、个股期货、个股期权同一天到期", _third_friday(y, m)))
        for m in (6, 12):
            out.append(("罗素指数调整日", "罗素指数成分股调整，跟踪指数的基金在收盘集中调仓", _last_friday(y, m)))
    res = []
    for kind, why, d0 in out:
        d = _shift(d0, hol)
        if abs((d - today).days) > WINDOW_DAYS:
            continue
        res.append(dict(kind=kind, why=why, date=d, orig=d0 if d != d0 else None))
    # 同一天既是四巫日又是罗素调整日（6 月有时会撞上）时合并
    merged = {}
    for r in sorted(res, key=lambda x: x["date"]):
        if r["date"] in merged:
            merged[r["date"]]["kind"] += " + " + r["kind"]
            merged[r["date"]]["why"] += "；" + r["why"]
        else:
            merged[r["date"]] = r
    return list(merged.values())


def confirm(d0: date) -> dict | None:
    """噪音日之后，标普和纳指是否：已过 ≥2 个交易日、没再跌破噪音日最低点、连续 2 天收在 20 日线上。"""
    import yfinance as yf
    df = yf.download(list(INDEX), period="6mo", group_by="ticker", auto_adjust=True, progress=False)
    per, n_after = [], None
    for sym, cn in INDEX.items():
        try:
            d = df[sym].dropna(subset=["Close"])
        except KeyError:
            return None
        d.index = pd.to_datetime(d.index).date
        on = d[d.index <= d0]
        if on.empty:
            return None
        low0 = float(on["Low"].iloc[-1])
        after = d[d.index > d0]
        n_after = len(after)
        sma20 = d["Close"].rolling(20).mean()
        new_low = bool(len(after) and float(after["Low"].min()) < low0)
        last2 = d.tail(2)
        above = bool(len(after) >= 1 and (last2["Close"] > sma20.tail(2)).all())
        per.append(dict(sym=sym, cn=cn, low0=low0, new_low=new_low, above=above,
                        close=float(d["Close"].iloc[-1]), sma20=float(sma20.iloc[-1]),
                        min_after=float(after["Low"].min()) if len(after) else None))
    ok_days = (n_after or 0) >= CONFIRM_DAYS
    ok_low = all(not p["new_low"] for p in per)
    ok_ma = all(p["above"] for p in per)
    if not ok_days:
        verdict, tone = f"观察期：噪音日后才过 {n_after} 个交易日，至少等满 {CONFIRM_DAYS} 个", "wait"
    elif not ok_low:
        verdict, tone = "继续等：噪音日之后指数又跌破了当天的最低点，说明下跌还没结束", "wait"
    elif not ok_ma:
        verdict, tone = "继续等：指数还没连续两天站上 20 日线", "wait"
    else:
        verdict, tone = "确认完毕：没再创新低，且站稳 20 日线，可以按计划行动（仍要看铁律）", "go"
    return dict(n_after=n_after, per=per, ok_days=ok_days, ok_low=ok_low, ok_ma=ok_ma, verdict=verdict, tone=tone)


def _ck(ok: bool, text: str) -> str:
    return f'<span class="nz-ck {"y" if ok else "n"}">{"✓" if ok else "✗"} {html.escape(text)}</span>'


def section(holidays: list[str], early_close: dict | None = None, today: date | None = None) -> str:
    today = today or date.today()
    days = noise_days(today, holidays)
    early = set((early_close or {}).keys())
    items = []
    for r in days:
        d = r["date"]
        diff = (d - today).days
        when = "今天" if diff == 0 else (f"{diff} 天后" if diff > 0 else f"{-diff} 天前")
        state = "today" if diff == 0 else ("next" if diff > 0 else "past")
        adj = (f'<span class="nz-adj">原定 {r["orig"]:%m-%d} 周{WD[r["orig"].weekday()]}休市，提前到这天</span>'
               if r["orig"] else "")
        half = '<span class="nz-adj">当天是半日市，13:00（纽约时间）收盘</span>' if str(d) in early else ""
        items.append(
            f'<li class="nz-d {state}"><span class="nz-date">{d:%m-%d} 周{WD[d.weekday()]}</span>'
            f'<span class="nz-when">{when}</span><b>{html.escape(r["kind"])}</b>'
            f'<span class="nz-why">{html.escape(r["why"])}</span>{adj}{half}</li>')
    lst = "".join(items) or '<li class="nz-none">前后 1 个月没有噪音日。</li>'

    past = [r for r in days if r["date"] < today]
    nxt = [r for r in days if r["date"] >= today]
    if past and (today - past[-1]["date"]).days > CONFIRM_WINDOW:
        d0 = past[-1]["date"]
        status = (f'<p class="nz-for">最近一个噪音日 {d0:%m-%d} {html.escape(past[-1]["kind"])}已过去 {(today - d0).days} 天，'
                  f'确认期已过，不需要额外等待。</p>')
    elif past:
        d0 = past[-1]["date"]
        try:
            cf = confirm(d0)
        except Exception:  # noqa: BLE001
            cf = None
        if cf:
            chips = _ck(cf["ok_days"], f"已过 {cf['n_after']} 个交易日（≥{CONFIRM_DAYS}）")
            for p in cf["per"]:
                chips += _ck(not p["new_low"], f"{p['cn']}没跌破 {d0:%m-%d} 最低 {p['low0']:.0f}")
            for p in cf["per"]:
                chips += _ck(p["above"], f"{p['cn']}连续 2 天收在 20 日线上（现 {p['close']:.0f} / {p['sma20']:.0f}）")
            status = (f'<p class="nz-for">最近一个噪音日：<b>{d0:%m-%d} {html.escape(past[-1]["kind"])}</b></p>'
                      f'<div class="nz-cks">{chips}</div><p class="nz-verdict {cf["tone"]}">{html.escape(cf["verdict"])}</p>')
        else:
            status = f'<p class="nz-for">最近一个噪音日：{d0:%m-%d}（指数数据暂缺，无法自动核对）</p>'
    else:
        status = '<p class="nz-for">过去 1 个月没有噪音日，不需要额外等待确认。</p>'
    if nxt:
        n0 = nxt[0]
        dd = (n0["date"] - today).days
        status += (f'<p class="nz-next">下一个噪音日：<b>{n0["date"]:%m-%d} 周{WD[n0["date"].weekday()]} {html.escape(n0["kind"])}</b>'
                   f'（{"今天" if dd == 0 else f"{dd} 天后"}）。当天尾盘不要冲进去，等之后 2–3 个交易日确认。</p>')

    return f"""<section class="card nz">
<div class="nz-head"><h2>美股量价两步防骗法则</h2><span class="small">按今天前后 1 个月自动更新 · 遇休市日自动提前</span></div>
<p class="nz-intro">这些日子成交量会被期权期货到期、指数基金调仓<b>机械性放大</b>，放量突破、放量下跌都可能是假信号。</p>
<div class="nz-grid">
  <div><h3>① 识别噪音日期</h3><ul class="nz-list">{lst}</ul>
  <p class="nz-foot">四巫日 = 3/6/9/12 月第三个周五；罗素指数调整日 = 6 月和 12 月最后一个周五。实际调整日以 FTSE Russell 官方公布为准。</p></div>
  <div><h3>② 静候行动</h3>
  <p class="nz-rule">不要在噪音日当天尾盘冲进去。等接下来 <b>2–3 个交易日</b>，确认指数<b>不再创新低</b>、并且<b>站稳均线</b>（这里用 20 日线）后再行动。</p>
  {status}</div>
</div>
</section>"""


CSS = """
.nz { margin-top: 20px; }
.nz-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.nz-head h2 { margin: 0; font-size: 17px; }
.nz-head .small { font-size: 12px; color: var(--muted); }
.nz-intro { margin: 8px 0 14px; font-size: 13.5px; color: var(--muted); }
.nz-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.nz-grid h3 { margin: 0 0 8px; font-size: 14.5px; }
.nz-list { list-style: none; margin: 0; padding: 0; }
.nz-d { display: grid; grid-template-columns: 92px 64px 1fr; gap: 2px 10px; padding: 9px 12px; border-radius: 10px; margin-bottom: 6px;
  background: var(--bg); font-size: 13px; align-items: baseline; }
.nz-d.next { background: var(--amber-bg); } .nz-d.today { background: var(--down-bg); }
.nz-d.past { opacity: .7; }
.nz-date { font-weight: 700; font-variant-numeric: tabular-nums; }
.nz-when { color: var(--muted); font-size: 12px; }
.nz-d.next .nz-when { color: var(--amber); font-weight: 650; } .nz-d.today .nz-when { color: var(--down); font-weight: 700; }
.nz-why, .nz-adj { grid-column: 3; font-size: 12px; color: var(--muted); }
.nz-adj { color: var(--amber); }
.nz-none { color: var(--muted); font-size: 13px; }
.nz-foot { margin: 8px 0 0; font-size: 12px; color: var(--muted); }
.nz-rule { margin: 0 0 10px; font-size: 13.5px; }
.nz-for, .nz-next { margin: 8px 0 4px; font-size: 13px; }
.nz-cks { display: flex; flex-wrap: wrap; gap: 6px; }
.nz-ck { font-size: 12.5px; padding: 2px 8px; border-radius: 6px; font-variant-numeric: tabular-nums; }
.nz-ck.y { background: var(--up-bg); color: var(--up); } .nz-ck.n { background: var(--bg); color: var(--muted); }
.nz-verdict { margin: 10px 0 0; padding: 8px 12px; border-radius: 8px; font-size: 13.5px; font-weight: 650; }
.nz-verdict.wait { background: var(--amber-bg); color: var(--amber); } .nz-verdict.go { background: var(--up-bg); color: var(--up); }
@media (max-width: 760px) { .nz-grid { grid-template-columns: 1fr; } .nz-d { grid-template-columns: 86px 1fr; } .nz-d b { grid-column: 1 / -1; } .nz-why, .nz-adj { grid-column: 1 / -1; } }
"""
