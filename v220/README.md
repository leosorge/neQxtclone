# V2.20 — Ponte verso Vivado: Kasli V2
Target verificato dalla scheda tecnica M-Labs: XC7A100T-3FGG484E
(Vivado: xc7a100tfgg484-3), clock di progetto 125 MHz (8 ns).
Capacità 63.400 LUT, 126.800 FF, 135 BRAM36, 240 DSP48.

## Fase A: GitHub Actions (Yosys)
Rigenera RTL V2.19 (Ibex, OBI/Wishbone, 256 KiB RAM, ARTIQ SED/TSC,
RTIO, UART e periferiche digitali) e il suo firmware di test effettivo
(FreeRTOS, MicroPython e OpenQASM). Usa le medesime revisioni upstream.
Il firmware viene incorporato nella RAM; il suo SHA-256 è registrato.
La top mantiene tutte le uscite logiche, non inserisce buffer I/O.
L'artefatto contiene risorse mappate, netlist EDIF e provenienza.

## Fase B: Vivado (richiede installazione AMD con supporto Artix-7)
Su un host Linux dotato di Vivado autorizzato:
    bash v220/run_vivado.sh /percorso/mapped.edif /percorso/report
Importa la netlist Yosys, target esatto, modalità out-of-context.
Esegue opt/place/phys_opt/route, report risorse, timing, clock, DRC e
checkpoint. Non abbassa severità DRC; verifica slack min/max sui
percorsi vincolati. Non è sintesi nativa Vivado: è implementazione Vivado
di una netlist di terze parti (flusso documentato AMD UG911/UG835).
Non è ancora eseguito se manca Vivado: nessun WNS/bitstream inventato.

## Fase C: integrazione fisica ancora necessaria
Le migliaia di bit interni devono diventare interfacce seriali EEM,
con pinout e livelli elettrici, clock/reset e CDC, driver SPI/DDS/DAC,
lettura SPAD e interlock indipendente. La firmware di test può armare
uscite simulate e **non va caricata su hardware reale**.
DDR3, rete e DRTIO completi non inclusi. Nessun bitstream o flashing.
Stima risorse OOC != occupazione finale di Kasli.
Fonti: https://m-labs.hk/docs/sinara-datasheets/1124.pdf
https://docs.amd.com/r/en-US/ug835-vivado-tcl-commands/link_design
https://docs.amd.com/r/en-US/ug911-vivado-migration/Example-2-Vivado-Design-Suite-Tcl-Commands-for-Third-Party-Synthesis-starting-from-EDIF
