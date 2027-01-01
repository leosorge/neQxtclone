#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
command -v yosys >/dev/null || { echo "Yosys assente"; exit 127; }
yosys -Q -l build/synthesis.log -p 'read_verilog -sv rtl/neqxt_peripherals.sv; hierarchy -check -top neqxt_peripherals; synth_xilinx -family xc7 -top neqxt_peripherals -noiopad; check; stat; write_json build/peripherals_xc7.json'
