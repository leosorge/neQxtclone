#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX="$(realpath "${1:?Ibex}")"; FR="$(realpath "${2:?FreeRTOS}")"; MP="$(realpath "${3:?MicroPython}")"
cd "$ROOT"
bash v2321/build_firmware.sh "$IBEX" "$FR" "$MP"
riscv64-unknown-elf-readelf -lW build/firmware232/firmware.elf | tee build/firmware232/segments.txt
python v2321/check_elf.py build/firmware232/firmware.elf
B="$ROOT/build/v2321"
fusesoc --cores-root="$IBEX" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$B/elab" leosorge:neqxt:soc_v2321:0.1 2>&1 | tee "$B/build.log"
exe="$(find "$B/elab" -type f -name Vneqxt_soc_v225b -perm -u+x -print -quit)"
test -n "$exe"
python v232/load_program.py v232/examples/bell.py --out "$B/bell"
(cd "$B/bell"; "$exe" 240000000) 2>&1 | tee "$B/bell/sim.log"
python v232/verify.py "$B/bell" bell
python v2321/verify_pmp.py "$B/bell"
