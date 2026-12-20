#!/usr/bin/env bash
# One engine configuration → one leaderboard row per language (22 tasks, en/it/pt, 3 runs).
# Usage: examples/compare.sh NAME PORT [extra saysdone run args]
# The server must already be running on 127.0.0.1:PORT (any OpenAI-compatible server with tool calling).
set -euo pipefail
cd "$(dirname "$0")/.."
NAME=$1; PORT=$2; shift 2
python3 -m saysdone run --endpoint "http://127.0.0.1:$PORT/v1" --model local --config "$NAME" --runs 3 --lang en,it,pt --out results "$@"
python3 -m saysdone report
