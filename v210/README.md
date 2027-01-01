# V2.10 initial upstream RTIO integration
Uses genuine upstream ARTIQ SED, TSC and InputCollector at the pinned archived
GitHub revision 7d7b85f377e0c172ae3496f0c03cfb6cb85ba022, not a reimplementation.
Project-specific Wishbone MMIO adapter and 64-bit payload (32-bit addr + data).
Two lanes of 16 entries, one output channel and one timestamped 4-bit SPAD
completion channel. All clocks share the SoC clock; resolution one clock period
(8 ns only if 125 MHz later closes timing). One write per tick, no simultaneous
independent physical PHY operations. Queued events arbitrate ahead of ordinary
CPU transactions; no scheduling writes to SYS/ARM, or outside peripheral bank.
The scheduled address/data are digital register requests, not analog waveforms.
Does not implement native ARTIQ kernel ABI, full Core CSR map, DMA, DRTIO, EEM
or physical timing/safety. This is a prototype, not board-ready gateware.
CI attempts full RTL simulation and Yosys mapping; report results separately.
