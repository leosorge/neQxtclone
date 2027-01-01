#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX_PATH="$(realpath "${1:?pass pinned Ibex source directory}")"
cd "$ROOT"
python3 v281/prepare.py
mkdir -p build/ibex281 build/firmware281
riscv64-unknown-elf-as -march=rv32imc_zicsr -mabi=ilp32 -o build/firmware281/smoke.o v281/smoke.S
riscv64-unknown-elf-ld -m elf32lriscv -Ttext=0x100080 --no-relax -o build/firmware281/smoke.elf build/firmware281/smoke.o
riscv64-unknown-elf-objcopy -O binary -j .text build/firmware281/smoke.elf build/firmware281/smoke.bin
riscv64-unknown-elf-objdump -d build/firmware281/smoke.elf > build/firmware281/smoke.dis
head -45 build/firmware281/smoke.dis
python3 - <<'PY'
from pathlib import Path
p=Path("build/firmware281")
b=bytes(0x80)+(p/"smoke.bin").read_bytes()
assert len(b)<=65536
b=b.ljust(65536,b'\0')
(p/"firmware.hex").write_text("".join(f"{int.from_bytes(b[i:i+4],'little'):08x}\n" for i in range(0,len(b),4)))
PY
fusesoc --cores-root="$IBEX_PATH" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$ROOT/build/ibex281" leosorge:neqxt:soc_v281:0.1 2>&1 | tee build/ibex281-build.log
exe="$(find "$ROOT/build/ibex281" -type f -name Vneqxt_soc_v281 -perm -u+x -print -quit)"
test -n "$exe"
cd "$ROOT/build/firmware281"
"$exe" 2>&1 | tee "$ROOT/build/ibex281-sim.log"
