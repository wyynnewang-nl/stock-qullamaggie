"""参考指标（长期估值温度计）：reports/valuation.html（主页面底部链接打开）。

七个指标，全部自动获取：
  1. 美国家庭股票占金融资产比例   FRED BOGZ1FL153064486Q（美联储 Z.1，季度）
  2. 托宾 Q（非金融企业）          FRED NCBEILQ027S ÷ TNWMVBSNNCB（Z.1，季度）
  3. 标普 500 市净率               iShares IVV 产品页（每个交易日）；自己逐日存历史
  4. Shiller CAPE（周期调整市盈率） shillerdata.com 的 ie_data.xls（每月）
  5. 巴菲特指标                    FRED NCBEILQ027S ÷ GDP（季度）
  6. 融资余额（保证金债务）        FINRA margin-statistics.xlsx（每月，滞后约 3–4 周）
  7. 货币基金 ÷ 股票市值           FRED MMMFFAQ027S ÷ NCBEILQ027S（季度）
AAII 散户配置调查不允许程序抓取，已换成 6、7 这两个能自动获取的同类指标。
数据缓存在 cache/valuation.json，超过 20 小时才重新下载；下载失败就用上次成功的数据，并在页面标出来。
"""
from __future__ import annotations

import html
import io
import json
import re
from datetime import date, datetime
from pathlib import Path

import warnings

import pandas as pd
import requests

warnings.filterwarnings("ignore", module="openpyxl")

from market_page import CSS as BASE_CSS

ROOT = Path(__file__).parent
CACHE = ROOT / "cache"
VAL_CACHE = CACHE / "valuation.json"
PB_HIST = CACHE / "pb-history.csv"
MANUAL = ROOT / "valuation_manual.json"
UA = {"User-Agent": "mamahuhu-stock-screener/1.0 (personal study)"}
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
ISHARES = "https://www.ishares.com/us/products/239726/ishares-core-sp-500-etf"


# ---------- 数据 ----------
def _fred(sid: str) -> pd.Series:
    for i in range(3):                         # FRED 偶尔很慢：放宽超时，最多试 3 次
        try:
            t = requests.get(FRED.format(sid), timeout=60).text   # 带自定义 User-Agent 时 FRED 会卡住不回
            break
        except requests.RequestException:
            if i == 2:
                raise
    d = pd.read_csv(io.StringIO(t))
    d.columns = ["date", "v"]
    d["v"] = pd.to_numeric(d["v"], errors="coerce")
    d = d.dropna()
    return pd.Series(d["v"].values, index=pd.to_datetime(d["date"]))


def _ishares_pb() -> dict:
    t = requests.get(ISHARES, headers=UA, timeout=30).text
    v = re.search(r'webqc-datapoint="fundamentalsAndRisk-priceBook">([\d.]+)<', t)
    a = re.search(r'webqc-datapoint="fundamentalsAndRisk-priceBook-asOf"[^>]*>as of(?:<!-- -->|\s)*([A-Za-z]{3} \d{2}, \d{4})<', t)
    pe = re.search(r'webqc-datapoint="fundamentalsAndRisk-priceEarnings">([\d.]+)<', t)
    if not v:
        raise ValueError("iShares 页面里没找到 P/B")
    asof = datetime.strptime(a.group(1), "%b %d, %Y").date().isoformat() if a else str(date.today())
    return dict(pb=float(v.group(1)), asof=asof, pe=float(pe.group(1)) if pe else None)


def _cape() -> pd.Series:
    h = requests.get("https://shillerdata.com/", timeout=40).text
    links = [x for x in re.findall(r'href="([^"]+)"', h) if "ie_data.xls" in x]
    if not links:
        raise ValueError("shillerdata.com 上没找到 ie_data.xls")
    u = ("https:" + links[0]) if links[0].startswith("//") else links[0]
    d = pd.read_excel(io.BytesIO(requests.get(u, timeout=90).content), sheet_name="Data", header=7, engine="calamine")
    d = d[pd.to_numeric(d["Date"], errors="coerce").notna() & pd.to_numeric(d["CAPE"], errors="coerce").notna()]
    idx = pd.to_datetime([f"{float(x):.2f}".replace(".", "-") + "-01" for x in d["Date"]])   # 2026.10 = 10 月
    return pd.Series(pd.to_numeric(d["CAPE"]).values, index=idx)


def _margin() -> pd.Series:
    page = "https://www.finra.org/rules-guidance/key-topics/margin-accounts/margin-statistics"
    h = requests.get(page, timeout=40).text
    links = [x for x in re.findall(r'href="([^"]+margin-statistics[^"]*\.xlsx)"', h)]
    u = links[0] if links else "/sites/default/files/2021-03/margin-statistics.xlsx"
    u = ("https://www.finra.org" + u) if u.startswith("/") else u
    d = pd.read_excel(io.BytesIO(requests.get(u, timeout=60).content))
    d = d[[d.columns[0], d.columns[1]]].dropna()
    d.columns = ["ym", "debit"]
    s = pd.Series(pd.to_numeric(d["debit"]).values, index=pd.to_datetime(d["ym"].astype(str) + "-01")).sort_index()
    return s   # 百万美元


def _ser(s: pd.Series) -> list:
    return [[d.strftime("%Y-%m-%d"), round(float(v), 4)] for d, v in s.items()]


def fetch(force: bool = False) -> dict:
    """下载（或读缓存）。返回 {household, tobin, pb, fetched, errors}。"""
    try:
        old = json.loads(VAL_CACHE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        old = {}
    if not force and old.get("fetched"):
        age = (datetime.now() - datetime.fromisoformat(old["fetched"])).total_seconds() / 3600
        if age < 20 and not old.get("errors"):   # 上次有失败的项就不等，直接重试
            return old
    new, errors = dict(old), []
    try:
        new["household"] = _ser(_fred("BOGZ1FL153064486Q"))
        new["household_fetched"] = datetime.now().isoformat(timespec="minutes")
    except Exception as e:  # noqa: BLE001
        errors.append(f"家庭股票配置：{type(e).__name__}")
    try:
        eq, nw = _fred("NCBEILQ027S"), _fred("TNWMVBSNNCB")
        q = (eq / nw).dropna()
        new["tobin"] = _ser(q)
        new["tobin_fetched"] = datetime.now().isoformat(timespec="minutes")
    except Exception as e:  # noqa: BLE001
        errors.append(f"托宾 Q：{type(e).__name__}")
    try:
        eq, gdp = _fred("NCBEILQ027S"), _fred("GDP")
        new["buffett"] = _ser((eq / 1000 / gdp * 100).dropna())          # 百万 ÷ 十亿
        mmf = _fred("MMMFFAQ027S")
        cash = (mmf / eq * 100).dropna()
        new["cash"] = _ser(cash[cash.index >= "1975-01-01"])   # 货币基金 1970 年代才出现，之前是 0
        new["fred2_fetched"] = datetime.now().isoformat(timespec="minutes")
    except Exception as e:  # noqa: BLE001
        errors.append(f"巴菲特指标 / 货基：{type(e).__name__}")
    try:
        new["cape"] = _ser(_cape())
        new["cape_fetched"] = datetime.now().isoformat(timespec="minutes")
    except Exception as e:  # noqa: BLE001
        errors.append(f"CAPE：{type(e).__name__}")
    try:
        m = _margin()
        new["margin"] = _ser(m / 1e6)                                       # 万亿美元
        new["margin_yoy"] = _ser((m / m.shift(12) - 1).dropna() * 100)
        new["margin_fetched"] = datetime.now().isoformat(timespec="minutes")
    except Exception as e:  # noqa: BLE001
        errors.append(f"融资余额：{type(e).__name__}")
    try:
        pb = _ishares_pb()
        pb["fetched"] = datetime.now().isoformat(timespec="minutes")
        new["pb"] = pb
        h = pd.read_csv(PB_HIST) if PB_HIST.exists() else pd.DataFrame(columns=["date", "pb", "pe"])
        h = h[h["date"] != pb["asof"]]
        h = pd.concat([h, pd.DataFrame([dict(date=pb["asof"], pb=pb["pb"], pe=pb["pe"])])]).sort_values("date")
        h.to_csv(PB_HIST, index=False)
    except Exception as e:  # noqa: BLE001
        errors.append(f"市净率：{type(e).__name__}")
    new["fetched"] = datetime.now().isoformat(timespec="minutes")
    new["errors"] = errors
    try:
        CACHE.mkdir(exist_ok=True)
        VAL_CACHE.write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    return new


# ---------- 统计 ----------
FREQ = "Q"


def _q(d: str) -> str:
    t = pd.Timestamp(d)
    return f"{t.year}-{t.month:02d}" if FREQ == "M" else f"{t.year} Q{(t.month - 1) // 3 + 1}"


def stats(pts: list, freq: str = "Q", hot_high: bool = True) -> dict | None:
    """hot_high=False：数值越低越“热”（比如场外现金越少越危险）。"""
    global FREQ
    FREQ = freq
    if not pts:
        return None
    s = pd.Series([v for _, v in pts], index=pd.to_datetime([d for d, _ in pts]))
    cur = float(s.iloc[-1])
    pct = float((s < cur).mean() * 100)
    yo = 12 if freq == "M" else 4

    def win(a, b, fn):
        w = s[(s.index >= a) & (s.index <= b)]
        if w.empty:
            return None
        i = w.idxmax() if fn == "max" else w.idxmin()
        return (_q(str(i.date())), float(w[i]))
    rec = (" · 创历史新高" if cur >= s.max() else "") if hot_high else (" · 创历史新低" if cur <= s.min() else "")
    rank = f" · 高于历史 {pct:.0f}% 的时间" if hot_high else f" · 低于历史 {100 - pct:.0f}% 的时间"
    out = dict(
        cur=cur, cur_q=_q(str(s.index[-1].date())), prev=float(s.iloc[-2]) if len(s) > 1 else None,
        yoy=float(s.iloc[-(yo + 1)]) if len(s) > yo else None, freq=freq,
        hot=pct if hot_high else 100 - pct, tag=rec or rank,
        median=float(s.median()), mean=float(s.mean()), pct=pct,
        lo=(_q(str(s.idxmin().date())), float(s.min())), hi=(_q(str(s.idxmax().date())), float(s.max())),
        since=str(s.index[0].year), n=len(s),
        marks=[("1960 年代末“漂亮 50”高点", win("1965-01-01", "1973-12-31", "max")),
               ("1980 年代初低点", win("1979-01-01", "1984-12-31", "min")),
               ("2000 年互联网泡沫高点", win("1998-01-01", "2001-06-30", "max")),
               ("2009 年金融危机低点", win("2008-06-01", "2009-12-31", "min")),
               ("2021 年疫情后高点", win("2021-01-01", "2022-03-31", "max")),
               ("2022 年熊市低点", win("2022-04-01", "2023-03-31", "min"))],
    )
    if s.index[0].year < 1900:
        out["marks"] = [("1929 年大萧条前高点", win("1928-01-01", "1929-12-31", "max")),
                        ("1932 年大萧条低点", win("1931-01-01", "1933-12-31", "min"))] + out["marks"]
    FREQ = "Q"
    return out


def level(pct: float) -> tuple[str, str]:
    """pct：越大越“热”（已按方向换算）。"""
    if pct >= 99:
        return "历史最高区", "stop"
    if pct >= 90:
        return "历史偏高", "stop"
    if pct >= 70:
        return "高于常态", "mid"
    if pct >= 30:
        return "常态区间", "go"
    return "偏低（便宜）", "go"


# ---------- 图 ----------
def chart(pts: list, fmt: str, median: float | None, cid: str, monthly: bool = False, zero: bool = False) -> str:
    """单序列折线：一条线 + 中位数虚线 + 最新点；悬停显示十字线和数值。"""
    if not pts or len(pts) < 2:
        return ""
    W, H, L, R, T, B = 900, 230, 46, 16, 14, 26
    xs = [pd.Timestamp(d).value for d, _ in pts]
    ys = [v for _, v in pts]
    x0, x1 = min(xs), max(xs)
    ext = ([median] if median is not None else []) + ([0.0] if zero else [])
    lo, hi = min(ys + ext), max(ys + ext)
    pad = (hi - lo) * 0.08 or 1
    lo, hi = lo - pad, hi + pad

    def X(x):
        return L + (x - x0) / (x1 - x0) * (W - L - R)

    def Y(y):
        return T + (hi - y) / (hi - lo) * (H - T - B)
    path = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(zip(xs, ys)))
    grid = ""
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        grid += (f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="vg"/>'
                 f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" class="vt" text-anchor="end">{fmt.format(v)}</text>')
    y0, y1 = pd.Timestamp(x0).year, pd.Timestamp(x1).year
    step = 10 if y1 - y0 > 30 else (5 if y1 - y0 > 12 else 1)
    for yr in range((y0 // step + 1) * step, y1 + 1, step):
        xx = X(pd.Timestamp(f"{yr}-01-01").value)
        grid += f'<text x="{xx:.1f}" y="{H - 8}" class="vt" text-anchor="middle">{yr}</text>'
    med = ""
    if median is not None:
        med = (f'<line x1="{L}" x2="{W - R}" y1="{Y(median):.1f}" y2="{Y(median):.1f}" class="vm"/>'
               f'<text x="{L + 6}" y="{Y(median) - 5:.1f}" class="vt vml">历史中位数 {fmt.format(median)}</text>')
    lx, ly = X(xs[-1]), Y(ys[-1])
    data = json.dumps([[d, v] for d, v in pts], separators=(",", ":"))
    if zero:
        med += f'<line x1="{L}" x2="{W - R}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" class="vz"/>'
    return (f'<div class="vc" id="{cid}"{' data-monthly="1"' if monthly else ''} data-fmt="{html.escape(fmt)}" data-x0="{x0}" data-x1="{x1}" data-lo="{lo}" data-hi="{hi}" '
            f'data-g="{L},{R},{T},{B},{W},{H}">'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="历史走势图">{grid}{med}'
            f'<path d="{path}" class="vl"/>'
            f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="5" class="vd"/>'
            f'<line class="vx" x1="0" x2="0" y1="{T}" y2="{H - B}" style="display:none"/>'
            f'<circle class="vh" r="5" style="display:none"/></svg>'
            f'<div class="vtip" style="display:none"></div>'
            f'<script type="application/json">{data}</script></div>')


# ---------- 页面 ----------
CSS = BASE_CSS + """
main { max-width: 1040px; }
h2.sec { font-size: 19px; margin: 34px 0 8px; }
.sec-note { margin: 0 0 12px; font-size: 13.5px; color: var(--muted); }
.core { margin-top: 20px; border-left: 5px solid var(--accent); font-size: 14.5px; line-height: 1.75; }
.core p { margin: 6px 0; }
.tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 16px; }
.tile { padding: 14px 16px; }
.tile .k { font-size: 12.5px; color: var(--muted); }
.tile .v { font-size: 28px; font-weight: 800; margin: 4px 0 2px; font-variant-numeric: tabular-nums; }
.tile .d { font-size: 12px; color: var(--muted); }
a.tile { color: var(--ink); text-decoration: none; display: block; } a.tile:hover { border-color: var(--accent); }
.lvl { display: inline-block; font-size: 12px; font-weight: 700; padding: 1px 8px; border-radius: 6px; margin-top: 6px; }
.lvl.stop { background: var(--down-bg); color: var(--down); } .lvl.mid { background: var(--amber-bg); color: var(--amber); }
.lvl.go { background: var(--up-bg); color: var(--up); }
.ind { margin-top: 18px; }
.ind h3 { margin: 0 0 4px; font-size: 18px; display: flex; gap: 10px; align-items: baseline; flex-wrap: wrap; }
.ind h3 .big { font-size: 26px; font-weight: 800; font-variant-numeric: tabular-nums; }
.ind .upd { font-size: 12.5px; color: var(--muted); margin: 0 0 10px; }
.ind .upd b { color: var(--ink); font-weight: 600; }
.ind .stale { color: var(--amber); font-weight: 700; }
.ind dl { display: grid; grid-template-columns: 96px 1fr; gap: 6px 12px; margin: 12px 0 0; font-size: 14px; line-height: 1.7; }
.ind dt { font-weight: 700; color: var(--muted); } .ind dd { margin: 0; }
.ind .src { font-size: 12.5px; color: var(--muted); margin-top: 10px; } .ind .src a { color: var(--accent); }
table.ht { margin-top: 10px; } table.ht td, table.ht th { text-align: left !important; white-space: normal; }
table.ht td.n { text-align: right !important; font-variant-numeric: tabular-nums; white-space: nowrap; }
.vc { position: relative; margin-top: 10px; }
.vc svg { width: 100%; height: auto; display: block; }
.vc .vg { stroke: var(--line); stroke-width: 1; }
.vc .vt { fill: var(--muted); font-size: 11px; }
.vc .vm { stroke: var(--muted); stroke-width: 1.5; stroke-dasharray: 5 4; }
.vc .vml { font-size: 11.5px; }
.vc .vz { stroke: var(--ink); stroke-width: 1; opacity: .5; }
.tiles { grid-template-columns: repeat(4, 1fr); }
.vc .vl { fill: none; stroke: var(--accent); stroke-width: 2; stroke-linejoin: round; }
.vc .vd { fill: var(--accent); stroke: var(--card); stroke-width: 2; }
.vc .vx { stroke: var(--muted); stroke-width: 1; }
.vc .vh { fill: var(--card); stroke: var(--accent); stroke-width: 2; }
.vc .vtip { position: absolute; top: 4px; pointer-events: none; background: var(--card); border: 1px solid var(--line); border-radius: 8px;
  padding: 4px 8px; font-size: 12.5px; box-shadow: 0 2px 8px rgba(0,0,0,.12); white-space: nowrap; }
.risk { border-left: 5px solid var(--down); }
.risk li { margin: 6px 0; font-size: 14px; line-height: 1.7; }
.warnbar { background: var(--amber-bg); border-radius: 10px; padding: 8px 14px; font-size: 13px; margin-top: 12px; }
@media (max-width: 820px) { .tiles { grid-template-columns: 1fr 1fr; } .ind dl { grid-template-columns: 1fr; } }
"""

JS = r"""
<script>
document.querySelectorAll(".vc").forEach(function (box) {
  var pts = JSON.parse(box.querySelector("script").textContent), svg = box.querySelector("svg");
  var g = box.dataset.g.split(",").map(Number), L = g[0], R = g[1], T = g[2], B = g[3], W = g[4], H = g[5];
  var x0 = +box.dataset.x0, x1 = +box.dataset.x1, lo = +box.dataset.lo, hi = +box.dataset.hi, fmt = box.dataset.fmt;
  var xs = pts.map(function (p) { return Date.parse(p[0]) * 1e6; });
  var vx = svg.querySelector(".vx"), vh = svg.querySelector(".vh"), tip = box.querySelector(".vtip");
  function f(v) { var m = fmt.match(/\{:\.(\d)f\}(.*)/); return v.toFixed(m ? +m[1] : 2) + (m ? m[2] : ""); }
  function move(e) {
    var r = svg.getBoundingClientRect(), px = (e.clientX - r.left) / r.width * W;
    var t = x0 + (px - L) / (W - L - R) * (x1 - x0), i = 0, best = Infinity;
    xs.forEach(function (x, k) { var d = Math.abs(x - t); if (d < best) { best = d; i = k; } });
    var X = L + (xs[i] - x0) / (x1 - x0) * (W - L - R), Y = T + (hi - pts[i][1]) / (hi - lo) * (H - T - B);
    vx.setAttribute("x1", X); vx.setAttribute("x2", X); vx.style.display = "";
    vh.setAttribute("cx", X); vh.setAttribute("cy", Y); vh.style.display = "";
    var d = new Date(pts[i][0]), q = box.dataset.monthly ? pts[i][0].slice(0, 7) : d.getUTCFullYear() + " Q" + (Math.floor(d.getUTCMonth() / 3) + 1);
    tip.innerHTML = "<b>" + q + "</b>　" + f(pts[i][1]); tip.style.display = "";
    var left = X / W * r.width; tip.style.left = Math.min(Math.max(left - tip.offsetWidth / 2, 0), r.width - tip.offsetWidth) + "px";
  }
  svg.addEventListener("pointermove", move);
  svg.addEventListener("pointerleave", function () { vx.style.display = vh.style.display = tip.style.display = "none"; });
});
</script>
"""


def _upd(period: str, fetched: str | None, freq: str, stale: bool = False) -> str:
    f = fetched.replace("T", " ") if fetched else "—"
    s = ' <span class="stale">⚠ 本次下载失败，显示的是上次成功的数据</span>' if stale else ""
    return f'<p class="upd">数据所属期：<b>{html.escape(period)}</b> · 本页抓取于 {html.escape(f)} · 更新频率：{freq}{s}</p>'


def _hist_rows(st: dict, fmt: str) -> str:
    rows = [(f"最新（{st['cur_q']}）", st["cur"])]
    if st.get("prev") is not None:
        rows.append(("上个月" if st.get("freq") == "M" else "上一季度", st["prev"]))
    if st.get("yoy") is not None:
        rows.append(("一年前", st["yoy"]))
    for lab, v in st["marks"]:
        if v:
            rows.append((f"{lab}（{v[0]}）", v[1]))
    rows += [(f"历史最高（{st['hi'][0]}）", st["hi"][1]), (f"历史最低（{st['lo'][0]}）", st["lo"][1]),
             (f"历史中位数（{st['since']} 年至今）", st["median"]), ("历史平均", st["mean"])]
    seen, out = set(), ""
    for lab, v in rows:
        if lab in seen:
            continue
        seen.add(lab)
        out += f'<tr><td>{html.escape(lab)}</td><td class="n">{fmt.format(v)}</td></tr>'
    return f'<table class="ht"><thead><tr><th>时点</th><th class="n">数值</th></tr></thead><tbody>{out}</tbody></table>'


def _card(cid, title, st, fmt, period_upd, defin, read, risk, src, extra_hist="", chart_html=""):
    lv, cls = level(st["hot"]) if st else ("—", "mid")
    head = (f'<h3>{title}<span class="big">{fmt.format(st["cur"]) if st else "—"}</span>'
            f'<span class="lvl {cls}">{lv}{st["tag"] if st else ""}</span></h3>')
    hist = (_hist_rows(st, fmt) if st else "") + extra_hist
    return (f'<div class="card ind" id="{cid}">{head}{period_upd}{chart_html}'
            f'<dl><dt>定义</dt><dd>{defin}</dd><dt>怎么看</dt><dd>{read}</dd><dt>局限与风险</dt><dd>{risk}</dd></dl>'
            f'<details style="margin-top:10px"><summary style="cursor:pointer;font-size:14px;font-weight:700">历史参数</summary>{hist}</details>'
            f'<p class="src">数据来源：{src}</p></div>')


def build(generated: str, data: dict | None = None) -> str:
    data = data or fetch()
    errs = data.get("errors") or []
    try:
        man = json.loads(MANUAL.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        man = {}
    hh, tq = stats(data.get("household") or []), stats(data.get("tobin") or [])
    pb = data.get("pb") or {}
    pbref = man.get("pb_reference") or {}

    # ---- 1. 家庭股票配置 ----
    c1 = _card(
        "hh", "① 美国家庭股票占金融资产比例", hh, "{:.1f}%",
        _upd(hh["cur_q"] if hh else "—", data.get("household_fetched"), "每季度（季度结束后约 10 周，美联储 Z.1 发布）",
             any("家庭" in e for e in errs)),
        "美国家庭（含非营利机构）直接和间接持有的公司股票，占他们全部金融资产（存款、债券、基金、养老金、股票等）的百分比。"
        "“间接”包括共同基金、401k / IRA 等养老账户里的股票。",
        "比例越高，说明大家已经把越多的钱放进了股市，场外还能继续买入的“弹药”越少。历史上这个比例和<b>未来 10 年</b>的美股年化回报明显负相关："
        "比例处在高位时，之后 10 年的回报往往偏低。",
        "① 它是<b>慢变量</b>，不能用来判断买卖时机：比例可以在高位停留好几年，股价同时继续上涨（1997–2000、2021 年之后都是这样）。"
        "② 股价上涨本身就会推高比例，所以它部分是“涨出来的”。③ 数据滞后约一个季度，而且会被美联储后续修订。",
        '<a href="https://fred.stlouisfed.org/series/BOGZ1FL153064486Q" target="_blank" rel="noopener">FRED BOGZ1FL153064486Q</a>'
        "（美联储 Financial Accounts of the United States, Z.1）",
        chart_html=chart(data.get("household") or [], "{:.0f}%", hh["median"] if hh else None, "ch-hh"))

    # ---- 2. 托宾 Q ----
    c2 = _card(
        "tq", "② 托宾 Q（美国非金融企业）", tq, "{:.2f}",
        _upd(tq["cur_q"] if tq else "—", data.get("tobin_fetched"), "每季度（与 ① 同一份美联储数据同时发布）",
             any("托宾" in e for e in errs)),
        "公司在股市上值多少钱 ÷ 按现价重新置办同样资产要花多少钱（重置成本）。这里用美联储数据计算："
        "非金融企业股票总市值（NCBEILQ027S）÷ 按市价重估的企业净资产（TNWMVBSNNCB）。"
        "<b>中位值</b>指把 1945 年以来每个季度的 Q 排队、取中间那个，当作“正常水平”；有些网站说的“中位值”是一篮子股票各算 Q 后取中间那只，思路相同。",
        "Q = 1 表示股价刚好等于重建成本；Q &gt; 1 偏贵（买现成公司比自己新建还贵），Q &lt; 1 偏便宜。和市净率相比，分母用的是按现价重估的资产，比账面值更接近真实价值。"
        "可以直接拿“当前 ÷ 历史中位数”看贵了多少倍。",
        "① 同样是慢变量，1990 年代后期 Q 一直偏高，股市又涨了好几年。② 重置成本里很难算进品牌、软件、专利等无形资产，"
        "现在的大公司无形资产占比远高于几十年前，所以 Q 会系统性偏高，和 1950–1990 年代直接比会夸大“贵”的程度。"
        "③ 这是本页自己用两个数列相除得到的，和 Advisor Perspectives、Smithers 等机构发布的版本口径略有不同。",
        '<a href="https://fred.stlouisfed.org/series/NCBEILQ027S" target="_blank" rel="noopener">FRED NCBEILQ027S</a> ÷ '
        '<a href="https://fred.stlouisfed.org/series/TNWMVBSNNCB" target="_blank" rel="noopener">FRED TNWMVBSNNCB</a>（美联储 Z.1）',
        chart_html=chart(data.get("tobin") or [], "{:.1f}", tq["median"] if tq else None, "ch-tq"))
    if tq:
        c2 = c2.replace('<p class="upd">', f'<p class="upd">当前约为历史中位数的 <b>{tq["cur"] / tq["median"]:.1f} 倍</b> · ', 1)

    # ---- 3. 市净率 ----
    pb_hist = pd.read_csv(PB_HIST) if PB_HIST.exists() else pd.DataFrame(columns=["date", "pb"])
    ref_rows = "".join(f'<tr><td>{html.escape(d)}{("（" + html.escape(n) + "）") if n else ""}</td><td class="n">{v:.2f}</td></tr>'
                       for d, v, n in pbref.get("points", []))
    if pbref:
        ref_rows += (f'<tr><td>历史平均（{html.escape(pbref.get("since", ""))}至今）</td><td class="n">{pbref.get("mean", 0):.2f}</td></tr>'
                     f'<tr><td>历史中位数</td><td class="n">{pbref.get("median", 0):.2f}</td></tr>')
    own = "".join(f'<tr><td>{r.date}</td><td class="n">{r.pb:.2f}</td></tr>' for r in pb_hist.tail(10).iloc[::-1].itertuples())
    pb_extra = (f'<p class="note" style="margin-top:12px">S&amp;P 官方口径（multpl.com 季度表，{html.escape(pbref.get("_说明", ""))}）：</p>'
                f'<table class="ht"><thead><tr><th>时点</th><th class="n">市净率</th></tr></thead><tbody>{ref_rows}</tbody></table>'
                f'<p class="note" style="margin-top:12px">本页从 {html.escape(str(pb_hist.date.iloc[0]) if len(pb_hist) else "今天")} 起每天自动记录的 iShares 数值（最近 10 次）：</p>'
                f'<table class="ht"><thead><tr><th>日期</th><th class="n">市净率</th></tr></thead><tbody>{own}</tbody></table>')
    pb_st = None
    if pb:
        ratio = pb["pb"] / pbref["median"] if pbref.get("median") else 1
        pb_st = dict(cur=pb["pb"], pct=95 if ratio >= 1.5 else (75 if ratio >= 1.15 else 50))
    lv, cls = level(pb_st["pct"]) if pb_st else ("—", "mid")
    c3 = (f'<div class="card ind" id="pb"><h3>③ 标普 500 市净率（P/B）<span class="big">{pb.get("pb", 0):.2f}</span>'
          f'<span class="lvl {cls}">{lv}{f" · 约为历史中位数的 {pb["pb"] / pbref["median"]:.1f} 倍" if pb and pbref.get("median") else ""}</span></h3>'
          + _upd(pb.get("asof", "—"), pb.get("fetched"), "每个交易日（iShares 每天更新）", any("市净率" in e for e in errs))
          + (f'<p class="upd">同一来源的市盈率（P/E）：<b>{pb["pe"]:.2f}</b></p>' if pb.get("pe") else "")
          + '<dl><dt>定义</dt><dd>股价 ÷ 每股净资产（账面价值 = 资产 − 负债）。这里取 iShares 标普 500 ETF（IVV）官网公布的数值：'
            '每只成分股用最新收盘价 ÷ 最近一个财年的每股净资产，净资产为负的公司不计入，再按持仓汇总。</dd>'
            '<dt>怎么看</dt><dd>数字越高，投资者为每 1 美元净资产付的钱越多。适合看银行、保险、周期股；对整个标普 500，常和托宾 Q、Shiller PE（CAPE）一起看。</dd>'
            '<dt>局限与风险</dt><dd>① 现在的标普 500 以科技、软件公司为主，大量价值来自品牌、专利、软件等不在账面上的无形资产，'
            '加上大规模回购会压低账面净资产，所以市净率天然比过去高。② iShares 口径和 S&amp;P 官方口径（multpl）不同，数值会差一些，'
            '只在同一口径内比较。③ 官方口径的净资产要晚一两个季度公布。④ 同样不能用来判断短期涨跌。</dd></dl>'
          + f'<details style="margin-top:10px"><summary style="cursor:pointer;font-size:14px;font-weight:700">历史参数</summary>{pb_extra}</details>'
          + f'<p class="src">数据来源：<a href="{ISHARES}" target="_blank" rel="noopener">iShares Core S&amp;P 500 ETF（IVV）· Characteristics</a>；'
            '历史参考 <a href="https://www.multpl.com/s-p-500-price-to-book/table/by-quarter" target="_blank" rel="noopener">multpl.com</a>；'
            'TradingView 代码 <code>MULTPL:SP500_PBV_RATIO_QUARTER</code></p></div>')

    # ---- 4. Shiller CAPE ----
    cp = stats(data.get("cape") or [], "M")
    c4 = _card(
        "cape", "④ Shiller CAPE（周期调整市盈率）", cp, "{:.1f}",
        _upd(cp["cur_q"] if cp else "—", data.get("cape_fetched"), "每月（Shiller 教授官网，月初更新上个月）",
             any("CAPE" in e for e in errs)),
        "标普 500 的价格 ÷ 过去 10 年经通胀调整后的平均每股盈利。用 10 年平均，是为了抹平经济周期里盈利的大起大落，"
        "比普通市盈率更能反映“长期来看贵不贵”。由耶鲁大学 Robert Shiller 教授提出，数据从 1871 年开始。",
        "这是研究最多、和<b>未来 10 年回报</b>关系最稳定的估值指标之一：CAPE 越高，之后 10 年的年化回报往往越低。"
        "历史上超过 30 倍只出现在 1929 年、1997–2001 年和 2018 年之后。",
        "① 同样不能择时：1990 年代后期 CAPE 超过 30 之后，美股又涨了 3 年。② 会计准则变化（商誉减值、股票期权费用化）让近年的盈利偏低、CAPE 偏高。"
        "③ 利率很低时，较高的 CAPE 有一定合理性；利率升高后这个理由就变弱。④ 最近几个月的盈利是 Shiller 的估计值，之后会修正。",
        '<a href="https://shillerdata.com/" target="_blank" rel="noopener">shillerdata.com</a>（Robert Shiller 官方数据，ie_data.xls）；'
        '对照 <a href="https://www.multpl.com/shiller-pe" target="_blank" rel="noopener">multpl.com/shiller-pe</a>',
        chart_html=chart(data.get("cape") or [], "{:.0f}", cp["median"] if cp else None, "ch-cape", monthly=True))

    # ---- 5. 巴菲特指标 ----
    bf = stats(data.get("buffett") or [])
    c5 = _card(
        "bf", "⑤ 巴菲特指标（股票总市值 ÷ GDP）", bf, "{:.0f}%",
        _upd(bf["cur_q"] if bf else "—", data.get("fred2_fetched"), "每季度（美联储 Z.1 + 美国 GDP）",
             any("巴菲特" in e for e in errs)),
        "美国企业股票总市值 ÷ 美国一年的 GDP（名义值）。这里用美联储的非金融企业股票总市值（NCBEILQ027S）÷ GDP 计算。"
        "巴菲特 2001 年说它“可能是任何时候衡量估值的最好单一指标”，因此得名。",
        "比例越高，股市相对实体经济越贵。100% 左右常被当作“合理”，2000 年泡沫时约 140%–150%。",
        "① 美国大公司有大量海外收入，而 GDP 只算美国本土，所以这个比例长期向上漂移，和几十年前直接比会夸大“贵”的程度。"
        "② 美联储这个市值数列包含非上市公司股权的估值，所以数值比常见的“Wilshire 5000 总市值 ÷ GDP”（约 200% 上下）明显偏高；只在本页同一口径内和历史比较。③ GDP 每季度公布后还会修订。④ 不能择时。",
        '<a href="https://fred.stlouisfed.org/series/NCBEILQ027S" target="_blank" rel="noopener">FRED NCBEILQ027S</a> ÷ '
        '<a href="https://fred.stlouisfed.org/series/GDP" target="_blank" rel="noopener">FRED GDP</a>',
        chart_html=chart(data.get("buffett") or [], "{:.0f}%", bf["median"] if bf else None, "ch-bf"))

    # ---- 6. 融资余额 ----
    mg = stats(data.get("margin_yoy") or [], "M")
    mlev = (data.get("margin") or [[None, None]])[-1]
    c6 = _card(
        "mg", "⑥ 融资余额（保证金债务）年增长", mg, "{:+.0f}%",
        _upd(mg["cur_q"] if mg else "—", data.get("margin_fetched"), "每月（FINRA，约在次月第三周公布）",
             any("融资" in e for e in errs)).replace('<p class="upd">', f'<p class="upd">当前余额 <b>{mlev[1]:.2f} 万亿美元</b> · ' if mlev[1] else '<p class="upd">', 1),
        "美国券商客户借钱买股票的总额（FINRA 会员券商客户保证金账户的借方余额），这里看的是<b>和一年前相比增长了多少</b>。",
        "反映散户和机构<b>加杠杆的热度</b>，可以看作 AAII 调查的替代：大家越乐观，借钱买股越多。"
        "历史上年增长超过 +30%～40% 时往往接近阶段顶部（2000、2007、2021 年），而从高位转为负增长常常发生在大跌期间或之后，是“去杠杆”的信号。",
        "① 融资余额会随股价上涨自然增加，余额创新高本身不说明问题，所以看增长率。② 它通常和股价同步甚至滞后，见顶信号要等转负才明确，不适合提前预判。"
        "③ 只包括券商保证金账户，不含期权、杠杆 ETF、对冲基金的其他杠杆。",
        '<a href="https://www.finra.org/rules-guidance/key-topics/margin-accounts/margin-statistics" target="_blank" rel="noopener">FINRA Margin Statistics</a>（1997 年起，月度）',
        chart_html=chart(data.get("margin_yoy") or [], "{:+.0f}%", None, "ch-mg", monthly=True, zero=True))

    # ---- 7. 场外现金 ----
    cs = stats(data.get("cash") or [], "Q", hot_high=False)
    c7 = _card(
        "cash", "⑦ 货币基金 ÷ 股票市值（场外现金）", cs, "{:.1f}%",
        _upd(cs["cur_q"] if cs else "—", data.get("fred2_fetched"), "每季度（美联储 Z.1）", any("货基" in e for e in errs)),
        "美国货币市场基金总资产 ÷ 美国非金融企业股票总市值。货币基金是“随时可以拿去买股票的现金”，这个比例衡量场外现金相对股市有多少。",
        "<b>数值越低越危险</b>：说明现金相对股市已经很少，继续推高股价的“弹药”有限，和 ① 家庭股票配置是同一件事的另一面。"
        "比例很高（比如 2009 年初）时，场外有大量现金，往往是长期的好买点。",
        "① 货币基金规模近几年因为利率高而大增，但股市涨得更快，比例仍然偏低。② 货币基金里有很多是企业和机构的流动资金，不会真的去买股票。③ 季度数据，滞后约一个季度。",
        '<a href="https://fred.stlouisfed.org/series/MMMFFAQ027S" target="_blank" rel="noopener">FRED MMMFFAQ027S</a> ÷ '
        '<a href="https://fred.stlouisfed.org/series/NCBEILQ027S" target="_blank" rel="noopener">FRED NCBEILQ027S</a>',
        chart_html=chart(data.get("cash") or [], "{:.0f}%", cs["median"] if cs else None, "ch-cash"))

    # ---- 汇总 ----
    def tile(href, k, v, d, st_lv):
        lvx, clsx = st_lv
        return (f'<a class="card tile" href="#{href}"><div class="k">{k}</div><div class="v">{v}</div>'
                f'<div class="d">{d}</div><span class="lvl {clsx}">{lvx}</span></a>')

    def t2(href, k, st, fmt, medfmt):
        if not st:
            return tile(href, k, "—", "", ("—", "mid"))
        return tile(href, k, fmt.format(st["cur"]), f'{st["cur_q"]} · 中位 {medfmt.format(st["median"])}', level(st["hot"]))
    tiles = (t2("hh", "家庭股票配置", hh, "{:.1f}%", "{:.0f}%") + t2("tq", "托宾 Q", tq, "{:.2f}", "{:.2f}")
             + tile("pb", "标普 500 市净率", f'{pb["pb"]:.2f}' if pb else "—",
                    f'{pb.get("asof", "")} · 中位 {pbref.get("median", 0):.2f}' if pb else "", (lv, cls))
             + t2("cape", "Shiller CAPE", cp, "{:.1f}", "{:.1f}") + t2("bf", "巴菲特指标", bf, "{:.0f}%", "{:.0f}%")
             + t2("mg", "融资余额年增长", mg, "{:+.0f}%", "{:+.0f}%") + t2("cash", "货基 ÷ 股票市值", cs, "{:.1f}%", "{:.1f}%"))
    allc = [level(x["hot"])[1] for x in (hh, tq, cp, bf, mg, cs) if x] + [cls]
    highs, n_all = sum(1 for x in allc if x == "stop"), len(allc)
    verdict = (f"{n_all} 个指标里有 <b>{highs} 个</b>处在历史偏高或最高区间。" +
               ("整体信号一致：<b>美股长期估值非常高</b>。这意味着未来多年（5–10 年）的平均回报可能偏低、回撤时跌幅可能更大，"
                "但它<b>不能告诉你明天、下个月会不会跌</b>。" if highs >= n_all * 0.6 else
                "信号不完全一致，长期估值处在中等偏高的位置。"))
    err_bar = (f'<div class="warnbar">⚠ 本次有数据下载失败：{html.escape("；".join(errs))}。对应指标显示的是上次成功下载的数据。</div>' if errs else "")

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>参考指标 · 美股长期估值温度计</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>参考指标 · 美股长期估值温度计</h1>
    <p>估值 · 杠杆 · 场外现金，7 个指标全部自动更新 · 页面生成于 {generated}（每天随扫描自动更新）</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>
{err_bar}
<div class="tiles">{tiles}</div>

<div class="card core">
  <p>{verdict}</p>
  <p><b>怎么用</b>：这几个指标只用于<b>长期仓位</b>（首页“稳健底仓”）：估值越高，越不加杠杆、越分批买、越多留现金和债券。
  <b>短线的 Qullamaggie 交易不看它们</b>，照样只看首页的大盘均线开关和交易铁律。</p>
  <p class="note">AAII 散户配置调查的网站不允许程序抓取，已换成能自动获取的同类指标：⑥ 融资余额（加杠杆热度）和 ⑦ 场外现金。想看原始调查可打开 <a href="https://www.aaii.com/assetallocationsurvey" target="_blank" rel="noopener">AAII Asset Allocation Survey</a>。</p>
  <p class="note">每张卡片的“历史参数”可以展开，看历次高点、低点和中位数。“高于历史 X% 的时间”指：历史上有 X% 的季度比现在低。</p>
</div>

{c1}
{c2}
{c3}
{c4}
{c5}
{c6}
{c7}

<h2 class="sec">风险说明</h2>
<div class="card risk"><ul>
  <li><b>估值高 ≠ 马上会跌。</b>这些指标在高位可以停留很多年：1996 年格林斯潘说“非理性繁荣”之后，美股又涨了 3 年多。按估值提前清仓，很可能错过大段涨幅。</li>
  <li><b>估值低 ≠ 马上会涨。</b>2008 年底估值已经回到正常水平，股市又跌了几个月，最低点在 2009 年 3 月。</li>
  <li><b>结构变化会让“历史均值”失效。</b>企业越来越轻资产、回购越来越多、利率长期变化，都会让今天的“正常水平”和几十年前不同。和中位数比只是参考，不是“必然回归”。</li>
  <li><b>数据有滞后和修订。</b>美联储数据晚约一个季度，之后还会修订；FINRA 和 Shiller 是月度数据；iShares 和 S&amp;P 官方口径不同。</li>
  <li><b>只是参考，不构成投资建议。</b>本页数字由程序自动抓取和计算，可能出错，重要决定前请到原始来源核对。</li>
</ul></div>

<footer>仅供学习，不构成投资建议。数据来自美联储（FRED）、iShares、FINRA、shillerdata.com、multpl.com，版权归原机构所有。</footer>
</main>
{JS}
</body>
</html>"""


if __name__ == "__main__":
    import sys
    d = fetch(force="--force" in sys.argv)
    (ROOT / "reports" / "valuation.html").write_text(build(datetime.now().strftime("%Y-%m-%d %H:%M"), d), encoding="utf-8")
    print("errors:", d.get("errors"))
