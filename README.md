# neQxt V2.7 — periferiche RTL sperimentali
## Stato
Bozza SystemVerilog destinata alla futura integrazione Ibex/OBI–Wishbone su Kasli v2 (Artix-7). Non è un bitstream, non è un'implementazione neQxt originale né un controllo sicuro di laboratorio. Il codice non è stato compilato o simulato da un simulatore HDL: Icarus e Yosys non risultano installati nell'ambiente Linux usato, l'installazione non è disponibile. Nessun dato di timing o risorse misurato.

## Contenuto
- `rtl/neqxt_peripherals.sv`: banco registri e logica digitale.
- `tb/tb_peripherals.sv`: testbench autocontrollante, arresto al primo errore; 125 MHz simulati.
- `docs/registers.csv`: mappa completa (151 indirizzi, 150 ereditati e uno aggiunto).
- `tools/check_map.py`: controllo statico di copertura degli indirizzi.
- `run_test.sh`: compilazione Icarus e simulazione con vvp; `synth_yosys.sh`: sintesi indicativa xc7, senza I/O pad o place-and-route.
- `docs/validation.txt`: risultati effettivi e blocchi.

## Interfacce
Wishbone Classic, indirizzamento byte 32 bit, dati 32 bit, clock sincrono, reset attivo alto. Solo word allineate con SEL=1111; altri accessi ERR. Risposte ACK/ERR combinatorie durante CYC/STB, campionate dal master sul fronte di salita. Ogni fronte valido scrive una sola transazione; il master deve terminare STB o presentare la successiva richiesta. Non pipelined, non burst. Ibex/bridge non inclusi. Clock di 125 MHz ipotizzato, da verificare a timing closure.

| Blocco | Base | Funzioni implementate |
|---|---|---|
| SYS | 0x0000 | ID 0x270, ARM, interlock sincronizzato, fault latched/W1C |
| RF | 0x1000 | richiesta ON/OFF, frequenza in Hz, monitor digitale esterno |
| DC | 0x2000 | 48 staging + 48 active x16, commit atomico digitale, epoch 32 bit |
| LASER | 0x3000 | 12 enable, 12 triple frequenza/phase/amplitude |
| OVEN | 0x4000 | richiesta ON/OFF, codice 16 bit |
| SPAD | 0x5000 | finestra in tick, soglia, contatore impulsi, bit, indice ione, busy/valid |

DC: 38 segmenti progettuali + 4 compensatori + 6 riserve. Questa allocazione non è la trappola Gen1 originale. Tutti i codici DC si inizializzano a 32768, non equivale a una tensione fisica certificata. Commit aggiorna insieme i registri d'uscita e genera un impulso di un ciclo: la simultaneità analogica richiede ancora DAC, SPI, LDAC, calibrazione e sequenziamento. Epoch è modulo 2^32.

RF/laser/oven: richieste logiche, non generazione RF, DDS o potenza reale. Il monitor RF è un ingresso digitale da un futuro ADC. I 12 DDS espongono i registri, senza SPI o controllo Urukul. Le configurazioni possono essere scritte anche a uscite spente. Nessun collegamento diretto a carichi o laser.

SPAD: avvio scrivendo 1 a 0x5000 quando autorizzato e inattivo. Conta un impulso sincrono alto per ogni fronte nei successivi N tick (incluso l'ultimo); finestra default 250000 tick = 2 ms a 125 MHz. Un segnale alto per più tick conta più volte: il front-end futuro deve produrre impulsi di un tick e garantire acquisizione e CDC senza perdita. Il testbench usa impulsi ideali. Il risultato è 1 se conteggio < soglia (dark), altrimenti 0. Status 0x5018 (nuovo): bit 0 busy, bit 1 valid. Completamento automatico e impulso done di un ciclo. Durante busy, modifiche a finestra/soglia/ione e un nuovo start sono respinte. Scrivere 0 interrompe, invalida il risultato corrente e conserva l'ultimo conteggio completato (da non usare se valid=0). Disarmo o interlock abortiscono una misura in corso. Il software deve verificare valid, spegnere la luce e coordinare trasporto/shelving: nessuna automatica manipolazione dello ione.

Interlock: sincronizzatore a due FF, fault memorizzato e riarmo esplicito, azzeramento delle richieste RF/laser/oven, chiusura gate. DC attive mantenute come nel modello V2.6; sicurezza reale da progettare. Latenza digitale di sincronizzazione e spegnimento, nessuna garanzia di safety: serve interlock fisico indipendente, gestione guasti e DAC/potenza disabilitabili in modo sicuro. Gli ingressi non sincronizzati, elettrici e fisici non sono ancora progettati.

## Prossimi passi
1. Compilazione HDL e regressione di `run_test.sh` in ambiente con Icarus Verilog.
2. Sintesi del solo banco registri con Yosys e report. Per la scheda reale, Vivado con part XC7A100T-3FGG484 e vincoli appropriati; nessun bitstream in questa fase.
3. V2.8: Ibex, OBI2Wishbone, RAM, periferiche, bus arbitration.
4. RTIO/ARTIQ e driver fisici EEM, SPI/LDAC, DDS, monitor e SPAD CDC: integrazione successiva.

## Uso Linux (gestito dall'assistente, non richiesto al committente)
Con Icarus Verilog e Python 3 disponibili:
    python3 tools/check_map.py
    ./run_test.sh
Per sintesi di stima del sottoblocco, con Yosys:
    ./synth_yosys.sh
Il testbench verifica permessi, 48 DC, 12 DDS, fault/riarmo, esatta finestra SPAD abbreviata, 12 misure con pattern noto. Non misura fedeltà ottica o quantistica.

## GitHub Actions
Repository didattico indipendente, non affiliato a neQxt. CI remota su Ubuntu:
`V2.7 Icarus regression` esegue il testbench, `V2.7 Artix-7 peripheral synthesis`
sintetizza esclusivamente le periferiche. Risultati nell'area Actions e negli
artifacts; SOP, CPU Ibex e RTIO non sono ancora integrati. Verilator per V2.8,
Vivado fisico per la successiva implementazione Kasli. Il repository IC Design
Studio rimane separato.

## Current status
V2.7 passed Icarus (890 assertions) and Yosys Artix-7 peripheral synthesis in
[run 53127906928](https://github.com/leosorge/neQxtclone/actions/runs/53127906928).
See docs/validation.txt. V2.8 is the Ibex integration experiment; see v28/README.md.

### V2.8 — Ibex functional integration (2027-01-01)
[Verilator run 53130226627](https://github.com/leosorge/neQxtclone/actions/runs/53130226627)
passed with actual upstream Ibex RTL and RV32IMC machine code: 1158 simulation
cycles, 123 Wishbone transactions, 0 bus errors. The test exercises RAM byte
lanes, multiply and compressed instructions, RF, all 48 DC codes and commit,
DDS/laser, oven, SPAD ideal pulses and final disarm.
Evidence: [build and simulation logs, ELF and disassembly](https://github.com/leosorge/neQxtclone/actions/runs/53130226627/artifacts/18398355322).
The earlier CSR/trap test failed on csrw mtvec; exception recovery and interrupt
handling are not validated, so this is not yet a FreeRTOS-capable SoC verification.
The simulation includes a local 64 KiB RAM and an experimental single-request
OBI-style to Wishbone bridge. No ARTIQ/RTIO, physical EEM drivers, complete SoC
synthesis, timing closure, or Vivado bitstream yet.

### V2.9 — mapped full SoC
[Yosys run 53131399419](https://github.com/leosorge/neQxtclone/actions/runs/53131399419)
passed: 5,849 logic LUTs, 5,100 FF/latches, 16 RAMB36E1, 1 DSP48E1.
See [V2.9 results](docs/v29-results.md) for capacity and limitations.
64 KiB local RAM maps to block RAM rather than LUTRAM; no ARTIQ/RTIO,
DDR3/network, EEM hardware or place-and-route in the estimate.

### V2.8.1 — traps, IRQ and BRAM regression
[Verilator run 53147684084](https://github.com/leosorge/neQxtclone/actions/runs/53147684084) passed: 1,529 cycles, 133 Wishbone transactions, two intentional access errors; four synchronous traps and timer, software and external machine interrupts. The explicit reset transition fixes the original CSR problem; pinned Ibex requires Smrnmi NMIE (CSR 0x744 bit 3) enabled before IRQs. V2.9 BRAM-compatible RAM runs the full regression. This is not yet a FreeRTOS port.

### V2.10 — upstream ARTIQ RTIO prototype
[Run 53148927094](https://github.com/leosorge/neQxtclone/actions/runs/53148927094) passed Verilator and Yosys. Five scheduled MMIO events 80 ticks apart, SPAD input timestamps, 2481 cycles, 283 Wishbone transactions, 2 deliberate bus faults. Mapped 7063 logic LUTs + 58 RAM32M (232 equivalent physical LUTs), 6514 FF/latches, 16 BRAM, 1 DSP. See [V2.10 results](docs/v210-results.md). Prototype only, no native ARTIQ runtime, physical EEM PHY or timing closure.

### V2.11 — FreeRTOS on Ibex
[Run 53151296969](https://github.com/leosorge/neQxtclone/actions/runs/53151296969) passed actual FreeRTOS V11.1.0 RV32IMC on unchanged V2.10 RTL. Three tasks + idle, static queue, four timer IRQs, external IRQ, five ARTIQ RTIO events, SPAD; 597766 cycles, 100955 transactions, zero bus errors. Text/data/BSS: 6960/12/6768 bytes. See [V2.11 results](docs/v211-results.md). MicroPython and physical FPGA implementation remain pending.


### V2.12 — MicroPython on FreeRTOS and Ibex
[Run 53152908306](https://github.com/leosorge/neQxtclone/actions/runs/53152908306) passed upstream MicroPython v1.26.1 on native Ibex RTL with FreeRTOS. 2,676,877 cycles, 387,170 transactions, zero bus errors; 18 timer IRQ edges; five RTIO events. Firmware text/data/BSS 138524/12/72784 bytes in 256 KiB local RAM. See [V2.12 results](docs/v212-results.md) for precise limitations and reproduction.


### V2.13 — MicroPython five-module API + new Artix-7 synthesis
[Run 53153761100](https://github.com/leosorge/neQxtclone/actions/runs/53153761100) passed the actual interpreter/RTOS, five-module API, RTIO sequencing and interlock regression plus full prototype XC7 logical synthesis. 9,745,422 cycles, 1,397,130 transactions, zero bus errors. Used 7,204 LUT equivalents, 6,530 FF/latch, 64 BRAM36 and 1 DSP; 215,868 bytes firmware. See [V2.13 report](docs/v213-results.md).


### V2.14 — UART and MicroPython console
[Run 53154715731](https://github.com/leosorge/neQxtclone/actions/runs/53154715731) passed actual UART bit-level console simulation and full prototype XC7 synthesis. 22,314,360 cycles, 3,115,713 transactions, zero bus errors, 343 host TX/840 host RX bytes. 7,316 LUT equivalents, 6,601 FF/latch, 64 BRAM36, 1 DSP. See [V2.14 results](docs/v214-results.md).


### V2.15 — QuantumProgram MicroPython library
[Run 53156066002](https://github.com/leosorge/neQxtclone/actions/runs/53156066002) passed the independent host unitary/Bell/GHZ12 tests and actual target MicroPython compiler/UART regression. 57,527,136 simulated cycles, 7,940,473 transactions, zero bus errors. 223,076-byte firmware in 256 KiB. Symbolic logical operations only; calibrated physical backend pending. See [V2.15 results](docs/v215-results.md).
