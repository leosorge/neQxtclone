#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
IBEX="$(realpath "${1:?Ibex}")"
FR="$(realpath "${2:?FreeRTOS}")"
MP="$(realpath "${3:?MicroPython}")"
cd "$ROOT"
python3 v210/generate.py
python3 v214/prepare.py
mkdir -p build/firmware_bell217 build/ibex_bell217
OUT="$ROOT/build/firmware_bell217"
PORT="$FR/portable/GCC/RISC-V"
CC=riscv64-unknown-elf-gcc
cp v212/mpconfigport.h v212/embed.mk "$OUT/"
python3 - <<'PY2'
from pathlib import Path
import json
out=Path("build/firmware_bell217/scripts.h")
scripts={"demo":"v213/demo.py","fault":"v213/fault.py","quantum":"v215/quantum.py","qtest":"v215/test_target.py","calibration":"v217/calibration.py","backend":"v217/backend.py","fixture":"v217/fixture.py","btest":"v217/test_target.py","exercise":"examples/bell/esercizio_bell.py","exercise_neqxt":"examples/bell/esercizio_bell_neqxt.py","exercise_test":"examples/bell/test_target.py"}
out.write_text("\n".join(f"static const char {name}_src[] = {json.dumps(Path(path).read_text())};" for name,path in scripts.items()))
PY2
cd "$OUT"
make -f embed.mk MICROPYTHON_TOP="$MP" -j2
cd "$ROOT"
E="$OUT/micropython_embed"
FLAGS=(-specs=picolibc.specs -march=rv32imc_zicsr -mabi=ilp32 -mcmodel=medany -msmall-data-limit=0 -Os -g -ffreestanding -fno-builtin -ffunction-sections -fdata-sections -fno-common -mno-relax -std=gnu99)
"$CC" "${FLAGS[@]}" -I v211 -I "$FR/include" -I "$PORT" -I "$PORT/chip_specific_extensions/RV32I_CLINT_no_extensions" -I v212 -I "$OUT" -I "$E" -I "$E/port" \
  -nostdlib -Wl,--gc-sections,-Map="$OUT/firmware.map" -T v212/link.ld \
  v211/start.S v212/main.c examples/bell/python_task.c v217/sim_backend.c v214/console.c v213/api.c "$FR/tasks.c" "$FR/queue.c" "$FR/list.c" "$PORT/port.c" "$PORT/portASM.S" \
  "$E"/py/*.c "$E"/shared/runtime/gchelper_generic.c -lc -lgcc -o "$OUT/firmware.elf" 2>&1 | tee "$OUT/compile.log"
riscv64-unknown-elf-size "$OUT/firmware.elf" | tee "$OUT/size.txt"
riscv64-unknown-elf-objdump -d "$OUT/firmware.elf" > "$OUT/firmware.dis"
riscv64-unknown-elf-objcopy -O binary "$OUT/firmware.elf" "$OUT/firmware.bin"
python3 - <<'PY'
from pathlib import Path
p=Path("build/firmware_bell217")
b=(p/"firmware.bin").read_bytes()
assert len(b)<=262144
b=b.ljust(262144,b'\0')
(p/"firmware.hex").write_text("".join(f"{int.from_bytes(b[i:i+4],'little'):08x}\n" for i in range(0,len(b),4)))
PY
fusesoc --cores-root="$IBEX" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$ROOT/build/ibex_bell217" leosorge:neqxt:soc_bell217:0.1 2>&1 | tee build/ibex_bell217-build.log
exe="$(find "$ROOT/build/ibex_bell217" -type f -name Vneqxt_soc_v210 -perm -u+x -print -quit)"
test -n "$exe"
cd "$OUT"
"$exe" 2>&1 | tee "$ROOT/build/ibex_bell217-sim.log"
