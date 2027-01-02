#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
name="${1:?fixture}"; B="$ROOT/build/v234"; mkdir -p "$B"; bundle="$ROOT/build/v233/bundle"
case "$name" in bell_zz|bell_xx|bell_yy|ms_zz|ms_xy|ms_yx|ms_negative_xy|product_xx);;*) exit 2;;esac
(cd "$bundle"; sha256sum -c SHA256SUMS)
chmod +x "$bundle/simulator"
out="$B/$name"
mkdir -p "$out"
python v232/load_program.py "v234/examples/$name.py" --firmware "$bundle/firmware.bin" --out "$out"
(cd "$out"; "$bundle/simulator" 240000000) 2>&1 | tee "$out/sim.log"
python v234/verify.py "$out" "$name"
python v2323/verify.py "$out" "$bundle" "$name"
