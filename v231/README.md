# V2.31 — interactive MicroPython laboratory
Browser runtime built from the same MicroPython source revision as V2.28/V2.30,
but the WebAssembly port is not the RV32/FreeRTOS firmware. The browser
executes user Python, the logical compiler and a complex-amplitude model.
A predicted RTIO trace is generated only for the existing synthetic two-ion
fixture; it is not a new Verilator hardware run. QV-12 and QV-XX remain open.
The loaded firmware test validates the reference Bell operation independently.

## Verification
- CPython reference regression: Bell (concurrence = 1; ideal fidelity = 1),
  GHZ12 (4096 amplitudes), Toffoli, partial measurement, Bloch, invalid circuit.
- Actual MicroPython WASM: Bell, GHZ12, Toffoli, 70-event synthetic RTIO plan.
  Use `node v231/test_wasm.mjs build/v231`.
- Build CI: https://github.com/leosorge/neQxtclone/actions/runs/53263673425
- Reference firmware V2.30: https://github.com/leosorge/neQxtclone/actions/runs/53262666473

From the repository root, `python v231/package_web.py build/v231 build/lab`
packages the website. Serve it over HTTP (not file://). The independent WASM
port has complex-number support; the firmware does not use this statevector
model. No new Ibex execution or physical validation is implied.
