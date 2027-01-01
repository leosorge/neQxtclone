#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX_PATH="$(realpath "${1:?pin Ibex source directory}")"
cd "$ROOT"
mkdir -p build/v29
python3 v29/prepare.py
riscv64-unknown-elf-as -march=rv32imc_zicsr -mabi=ilp32 -o build/v29/smoke.o v28/fw/smoke.S
riscv64-unknown-elf-ld -m elf32lriscv -Ttext=0x100080 --no-relax -o build/v29/smoke.elf build/v29/smoke.o
riscv64-unknown-elf-objcopy -O binary -j .text build/v29/smoke.elf build/v29/smoke.bin
python3 - <<'PY'
from pathlib import Path
p=Path("build/v29")
b=bytes(0x80)+(p/"smoke.bin").read_bytes()
assert len(b)<=65536
b=b.ljust(65536,b'\0')
(p/"firmware.hex").write_text("".join(f"{int.from_bytes(b[i:i+4],'little'):08x}\n" for i in range(0,len(b),4)))
PY
fusesoc --cores-root="$IBEX_PATH" --cores-root="$ROOT" run --target=sim --setup --build-root="$ROOT/build/v29/elab" leosorge:neqxt:soc:0.1
python3 v29/synth_script.py
cd build/v29
yosys -V
yosys -m slang -Q -l synthesis.log -s synth.ys
python3 "$ROOT/v29/report.py"
