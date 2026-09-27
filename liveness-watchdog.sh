#!/usr/bin/env bash
# liveness-watchdog.sh — 织星驾驶舱 (:43191) 活性看门狗
#
# 背景 (2026-09-24 事故): launchd KeepAlive 只覆盖「进程死掉」,
# 不覆盖「进程活着但端口没监听 / 僵死」的情况。本脚本做端口级活性探测。
#
# 逻辑: curl 5s 探测 → 连续 2 次失败才 kickstart -k 强制重启 (避免抖动误杀),
#       成功则清零计数。所有动作写日志, 可用 osascript 弹系统通知。
#
# launchd: com.omostation.zhixing-dashboard-watchdog, StartInterval=120

set -uo pipefail

PORT="${ZHIXING_WATCHDOG_PORT:-43191}"
URL="http://127.0.0.1:${PORT}/"
LABEL="com.omostation.zhixing-dashboard"
STATE="${ZHIXING_WATCHDOG_STATE:-/tmp/zhixing-watchdog.state}"
LOG="${ZHIXING_WATCHDOG_LOG:-/Users/xiamingxing/Workspace/runtime/dashboard/watchdog.log}"
DRY_RUN="${ZHIXING_WATCHDOG_DRY_RUN:-0}"
UID_N=$(id -u)

mkdir -p "$(dirname "$LOG")"

fail_count=0
[ -f "$STATE" ] && fail_count=$(cat "$STATE" 2>/dev/null || echo 0)

if curl -s -o /dev/null --max-time 5 "$URL"; then
  [ "$fail_count" != "0" ] && echo 0 > "$STATE"
  exit 0
fi

fail_count=$((fail_count + 1))
echo "$fail_count" > "$STATE"
echo "$(date '+%F %T') WARN probe failed ($fail_count/2)" >> "$LOG"

if [ "$fail_count" -ge 2 ]; then
  echo "$(date '+%F %T') ACTION kickstart -k $LABEL" >> "$LOG"
  if [ "$DRY_RUN" = "1" ]; then
    echo "$(date '+%F %T') DRY_RUN skip kickstart" >> "$LOG"
    exit 0
  fi
  launchctl kickstart -k "gui/${UID_N}/${LABEL}" >> "$LOG" 2>&1
  sleep 5
  if curl -s -o /dev/null --max-time 5 "$URL"; then
    echo "$(date '+%F %T') RECOVERED after kickstart" >> "$LOG"
    echo 0 > "$STATE"
    osascript -e "display notification \"织星驾驶舱已自动恢复 (:${PORT})\" with title \"zhixing watchdog\"" 2>/dev/null || true
  else
    echo "$(date '+%F %T') ERROR still down after kickstart — 需要人工介入" >> "$LOG"
    osascript -e "display notification \"织星驾驶舱自动恢复失败, 请检查 (:${PORT})\" with title \"zhixing watchdog\"" 2>/dev/null || true
  fi
fi
