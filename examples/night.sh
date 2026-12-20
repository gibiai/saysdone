#!/usr/bin/env bash
# The four setups of the first leaderboard, one after the other, with Gufo in podman on 127.0.0.1:8100.
# Needs: QWEN_DIR and FLASH_DIR (model folders). Usage: examples/night.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PORT=8100
NAME=prova-8100
IMAGE=${SAYSDONE_IMAGE:-docker.io/library/python:3.12-alpine}
HW="AMD Ryzen AI Max+ 395 (Radeon 8060S), 128 GB unified memory"
GPU=(--userns=keep-id:uid=1000,gid=1000 --device /dev/kfd --device /dev/dri --group-add keep-groups
     --ulimit memlock=-1:-1 --security-opt label=disable)

[ -n "${QWEN_DIR:-}" ] && [ -n "${FLASH_DIR:-}" ] || { echo "set QWEN_DIR and FLASH_DIR"; exit 1; }

serve() { # gufo-version model-dir model-file speculative-args...
  local version=$1 dir=$2 file=$3
  shift 3
  podman rm -f "$NAME" >/dev/null 2>&1 || true
  podman run -d --name "$NAME" "${GPU[@]}" -p "127.0.0.1:$PORT:8080" -v "$dir:/models:ro" \
    "ghcr.io/gufo-org/toolboxes/gufo-runtime:$version" gufo serve --host 0.0.0.0 --port 8080 llm \
    --model "/models/UD-Q4_K_XL/$file" "$@" --sessions 3 --context 131072 --served-model-name local >/dev/null
  for _ in $(seq 1 240); do
    curl -s -m 3 "http://127.0.0.1:$PORT/v1/models" | grep -q '"id"' && return 0
    podman ps --format '{{.Names}}' | grep -qx "$NAME" || { podman logs --tail 20 "$NAME"; return 1; }
    sleep 3
  done
  echo "server not ready"
  return 1
}

qwen() { # gufo-version speculative-args...
  local version=$1
  shift
  serve "$version" "$QWEN_DIR" Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf "$@"
}

bench() { # config engine model speculative [extra bench.py args]
  local config=$1 meta
  SAMPLING=$(podman logs "$NAME" 2>&1 | grep -o 'event=defaults.*' | head -1 | sed 's/^event=defaults //')
  meta="{\"engine\": \"$2\", \"model_name\": \"$3\", \"quant\": \"UD-Q4_K_XL\", \"speculative\": \"$4\", \"hardware\": \"$HW\", \"server_sampling\": \"$SAMPLING\"}"
  shift 4
  python3 bench.py run --url "http://127.0.0.1:$PORT/v1" --model local --config "$config" --meta "$meta" \
    --image "$IMAGE" "$@"
}

trap 'podman rm -f "$NAME" >/dev/null 2>&1 || true' EXIT

qwen 0.40.0 --speculative mtp
bench qwen4-q4-mtp-gufo040 "Gufo 0.40.0" Qwen4-35B-A3B MTP
bench qwen4-q4-mtp-gufo040-temp0.6 "Gufo 0.40.0" Qwen4-35B-A3B MTP --temperature 0.6

qwen 0.41.0 --speculative dflash2 --dflash-model /models/DFlash2/Qwen4-35B-A3B-DFlash2-Q4_K_M.gguf
bench qwen4-q4-dflash2-gufo041 "Gufo 0.41.0" Qwen4-35B-A3B DFlash2

serve 0.40.0 "$FLASH_DIR" Qwen3.8-Flash-Next-UD-Q4_K_XL-00001-of-00004.gguf \
  --speculative dflash2 --dflash-model /models/DFlash2/Qwen3.8-Flash-Next-DFlash2-Q4_K_M.gguf
bench flashnext-q4-dflash2-gufo040 "Gufo 0.40.0" Qwen3.8-Flash-Next DFlash2

python3 bench.py report
