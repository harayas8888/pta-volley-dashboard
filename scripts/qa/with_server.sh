#!/usr/bin/env bash
# 本番ビルドをプレビュー起動 → 指定コマンドを実行 → 停止  (使い方: bash scripts/qa/with_server.sh python3 scripts/qa/shots.py /tmp/shots)
cd "$(dirname "$0")/../.."
npx vite preview --port 4173 --host 127.0.0.1 >/tmp/preview.log 2>&1 &
PID=$!
for i in $(seq 1 30); do curl -s -o /dev/null http://127.0.0.1:4173/ && break; sleep 0.3; done
"$@"; RC=$?
kill $PID 2>/dev/null
exit $RC
