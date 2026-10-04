#!/usr/bin/env bash
# liveness-watchdog.sh — 织星驾驶舱 (:43191) 活性看门狗 (分级恢复版, BET-Y2Q4-T10-226)
#
# 背景 (2026-09-24 事故): launchd KeepAlive 只覆盖「进程死掉」,
# 不覆盖「进程活着但端口没监听 / 僵死」的情况。本脚本做端口级活性探测。
#
# 分级恢复 (2026-10-04, T10-226): 最常见故障模式是投影租约过期 (republisher 缺席/
# 调度错过), 此时重启 dashboard 服务对 stale projection 完全无效 (读端仍 503),
# 反而制造无谓抖动。恢复链改为:
#   tier1: kickstart republisher → 90s 内每 10s 重探 → 恢复记 recovered_via=republisher
#   tier2: 仍失败 → kickstart -k dashboard 服务 → 5s 后重探 → recovered_via=dashboard
#   tier3: 仍失败 → 系统通知人工介入
# republisher label 缺席时跳过 tier1 直接 tier2。
#
# launchd: com.omostation.zhixing-dashboard-watchdog, StartInterval=120

set -uo pipefail

PORT="${ZHIXING_WATCHDOG_PORT:-43191}"
URL="http://127.0.0.1:${PORT}/"
LABEL="com.omostation.zhixing-dashboard"
REPUBLISHER_LABEL="com.omostation.zhixing-projection-republisher"
STATE="${ZHIXING_WATCHDOG_STATE:-/tmp/zhixing-watchdog.state}"
LOG="${ZHIXING_WATCHDOG_LOG:-/Users/xiamingxing/Workspace/runtime/dashboard/watchdog.log}"
DRY_RUN="${ZHIXING_WATCHDOG_DRY_RUN:-0}"
UID_N=$(id -u)

mkdir -p "$(dirname "$LOG")"

log() { echo "$(date '+%F %T') $*" >> "$LOG"; }

notify() {
  osascript -e "display notification \"$1\" with title \"zhixing watchdog\"" 2>/dev/null || true
}

probe_ok() { curl -s -o /dev/null --max-time 5 "$URL"; }

fail_count=0
[ -f "$STATE" ] && fail_count=$(cat "$STATE" 2>/dev/null || echo 0)

if probe_ok; then
  [ "$fail_count" != "0" ] && echo 0 > "$STATE"
  exit 0
fi

fail_count=$((fail_count + 1))
echo "$fail_count" > "$STATE"
log "WARN probe failed ($fail_count/2)"

if [ "$fail_count" -ge 2 ]; then
  # ---- tier1: 投影续期 (最常见故障的根因修复) ----
  if launchctl list "$REPUBLISHER_LABEL" >/dev/null 2>&1; then
    log "ACTION tier1 kickstart $REPUBLISHER_LABEL"
    if [ "$DRY_RUN" = "1" ]; then
      log "DRY_RUN skip republisher kickstart"
    else
      launchctl kickstart "gui/${UID_N}/${REPUBLISHER_LABEL}" >> "$LOG" 2>&1
    fi
    i=0
    while [ "$i" -lt 9 ]; do
      sleep 10
      i=$((i + 1))
      if probe_ok; then
        log "RECOVERED via=republisher after ~$((i * 10))s"
        echo 0 > "$STATE"
        notify "织星驾驶舱已自动恢复 (投影续期, :${PORT})"
        exit 0
      fi
    done
    log "WARN tier1 republisher did not recover within 90s, escalating"
  else
    log "WARN republisher label absent, skip tier1"
  fi

  # ---- tier2: dashboard 服务重启 (原动作) ----
  log "ACTION tier2 kickstart -k $LABEL"
  if [ "$DRY_RUN" = "1" ]; then
    log "DRY_RUN skip kickstart"
    exit 0
  fi
  launchctl kickstart -k "gui/${UID_N}/${LABEL}" >> "$LOG" 2>&1
  sleep 5
  if probe_ok; then
    log "RECOVERED via=dashboard after restart"
    echo 0 > "$STATE"
    notify "织星驾驶舱已自动恢复 (:${PORT})"
  else
    log "ERROR still down after tier2 — 需要人工介入"
    notify "织星驾驶舱自动恢复失败, 请检查 (:${PORT})"
  fi
fi
