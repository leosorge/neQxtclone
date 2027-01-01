# V2.17 — timeline continua e profili di calibrazione
Solo simulazione digitale, non software per comandare laser/trappole reali.
Ibex, FreeRTOS, MicroPython, UART e RTIO RTL V2.14 restano invariati.

- calibration.py: schema versionato, provenance SYNTHETIC_ONLY, valori
  separati per 12 singole rotazioni, 12 letture SPAD, una sola coppia XX
  (0,1), due zone DC e parametri delle fasi di preparazione.
  Le frequenze sono codici DDS fittizi, non mappatura ottica o frequenze
  fisiche. Il profilo DC è ancora due frame di due canali, non potenziali.
  Mancanze o profili non sintetici sono rifiutati prima dell'esecuzione.
- backend.py: converte l'intero programma in eventi con offset globali
  rispetto a un solo epoch RTIO. RZ virtuali modificano i frame; durata
  e offset fase per ione sono dimostrativi. La coppia XX ha parametri
  specifici, non un gate Mølmer–Sørensen fisicamente calibrato.
- sim_backend.c: valida e accoda fino a 192 eventi complessivi, con un
  massimo di 14 in volo nella coda RTIO. Usa un unico orologio hardware,
  non richiama l'interprete durante l'esecuzione. Rileva deadline perse,
  errori RTIO e interlock; disarma in caso di errore durante la sequenza.
  Nessuna certificazione safety o garanzia hard real-time.
  I risultati SPAD sono raccolti mentre la timeline continua.
  L'harness abilita l'esecutore esclusivamente durante il test, non UART.
- fixture: preparazione, shuttling, H(0), CNOT(0,1), MEASURE 0/1.
  15 blocchi, 139 eventi, 5 frame virtuali; 16384 tick di margine
  deterministico fra blocchi, 243024 tick fra primo e ultimo evento.
  Non è un'esecuzione senza pause: sono pause pianificate, non jitter di Python.
- test: confronto di tutti gli offset globali reali registrati da Verilator
  e del valore di latenza costante (4 tick, rilevato nella V2.16).
  SPAD simulato da impulsi artificiali, non una misura quantistica.
  Regressione V2.15 matematica, V2.14 UART, interlock di fine prova.
  Non è stato testato un arresto in ogni punto di una timeline in corso.

I parametri sintetici non sono esportabili come calibrazioni fisiche.
Serviranno misure Rabi, frequenze modi, indirizzamento AOD, soluzioni DC
e caratterizzazione SPAD, oltre al bitstream definitivo.
