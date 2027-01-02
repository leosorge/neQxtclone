#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
name="${1:?fixture}"; B="$ROOT/build/v235"; mkdir -p "$B"; bundle="$ROOT/build/v235/bundle"
case "$name" in batch0|batch1|batch2|batch3|batch4|batch5|cross_zz|cross_xy|cross_yx|bad_pairs|all12|bell|qasm|repeated_readout);;*) exit 2;;esac
(cd "$bundle"; sha256sum -c SHA256SUMS)
chmod +x "$bundle/simulator"
out="$B/$name"
mkdir -p "$out"
python v232/load_program.py "v235/examples/$name.py" --firmware "$bundle/firmware.bin" --out "$out"
(cd "$out"; "$bundle/simulator" 240000000) 2>&1 | tee "$out/sim.log"
python v235/verify.py "$out" "$name"
python v2323/verify.py "$out" "$bundle" "$name"
