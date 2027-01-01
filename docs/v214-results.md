# V2.14 — serial MicroPython console

Validated 2027-01-01 on GitHub Actions: [run 53154715731](https://github.com/leosorge/neQxtclone/actions/runs/53154715731), [artifact 18408270588](https://github.com/leosorge/neQxtclone/actions/runs/53154715731/artifacts/18408270588). Tested commit 826324de4c72e1de594d66484d7b3aa408c0ee16.

## Verified operation
- UART 8N1 with nominal 125 MHz clock and integer divider 1085, nominal 115200 baud (~115207 actual model baud), two-flop RX synchronizer, 32 byte RX FIFO, TX shifter, sticky framing/overflow flags. Four full-word MMIO registers, polling, no UART interrupts. Testbench drives and samples serial bits at top-level pins.
- FreeRTOS task continues running true MicroPython v1.26.1 on Ibex with V2.13 API (17 bounded functions). Existing simulated interlock remains latched/disarmed; no raw MMIO or arm/fault-clear API.
- Single-line console retained variable x across prompts, displays expression 42, reads DC/RTIO/fault status 42000 10 1, rejects rf_enable(1) with RuntimeError, syntax error 1 + with SyntaxError, invalid DC index 48 with ValueError, backspace 99 -> 98, Ctrl-C during input did not change x, discarded overlong input. Final expression returned V214_CONSOLE_OK 22. CRLF handling verified. No claim of executing Ctrl-C while VM code is running.
- 22,314,360 simulated cycles, 3,115,713 Wishbone transactions, 175 timer IRQs, 10 prior RTIO events, zero bus errors. Host transmitted 343 bytes, received 840 bytes, 11 prompts for 10 input sequences, zero receive framing errors in tested traffic, no latched UART overflow. Not an exhaustive noise/overflow/clock-drift test.
- Firmware text/data/BSS 144096/12/72800 bytes; total 216908/262144 (82.74%). 45236 nominal remaining bytes, 43188 after 2048-byte startup stack reservation, subject to alignment. BSS still includes 48 KiB MicroPython GC arena and 16 KiB task stack. RWX LOAD warning remains for bare-metal RAM.

## FPGA logical synthesis
| Resource | V2.13 | V2.14 | Delta | Nominal left XC7A100T |
|---|---:|---:|---:|---:|
| Logic LUT | 6972 | 7076 | +104 | — |
| LUT including 60 RAM32M x4 | 7204 | 7316 | +112 | 56084 |
| FF/latch | 6530 | 6601 | +71 | 120199 |
| BRAM36 | 64 | 64 | 0 | 71 |
| DSP48E1 | 1 | 1 | 0 | 239 |

Yosys synth_xilinx -family xc7; zero check problems; no pin constraints, placement/routing, timing closure or hardware flash. No physical serial port, signal voltage or USB-UART bridge selected. No multiline, raw/paste REPL, storage, network, authentication, or executing-code interrupt. This is a prototype, not a physical interlock certification.
