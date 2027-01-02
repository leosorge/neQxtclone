# V2.25a — bridge MMIO RTIO
First incremental integration target, not yet integrated with Ibex or Kasli pins.
Uses the V2.24.1 BRAM DC staging, shared SPI and actual upstream RTIO scheduler.
Physical RF/laser/oven gates remain disabled. The host writes data only; all timed commands go through RTIO.
  
| MMIO | Meaning |
|---|---|
| 0x8000–0x80ff | Original RTIO MMIO, 64-bit time |
| 0x9100–0x910c | V2.24.1 DC staging |
| 0x9200+8*n | DDS frequency (Hz), n=0..12, low staging |
| 0x9204+8*n | phase bits 15:0, amplitude bits 31:16; atomic commit |
| 0x9280 | attenuator staging |
| 0x9300 | status bits 0 fully ready, 1 permit, 2 maintenance busy, 3 maintenance fault, 4 DC busy, 5 prepared, 6 armed, 7 done, 8 fault, 9 DDS busy, 10 DDS fault, 11 ADC busy, 12 ADC done, 13 ADC fault, 14 SPAD result pulse, 15 SPAD window active |
| 0x9304 | init-ready bits 3:0; valid profiles bits 16:4 |
| 0x9308 | pending bits 12:0; committed bits 28:16 |
| 0x930c | SPAD count |
| 0x9310–0x931c | ADC samples, four words |
| 0x9320–0x932c | attenuator readback |
| 0x9330–0x9338 | Urukul status, three words |

Protocol: full aligned 32-bit accesses only. A matching low write is necessary before each high write. Software must not overwrite a staged profile or attenuation image between scheduling and execution of its RTIO command. Serialize producers; the next firmware integration must enforce this and use finite timeouts. Profiles lose validity on reset or loss of permit. ADC/attenuator/status multiregister reads require quiescent hardware. Native UART space 0x9000–0x90ff is distinct: RTIO event destination codes are payloads, not CPU MMIO addresses.

Verification pending CI: Icarus and Verilator existing independent SPI/ADC regression adapted to the MMIO host; Yosys XC7 synthesis. No real board validation. Next step: single scheduler in Ibex/OBI SoC, preserve UART and timer, test FreeRTOS and MicroPython with staged driver data and interlocks. Replace all legacy direct-actuator paths in the final SoC; they are not physical outputs of this bridge.
