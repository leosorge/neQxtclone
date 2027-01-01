# V2.23 — driver logici e RTIO
Progetto indipendente, non specifica neQxt. Configurazione V2.22 invariata (10 EEM, 2 liberi).
La pipeline riusa il vero TSC/SED/InputCollector ARTIQ generato da V2.10 e il Wishbone MMIO.
Il nuovo decodificatore inoltra gli eventi ai driver DC48, Urukul, Sampler e 2118.
Le immagini dei registri DC/DDS sono ingressi staged del top: non ancora collegate al banco MMIO Ibex.
Un solo dispatcher / un evento alla volta; niente simultaneità cross-board garantita.
Eventi rifiutati per configurazione, occupazione, dati non validi: errore sticky MMIO bit 4.
Nessuna uscita RF, laser o fornetto realmente abilitata. Non collegare all'hardware.
## Urukul
Board 0 RF (DDS12, singolo EEM); board 1/2/3 (DDS0..3,4..7,8..11), dual EEM.
Clock nominale FPGA 125 MHz, SPI 7.8125 MHz, modo 0, selezione CPLD codificata 4..7,
CS continuo durante una scrittura profilo 0 AD9910 di 72 bit:
0x0e, 2 bit riservati zero, ASF14, POW16, FTW32. Clock DDS 1 GHz ipotizzato.
Il trasferimento seriale prepara il registro, IO_UPDATE è un evento RTIO separato
che aggiorna l'intera scheda; pending e committed sono solo stato digitale.
La seconda EEM rende disponibili i 4 switch TTL; maschera candidata solo su canali committed.
Non implementati init PLL/CFR, CPLD CFG24/52, attenuatori, MISO/readback, calibrazione,
SYNC_CLK/IO_UPDATE fine alignment, XDC/LVDS e qualificazione interlock. Configured è un
ingresso esterno di test, non un'autoconfigurazione. La SPI effettiva non è ancora qualificata.
## Sampler
Impulso CNV 4 cicli, attesa 60 cicli, 128 bit ADC seriali (8 parole da 16 bit, raw, CH7..0).
PGIA, configurazione, conversione in volt e PHY non inclusi; monitor raw non è ancora MMIO.
## DC / SPAD / forno
Preload DC già testato V2.22; ARM accetta offset positivo da TSC osservato al dispatch
(non dal timestamp nominale). LDAC indipendente. Finestra SPAD con contatore saturante,
InputCollector riceve ID dello ione; conteggio disponibile come uscita del top, non ancora
MMIO. Il fornetto resta una richiesta candidata con tre interlock sincronizzati.
## Fonti
- ARTIQ Urukul driver: https://m-labs.hk/artiq/manual/_modules/artiq/coredevice/urukul.html
- AD9910 driver: https://m-labs.hk/artiq/manual/_modules/artiq/coredevice/ad9910.html
- Sampler: https://m-labs.hk/artiq/manual/_modules/artiq/coredevice/sampler.html
- Gateware: https://github.com/m-labs/artiq (commit pin in workflow).
- EEM allocation: ../v222/eem.csv. Simulation only: GitHub Actions interfaces223.yml.
