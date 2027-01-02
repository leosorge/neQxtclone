# V2.31 — interactive MicroPython laboratory
Browser runtime built from the same MicroPython source revision as V2.28/V2.30,
but the WebAssembly port is not the RV32/FreeRTOS firmware. The browser
executes user Python, the logical compiler and a complex-amplitude model.
A predicted RTIO trace is generated only for the existing synthetic two-ion
fixture; it is not a new Verilator hardware run. QV-12 and QV-XX remain open.
The loaded firmware test validates the reference Bell operation independently.
