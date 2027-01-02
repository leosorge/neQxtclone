# V2.30 validation — 2 January 2027

CI PASS: https://github.com/leosorge/neQxtclone/actions/runs/53262666473
Tested source: `04dc1c61eb58622fb67a41839db9eb2aa79ae9af`.
Same firmware SHA-256: `14b199f58413c644192f704b8a12069caabb31085190bcab1677c514fad3cd9a`.

| Resource | Baseline | FPGA RF | FPGA RF + shared timer | XC7A100T capacity |
|---|---:|---:|---:|---:|
| Logic LUT primitives | 7143 | 6085 | 6053 | 63400 |
| FF/latch primitives | 5315 | 4333 | 4269 | 126800 |
| BRAM36 equivalent | 65 | 65 | 65 | 135 |
| DSP48E1 | 1 | 1 | 1 | 240 |
| RAM32M (distributed LUTRAM) | 71 | 83 | 83 | not counted in logic LUTs |

Combined: -1090 logic LUT (-15.26%), -1046 FF/latches (-19.68%). BRAM and DSP unchanged. Nominal logic LUT margin excludes distributed RAM and packing. No physical implementation/timing claims.

Icarus PASS: 64-bit timer equivalence, MMIO, interrupts and reset. Verilator PASS: 77,903,537 cycles (identical to V2.28), 16 DDS verified, 22 profiles, 10 exact-width candidate pulses, 78 RTIO events, SPAD 8, 32 DC rows, 2 LDAC, interlock latched. Firmware size 237,852 bytes; 256 KiB RAM maintained. Combined variant is the candidate for subsequent work, warm-reset RF zeroization not verified; no physical ion measurement. QV-12 and QV-XX remain open per v230/README.md. V2.29 deferred.
