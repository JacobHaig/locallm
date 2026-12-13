#!/usr/bin/env bash
# Optional third stack: aktor-lab TensorFold FITQ, run inside WSL2 Ubuntu 24.04.
# Linux-only upstream (its install.sh refuses anything else). Not the default here: see docs/STACKS.md.
#
#   wsl -d Ubuntu-24.04 -- bash wsl/tensorfold.sh check            # preflight only
#   wsl -d Ubuntu-24.04 -- bash wsl/tensorfold.sh install [preset]  # rtx-16gb (default) | rtx-16gb-quality | ...
#   wsl -d Ubuntu-24.04 -- bash wsl/tensorfold.sh serve   [preset]  # http://127.0.0.1:8000/v1 (reachable from Windows)
#
# Everything lands in ~/locallm-tensorfold on WSL's own ext4 disk (never /mnt/c: 9P is far too slow for mmap).
set -euo pipefail

PIN_REPO=https://github.com/aktor-lab/Qwen4-TensorFold-FITQ
PIN_SHA=f7a066d5ba6bf398207c72b2c88a0de143f73134   # verified 2026-12-12
DIR="${TF_HOME:-$HOME/locallm-tensorfold}"
CMD="${1:-check}"
PRESET="${2:-rtx-16gb}"

fail() { echo "FAIL $*" >&2; exit 1; }
warn() { echo "warn $*" >&2; }

preflight() {
  command -v nvidia-smi >/dev/null || fail "nvidia-smi missing: the Windows NVIDIA driver exposes it at /usr/lib/wsl/lib"
  echo "GPU: $(nvidia-smi --query-gpu=name,memory.free --format=csv,noheader)"

  local mem_gib; mem_gib=$(awk '/MemTotal/ {printf "%d", $2/1048576}' /proc/meminfo)
  echo "WSL RAM: ${mem_gib} GiB"
  if [ "$mem_gib" -lt 24 ]; then
    fail "WSL has ${mem_gib} GiB; TensorFold's cold-expert offload refuses below 24 GiB and pins ~12.3 GiB (3.00 bpw) / ~14.5 GiB (4.00 bpw).
     Raise memory= in %UserProfile%\\.wslconfig to 26GB or more, then 'wsl --shutdown'. Or use preset rtx-16gb-no-offload (16K ctx, no drafter)."
  fi

  local nvcc=""
  for c in "${CUDA_HOME:-}/bin/nvcc" /usr/local/cuda/bin/nvcc /usr/local/cuda-13*/bin/nvcc; do [ -x "$c" ] && nvcc="$c" && break; done
  [ -n "$nvcc" ] || fail "CUDA 13 nvcc not found. Install NVIDIA's WSL-Ubuntu cuda-toolkit-13-x package (toolkit only, never a Linux driver:
     a libnvidia-compute-* package inside WSL crashes CUDA apps). https://developer.nvidia.com/cuda-downloads (Linux > x86_64 > WSL-Ubuntu)"
  "$nvcc" --version | grep -q "release 13" || fail "$nvcc is not CUDA 13"
  echo "nvcc: $nvcc"

  if dpkg -l 2>/dev/null | grep -q '^ii  libnvidia-compute'; then
    warn "libnvidia-compute-* is installed inside WSL; remove it (it shadows the Windows driver's libraries)"
  fi

  local free_gib; mkdir -p "$DIR"; free_gib=$(df -BG --output=avail "$DIR" | tail -1 | tr -dc 0-9)
  echo "Disk free for $DIR: ${free_gib} GiB (WSL's ext4.vhdx lives on the Windows drive: check that drive's real free space too)"
  [ "$free_gib" -ge 50 ] || warn "rtx-16gb needs ~46 GiB (engine 10 + pack 33.4 + drafter + margin); rtx-16gb-quality ~50 GiB"
}

checkout() {
  if [ ! -d "$DIR/recipes/.git" ]; then git clone "$PIN_REPO" "$DIR/recipes"; fi
  git -C "$DIR/recipes" fetch --quiet origin "$PIN_SHA"
  git -C "$DIR/recipes" checkout --quiet --detach "$PIN_SHA"
}

case "$CMD" in
  check)   preflight ;;
  install) preflight; checkout; cd "$DIR/recipes" && ./scripts/install.sh --preset "$PRESET" ;;
  serve)   checkout; cd "$DIR/recipes" && ./tools/start.sh --preset "$PRESET" --host 0.0.0.0 ;;
  verify)  cd "$DIR/recipes" && ./tools/verify.sh --preset "$PRESET" ;;
  *) fail "usage: tensorfold.sh check|install|serve|verify [preset]" ;;
esac
