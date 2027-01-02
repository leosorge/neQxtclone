#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX="$(realpath "${1:?Ibex}")"
FR="$(realpath "${2:?FreeRTOS}")"
MP="$(realpath "${3:?MicroPython}")"
cd "$ROOT"
mkdir -p build/v230/regression
iverilog -g2012 -s timer_test -o build/v230/regression/timer.vvp v281/timer.sv v230/timer_shared.sv v230/timer_test.sv
vvp build/v230/regression/timer.vvp | tee build/v230/regression/timer-test.log
bash v230/build_firmware.sh "$IBEX" "$FR" "$MP"
B="$ROOT/build/v230/regression"
fusesoc --cores-root="$IBEX" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$B/elab" leosorge:neqxt:soc_v230_shared_timer:0.1 2>&1 | tee "$B/build.log"
exe="$(find "$B/elab" -type f -name Vneqxt_soc_v225b -perm -u+x -print -quit)"
test -n "$exe"
cd "$ROOT/build/firmware228"
"$exe" 2>&1 | tee "$B/sim.log"
