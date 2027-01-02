#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX_PATH="$(realpath "${1:?pass pinned Ibex source directory}")"
cd "$ROOT"
python3 v210/generate.py
python3 v225b/prepare.py
mkdir -p build/ibex225b build/firmware225b
riscv64-unknown-elf-as -march=rv32imc_zicsr -mabi=ilp32 -o build/firmware225b/smoke.o v225b/smoke.S
riscv64-unknown-elf-ld -m elf32lriscv -Ttext=0x100080 --no-relax -o build/firmware225b/smoke.elf build/firmware225b/smoke.o
riscv64-unknown-elf-objcopy -O binary -j .text build/firmware225b/smoke.elf build/firmware225b/smoke.bin
riscv64-unknown-elf-objdump -d build/firmware225b/smoke.elf > build/firmware225b/smoke.dis
head -45 build/firmware225b/smoke.dis
python3 - <<'PY'
from pathlib import Path
p=Path("build/firmware225b")
b=bytes(0x80)+(p/"smoke.bin").read_bytes()
assert len(b)<=262144
b=b.ljust(262144,b'\0')
(p/"firmware.hex").write_text("".join(f"{int.from_bytes(b[i:i+4],'little'):08x}\n" for i in range(0,len(b),4)))
PY
fusesoc --cores-root="$IBEX_PATH" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$ROOT/build/ibex225b" leosorge:neqxt:soc_v225b:0.1 2>&1 | tee build/ibex225b-build.log
exe="$(find "$ROOT/build/ibex225b" -type f -name Vneqxt_soc_v225b -perm -u+x -print -quit)"
test -n "$exe"
cd "$ROOT/build/firmware225b"
"$exe" 2>&1 | tee "$ROOT/build/ibex225b-sim.log"
