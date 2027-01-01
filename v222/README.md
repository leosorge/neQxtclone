# V2.22 — consolidamento EEM e precaricamento DC
Decisione: 3 DAC81416 su una scheda 48 canali, 1 EEM (6 coppie
logiche, due riservate). EEM 9 condivisa fra SPAD e fornetto su 2118,
gruppi 4 IN/4 OUT. Fornetto con regolatore autonomo e interlock
indipendente, non veicolare il codice di corrente V2.21 tramite TTL.
Tre Urukul laser dual-EEM; Urukul RF single; Sampler standalone.
Totale 10 di 12; 2 libere. Non SU-Servo e non pinout fisico validato.
Nessun attuatore fisico abilitato.

Il nuovo DC222 separa preload dall'arm: snapshot 48 parole, tre SDI
in parallelo, 16 frame a 24 bit. Il timestamp è accettato soltanto a
preload terminato e se futuro; al fronte clock corrispondente a now_tick
LDAC diventa basso. Ack done al termine del pulse di 8 tick. Se richiesta
anticipata/scaduta, overlap o perdita permit/configured: fault latched,
nessun nuovo LDAC sino al reset. L'interlock dopo LDAC non può annullare
un aggiornamento già avvenuto. Il modello usa clock e timestamp
sincroni, monotoni e senza wrap durante l'esperimento. Non è integrato
al TSC/SED RTIO legacy o al firmware: handshake esterno di prova.
DAC inizializzati in modalità sincrona (flag configured), CRC off,
SPI a 7.8125 MHz nominali su clock 125 MHz. Non implementa readback,
livelli LVDS, terminazioni, alimentazioni, settling o protezione hardware.
Tempo digitale misurato in sim, non hardware. RF e laser restano
inibiti; non contiene ancora le interfacce Urukul CPLD/FPGA o ADC.
I quattro ingressi TTL sono SPAD condizionato, corrente OK, temperatura
OK e watchdog OK; ingressi sincronizzati su 2 FF. L'uscita candidata
oven_enable è logica di simulazione, il vettore TTL fisico resta zero.
Gli impulsi SPAD devono essere condizionati per CDC; nessuna garanzia
sul conteggio di impulsi originali stretti. L'interlock indipendente
deve agire direttamente sulla reale alimentazione. Non cablare.
Sorgenti tecniche: https://www.ti.com/lit/ds/symlink/dac81416.pdf ,
https://m-labs.hk/docs/sinara-datasheets/4410-4412.pdf ,
https://m-labs.hk/docs/sinara-datasheets/5108.pdf ,
https://m-labs.hk/docs/sinara-datasheets/2118-2128.pdf
