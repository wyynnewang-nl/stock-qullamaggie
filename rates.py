"""
美联储 / 欧洲央行议息日程 + 利率决议记录，以及利率对大盘的影响判断。

数据来源（都免费、不用账号）：
  - 美联储日程：federalreserve.gov/monetarypolicy/fomccalendars.htm（自动解析，含下一年）
  - 欧洲央行日程：ecb.europa.eu 会议日程页（只列未来）；过去的写在 ECB_PAST
  - 美联储目标利率区间：纽约联储 markets.newyorkfed.org（EFFR 接口里带 target range）
  - 欧洲央行存款便利利率 DFR：data-api.ecb.europa.eu

决议记录累计保存在 data/rate_decisions.json：每次运行补上新结果，已经确定的记录不再改动。
网络失败时直接用这份记录。
"""
from __future__ import annotations

import io
import json
import re
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "data" / "rate_decisions.json"
NL = ZoneInfo("Europe/Amsterdam")
NY = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 (Macintosh) stock-screener"}

SINCE = date(2025, 1, 1)        # 从这天起记录每一次会议（包括按兵不动）；更早的只记录利率变动
HISTORY_SINCE = "2019-01-01"

FED_URL = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
ECB_URL = "https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html"
FED_RATE_URL = ("https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json"
                "?startDate={start}&endDate={end}")
ECB_RATE_URL = ("https://data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.4F.KR.DFR.LEV"
                "?format=csvdata&startPeriod={start}")

# 欧洲央行官网只列未来会议，过去的在这里（第 1 天, 第 2 天=公布日）。已用 DFR 生效日（公布日 + 6 天）核对过
ECB_PAST = [
    ("2025-01-29", "2025-01-30"), ("2025-03-05", "2025-03-06"), ("2025-04-16", "2025-04-17"),
    ("2025-06-04", "2025-06-05"), ("2025-07-23", "2025-07-24"), ("2025-09-10", "2025-09-11"),
    ("2025-10-29", "2025-10-30"), ("2025-12-17", "2025-12-18"),
    ("2026-02-04", "2026-02-05"), ("2026-03-18", "2026-03-19"), ("2026-04-29", "2026-04-30"),
    ("2026-06-10", "2026-06-11"), ("2026-07-22", "2026-07-23"), ("2026-09-09", "2026-09-10"),
    ("2026-10-28", "2026-10-29"), ("2026-12-16", "2026-12-17"),
]

# 公布时间（当地）：美联储 14:00 纽约时间，发布会 14:30；欧洲央行 14:15 法兰克福时间，发布会 14:45
ANNOUNCE = {"FED": (NY, dtime(14, 0), dtime(14, 30)), "ECB": (NL, dtime(14, 15), dtime(14, 45))}
# 公布后多少天利率生效（用来从每日利率里找“决议后”的值）
EFFECT_LAG = {"FED": 1, "ECB": 6}
BANK_CN = {"FED": "美联储", "ECB": "欧洲央行"}
RATE_CN = {"FED": "联邦基金利率目标区间", "ECB": "存款便利利率 DFR"}

MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September",
     "October", "November", "December"], 1)}
MON_ABBR = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8,
            "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}


# ---------- 日程 ----------
def fed_schedule() -> list[dict]:
    s = requests.get(FED_URL, headers=UA, timeout=30).text
    parts = re.split(r">\s*(\d{4}) FOMC Meetings\s*<", s)
    out = []
    for i in range(1, len(parts), 2):
        y = int(parts[i])
        for mon, d in re.findall(r"fomc-meeting__month[^>]*>\s*<strong>([^<]+)</strong>.*?"
                                 r"fomc-meeting__date[^>]*>([^<]+)<", parts[i + 1], re.S):
            mon, d = mon.strip(), d.strip()
            if "notation" in d:
                continue
            unscheduled = "unscheduled" in d
            nums = [int(x) for x in re.findall(r"\d+", d.split("(")[0])]
            if "/" in mon:
                m1, m2 = (MON_ABBR[x[:3]] for x in mon.split("/"))
            else:
                m1 = m2 = MONTHS.get(mon) or MON_ABBR[mon[:3]]
            start = date(y, m1, nums[0])
            end = date(y if m2 >= m1 else y + 1, m2, nums[-1])
            out.append(dict(bank="FED", start=str(start), announce=str(end),
                            kind="unscheduled" if unscheduled else "scheduled"))
    return out


def ecb_schedule() -> list[dict]:
    out = {a: dict(bank="ECB", start=s, announce=a, kind="scheduled") for s, a in ECB_PAST}
    try:
        t = requests.get(ECB_URL, headers=UA, timeout=30).text
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "|", t))
        items = re.findall(r"(\d{2})/(\d{2})/(\d{4})[\s|]+(Governing Council of the ECB: monetary policy meeting[^|]*)", t)
        days = [(date(int(y), int(m), int(d)), seg) for d, m, y, seg in items]
        for i, (d, seg) in enumerate(days):
            if "press conference" in seg:      # 第 2 天：公布决议
                start = days[i - 1][0] if i and (d - days[i - 1][0]).days <= 2 else d
                out[str(d)] = dict(bank="ECB", start=str(start), announce=str(d), kind="scheduled")
    except Exception as e:  # noqa: BLE001
        print(f"  欧洲央行日程获取失败：{e}")
    return list(out.values())


# ---------- 利率 ----------
def fed_rates() -> pd.DataFrame:
    url = FED_RATE_URL.format(start=HISTORY_SINCE, end=date.today())
    r = requests.get(url, headers=UA, timeout=40).json()["refRates"]
    df = pd.DataFrame(r)[["effectiveDate", "targetRateFrom", "targetRateTo"]]
    df.columns = ["date", "lo", "hi"]
    df["date"] = pd.to_datetime(df["date"]).dt.date
    return df.sort_values("date").reset_index(drop=True)


def ecb_rates() -> pd.DataFrame:
    t = requests.get(ECB_RATE_URL.format(start=HISTORY_SINCE), headers=UA, timeout=40).text
    df = pd.read_csv(io.StringIO(t))[["TIME_PERIOD", "OBS_VALUE"]]
    df.columns = ["date", "hi"]
    df["lo"] = df["hi"]
    df["date"] = pd.to_datetime(df["date"]).dt.date
    return df.sort_values("date").reset_index(drop=True)


def _rate_at(df: pd.DataFrame, d: date, after: bool) -> tuple[float, float] | None:
    sel = df[df.date >= d] if after else df[df.date <= d]
    if sel.empty:
        return None
    row = sel.iloc[0] if after else sel.iloc[-1]
    return float(row.lo), float(row.hi)


def _changes(df: pd.DataFrame) -> list[tuple[date, float, float, float]]:
    """(生效日, 新下限, 新上限, 变动百分点)"""
    out = []
    prev = None
    for r in df.itertuples():
        if prev is not None and r.hi != prev:
            out.append((r.date, float(r.lo), float(r.hi), round(float(r.hi - prev), 4)))
        prev = r.hi
    return out


# ---------- 合并成决议记录 ----------
def announce_times(bank: str, d: str) -> tuple[str, str]:
    tz, t1, t2 = ANNOUNCE[bank]
    day = date.fromisoformat(d)
    a = datetime.combine(day, t1, tz).astimezone(NL)
    p = datetime.combine(day, t2, tz).astimezone(NL)
    return a.isoformat(), p.isoformat()


def build_records(meetings: list[dict], rates: dict[str, pd.DataFrame]) -> list[dict]:
    now = datetime.now(NL)
    recs = []
    for m in meetings:
        bank, ann = m["bank"], date.fromisoformat(m["announce"])
        if ann < SINCE:
            continue
        a_nl, p_nl = announce_times(bank, m["announce"])
        r = dict(bank=bank, start=m["start"], announce=m["announce"], announce_nl=a_nl, press_nl=p_nl,
                 kind=m["kind"], before=None, after=None, change_bp=None, status="upcoming")
        df = rates.get(bank)
        if datetime.fromisoformat(a_nl) <= now and df is not None:
            before = _rate_at(df, ann - timedelta(days=1), after=False)
            after = _rate_at(df, ann + timedelta(days=EFFECT_LAG[bank]), after=True)
            r["before"] = before
            if after and before:
                r.update(after=after, change_bp=round((after[1] - before[1]) * 100), status="done")
            else:
                r["status"] = "pending"           # 已公布，利率数据还没更新到生效日
        elif datetime.fromisoformat(a_nl) <= now:
            r["status"] = "pending"
        elif df is not None and not df.empty:   # 还没开的会：记下当前利率，方便对比
            r["before"] = (float(df.iloc[-1].lo), float(df.iloc[-1].hi))
        recs.append(r)

    # 利率变动但对不上任何会议的：2025 年前的历史变动，或临时（紧急）会议
    known = {(r["bank"], r["announce"]) for r in recs}
    for bank, df in rates.items():
        for eff, lo, hi, chg in _changes(df):
            ann = eff - timedelta(days=EFFECT_LAG[bank])
            if (bank, str(ann)) in known:
                continue
            prev = _rate_at(df, eff - timedelta(days=1), after=False)
            a_nl, p_nl = announce_times(bank, str(ann))
            recs.append(dict(bank=bank, start="", announce=str(ann), announce_nl=a_nl, press_nl="",
                             kind="history" if ann < SINCE else "unscheduled",
                             before=prev, after=(lo, hi), change_bp=round(chg * 100), status="done",
                             effective=str(eff)))
    return recs


def load_log() -> list[dict]:
    if LOG.exists():
        try:
            return json.loads(LOG.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return []
    return []


def update_log() -> tuple[list[dict], str]:
    """拉最新日程和利率，合并进累计记录。返回 (记录, 出错信息)。"""
    old = {(r["bank"], r["announce"]): r for r in load_log()}
    err = []
    meetings, rates = [], {}
    for name, fn in (("美联储日程", fed_schedule), ("欧洲央行日程", ecb_schedule)):
        try:
            meetings += fn()
        except Exception as e:  # noqa: BLE001
            err.append(f"{name}获取失败")
            print(f"  {name}获取失败：{e}")
    for bank, fn in (("FED", fed_rates), ("ECB", ecb_rates)):
        try:
            rates[bank] = fn()
        except Exception as e:  # noqa: BLE001
            err.append(f"{BANK_CN[bank]}利率获取失败")
            print(f"  {BANK_CN[bank]}利率获取失败：{e}")
    today = str(date.today())
    merged = dict(old)
    for r in build_records(meetings, rates):
        k = (r["bank"], r["announce"])
        prev = old.get(k)
        if prev and prev.get("status") == "done":
            continue                              # 已确定的结果不再改
        r["recorded"] = prev.get("recorded", today) if prev else today
        merged[k] = r
    # 日程里已经消失、又还没开的会（改期了）去掉
    live = {(m["bank"], m["announce"]) for m in meetings}
    if meetings:
        merged = {k: v for k, v in merged.items()
                  if v["status"] != "upcoming" or k in live or v["bank"] not in {b for b, _ in live}}
    recs = sorted(merged.values(), key=lambda r: r["announce_nl"], reverse=True)
    for r in recs:  # JSON 里 tuple 会变成 list，统一一下
        for k in ("before", "after"):
            if r.get(k) is not None:
                r[k] = list(r[k])
    LOG.parent.mkdir(exist_ok=True)
    LOG.write_text(json.dumps(recs, ensure_ascii=False, indent=1), encoding="utf-8")
    return recs, "；".join(err)


# ---------- 展示用 ----------
def fmt_rate(bank: str, r: list | tuple | None) -> str:
    if not r:
        return "—"
    lo, hi = r
    return f"{lo:.2f}–{hi:.2f}%" if bank == "FED" else f"{hi:.2f}%"


def table_rows(recs: list[dict], upcoming_per_bank: int = 2) -> list[dict]:
    """显示顺序：倒序；未来的会议每家只留最近 2 次。"""
    up = {}
    rows = []
    for r in sorted(recs, key=lambda r: r["announce_nl"]):
        if r["status"] == "upcoming":
            up.setdefault(r["bank"], 0)
            if up[r["bank"]] >= upcoming_per_bank:
                continue
            up[r["bank"]] += 1
        rows.append(r)
    return list(reversed(rows))


def current_rate(recs: list[dict], bank: str) -> list | None:
    for r in recs:
        if r["bank"] == bank and r["status"] == "done" and r.get("after"):
            return r["after"]
    for r in recs:
        if r["bank"] == bank and r.get("before"):
            return r["before"]
    return None


def changes(recs: list[dict], bank: str, n: int = 6) -> list[dict]:
    return [r for r in recs if r["bank"] == bank and r["status"] == "done" and r["change_bp"]][:n]


def next_meeting(recs: list[dict], bank: str) -> dict | None:
    up = [r for r in recs if r["bank"] == bank and r["status"] == "upcoming"]
    return min(up, key=lambda r: r["announce_nl"]) if up else None


def _cycle_text(recs: list[dict], bank: str) -> str:
    ch = [r for r in recs if r["bank"] == bank and r["status"] == "done" and r["change_bp"]]
    if not ch:
        return f"{BANK_CN[bank]}近期没有调整利率。"
    sign = 1 if ch[0]["change_bp"] > 0 else -1
    run = []
    for r in ch:
        if (r["change_bp"] > 0) == (sign > 0):
            run.append(r)
        else:
            break
    total = sum(r["change_bp"] for r in run)
    first, last = run[-1]["announce"], run[0]["announce"]
    verb = "加息" if sign > 0 else "降息"
    span = f"{first[:7]} 起" if len(run) > 1 else f"{last}"
    s = f"{BANK_CN[bank]}本轮{verb} {len(run)} 次、共 {abs(total)}bp（{span}），最近一次 {last}，现在 {fmt_rate(bank, ch[0]['after'])}。"
    if len(ch) > len(run):
        prev = ch[len(run)]
        s += f"之前一轮是{'加息' if prev['change_bp'] > 0 else '降息'}，最后一次在 {prev['announce']}。"
    return s


def impact(recs: list[dict], regime: dict, idx: dict) -> dict:
    """按利率周期 + 大盘均线状态，判断当前属于哪种情形。以美联储和美股为主。"""
    today = date.today()
    fed = [r for r in recs if r["bank"] == "FED" and r["status"] == "done" and r["change_bp"]]
    last = fed[0] if fed else None
    days = (today - date.fromisoformat(last["announce"])).days if last else 9999
    recent = [r for r in fed if (today - date.fromisoformat(r["announce"])).days <= 180]

    q = {r["sym"]: r for r in regime["rows"]}
    spy, qqq = q.get("SPY"), q.get("QQQ")
    ix = {r["sym"]: r for r in idx.get("rows", [])}
    spx, ndx = ix.get("^GSPC"), ix.get("^NDX")
    dd = min((r["drawdown"] for r in (spx, ndx) if r), default=0.0)
    below200 = any(r["below200"] for r in (spx, ndx) if r)
    above50 = sum(bool(r and r["above50"]) for r in (spy, qqq))
    above20 = sum(bool(r and r["above20"]) for r in (spy, qqq))
    strong = above50 == 2 and above20 >= 1 and dd > -0.10 and not below200
    weak = above50 == 0 and (dd <= -0.10 or below200)

    cuts = [r for r in recent if r["change_bp"] < 0]
    hikes = [r for r in recent if r["change_bp"] > 0]
    emergency = any(r["kind"] == "unscheduled" or r["change_bp"] <= -50 for r in cuts)

    if cuts and (emergency or weak):
        key = "rescue"
    elif cuts and strong:
        key = "good_cut"
    elif cuts:
        key = "cut_mixed"
    elif hikes and not strong:
        key = "hike_cool"
    elif hikes:
        key = "hike_hot"
    elif strong:
        key = "hold_up"
    elif weak:
        key = "hold_down"
    else:
        key = "hold_mixed"

    TYPES = {
        "good_cut": ("利好降息（预防式）", "up",
                     "经济没出大问题、大盘在 50 日线上方时降息，是给经济“加油”，历史上（1995、2019、2024）之后一年美股多数上涨。动量策略可以正常做。"),
        "rescue": ("救火降息", "down",
                   "大盘已经跌破均线或出现大幅/临时降息，说明央行在应对经济或金融危机。历史上（2001、2007–08、2020 初）救火降息后股市往往还会再跌一段，"
                   "别因为“降息了”就抄底，等指数重新站上 50 日线再说。"),
        "cut_mixed": ("降息中，市场还没企稳", "amber",
                      "央行在降息，但大盘没有明显走强。要观察：如果继续跌破 200 日线，就可能从“预防式降息”变成“救火降息”。"),
        "hike_cool": ("加息压制，股市降温", "down",
                      "央行在加息，大盘走弱。加息让借钱变贵、债券收益更有吸引力，高估值的成长股（纳指）通常最受压。"
                      "这种环境下突破容易失败，动量交易轻仓或空仓；底仓按计划分批，不追高。"),
        "hike_hot": ("加息但股市扛得住（经济偏热）", "amber",
                     "央行在加息，但大盘还在均线上方，说明盈利和经济够强。要留意后面继续加息的速度，一旦大盘跌破 50 日线，往往就转为“加息降温”。"),
        "hold_up": ("利率稳定，市场自己走强", "up",
                    "最近半年没调息，大盘在均线上方，涨跌主要看公司盈利。利率不是当前的主要矛盾。"),
        "hold_down": ("利率没变，下跌另有原因", "down",
                      "最近半年没调息，但大盘走弱，原因多半在盈利、估值或地缘事件。留意市场是否开始押注“救火降息”。"),
        "hold_mixed": ("利率稳定，市场震荡", "amber",
                       "最近半年没调息，大盘在均线附近反复。等方向明确再加仓。"),
    }
    label, color, explain = TYPES[key]

    mkt = []
    for r in (spy, qqq):
        if not r:
            continue
        pos = "、".join(f"{'站上' if r[f'above{n}'] else '跌破'} {n} 日线" for n in (10, 20, 50))
        mkt.append(f"{r['sym']} {pos}")
    basis = (f"依据：{'；'.join(mkt)}；标普 500 / 纳指 100 距一年高点 "
             f"{(spx['drawdown'] * 100 if spx else 0):.1f}% / {(ndx['drawdown'] * 100 if ndx else 0):.1f}%"
             f"{'，已跌破 200 日线' if below200 else ''}。")
    if last:
        basis += f" 美联储最近一次调息在 {days} 天前（{last['announce']}，{last['change_bp']:+d}bp）。"
    nxt = next_meeting(recs, "FED")
    nxt_txt = ""
    if nxt:
        a = datetime.fromisoformat(nxt["announce_nl"])
        nxt_txt = (f"下一次美联储决议：{a:%m-%d} {a:%H:%M}（荷兰时间），还有 {(a.date() - today).days} 天。"
                   "决议前后几天指数波动通常放大，新仓位宜小。")
    return dict(key=key, label=label, color=color, explain=explain, basis=basis, next=nxt_txt,
                fed_cycle=_cycle_text(recs, "FED"), ecb_cycle=_cycle_text(recs, "ECB"),
                fed_changes=changes(recs, "FED"), ecb_changes=changes(recs, "ECB"),
                fed_now=fmt_rate("FED", current_rate(recs, "FED")),
                ecb_now=fmt_rate("ECB", current_rate(recs, "ECB")))


# ---------- Markdown ----------
WD = "一二三四五六日"


def nl_time(iso: str, with_time: bool = True) -> str:
    d = datetime.fromisoformat(iso)
    return f"{d:%Y-%m-%d} 周{WD[d.weekday()]}" + (f" {d:%H:%M}" if with_time else "")


def planned(r: dict) -> str:
    if r["kind"] == "history":
        return "—"
    if r["kind"] == "unscheduled":
        return "临时会议"
    s, e = date.fromisoformat(r["start"]), date.fromisoformat(r["announce"])
    if s == e:
        return f"{e.month}月{e.day}日"
    if s.month == e.month:
        return f"{e.month}月{s.day}–{e.day}日"
    return f"{s.month}月{s.day}日–{e.month}月{e.day}日"


def change_text(r: dict) -> str:
    if r["status"] == "upcoming":
        return "待开会"
    if r["status"] == "pending":
        return "已公布，数据待更新"
    c = r["change_bp"]
    return "不变" if c == 0 else f"{'加息' if c > 0 else '降息'} {c:+d}bp"


def to_markdown(recs: list[dict], imp: dict, regime: dict, n: int = 10) -> list[str]:
    rows = table_rows(recs)[:n]
    L = ["", "## 美欧央行议息日程（荷兰时间）", "",
         f"美联储 {imp['fed_now']} · 欧洲央行 DFR {imp['ecb_now']}。完整记录在 data/rate_decisions.json。", "",
         "| 央行 | 消息日期（荷兰时间） | 会议计划日期 | 基准利率 | 变化 |", "|---|---|---|---|---|"]
    for r in rows:
        when = nl_time(r["announce_nl"], r["kind"] != "history")
        rate = fmt_rate(r["bank"], r["after"] or r["before"])
        if r["status"] == "upcoming" and r["before"]:
            rate = "现 " + rate
        L.append(f"| {BANK_CN[r['bank']]} | {when} | {planned(r)} | {rate} | {change_text(r)} |")
    L += ["", "## 利率调整对大盘的影响", "",
          f"**{imp['label']}。** {imp['explain']}", "", imp["basis"], "", imp["next"], "",
          "| 指数 | 收盘 | 10日线 | 20日线 | 50日线 |", "|---|---|---|---|---|"]
    for r in regime["rows"]:
        if r["sym"] not in ("QQQ", "SPY"):
            continue
        cell = lambda n: f"{r[f'sma{n}']:.2f} {'✓' if r[f'above{n}'] else '✗'}"  # noqa: E731
        L.append(f"| {r['sym']} | {r['close']:.2f} | {cell(10)} | {cell(20)} | {cell(50)} |")
    L += ["", f"- {imp['fed_cycle']}", f"- {imp['ecb_cycle']}", ""]
    for bank, key in (("FED", "fed_changes"), ("ECB", "ecb_changes")):
        L.append(f"{BANK_CN[bank]}最近几次调息：" + "；".join(
            f"{r['announce']} {r['change_bp']:+d}bp → {fmt_rate(bank, r['after'])}" for r in imp[key]))
        L.append("")
    return L
