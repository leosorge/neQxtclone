#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
name="${1:?fixture}"; B="$ROOT/build/v236"; mkdir -p "$B"; bundle="$ROOT/build/v235/bundle"
case "$name" in ghz3_z|ghz3_x|ghz6_z|ghz6_x|ghz12_z|ghz12_x|ghz12_yyx|ghz12_minus_x|overflow);;*) exit 2;;esac
(cd "$bundle"; sha256sum -c SHA256SUMS)
chmod +x "$bundle/simulator"
out="$B/$name"
mkdir -p "$out"
python v232/load_program.py "v236/examples/$name.py" --firmware "$bundle/firmware.bin" --out "$out"
(cd "$out"; "$bundle/simulator" 240000000) 2>&1 | tee "$out/sim.log"
python v236/verify.py "$out" "$name"
python v2323/verify.py "$out" "$bundle" "$name"
