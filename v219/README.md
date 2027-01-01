# V2.19 — OpenQASM 3 front-end for neQxtclone

Subset statico, non implementazione completa di OpenQASM. Stessa RTL Kasli
V2 / Ibex / FreeRTOS / MicroPython e back-end sintetico V2.17. Nessun
collegamento a trappola reale. Il compilatore usa soltanto interi.

## Esempio
```qasm
OPENQASM 3.0;
include "stdgates.inc";
qubit[12] q;
bit[2] c;
h q[0];
cx q[0], q[1];
c[0] = measure q[0];
c[1] = measure q[1];
```

OpenQASM -> parser -> QuantumProgram V2.15 -> RX/RY/RZ/XX/MEASURE ->
timeline V2.17 (opzionale, sintetica). Bell: 13 primitive unitarie,
2 misure; con preparazione esplicita, 5 richieste di sequenza aggiuntive,
139 eventi RTIO, 15 blocchi, 5 aggiornamenti virtuali di fase.
La mappa di lettura conserva le destinazioni classiche, ma non produce
risultati sperimentali e non esegue il circuito.

### Sottoinsieme e limiti
- Header 3 o 3.0 e include esatto stdgates.inc obbligatori.
- qubit/bit scalari e array dichiarati all'inizio, max 12 ciascuno.
- x/y/z/h/id/s/sdg/t/tdg/sx/rx/ry/rz/p, cx/cz/ccx/swap.
  Le decomposizioni sono equivalenti a meno di fase globale.
- Angoli razionali di pi (pi, -pi/2, 3*pi/8, pi*3/8, 0), +/-8pi;
  arrotondamento simmetrico a pi/4096, errore massimo pi/8192 rad.
  Contatore approx indica gli angoli quantizzati in modo non esatto.
  Decimali, operatori generici, costanti simboliche non supportati.
- Broadcast su gate singolo; gate multi-qubit soltanto su operandi
  scalari o indicizzati (anche array di un elemento).
- Misure terminali con assegnamento o freccia; destinazioni e qubit unici.
- barrier verifica i riferimenti; non riordina istruzioni.
- Niente reset, condizioni, loop, gate utente, gphase, timing,
  modificatori, pulse calibration o import arbitrari.
- Sorgente <=4096 caratteri, <=192 primitive; timeline <=192 eventi.
- Solo coppia XX (0,1) ha un profilo numerico sintetico V2.17.
  GHZ12 e Toffoli sono compilabili logicamente, non pianificabili con
  questa fixture. run() resta bloccato; qasm_timeline non invia eventi.

## Test host
```
PYTHONPATH=v215:v217:v219 python v219/test_host.py
```
Il workflow qasm219 usa il vero interprete MicroPython sul core Ibex
simulato da Verilator, dopo aver eseguito la regressione V2.17.
Il marker UART QASM219_TARGET_PASS e il mailbox 0x21900001 verificano
il test e che il contatore RTIO resti 149 dopo l'interlock.

Riferimento linguaggio: https://openqasm.com/ (OpenQASM 3).
