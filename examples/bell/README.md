# Esercizio Bell — test su Ibex simulato
I due script sono quelli scaricabili dal sito, con una correzione al PRNG
per il port senza longint: la moltiplicazione modulare è suddivisa in
byte preservando esattamente il risultato modulo 65536.
Il workflow esegue il firmware V2.17 e le sue regressioni, poi i due
sorgenti MicroPython dentro la VM RV32IMC dopo il disarmo simulato.
Il testbench Verilator decodifica l'UART e confronta i quattro risultati
attesi e le due timeline stampate (139 e 155 eventi). Gli eventi del
controller non aumentano durante l'esercizio. La timeline X viene
compilata, non eseguita come impulso RTIO.
Nessuna FPGA fisica o trappola è utilizzata.
