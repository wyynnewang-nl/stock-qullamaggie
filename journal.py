"""
个人交易统计：读 journal/trades.csv，每 20 笔已平仓交易算一次三个核心数字。

  胜率          = 赚钱笔数 ÷ 总笔数              25–40% 正常
  平均盈亏比    = 平均每笔赚的钱 ÷ 平均每笔亏的钱   必须 ≥ 2.5–3
  最大单笔亏损  = 亏得最多那一笔占当时本金的 %      不能超过 0.5% 红线

模拟盘和实盘分开算。没填“平仓日期 / 卖出均价”的算持仓中，不进统计。
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
TRADES = ROOT / "journal" / "trades.csv"
BATCH = 20
MAX_LOSS_LINE = 0.005      # 0.5% 红线
MAX_LOSS_TOL = 0.0055      # 超过 0.55% 才算违规；0.50–0.55% 多半是手续费 / 滑点，标黄提醒

COLS = {
    "序号": "no", "账户": "account", "代码": "symbol", "形态": "setup", "开仓日期": "date_in",
    "买入价": "entry", "止损价": "stop", "股数": "shares", "本金": "capital", "平仓日期": "date_out",
    "卖出均价": "exit", "手续费": "fees", "出场原因": "exit_reason", "复盘分类": "review", "备注": "notes",
}
TEMPLATE = (
    ",".join(COLS) + "\n"
    "# 每笔交易一行。以 # 开头的行不算。账户填“模拟”或“实盘”。分批卖出时“卖出均价”填加权平均价。\n"
    "# 本金 = 开仓时账户总资金（算“亏损占本金 %”用）。还没平仓就把 平仓日期 / 卖出均价 空着。\n"
    "# 复盘分类建议：按规则止损 / 形态没走好（手痒） / 标准形态遇大盘跳水 / 按规则卖 / 情绪提前卖\n"
    "# 例：1,模拟,ABCD,突破,2026-12-01,44.10,42.60,66,20000,2026-12-10,49.80,2,第4天卖一半+跌破10日线,按规则卖,开盘5分钟高点突破\n"
)


def ensure_file() -> None:
    if not TRADES.exists():
        TRADES.parent.mkdir(exist_ok=True)
        TRADES.write_text(TEMPLATE, encoding="utf-8")


def load() -> pd.DataFrame:
    ensure_file()
    df = pd.read_csv(TRADES, comment="#", skip_blank_lines=True, dtype=str)
    df = df.rename(columns=lambda c: COLS.get(c.strip(), c.strip()))
    for c in COLS.values():
        if c not in df:
            df[c] = np.nan
    df = df.dropna(subset=["symbol"]).copy()
    for c in ("entry", "stop", "shares", "capital", "exit", "fees"):
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")
    df["fees"] = df["fees"].fillna(0.0)
    for c in ("date_in", "date_out"):
        df[c] = pd.to_datetime(df[c], errors="coerce").dt.date
    df["account"] = df["account"].fillna("模拟").str.strip().replace({"": "模拟"})
    for c in ("setup", "exit_reason", "review", "notes"):
        df[c] = df[c].fillna("")
    df["closed"] = df["exit"].notna() & df["date_out"].notna()
    df["risk_amt"] = (df["entry"] - df["stop"]) * df["shares"]
    df["pnl"] = np.where(df["closed"], (df["exit"] - df["entry"]) * df["shares"] - df["fees"], np.nan)
    df["pct_cap"] = df["pnl"] / df["capital"]
    df["planned_risk_pct"] = df["risk_amt"] / df["capital"]
    df["r"] = df["pnl"] / df["risk_amt"]
    df["days"] = [np.busday_count(a, b) if pd.notna(a) and pd.notna(b) else np.nan
                  for a, b in zip(df["date_in"], df["date_out"])]
    df["date_out"] = [d if pd.notna(d) else None for d in df["date_out"]]
    df["date_in"] = [d if pd.notna(d) else None for d in df["date_in"]]
    return df.reset_index(drop=True)


def stats(t: pd.DataFrame) -> dict:
    n = len(t)
    wins, losses = t[t.pnl > 0], t[t.pnl < 0]
    avg_win = float(wins.pnl.mean()) if len(wins) else 0.0
    avg_loss = float(-losses.pnl.mean()) if len(losses) else 0.0
    worst = t.loc[t.pct_cap.idxmin()] if t.pct_cap.notna().any() else None
    viol = t[t.pct_cap < -MAX_LOSS_TOL]
    slight = t[(t.pct_cap < -MAX_LOSS_LINE) & (t.pct_cap >= -MAX_LOSS_TOL)]
    wr = len(wins) / n if n else 0.0
    payoff = avg_win / avg_loss if avg_loss else (np.inf if avg_win else np.nan)
    exp_r = float(t.r.mean()) if t.r.notna().any() else np.nan
    # 行为检查：处置效应（赚钱单拿得比亏钱单还短）、过度交易（每月笔数）
    hold_win = float(wins.days.mean()) if len(wins) and wins.days.notna().any() else np.nan
    hold_loss = float(losses.days.mean()) if len(losses) and losses.days.notna().any() else np.nan
    d0 = min((d for d in t.date_in if d), default=None)
    d1 = max((d for d in t.date_out if d), default=None)
    months = max(((d1 - d0).days / 30.44) if d0 and d1 else 0, 1.0)
    return dict(hold_win=hold_win, hold_loss=hold_loss, per_month=n / months,n=n, wins=len(wins), losses=len(losses), win_rate=wr, avg_win=avg_win, avg_loss=avg_loss,
                payoff=payoff, max_loss=float(worst.pct_cap) if worst is not None and worst.pct_cap < 0 else 0.0,
                max_loss_sym=worst.symbol if worst is not None and worst.pct_cap < 0 else "",
                max_loss_date=str(worst.date_out) if worst is not None and worst.pct_cap < 0 else "",
                violations=viol[["no", "symbol", "date_out", "pct_cap"]].to_dict("records"), slight=len(slight),
                exp_r=exp_r, total=float(t.pnl.sum()))


def level_wr(x: float) -> tuple[str, str]:
    if x > 0.40:
        return "很好（高于 40%）", "green"
    if x >= 0.25:
        return "正常（25–40%）", "green"
    if x >= 0.20:
        return "偏低", "yellow"
    return "太低，检查选股和大盘", "red"


def level_payoff(x: float) -> tuple[str, str]:
    if not np.isfinite(x):
        return ("还没有亏损单" if x == np.inf else "数据不足"), "green" if x == np.inf else ""
    if x >= 3:
        return "达标（≥ 3 倍）", "green"
    if x >= 2.5:
        return "刚及格（2.5–3 倍）", "yellow"
    return "不达标：没拿住大赢单，或止损太宽", "red"


def level_maxloss(x: float) -> tuple[str, str]:
    if x >= -MAX_LOSS_LINE:
        return "守住 0.5% 红线", "green"
    if x >= -MAX_LOSS_TOL:
        return "略超红线（多半是手续费 / 滑点）", "yellow"
    return "违规！明显超过 0.5% 红线", "red"


def summary() -> dict:
    """按账户：全部已平仓统计 + 每 20 笔一批 + 持仓中。"""
    df = load()
    out = {}
    for acc in sorted(df.account.unique(), key=lambda a: (a != "实盘", a)):
        d = df[df.account == acc]
        closed = d[d.closed].sort_values(["date_out", "date_in"]).reset_index(drop=True)
        batches = []
        for i in range(0, len(closed), BATCH):
            part = closed.iloc[i:i + BATCH]
            batches.append(dict(label=f"第 {i // BATCH + 1} 批（{i + 1}–{i + len(part)}）",
                                done=len(part) == BATCH, **stats(part)))
        out[acc] = dict(
            all=stats(closed) if len(closed) else None, batches=batches,
            recent=closed.iloc[::-1].head(30).to_dict("records"),
            open=d[~d.closed].to_dict("records"),
        )
    return out


def to_markdown(s: dict) -> list[str]:
    L = ["", "## 个人交易统计（每 20 笔算一次）", ""]
    if not any(v["all"] for v in s.values()) and not any(v["open"] for v in s.values()):
        return L + ["还没有交易记录。在 journal/trades.csv 里每笔一行。", ""]
    for acc, v in s.items():
        a = v["all"]
        if a:
            L.append(f"**{acc}**：已平仓 {a['n']} 笔 · 胜率 {a['win_rate'] * 100:.0f}% · "
                     f"盈亏比 {a['payoff']:.2f} · 最大单笔亏损 {a['max_loss'] * 100:.2f}%"
                     + (f" · ⚠ {len(a['violations'])} 笔超过 0.5% 红线" if a["violations"] else ""))
        if v["open"]:
            L.append(f"{acc}持仓中：" + "、".join(f"{o['symbol']}（{o['date_in']} 开仓）" for o in v["open"]))
        L.append("")
    return L
