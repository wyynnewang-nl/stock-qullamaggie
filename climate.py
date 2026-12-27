"""
行情晴雨表：把大盘归到四种“气候”之一，并给出对应的操作指令。

判断用标普 500（^GSPC）和纳指 100（^NDX）的 10/20/50/200 日线 + QQQ/SPY 均线方向 + VIX。
优先级：暴雨崩盘 > 阴跌熊市 > 晴空大牛 > 阴雨震荡（其余情况都算震荡）。
"""
from __future__ import annotations

STAGES = [
    dict(id=1, icon="☀️", name="晴空大牛市", tag="进攻窗口", share=47.5, share_txt="约 45–50%",
         dur="6 个月–2 年以上", dur_note="单波段主升浪多为 2–6 个月",
         ma="指数稳站 20/50/200 日均线上方，且 10 日 > 20 日均线，向上发散", vix="平稳运行在 12–20 之间",
         samples="2013、2017、2020 下半年–2021、2023–2024",
         momentum="全速启动：积极用 Qullamaggie 规则做突破交易，单笔止损 0.5%",
         core="不追高，继续持有已有的底仓"),
    dict(id=2, icon="🌧️", name="阴雨震荡 / 加息调整期", tag="高危绞肉机", share=32.5, share_txt="约 30–35%",
         dur="3 周–4 个月", dur_note="全年最常见、最磨人的状态",
         ma="指数跌破 10 日和 20 日均线，在 50 日均线附近宽幅上下剧烈震荡", vix="升高到 22–32 区间反复跳动",
         samples="2015–2016 年初、2018 年 Q1、2025 年春季",
         momentum="100% 空仓，只用模拟盘回放练手",
         core="继续持币等待，不急于半山腰接飞刀"),
    dict(id=3, icon="⛈️", name="暴雨恐慌崩盘期", tag="黄金抄底区", share=6.5, share_txt="约 5–8%",
         dur="1–6 周", dur_note="来得极猛、去得极快",
         ma="指数大幅回调 15–25% 以上，跌破甚至远离 200 日均线", vix="向上扎出尖峰，冲破 35–40 以上",
         samples="1998 年 8 月、2011 年 8 月、2018 年 12 月、2020 年 3 月",
         momentum="继续空仓",
         core="防守资金分 3–4 批逢跌买入标普 500 或优质蓝筹；等 VIX 冲高回落、均线重新走多后再切回动量仓"),
    dict(id=4, icon="❄️", name="漫长阴跌熊市", tag="严冬休眠期", share=13.5, share_txt="约 12–15%",
         dur="6 个月–1.5 年", dur_note="平均每 6–8 年遇到一次",
         ma="10 < 20 < 50 < 200 日均线全面空头向下排列，反弹无力", vix="长期维持在 25–35 高位，阴跌不急跌",
         samples="2000–2002 互联网泡沫、2008 次贷危机、2022 加息熊市",
         momentum="零操作，彻底远离股市、享受生活",
         core="只在极端深跌时分批定投，其余时间把闲钱放在高息货币基金里吃利息"),
]


def classify(idx: dict, regime: dict, gauges: dict) -> dict | None:
    ix = {r["sym"]: r for r in idx.get("rows", [])}
    spx, ndx = ix.get("^GSPC"), ix.get("^NDX")
    if not spx or not ndx:
        return None
    et = {r["sym"]: r for r in regime.get("rows", [])}
    vix = (gauges.get("vix") or {}).get("value")
    pair = (spx, ndx)
    nm = {"^GSPC": "标普", "^NDX": "纳指"}

    def ck(ok: bool, text: str) -> dict:
        return dict(ok=bool(ok), text=text)

    worst = min(pair, key=lambda r: r["drawdown"])
    vix_txt = f"{vix:.1f}" if vix is not None else "—"

    # 晴空大牛
    c1 = [
        ck(all(r["vs20"] > 0 and r["vs50"] > 0 and r["vs200"] > 0 for r in pair), "标普、纳指都站在 20/50/200 日线上方"),
        ck(all(r["sma10"] > r["sma20"] for r in pair), "10 日线在 20 日线上方"),
        ck(all(et[s]["up10"] and et[s]["up20"] for s in ("QQQ", "SPY") if s in et), "QQQ、SPY 的 10/20 日线向上"),
        ck(vix is not None and vix <= 20, f"VIX ≤ 20（现 {vix_txt}）"),
    ]
    # 暴雨崩盘
    c3 = [
        ck(worst["drawdown"] <= -0.15, f"回调 ≥ 15%（{nm[worst['sym']]} {worst['drawdown'] * 100:.1f}%）"),
        ck(worst["below200"], f"{nm[worst['sym']]}跌破 200 日线（{worst['vs200'] * 100:+.1f}%）"),
        ck(vix is not None and vix >= 35, f"VIX ≥ 35（现 {vix_txt}）"),
    ]
    # 阴跌熊市
    c4 = [
        ck(all(r["sma10"] < r["sma20"] < r["sma50"] < r["sma200"] for r in pair), "10 < 20 < 50 < 200 日线空头排列"),
        ck(all(not r["up200"] for r in pair), "200 日线向下"),
    ]
    # 阴雨震荡（特征，不是硬条件）
    c2 = [
        ck(any(r["vs10"] < 0 and r["vs20"] < 0 for r in pair), "跌破 10 日和 20 日线"),
        ck(any(abs(r["vs50"]) <= 0.08 for r in pair),
           "在 50 日线附近（" + " / ".join(f"{nm[r['sym']]} {r['vs50'] * 100:+.1f}%" for r in pair) + "）"),
        ck(vix is not None and 22 <= vix <= 32, f"VIX 在 22–32（现 {vix_txt}）"),
    ]
    checks = {1: c1, 2: c2, 3: c3, 4: c4}
    if all(c["ok"] for c in c3):
        stage = 3
    elif all(c["ok"] for c in c4):
        stage = 4
    elif all(c["ok"] for c in c1):
        stage = 1
    else:
        stage = 2
    return dict(stage=stage, info=STAGES[stage - 1], checks=checks)


def to_markdown(cl: dict | None) -> list[str]:
    if not cl:
        return []
    s = cl["info"]
    why = "；".join(f"{'✓' if c['ok'] else '✗'} {c['text']}" for c in cl["checks"][cl["stage"]])
    return [f"**行情晴雨表：{s['icon']} {s['name']}（{s['tag']}）。** 动量仓：{s['momentum']}；稳健底仓：{s['core']}。",
            f"依据：{why}", ""]
