#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX_PATH="$(realpath "${1:?pass pinned Ibex source directory}")"
cd "$ROOT"
python3 v210/generate.py
python3 v210/prepare.py
mkdir -p build/ibex210 build/firmware210
riscv64-unknown-elf-as -march=rv32imc_zicsr -mabi=ilp32 -o build/firmware210/smoke.o v210/smoke.S
riscv64-unknown-elf-ld -m elf32lriscv -Ttext=0x100080 --no-relax -o build/firmware210/smoke.elf build/firmware210/smoke.o
riscv64-unknown-elf-objcopy -O binary -j .text build/firmware210/smoke.elf build/firmware210/smoke.bin
riscv64-unknown-elf-objdump -d build/firmware210/smoke.elf > build/firmware210/smoke.dis
head -45 build/firmware210/smoke.dis
python3 - <<'PY'
from pathlib import Path
p=Path("build/firmware210")
b=bytes(0x80)+(p/"smoke.bin").read_bytes()
assert len(b)<=65536
b=b.ljust(65536,b'\0')
(p/"firmware.hex").write_text("".join(f"{int.from_bytes(b[i:i+4],'little'):08x}\n" for i in range(0,len(b),4)))
PY
fusesoc --cores-root="$IBEX_PATH" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$ROOT/build/ibex210" leosorge:neqxt:soc_v210:0.1 2>&1 | tee build/ibex210-build.log
exe="$(find "$ROOT/build/ibex210" -type f -name Vneqxt_soc_v210 -perm -u+x -print -quit)"
test -n "$exe"
cd "$ROOT/build/firmware210"
"$exe" 2>&1 | tee "$ROOT/build/ibex210-sim.log"
