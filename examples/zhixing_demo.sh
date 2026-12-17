#!/usr/bin/env bash
# Zhixing Dashboard 演示。
# 运行：cd zhixing-dashboard && bash examples/zhixing_demo.sh
set -euo pipefail
echo "== 启动驾驶舱（回环） =="
python3 live_server.py >/tmp/zhixing-server.log 2>&1 &
pid=$!
trap 'kill $pid 2>/dev/null || true' EXIT
sleep 2
echo "== 首页 =="
curl --noproxy '*' -s -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8000/ || true
echo "== 健康 =="
curl --noproxy '*' -s -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8000/health || true
kill $pid 2>/dev/null || true
trap - EXIT
