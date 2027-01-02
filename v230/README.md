# V2.30 — full FPGA optimization, Kasli V2 / Artix-7 XC7A100T

Same V2.28 firmware image, 256 KiB RAM, RV32IMC and RTIO SED (2 lanes,
16-entry output and input FIFOs), UART, 13 DDS profiles, 48 DC codes,
SPAD, ADC, interlock and simulation diagnostics. No physical actuator
outputs enabled; no pinout, DDR, Ethernet/DRTIO or Vivado timing claimed.

Controlled synthesis comparison:
* baseline: exact V2.28 SoC, Ibex RegFileFF, separate 64-bit mtime.
* fpga_regfile: upstream Ibex RegFileFPGA instead of FF. FPGA distributed
  RAM with 2 reads/1 write, 32 registers, unchanged ISA. x0 constant; x1-x31
  have initialized RAM but no warm-reset clear (RISC-V registers generally
  unspecified on reset); firmware restart/security zeroization not certified.
* shared_timer: same FPGA register file plus reuse existing 64-bit RTIO TSC
  as mtime. In this build both clocks/reset are identical, TSC load tied
  off, no fine timestamp bits. mtimecmp, MSIP, addresses and IRQ semantics
  unchanged. Do NOT share time if a future design loads or independently
  resets the TSC or crosses clock domains.

Yosys/slang, identical pinned sources, same firmware SHA-256, xc7 mapping
and preserved top outputs. Compare logic LUT, distributed RAM/SRL,
FF, BRAM36 equivalents, DSP and report nominal device headroom.
No post-route slack or physical Kasli usage. Full V2.28 Verilator regression
for optimized shared-timer candidate, plus timer equivalence test.
Original baseline stays available. Firmware RAM not reduced to avoid
sacrificing the 24,292 B gross free margin.

## Explicit backlog — user request, 2 January 2027
* QV-12: Verify individually all 12 ions (q0 through q11): logical
  address mapping, per-ion synthetic single-qubit pulse/phase, SPAD
  association and isolation, independent observations and range checks.
  V2.28 only exercises two addressed ions; existing 12-qubit statevector
  tests do not establish twelve physical readout/address channels.
* QV-XX: Verify controlled two-ion entanglement: mathematical Bell state
  and XX decomposition already tested; extend digital pulse/calibration
  model and measurement simulation. Test parity/coherence in complementary
  bases, not just 00/11 populations. Physical entanglement, process fidelity
  and crosstalk require measured calibration and actual experimental data;
  no physical board will be acquired, so this part remains unverified.
* Timeline global between pulses (V2.29) deferred by user priority. Do not
  present fixed pulse widths as a continuous deterministic circuit.
