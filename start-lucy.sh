#!/usr/bin/env bash
set -e

cd "$(dirname "$(realpath "$0")")"

echo "[LUCY] Initializing systems..."

if ! systemctl is-active --quiet ollama; then
    echo "[ERROR] Ollama is offline."
    exit 1
fi

echo "[OK] Neural engine available"

if ! pgrep -u "$(id -u)" -f '^.*/python -u scheduler.py$' >/dev/null; then
    nohup systemd-inhibit \
      --what=idle:sleep \
      --who="Lucy AI" \
      --why="Autonomous education and morning alarm" \
      .venv/bin/python -u scheduler.py \
      >> logs/scheduler-output.log 2>&1 &

    echo "[LUCY] Scheduler launch requested"
else
    echo "[OK] Scheduler already running"
fi

echo "[LUCY] Connecting prior exam results to lesson sources..."
.venv/bin/python -m learning.mastery --sync

echo "[LUCY] Educational database status:"
.venv/bin/python -m learning.statistics

echo "[LUCY] Starting terminal interface"

exec .venv/bin/python -u brain.py
