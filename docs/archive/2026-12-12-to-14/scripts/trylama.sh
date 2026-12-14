#!/usr/bin/env bash
# usage: trylama.sh NAME extra-args...   starts llama-server, waits, quick bench, stops.
NAME=$1; shift
R=<LOCALLM_HOME>
M="<LOCALLM_HOME>\\models\\gguf-iq4xs\\UD-IQ4_XS\\Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
export PATH="$R/runtime/cuda13:$PATH"
LOG="$PWD/llama-$NAME.log"
"$R/runtime/llamacpp/llama-server.exe" -m "$M" --host 127.0.0.1 --port 8090 -fa on -ctk q8_0 -ctv q8_0 --alias qwen4 "$@" > "$LOG" 2>&1 &
PID=$!
until curl -s -m 2 http://127.0.0.1:8090/health | grep -q '"ok"' || ! kill -0 $PID 2>/dev/null; do sleep 3; done
echo "== $NAME: $*"
grep -E "fit|n_cpu_moe|offloaded|CUDA0 model buffer|CPU_Mapped model buffer|CUDA_Host" "$LOG" | tail -8
nvidia-smi --query-gpu=memory.used --format=csv,noheader
timeout 400 python -I <repo>/scripts/bench.py --runs 1 --max-tokens 256 --workloads prose,code,struct 2>&1 | tail -4
taskkill //F //PID $PID >/dev/null 2>&1; powershell -NoProfile -c "Get-Process llama-server -EA SilentlyContinue | Stop-Process -Force"
