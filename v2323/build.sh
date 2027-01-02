#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX="$(realpath "${1:?Ibex}")"; FR="$(realpath "${2:?FreeRTOS}")"; MP="$(realpath "${3:?MicroPython}")"
cd "$ROOT"
bash v2321/build_firmware.sh "$IBEX" "$FR" "$MP"
B="$ROOT/build/v2323"
mkdir -p "$B/bundle"
riscv64-unknown-elf-readelf -lW build/firmware232/firmware.elf | tee "$B/bundle/segments.txt"
python v2321/check_elf.py build/firmware232/firmware.elf
fusesoc --cores-root="$IBEX" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$B/elab" leosorge:neqxt:soc_v2321:0.1 2>&1 | tee "$B/bundle/build.log"
exe="$(find "$B/elab" -type f -name Vneqxt_soc_v225b -perm -u+x -print -quit)"
test -n "$exe"
cp "$exe" "$B/bundle/simulator"
cp build/firmware232/{firmware.bin,firmware.elf,elf_permissions.json,size.txt,compile.log} "$B/bundle/"
python v2323/audit_slot.py "$B/bundle"
(cd "$B/bundle"; sha256sum simulator firmware.bin firmware.elf elf_permissions.json slot.json > SHA256SUMS)
