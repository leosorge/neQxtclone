#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX_PATH="$(realpath "${1:?pass pinned Ibex source directory}")"
cd "$ROOT"
mkdir -p build/ibex build/firmware
riscv64-unknown-elf-as -march=rv32imc_zicsr -mabi=ilp32 -o build/firmware/smoke.o v28/fw/smoke.S
riscv64-unknown-elf-ld -m elf32lriscv -Ttext=0x100080 --no-relax -o build/firmware/smoke.elf build/firmware/smoke.o
riscv64-unknown-elf-objcopy -O binary -j .text build/firmware/smoke.elf build/firmware/smoke.bin
riscv64-unknown-elf-objdump -d build/firmware/smoke.elf > build/firmware/smoke.dis
head -45 build/firmware/smoke.dis
python3 - <<'PY'
from pathlib import Path
p=Path("build/firmware")
b=bytes(0x80)+(p/"smoke.bin").read_bytes()
assert len(b)<=65536
b=b.ljust(65536,b'\0')
(p/"firmware.hex").write_text("".join(f"{int.from_bytes(b[i:i+4],'little'):08x}\n" for i in range(0,len(b),4)))
PY
fusesoc --cores-root="$IBEX_PATH" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$ROOT/build/ibex" leosorge:neqxt:soc:0.1 2>&1 | tee build/ibex-build.log
exe="$(find "$ROOT/build/ibex" -type f -name Vneqxt_soc -perm -u+x -print -quit)"
test -n "$exe"
cd "$ROOT/build/firmware"
"$exe" 2>&1 | tee "$ROOT/build/ibex-sim.log"
