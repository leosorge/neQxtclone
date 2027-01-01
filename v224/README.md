# V2.24 — Urukul maintenance, init and readback
Independent educational design, logical RTL only. The V2.22 BOM/10 EEM mapping remains unchanged.
The actual PCB revision, XO population and wiring must be checked before use.
## Clock and protocol assumptions
Board revision supplied explicitly (8 or 9), then checked against MISO status;
no blind initialization or automatic probing of unknown revisions.
Assumed onboard 100 MHz XO, default divide-by-4 for AD9910, PLL ×40 to 1 GHz.
CFR3 VCO5, CP7, PFD reset then release. No arbitrary clock auto-detection.
Profile 0 matches V2.23; RF switch bits remain zero. Rev9 attenuators enabled.
## Sequence
1. CPLD I/O reset, check revision and switches; release after 100 us; wait 1 ms.
2. All four attenuator codes = 0 (maximum nominal attenuation), read and restore expected word under continuous CS. A mismatch fails closed.
3. For each of 4 DDS (including unused RF-board channels): CFR1, IO_UPDATE, AUX_DAC check (0x7f), CFR2, CFR3/PFD reset, CFR3 release, wait and poll per-channel PLL lock, zero profile 0 plus readback.
4. Only after all four boards verified may V2.23 RTIO profile writes and IO_UPDATE run. Runtime attenuation writes preserve all 4 staged bytes, verification read restores expected value. Unused RF board channels remain zero. Poll lock/status explicitly through RTIO.
5. SYNC candidate common 62.5 MHz from TSC bit 0 for 3 dual-EEM boards (coarse clock 125 MHz). This is only digital common-phase generation; SYNC_IN wiring, delay tap, DDS SYNC_CLK and fine IO_UPDATE phase calibration are NOT implemented. Do not equate digital ready with quantum-operation readiness.
SPI maintenance mode 0, nominal 3.90625 MHz, continuous encoded CS for each frame;
runtime profile transport remains V2.23. All physical RF/laser/oven gates inhibited.
Loss of permit or a mismatch latches fault and clears all ready; reset required.
Board ready reflects the last measured readback, not continuous PLL health telemetry.
## RTIO extension
See events.csv. Actual upstream SED/TSC and Wishbone adapter reused.
Maintenance serializes board access; V2.23 runtime is blocked during maintenance.
Attenuation image, revision flags, clock qualification and status/shadow are external staged ports, not yet exposed via Ibex MMIO. The sync output is a logical candidate only.
Simulation uses accelerated wait parameters and independent ideal SPI slave; no analog PLL, board, signal integrity, or actual phase synchronization measured.
CI: Icarus, Verilator, Yosys XC7 on default-parameter RTL; not full SoC synthesis.
## Sources
* https://m-labs.hk/artiq/manual/_modules/artiq/coredevice/urukul.html
* https://m-labs.hk/artiq/manual/_modules/artiq/coredevice/ad9910.html
* https://www.analog.com/en/products/ad9910.html
