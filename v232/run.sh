#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IBEX="$(realpath "${1:?Ibex}")"; FR="$(realpath "${2:?FreeRTOS}")"; MP="$(realpath "${3:?MicroPython}")"
cd "$ROOT"
bash v232/build_firmware.sh "$IBEX" "$FR" "$MP"
B="$ROOT/build/v232"
mkdir -p "$B"
fusesoc --cores-root="$IBEX" --cores-root="$ROOT" run --target=sim --setup --build --build-root="$B/elab" leosorge:neqxt:soc_v232:0.1 2>&1 | tee "$B/build.log"
exe="$(find "$B/elab" -type f -name Vneqxt_soc_v225b -perm -u+x -print -quit)"
test -n "$exe"
if [[ -n "${NQ32_CUSTOM_B64:-}" ]]; then
  python - <<'PY'
import os,base64
from pathlib import Path
p=Path("build/v232/custom.py")
s=base64.b64decode(os.environ["NQ32_CUSTOM_B64"],validate=True)
if not 0<len(s)<=4096:raise ValueError("invalid input length")
p.write_bytes(s)
PY
  fixtures=(custom)
else
  fixtures=(bell xx rotations qasm unmapped syntax_error loop)
fi
for name in "${fixtures[@]}"; do
  out="$B/$name"
  src="v232/examples/$name.py"
  if [[ "$name" == custom ]]; then src="$B/custom.py"; fi
  python v232/load_program.py "$src" --out "$out"
  limit=240000000; [[ "$name" != loop ]] || limit=65000000
  set +e
  (cd "$out"; "$exe" "$limit") 2>&1 | tee "$out/sim.log"
  rc=${PIPESTATUS[0]}
  set -e
  if [[ "$name" == loop ]]; then test "$rc" = 3
  elif [[ "$name" == custom ]]; then [[ "$rc" == 0 || "$rc" == 3 ]]
  else test "$rc" = 0; fi
  python v232/verify.py "$out" "$name"
done
