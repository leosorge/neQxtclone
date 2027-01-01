#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX="$(realpath "${1:?Ibex}")"
FR="$(realpath "${2:?FreeRTOS}")"
MP="$(realpath "${3:?MicroPython}")"
cd "$ROOT"
# Rebuild the same firmware with the same pinned upstream dependencies.
bash v220/build_firmware.sh "$IBEX" "$FR" "$MP"
mkdir -p build/v220
fusesoc --cores-root="$IBEX" --cores-root="$ROOT" run --target=sim --setup --build-root="$ROOT/build/v220/elab" leosorge:neqxt:soc_v219:0.1
python3 v220/export.py
cd build/v220
yosys -V
yosys -Q -l synthesis.log -s synth.ys
python3 "$ROOT/v220/report.py"
