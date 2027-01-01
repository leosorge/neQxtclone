#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VIVADO="${VIVADO:-vivado}"
NETLIST="$(realpath "${1:?mapped.edif from synthesis artifact}")"
OUT="$(realpath -m "${2:-$ROOT/build/v220/vivado}")"
command -v "$VIVADO" >/dev/null || { echo "BLOCKED: AMD Vivado not installed or not on PATH"; exit 127; }
mkdir -p "$OUT"
cd "$OUT"
"$VIVADO" -mode batch -nojournal -log "$OUT/vivado.log" -source "$ROOT/v220/vivado_ooc.tcl" -tclargs "$NETLIST" "$OUT"
