#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX="$(realpath "${1:?Ibex}")"; FR="$(realpath "${2:?FreeRTOS}")"; MP="$(realpath "${3:?MicroPython}")"
cd "$ROOT"
bash v2321/build_firmware.sh "$IBEX" "$FR" "$MP"
python v2321/check_elf.py build/firmware232/firmware.elf
for VAR in pmp_off pmp_on; do
  B="$ROOT/build/v2321_yosys/$VAR"
  mkdir -p "$B"
  if [[ "$VAR" == pmp_off ]]; then
    CORE=leosorge:neqxt:soc_v230_shared_timer:0.1
    cp build/v230/shared_timer/neqxt_soc_v225b.sv "$B/"
  else
    CORE=leosorge:neqxt:soc_v2321:0.1
    cp build/v2321/neqxt_soc_v225b.sv "$B/"
  fi
  fusesoc --cores-root="$IBEX" --cores-root="$ROOT" run --target=sim --setup --build-root="$B/elab" "$CORE"
  python3 v2321_yosys/export.py "$VAR"
  (cd "$B"; yosys -V; yosys -Q -l synthesis.log -s synth.ys; python3 "$ROOT/v2321_yosys/report.py")
done
python3 v2321_yosys/compare.py
