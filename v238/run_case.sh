#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
name="${1:?fixture}"; B="$ROOT/build/v238"; bundle="$B/bundle"
case "$name" in ghz3_z|ghz3_x|ghz6_z|ghz6_x|ghz12_z|ghz12_x|ghz12_yyx|ghz12_minus_x|overflow|all12|bell|bad_pairs|qasm|repeated_readout|custom_valid|custom);;*) exit 2;;esac
(cd "$bundle"; sha256sum -c SHA256SUMS)
chmod +x "$bundle/simulator"
out="$B/$name"
mkdir -p "$out"
src="v238/examples/$name.py"
if [[ "$name" == custom || "$name" == custom_valid ]]; then
 src="$out/source.py"
 python v238/prepare_input.py "$name" "$src"
fi
python v232/load_program.py "$src" --firmware "$bundle/firmware.bin" --out "$out"
set +e
(cd "$out"; "$bundle/simulator" 240000000) 2>&1 | tee "$out/sim.log"
rc=${PIPESTATUS[0]}
set -e
if [[ "$name" == custom ]]; then [[ "$rc" == 0 || "$rc" == 3 ]]; else test "$rc" = 0; fi
python v238/verify.py "$out" "$name"
# V2.32.3 verifier has a special two-ion fixture named custom_valid.
verify="$name"; [[ "$name" != custom_valid ]] || verify=custom_valid238
python v2323/verify.py "$out" "$bundle" "$verify"
# Restore the public fixture name changed by the PMP verifier.
if [[ "$name" == custom_valid ]]; then
 python - "$out/observed.json" <<'PY'
import sys,json
from pathlib import Path
p=Path(sys.argv[1]);r=json.loads(p.read_text());r["test"]="custom_valid";p.write_text(json.dumps(r,indent=2)+"\n")
PY
fi
