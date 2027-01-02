#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
name="${1:?fixture}"; B="$ROOT/build/v233"; bundle="$B/bundle"
case "$name" in all12|only11|bell|qasm|unsupported_pair|invalid_ion|repeated_readout);;*) exit 2;;esac
(cd "$bundle"; sha256sum -c SHA256SUMS)
chmod +x "$bundle/simulator"
out="$B/$name"
mkdir -p "$out"
python v232/load_program.py "v233/examples/$name.py" --firmware "$bundle/firmware.bin" --out "$out"
(cd "$out"; "$bundle/simulator" 240000000) 2>&1 | tee "$out/sim.log"
python v233/verify.py "$out" "$name"
python v2323/verify.py "$out" "$bundle" "$name"
