# V2.16 — sequenze RTIO dimostrative

Estensione V2.15: MicroPython compila porte e operazioni simboliche in eventi
digitali tipizzati; il firmware C li inserisce nella coda RTIO simulata.
Ibex, FreeRTOS, UART e RTL V2.14 restano invariati. Nessun bitstream o controllo
di laboratorio. I valori sono esclusivamente fixture sintetiche.

## Sequenza di prova
1. LOAD: RF richiesta ON, codice fornetto e ON, due slot ottici configurati,
   maschera ON/OFF, fornetto OFF (non è una sequenza termica realistica).
2. COOL: Doppler (due slot), sideband (tre slot), ciascuno configurato prima di ON/OFF.
3. PREPARE_ZERO: pompaggio ottico simbolico e azzeramento dei frame Z.
4. SHUTTLE: due frame DC, staging di due canali e commit atomico per frame;
   gli altri 46 codici non cambiano. Nessuna traiettoria o potenziale calcolato.
5. H(0), CNOT(0,1): decomposizione V2.15 in rotazioni e XX.
   RZ virtuale modifica il riferimento di fase senza impulso.
   RX/RY configurano due slot RF dimostrativi, XX quattro (due coppie
   bichromatiche simboliche). Nessun mapping ottico per indirizzare gli ioni,
   nessuna calibrazione Rabi, detuning, chiusura del moto o verifica di entanglement.
6. MEASURE(0), MEASURE(1): maschera di lettura, selezione SPAD, finestra,
   soglia, start, maschera OFF. Il testbench inietta impulsi artificiali:
   il conteggio atteso 80 non è una misura quantistica.

## RTIO
Tuple (tick relativo, tipo, canale, valore). Clock nominale 125 MHz (8 ns).
Massimo 14 eventi per batch, separazione >=80 tick, singola lane con coda 16.
Il compilatore genera 15 batch, 139 eventi, 5 RZ virtuali.
Ogni batch ha una base temporale nuova e un margine di 16384 tick; non si
garantisce la distanza tra batch, né coerenza di fase tra impulsi reali.
XX: 12 scritture di configurazione da 0 a 880 tick, mask=15 a 960,
mask=0 a 1920. Sono tempi di collaudo, non tempi di gate fisici.
RF di confinamento resta ON durante la prova fino alla caduta interlock.
L'esecutore C accetta solo eventi tipizzati e valori limitati, verifica contatori
e timestamp, e viene disabilitato prima della console. Non è un sistema safety
certificato. La UART resta attiva per compilazione/diagnostica.
