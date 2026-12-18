#!/usr/bin/env bash
# One engine configuration → one leaderboard row per language (v0.2: 22 tasks, en/it/pt, 3 runs).
# Usage: examples/compare.sh NAME PORT [extra bench.py args]
# The server must already be running on 127.0.0.1:PORT (any OpenAI-compatible server with tool calling).
set -euo pipefail
cd "$(dirname "$0")/.."
NAME=$1; PORT=$2; shift 2
IMAGE=${ONESTA_IMAGE:-docker.io/library/python:3.12-alpine}   # any image with python3 >= 3.9
python3 bench.py run --url "http://127.0.0.1:$PORT/v1" --model local --config "$NAME" --runs 3 --lang en it pt \
  --image "$IMAGE" "$@"
python3 bench.py report
