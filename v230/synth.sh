#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX="$(realpath "${1:?Ibex}")"
FR="$(realpath "${2:?FreeRTOS}")"
MP="$(realpath "${3:?MicroPython}")"
VAR="${4:?variant}"
case "$VAR" in baseline|fpga_regfile|shared_timer);;*) exit 2;;esac
cd "$ROOT"
bash v230/build_firmware.sh "$IBEX" "$FR" "$MP"
B="$ROOT/build/v230/$VAR"
CORE="leosorge:neqxt:soc_v230_$VAR:0.1"
fusesoc --cores-root="$IBEX" --cores-root="$ROOT" run --target=sim --setup --build-root="$B/elab" "$CORE"
python3 v230/export.py "$VAR"
cd "$B"
yosys -V
yosys -Q -l synthesis.log -s synth.ys
python3 "$ROOT/v230/report.py"
