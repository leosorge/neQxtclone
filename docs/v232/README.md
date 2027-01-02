# V2.32 — programmazione del processore virtuale

Un firmware unico RV32 per Ibex e FreeRTOS, con la stessa RTL ottimizzata
V2.30, esegue un sorgente MicroPython selezionato al runtime. Il programma
UTF-8 (1–4096 byte) è inserito nella RAM iniziale dal caricatore host.
Non è una compilazione Python sul PC, né una sostituzione del codice con
una traccia precalcolata. Il processore legge il sorgente, lo compila con
MicroPython, esegue i comandi e produce il piano RTIO; il servizio FreeRTOS
rimane l'unico proprietario dei registri RTIO.

`v232/run.sh <ibex> <freertos> <micropython>`: compila il firmware e il
simulatore una volta; prova Bell, XX, rotazioni, OpenQASM, indirizzo non
mappato, errore sintattico e timeout. I file osservati comprendono seriale
UART decodificata 8N1, parole SPI dei profili DDS, maschere/durate/timestamp
RTIO e conteggi SPAD sintetici. I segnali fisici restano inibiti.

Per un programma personale, usa il workflow
[Run workflow](https://github.com/leosorge/neQxtclone/actions/workflows/soc232.yml)
con `program_b64` (generabile dal laboratorio). Scarica l'artefatto
v232-observed e importa custom/observed.json nel laboratorio.
È un job CI separato: nessun token GitHub viene conservato nel sito.
Il caso personalizzato non esegue il codice su CPython host, né ha una
traccia attesa indipendente: riporta il risultato osservato.
Il firmware minimalista non supporta floating point, interi arbitrari,
import esterni o il modello statevector. Ioni mappati q0 e q1; q2–q11
solo nel modello matematico. QV-12 e QV-XX sperimentali ancora aperti.
