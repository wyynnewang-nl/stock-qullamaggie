#!/bin/bash
# 每日定时任务入口：跑扫描、写日志、弹 macOS 通知
# 扫描要跑将近 1 小时：用 caffeinate 防止中途空闲睡眠（合上盖子用电池时仍会睡，这个挡不住）
if [ -z "$QM_AWAKE" ]; then
  QM_AWAKE=1 exec /usr/bin/caffeinate -i /bin/bash "$0" "$@"
fi
cd "$(dirname "$0")" || exit 1
mkdir -p logs
LOG="logs/$(date +%Y-%m-%d).log"
# 电脑刚从睡眠醒来时可能还没联网：每次扫描前最多等 10 分钟
wait_net() {
  for _ in $(seq 1 40); do
    /usr/bin/curl -s -m 5 -o /dev/null https://query1.finance.yahoo.com && return 0
    sleep 15
  done
  return 1
}
# 跑到一半断网会失败：最多试 3 次，间隔 10 分钟（前几次的日志留在 .log.1st / .log.2nd）
run_scan() { wait_net; .venv/bin/python screener.py >"$LOG" 2>&1; }
if run_scan || { cp "$LOG" "$LOG.1st"; sleep 600; run_scan; } || { cp "$LOG" "$LOG.2nd"; sleep 600; run_scan; }; then
  osascript -e 'display notification "今日 10 只候选已更新，打开 reports/latest.html" with title "Qullamaggie 扫描"'
  # 大盘深跌预警：跌破 200 日线或回撤 ≥15% 时，另弹一条带提示音的通知
  if [ -s reports/alert.txt ]; then
    MSG=$(sed 's/["\\]//g' reports/alert.txt)
    osascript -e "display notification \"$MSG\" with title \"⚠ 大盘深跌预警\" sound name \"Basso\""
  fi
else
  osascript -e 'display notification "扫描失败，看 logs 目录" with title "Qullamaggie 扫描"'
fi

# 林奇基本面选股：基本面一季度才变，每周六跑一次（还没生成过也跑）
if [ "$(date +%u)" = "6" ] || [ ! -f reports/lynch.html ]; then
  .venv/bin/python lynch.py >>"$LOG" 2>&1 || osascript -e 'display notification "林奇基本面更新失败，看 logs 目录" with title "Qullamaggie 扫描"'
else
  # 其他日子只刷新林奇晴雨表和铁律（大盘每天在变，名单一周一换）
  .venv/bin/python lynch.py --page-only >>"$LOG" 2>&1
fi
