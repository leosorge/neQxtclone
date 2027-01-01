#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
command -v iverilog >/dev/null || { echo "Icarus Verilog assente"; exit 127; }
command -v vvp >/dev/null || { echo "vvp assente"; exit 127; }
iverilog -g2012 -Wall -s tb_peripherals -o build/tb rtl/neqxt_peripherals.sv tb/tb_peripherals.sv
vvp build/tb | tee build/simulation.log
