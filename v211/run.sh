#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX="$(realpath "${1:?Ibex}")"
FR="$(realpath "${2:?FreeRTOS Kernel}")"
cd "$ROOT"
python3 v210/generate.py
python3 v210/prepare.py
mkdir -p build/firmware211 build/ibex211
OUT="$ROOT/build/firmware211"
PORT="$FR/portable/GCC/RISC-V"
CC=riscv64-unknown-elf-gcc
"$CC" --version
"$CC" -march=rv32imc_zicsr -mabi=ilp32 -mcmodel=medany -msmall-data-limit=0 \
  -Os -g -ffreestanding -fno-builtin -ffunction-sections -fdata-sections -fno-common -mno-relax \
  -I v211 -I v211/include -I "$FR/include" -I "$PORT" \
  -I "$PORT/chip_specific_extensions/RV32I_CLINT_no_extensions" \
  -nostdlib -Wl,--gc-sections,-Map="$OUT/firmware.map" -T v211/link.ld \
  v211/start.S v211/main.c "$FR/tasks.c" "$FR/queue.c" "$FR/list.c" "$PORT/port.c" "$PORT/portASM.S" \
  -lgcc -o "$OUT/firmware.elf"
riscv64-unknown-elf-size "$OUT/firmware.elf" | tee "$OUT/size.txt"
riscv64-unknown-elf-objdump -d "$OUT/firmware.elf" > "$OUT/firmware.dis"
riscv64-unknown-elf-objcopy -O binary "$OUT/firmware.elf" "$OUT/firmware.bin"
python3 - <<'PY'
from pathlib import Path
p=Path("build/firmware211")
b=(p/"firmware.bin").read_bytes()
assert len(b)<=65536
b=b.ljust(65536,b'\0')
(p/"firmware.hex").write_text("".join(f"{int.from_bytes(b[i:i+4],'little'):08x}\n" for i in range(0,len(b),4)))
PY
fusesoc --cores-root="$IBEX" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$ROOT/build/ibex211" leosorge:neqxt:soc_v211:0.1 2>&1 | tee build/ibex211-build.log
exe="$(find "$ROOT/build/ibex211" -type f -name Vneqxt_soc_v210 -perm -u+x -print -quit)"
test -n "$exe"
cd "$OUT"
"$exe" 2>&1 | tee "$ROOT/build/ibex211-sim.log"
