#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
name="${1:?fixture}"; B="$ROOT/build/v2323"; bundle="$B/bundle"
case "$name" in bell|xx|rotations|qasm|unmapped|syntax_error|loop|custom_valid|custom);;*) exit 2;;esac
(cd "$bundle"; sha256sum -c SHA256SUMS)
chmod +x "$bundle/simulator"
out="$B/$name"
mkdir -p "$out"
src="v232/examples/$name.py"
verify="$name"
if [[ "$name" == custom || "$name" == custom_valid ]]; then
  src="$out/source.py"; verify=custom
  python v2323/prepare_input.py "$name" "$src"
fi
python v232/load_program.py "$src" --firmware "$bundle/firmware.bin" --out "$out"
limit=240000000; [[ "$name" != loop ]] || limit=65000000
set +e
(cd "$out"; "$bundle/simulator" "$limit") 2>&1 | tee "$out/sim.log"
rc=${PIPESTATUS[0]}
set -e
if [[ "$name" == loop ]]; then test "$rc" = 3
elif [[ "$name" == custom ]]; then [[ "$rc" == 0 || "$rc" == 3 ]]
else test "$rc" = 0; fi
python v232/verify.py "$out" "$verify"
python v2323/verify.py "$out" "$bundle" "$name"
