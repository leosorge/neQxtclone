# V2.21 — interfacce digitali preliminari, non bitstream
Integra i segnali del banco registri V2.7–V2.19 con un adapter RTL.
Non modifica la firmware o la timeline V2.19 finché non è disponibile
la semantica di pre-caricamento e conferma fisica. RF e laser restano
forzati a zero; non collegare a componenti reali.
## EEM (ipotesi)
10 porte di 12 in single-EEM mode; 2 riserve. Nuovo Urukul RF dedicato
(1 di 4 canali utilizzati); costo non aggiornato. 3 Urukul laser da 4.
Su schede che richiedono 2 EEM, la mappa dovrà cambiare; la sincronizzazione
e SU-Servo non sono implementati. Pinout e livelli elettrici non scelti.
## DC
3 chip DAC81416 in parallelo, 16 canali ciascuno, 24-bit write a indirizzo
0x10–0x1f, clock nominale 7.8125 MHz (125 MHz / 16),
campionamento cadente, CS/LDAC comuni logici. 48 parole in 16 frame.
LDAC si attiva una sola volta, dopo trasmissione completa dello snapshot.
Presuppone DAC inizializzati da futuro driver (CRC off, SYNCCONFIG=FFFF,
range e power-up non implementati). Flag configured è contratto di test,
non prova di readback. LDAC non garantisce simultaneità analogica.
Overlap, interlock o perdita configured abortiscono e latched fault
richiede reset. Il buffer parziale va riscritto dopo nuova qualifica.
La finestra da 80 tick usata in V2.17 non basta: circa 51.5 us per frame
globale, oltre al settling; necessaria prossima revisione del sequenziatore.
## RF / Laser
13 payload AD9910 (12 laser, 1 RF), sequenziali su handshake:
8-bit scrittura profilo 0, 2 bit zero, ASF 14, POW 16, FTW 32.
FTW = floor(f/1GHz * 2^32), calcolato con 32 raddoppi interi.
Ampiezza relativa 16-bit ridotta a 14 bit, RF ampiezza zero di test.
Freq <400 MHz, nessuna certezza di clock effettivo senza inizializzazione.
Frame esatto a livello chip; NON il protocollo CPLD/EEM Urukul.
ready è ricezione del payload, non IO_UPDATE né ack hardware.
RF gate e laser gate hardwired 0; niente commutazione AOM/AOD reale.
Sampler: ingresso digitale monitor_sample/valid, driver ADC SPI mancante.
## Fornetto / SPAD
Command code fornetto e inibizione con temperatura/corrente/watchdog,
regolatore/circuito di potenza e protezione indipendente non implementati.
SPAD: ricezione condizionata e sincronizzata a 125 MHz, edge detection,
conteggio nel banco V2.19. Impulsi originali potenzialmente stretti: serve
traslatore + pulse stretcher o contatore asincrono validato; non connettere
il TTL direttamente all'Artix. Test usa impulsi condizionati di 32 ns.
## Test
Verilator, Icarus e Yosys (adapter separato, non aggiungere ingenuamente
alle risorse del SoC: le nuove funzioni vanno sintetizzate insieme).
Test include il vero banco di registri, ma non CPU/FreeRTOS o RTIO
fisico; il software V2.19 non è pronto a rispettare le nuove latenze.
## Riferimenti
- https://www.ti.com/lit/ds/symlink/dac81416.pdf
- https://www.analog.com/media/en/technical-documentation/data-sheets/ad9910.pdf
- https://m-labs.hk/docs/sinara-datasheets/4410-4412.pdf
- https://m-labs.hk/docs/sinara-datasheets/5108.pdf
- https://www.hamamatsu.com/content/dam/hamamatsu-photonics/sites/documents/99_SALES_LIBRARY/ssd/c13001-01_kacc1207e.pdf
