"""提高 Kullamägi 方法的成功率：reports/winrate.html（主页面底部链接打开）。

正文是六个过滤机制 + 优先级清单 + 开盘成交量基准；结合每日数据补充：
今天的大盘绿灯状态、当天 10 只候选明天开盘需要的成交量门槛，以及一个开盘量能计算器。
"""
from __future__ import annotations

import html

import pandas as pd

from market_page import CSS as BASE_CSS

FILTERS = [
    dict(n=1, title="严苛的大盘环境过滤", tag="最高效的胜率杠杆",
         lead="动量突破策略极度依赖市场流动性与风险偏好，大约 70% 的突破失败都发生在指数震荡或下跌阶段。",
         items=[("只在大盘“绿灯期”出手", "严格观察大盘基准指数（如纳指 QQQ、标普 SPY 或中小盘 IWM）的 10 日与 20 日均线。只有当指数价格站稳在上行的 10 日和 20 日均线之上，且市场广度（如新高新低比、高于 50 日均线的股票占比）处于改善状态时，才允许全仓位执行突破买入。"),
                ("熊市与震荡市强制空仓", "当 QQQ 跌破 20 日均线且均线拐头向下时，突破形态的假突破（Squat）概率会飙升至 80% 以上。此时直接停止开新仓，能瞬间过滤掉绝大多数无效止损。")],
         use='首页第 1 部分“大盘环境”和交易铁律；今天的状态见下方。'),
    dict(n=2, title="聚焦“最强板块的绝对龙头”", tag="TML 原则",
         lead="很多交易者胜率低，是因为在弱势板块或补涨杂毛股里寻找突破图形。",
         items=[("板块共振（Sector Theme）", "Kullamägi 极度强调“题材与板块效应”。如果 AI 芯片、生物医药或能源板块正处于市场资金的风口，只做该板块里涨幅最快、相对强度（RS）排名前 1%～2% 的 1～3 只核心龙头，坚决放弃同板块的“跟风补涨股”。"),
                ("流动性与波动率双高", "只筛选日均成交额较大（确保机构资金在场，而非游资对倒）且 ADR%（平均日波幅）> 4%～5% 的股票。缺乏机构资金背书的低流动性股票，突破后极易回落。")],
         use='<a href="market.html">美股市场</a>页按 13 个板块排名，看哪个板块领涨、板块里谁最强；首页 10 只已经要求 ADR ≥ 4%、日均成交额 ≥ 500 万美元。'),
    dict(n=3, title="等待更完美的“波动率收缩（VCP）”与均线追赶", tag="",
         lead="形态质量直接决定突破后的爆发力与止损安全度。",
         items=[("充分的横盘整固", "一轮大涨（前期涨幅 30%～100%+）之后，股价必须经过至少 2 周到 8 周的横盘整理，让此前获利盘充分换手。如果只整理了 2～3 天就强行追高突破，失败率极高。"),
                ("均线贴合与成交量萎缩", "最理想的买点发生在股价回调幅度逐次收窄、成交量萎缩至近期地量，且 10 日与 20 日均线已经向上追赶并紧贴股价下方之时。均线在此处既提供技术支撑，也能帮交易者设置极其紧凑的止损位。")],
         use='<a href="filter5.html">5 秒快速过滤劣质突破</a>页会对当天 10 只自动检查均线、回踩深度、K 线收敛和缩量。'),
    dict(n=4, title="利用“开盘区间突破（ORB）”确认日内资金承接", tag="",
         lead="不要在盘前或开盘第一秒盲目挂单追高，利用日内结构过滤掉“高开低走”的假突破：",
         items=[("1 分钟 / 5 分钟 ORH 确认", "Kullamägi 习惯在开盘后观察 1 分钟或 5 分钟 K 线的高点（Opening Range High, ORH）。只有当股价在开盘放量（通常前 15～30 分钟成交量已达到日均成交量的 30%～50% 以上）并强势突破 ORH 时才入场。"),
                ("观察收盘强弱", "如果买入后盘中冲高回落、跌破开盘价甚至翻绿，说明突破缺乏机构持续承接，应果断在收盘前减仓或离场，避免隔夜跳空风险。")],
         use='下方“开盘成交量基准”列出了当天 10 只明天开盘需要达到的成交量，还有一个计算器。'),
    dict(n=5, title="优先选择有“强基本面催化剂”的财报缺口（EP）", tag="",
         lead="单纯依靠技术图形的突破（Breakout）胜率通常低于带基本面驱动的事件驱动型缺口（Episodic Pivot, EP）：",
         items=[("筛选高含金量催化剂", "专注寻找因超预期财报（营收 / 利润大幅加速增长）、FDA 关键药物获批、重大行业政策或重磅订单引发的跳空高开（通常跳空幅度 > 8%～10%，且开盘成交量暴增）。"),
                ("基本面验证机构建仓", "这种突破背后是公募、对冲基金被迫在未来几周持续调仓买入的刚性买盘，因此突破后的趋势延续性远高于纯技术面图形。")],
         use='首页报告（latest.md）每天列出跳空 ≥10% 且放量 3 倍的 EP 股票；<a href="cross.html">交叉股票</a>页是基本面过硬的公司，催化剂最容易核实。'),
    dict(n=6, title="“渐进式曝光（Progressive Exposure）”试错法", tag="",
         lead="通过资金管理动态调整出手节奏，避免在市场转向时连续大额亏钱：",
         items=[("先用小仓位试水", "在市场刚从下跌转为震荡筑底时，将单笔风险从常规的 0.5%～1% 降至 0.1%～0.25%（先开 1～2 只小仓位试探）。"),
                ("凭战绩加码", "只有当这批试探性头寸开始产生浮盈、顺利脱离成本区时，才逐步放大后续新开仓的头寸规模。如果连续 3～4 笔试探单全部触及止损，说明市场时机未到，立刻暂停交易退回观察状态。")],
         use='<a href="journal.html">个人复盘表</a>记录每一笔，能看到最近是不是连续止损。'),
]

PRIORITY = [
    ("第一层（决定生死）", "只在 QQQ/SPY 站稳上行 10/20 日均线时交易", "直接砍掉 60% 以上的假突破亏损"),
    ("第二层（决定空间）", "只做最强主线板块的前 2 名龙头 + 强财报催化", "提高突破后走出 10R～20R 主升浪的概率"),
    ("第三层（决定买点）", "等足横盘时间 + 10/20 日均线贴合 + ORH 放量突破", "缩小初始止损距离，提升单笔盈亏比"),
    ("第四层（保护本金）", "试探仓盈利后再放大仓位，连亏即停手", "防止震荡市出现大幅资金回撤"),
]

VOL_TABLE = [
    ("过去 20/50 日平均日成交量（最常用）", "衡量整体机构资金介入深度", "开盘前 15～30 分钟成交量 ≥ 20/50 日均量的 30%～50%"),
    ("前一日全天成交量", "突破前经历极度缩量洗盘的形态", "开盘前 15～30 分钟成交量超过前一日全天总成交量"),
    ("过去 20 日同时间段均量（RVOL）", "盘中实时过滤假突破的最精准指标", "开盘前 30 分钟 RVOL ≥ 2.0（EP 缺口要求 ≥ 3.0～5.0）"),
]

CSS = BASE_CSS + """
main { max-width: 1040px; }
.core { margin-top: 20px; border-left: 5px solid var(--accent); font-size: 14.5px; line-height: 1.75; }
.core p { margin: 6px 0; }
.core .warn { background: var(--amber-bg); border-radius: 10px; padding: 10px 14px; margin-top: 10px; font-size: 13.5px; }
h2.sec { font-size: 19px; margin: 34px 0 8px; }
.sec-note { margin: 0 0 12px; font-size: 13.5px; color: var(--muted); }
.flt { margin-top: 12px; }
.flt h3 { margin: 0 0 6px; font-size: 16.5px; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.flt .num { flex: none; width: 28px; height: 28px; border-radius: 50%; background: var(--accent); color: var(--card); display: grid; place-items: center; font-size: 14px; }
.flt .tg { font-size: 11.5px; font-weight: 700; padding: 2px 8px; border-radius: 6px; background: var(--amber-bg); color: var(--amber); }
.flt .ld { margin: 0 0 8px; font-size: 14px; }
.flt ul { margin: 0; padding-left: 20px; } .flt li { margin: 6px 0; font-size: 14px; line-height: 1.65; }
.flt .use { margin-top: 10px; font-size: 12.5px; color: var(--muted); } .flt .use a { color: var(--accent); }
.mk { margin-top: 12px; padding: 10px 14px; border-radius: 10px; font-size: 13.5px; }
.mk.go { background: var(--up-bg); } .mk.stop { background: var(--down-bg); } .mk.mid { background: var(--amber-bg); }
.mk b { font-size: 14px; }
.ck { display: inline-block; margin: 3px 6px 3px 0; padding: 2px 8px; border-radius: 6px; font-size: 12.5px; background: var(--card); }
.ck.y { color: var(--up); } .ck.n { color: var(--down); }
table.pt td, table.pt th { white-space: normal; text-align: left !important; }
.pt td:first-child { font-weight: 700; white-space: nowrap; }
.vol-dim { display: grid; gap: 10px; }
.vol-dim .card h3 { margin: 0 0 6px; font-size: 15px; }
.vol-dim .card p, .vol-dim .card li { font-size: 13.5px; line-height: 1.65; }
.vol-dim ul { margin: 4px 0; padding-left: 20px; }
.calc { margin-top: 12px; }
.calc .row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
.calc label { font-size: 12px; color: var(--muted); display: block; }
.calc input { width: 100%; font: inherit; font-size: 14px; padding: 6px 8px; border: 1px solid var(--line); border-radius: 8px; background: var(--bg); color: var(--ink); margin-top: 3px; }
.calc .out { margin-top: 12px; display: grid; gap: 6px; font-size: 13.5px; }
.calc .res { padding: 6px 10px; border-radius: 8px; background: var(--bg); }
.calc .res.y { background: var(--up-bg); color: var(--up); } .calc .res.n { background: var(--down-bg); color: var(--down); }
.calc .seg { display: inline-flex; gap: 4px; margin-left: 8px; }
.calc .seg button { font: inherit; font-size: 12.5px; border: 1px solid var(--line); background: var(--card); color: var(--muted); border-radius: 999px; padding: 2px 10px; cursor: pointer; }
.calc .seg button[aria-pressed="true"] { background: var(--ink); color: var(--card); }
td.name { white-space: normal; min-width: 170px; }
@media (max-width: 720px) { .calc .row { grid-template-columns: 1fr 1fr; } }
"""

JS = r"""
<script>
(function () {
  var mode = "bo";
  function v(id) { var x = parseFloat(String(document.getElementById(id).value).replace(/[, ]/g, "")); return isNaN(x) ? null : x; }
  function res(ok, txt) { return '<div class="res ' + (ok === null ? "" : ok ? "y" : "n") + '">' + (ok === null ? "· " : ok ? "✓ " : "✗ ") + txt + "</div>"; }
  function run() {
    var adv = v("c-adv"), prev = v("c-prev"), now = v("c-now"), same = v("c-same"), out = [];
    if (now == null) { document.getElementById("c-out").innerHTML = '<div class="res">输入开盘至今的成交量后，这里显示判断结果。</div>'; return; }
    if (adv) { var p = now / adv; out.push(res(p >= 0.3, "开盘至今 = 20 日均量的 " + (p * 100).toFixed(0) + "%（门槛 30%–50%" + (mode === "ep" ? "，EP 最好接近 100%" : "") + "）")); }
    if (prev) { var q = now / prev; out.push(res(q >= 1, "开盘至今 = 前一日全天量的 " + (q * 100).toFixed(0) + "%（超过 100% = 开盘即覆盖前日全天量）")); }
    if (same) { var r = now / same, th = mode === "ep" ? 3 : 2; out.push(res(r >= th, "RVOL = " + r.toFixed(1) + "（" + (mode === "ep" ? "EP 门槛 ≥ 3.0–5.0" : "突破门槛 ≥ 1.5–2.0，这里按 2.0") + "）")); }
    if (!out.length) out.push(res(null, "再填 20 日均量、前一日成交量或同时段均量中的任意一项。"));
    document.getElementById("c-out").innerHTML = out.join("");
  }
  document.querySelectorAll(".calc input").forEach(function (i) { i.addEventListener("input", run); });
  document.querySelectorAll(".calc .seg button").forEach(function (b) {
    b.addEventListener("click", function () {
      mode = b.dataset.m;
      document.querySelectorAll(".calc .seg button").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      run();
    });
  });
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-fill]"); if (!b) return;
    var d = b.dataset.fill.split("|");
    document.getElementById("c-adv").value = d[0]; document.getElementById("c-prev").value = d[1];
    document.getElementById("c-now").value = ""; document.getElementById("c-same").value = "";
    document.getElementById("c-sym").textContent = "（" + d[2] + "）";
    document.getElementById("calc").scrollIntoView({ behavior: "smooth", block: "start" });
    document.getElementById("c-now").focus(); run();
  });
  run();
})();
</script>
"""


def _vol(x):
    if x is None or pd.isna(x):
        return "—"
    return f"{x / 1e6:.2f}M" if x >= 1e6 else f"{x / 1e3:.0f}K"


def _market(regime: dict | None, breadth50: float | None) -> str:
    if not regime:
        return ""
    chips, ok_all = "", True
    for r in regime.get("rows", []):
        ok = bool(r["above10"] and r["above20"] and r["up10"] and r["up20"])
        ok_all &= ok if r["sym"] in ("QQQ", "SPY") else True
        chips += f'<span class="ck {"y" if ok else "n"}">{"✓" if ok else "✗"} {r["sym"]} 站稳上行 10/20 日线</span>'
    qqq = next((r for r in regime.get("rows", []) if r["sym"] == "QQQ"), None)
    stop = bool(qqq and not qqq["above20"] and not qqq["up20"])
    if breadth50 is not None:
        good = breadth50 >= 50
        chips += f'<span class="ck {"y" if good else "n"}">{"✓" if good else "✗"} 50 日线上方股票占比 {breadth50:.0f}%</span>'
    if ok_all and not stop:
        cls, txt = "go", "绿灯：QQQ 和 SPY 都站稳在上行的 10/20 日线上，可以按正常仓位执行突破。"
    elif stop:
        cls, txt = "stop", "红灯：QQQ 在 20 日线下方且 20 日线向下，按这一条应停止开新仓。"
    else:
        cls, txt = "mid", "黄灯：条件不完全满足，不全仓执行；最多用第 6 条的试探仓。"
    return f'<div class="mk {cls}"><b>今天的状态</b>　{txt}<div style="margin-top:6px">{chips}</div></div>'


def build(top: pd.DataFrame | None, regime: dict | None, generated: str, data_date: str = "",
          breadth50: float | None = None) -> str:
    flts = ""
    for f in FILTERS:
        items = "".join(f"<li><b>{html.escape(t)}</b>：{html.escape(x)}</li>" for t, x in f["items"])
        extra = _market(regime, breadth50) if f["n"] == 1 else ""
        flts += (f'<div class="card flt" id="f{f["n"]}"><h3><span class="num">{f["n"]}</span>{html.escape(f["title"])}'
                 + (f'<span class="tg">{html.escape(f["tag"])}</span>' if f["tag"] else "")
                 + f'</h3><p class="ld">{html.escape(f["lead"])}</p><ul>{items}</ul>{extra}'
                 f'<p class="use">在本项目里：{f["use"]}</p></div>')
    prio = "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td>{html.escape(c)}</td></tr>" for a, b, c in PRIORITY)
    volt = "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td>{html.escape(c)}</td></tr>" for a, b, c in VOL_TABLE)

    vrows = ""
    if top is not None and len(top):
        for i, r in enumerate(top.to_dict("records"), 1):
            adv, prev = r.get("avg_vol"), r.get("vol_today")
            url = html.escape(str(r.get("tv_url") or ""))
            vrows += (f'<tr><td class="rank">{i}</td><td class="name"><a href="{url}" target="_blank" rel="noopener">'
                      f'{html.escape(str(r.get("name") or r["symbol"]))}</a><span class="tk">{r["symbol"]}</span></td>'
                      f'<td data-l="20 日均量">{_vol(adv)}</td><td data-l="30% 门槛"><b>{_vol(adv * 0.3 if adv else None)}</b></td>'
                      f'<td data-l="50% 门槛">{_vol(adv * 0.5 if adv else None)}</td><td data-l="前一日全天量">{_vol(prev)}'
                      f'<span class="sub">{(prev / adv if adv and prev else 0):.1f}× 均量</span></td>'
                      f'<td class="act"><button type="button" class="view" data-fill="{int(adv or 0)}|{int(prev or 0)}|{r["symbol"]}">填入计算器</button></td></tr>')
    try:
        from webpage import NYSE_EARLY_CLOSE
        half = str(data_date) in NYSE_EARLY_CLOSE
    except Exception:  # noqa: BLE001
        half = False
    half_note = (f'<div class="mk mid" style="margin:0 0 10px"><b>⚠ {html.escape(str(data_date))} 是半日市</b>　'
                 f'那天 13:00（纽约时间）就收盘，“前一日全天量”只有平时的一半左右，开盘很容易就超过它，这一列这次不宜当基准，'
                 f'以 20 日均量的 30%–50% 为准。</div>') if half else ""
    half_th = "（半日市）" if half else ""
    vtable = (half_note + f'<div class="card tbl"><table><thead><tr><th>#</th><th>名称 / 代码</th><th>20 日均量</th>'
              f'<th>开盘 15–30 分钟<br>需达到（30%）</th><th>更强（50%）</th><th>前一日全天量{half_th}</th><th></th></tr></thead>'
              f'<tbody>{vrows}</tbody></table></div>') if vrows else ""

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>提高 Kullamägi 方法的成功率</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div>
    <h1>提高 Kullamägi 方法的成功率</h1>
    <p>过滤噪音、聚焦主线、顺大势逆小势 · 生成于 {generated}</p>
  </div>
  <div><a class="btn" href="latest.html">← 回到今日动量股</a></div>
</header>

<div class="card core">
  <p>核心思路是<b>“过滤噪音、聚焦主线、顺大势逆小势”</b>，通过牺牲部分出手频率，将原本 25%～35% 的基础胜率稳步提升至 40%～45% 左右。</p>
  <div class="warn">需要注意的是，在动量突破体系中，过度追求“高胜率”（例如强求 60% 以上）往往意味着过早止盈或把止损放得太宽，反而会破坏系统的正期望值；因此，所有提升胜算率的手段都必须在<b>不牺牲盈亏比</b>的前提下进行。</div>
  <p>结合 Kullamägi 本人及其师承体系（如 Mark Minervini、William O'Neil、Pradeep Bonde）的实战经验，以下是提升该体系胜算率最有效的六个过滤机制：</p>
</div>

{flts}

<h2 class="sec">总结：提高胜算率的优先级清单</h2>
<div class="card tbl"><table class="pt"><thead><tr><th>优化层级</th><th>具体动作</th><th>对系统的实际改善</th></tr></thead><tbody>{prio}</tbody></table></div>

<h2 class="sec" id="vol">开盘成交量基准：和“日均成交量”比什么</h2>
<p class="sec-note">通常指的是过去 20 日或 50 日的平均日成交量（Average Daily Volume, ADV），但在实盘操作中，交易员也会同时对比“前一日成交量”以及“盘中同一时间段的相对成交量（RVOL）”。
之所以一般不使用单纯的“前一日成交量”作为唯一基准，是因为突破前的几天股票往往处于极度缩量整理（地量状态），前一日成交量可能异常偏低；用过去 20～50 个交易日的平均日成交量，才能真实衡量机构资金是否大举进场。</p>
<div class="vol-dim">
  <div class="card"><h3>1. 主流标准：过去 20 日或 50 日平均日成交量（ADV）</h3>
    <p>在 Kullamägi 及主流美股动量交易软件（如 TC2000、TradingView）中，“日均成交量”默认采用 20 日均量（20-day SMA of Volume）或 50 日均量（50-day SMA of Volume）：</p>
    <ul><li><b>判断标准</b>：美股全天常规交易时间为 390 分钟（6.5 小时）。正常情况下，开盘前 30 分钟的成交量大约占全天平均成交量的 15%～20%。</li>
    <li><b>有效突破信号</b>：如果在开盘前 15～30 分钟内，累计成交量就已经达到过去 20/50 日平均日成交量的 30%～50% 以上（甚至更高），说明当天的开盘买盘强度是平时正常水平的 2 到 3 倍，这是机构资金集中扫货的强力信号。</li></ul></div>
  <div class="card"><h3>2. 辅助参考：与“前一日成交量”的对比</h3>
    <p>虽然主基准是 20/50 日均量，但“前一日成交量”在 VCP（波动率收缩）突破中也有很强的参考意义：</p>
    <ul><li><b>前一日特征</b>：完美突破的前一天（或前几天），成交量通常会萎缩至近期极低水平（即“地量”或 Pocket Pivot 口袋支点前的缩量）。</li>
    <li><b>对比用法</b>：如果前一日处于极度缩量状态，突破当天的开盘前 15～30 分钟成交量往往会直接超过“前一日全天成交量”。这一现象被称为“开盘即覆盖前日全天量”，同样是判断真突破的高胜率信号。</li></ul></div>
  <div class="card"><h3>3. 更精确的进阶指标：分时相对成交量（Intraday RVOL）</h3>
    <p>很多专业交易员在盘中会直接看相对成交量（Relative Volume, RVOL）：</p>
    <ul><li><b>计算逻辑</b>：将今天开盘至今（比如前 30 分钟）的成交量，直接除以过去 20 个交易日同一时间段（前 30 分钟）的平均成交量。</li>
    <li><b>判断门槛</b>：普通图形突破（Breakout）要求开盘前 30 分钟的 RVOL ≥ 1.5～2.0（即达到平时同一时段成交量的 1.5 到 2 倍以上）；财报缺口突破（Episodic Pivot, EP）要求更加严苛，开盘前 15～30 分钟的 RVOL 通常要达到 ≥ 3.0～5.0 以上，甚至开盘半小时就完成平时一整天的成交量（即达到 20 日均量的 100%）。</li></ul></div>
</div>
<h2 class="sec" style="font-size:16px">总结对照表</h2>
<div class="card tbl"><table class="pt"><thead><tr><th>对比基准</th><th>适用场景</th><th>有效突破的量化门槛</th></tr></thead><tbody>{volt}</tbody></table></div>

<h2 class="sec">今日 10 只：明天开盘需要的成交量</h2>
<p class="sec-note">按上面的主流标准算好：开盘 15–30 分钟（荷兰时间约 15:30–16:00，夏令时错开的几周是 14:30–15:00）累计成交量达到“30% 门槛”算合格，达到 50% 更强；超过“前一日全天量”是另一个强信号。数据截至美股 {html.escape(str(data_date))} 收盘。</p>
{vtable}

<div class="card calc" id="calc"><h3 style="margin:0 0 10px;font-size:15px">开盘量能计算器 <span id="c-sym" class="mut"></span>
  <span class="seg"><button type="button" data-m="bo" aria-pressed="true">普通突破</button><button type="button" data-m="ep" aria-pressed="false">EP 缺口</button></span></h3>
  <div class="row">
    <div><label for="c-now">开盘至今成交量（必填）</label><input id="c-now" inputmode="numeric" placeholder="例如 450000"></div>
    <div><label for="c-adv">20 日平均日成交量</label><input id="c-adv" inputmode="numeric"></div>
    <div><label for="c-prev">前一日全天成交量</label><input id="c-prev" inputmode="numeric"></div>
    <div><label for="c-same">过去 20 日同时段均量（可选）</label><input id="c-same" inputmode="numeric"></div>
  </div>
  <div class="out" id="c-out"></div>
  <p class="note">点上面表格里的“填入计算器”会自动带入 20 日均量和前一日成交量，开盘后只要填 TradingView 上看到的累计成交量。同时段均量（RVOL 的分母）在 TradingView 的 “Relative Volume at Time” 指标里能看到。</p>
</div>

<footer>仅供学习，不构成投资建议。文中的胜率和比例是经验数字，不是保证。</footer>
</main>
{JS}
</body>
</html>"""
