# neQxtclone V2.18 — gemello digitale fisico ridotto (12 Ca-40+)

Modello classico di moto secolare, non replica CAD Gen1. Non aziona hardware,
non calibra i volt del DAC, non altera V2.17 e non pretende di simulare un
gate laser o uno stato elettronico quantistico. Eseguire in Python 3.12:

    pip install -r v218/requirements.txt
    python v218/test_twin.py
    python v218/report.py build/v218

Aprire build/v218/neQxt_V2.18_Gemello.html (standalone, nessun CDN).
JSON e CSV contengono equilibri, 36 modi, traiettorie e 38 coefficienti DC.
Il workflow GitHub Actions produce gli stessi file in un artifact.

## Modello
Assunzioni (non dati Gen1): 19 elettrodi per fila, 2 file simmetriche,
passo 200 µm, semidistanza 150 µm, fattore di efficienza DC 0,2,
RF 34 MHz (picco equivalente 53,16 V nel quadrupolo ideale), q=0,25,
curvatura assiale locale 0,35 MHz, spostamento 200 µm. I 4 compensatori
e 6 riserve di V2.17 non sono modellati. La configurazione è un
equivalente ipotetico, non la geometria a 76 DC citata nel reverse engineering iniziale.

RF: U_rf=m*omega_rf²*(y²+z²)/2, omega_rf=|q|*Omega/(2*sqrt(2)).
q = 2 e Vpeak/(m r0² Omega²), convenzione phi_RF=Vpeak*(y²-z²)/(2 r0²).
Dimensioni reali, fattore geometrico, risonatore e micromoto non noti.
DC: phi_j=alpha*d*V_j/|r-R_j|, 38 sorgenti esterne a punti, harmonic proxy.
Ogni coppia speculare usa lo stesso coefficiente; least-norm regolarizzata
impone gradiente assiale nullo, curvatura locale, derivata cubica nulla
e curvatura radiale simmetrica al centro. Laplace rispettata localmente,
non condizioni al contorno elettrodiche BEM/FEM. Nessuna garanzia di
profondità della trappola o stabilità globale; 21 posizioni testate.

Energia totale = RF + e*somma(phi_j) + somma_i<j e²/(4*pi*eps0*r_ij).
Gradiente analitico, equilibrio lungo asse, Hessiano completo 36x36,
modi ottenuti diagonalizzando i tre blocchi (simmetria lineare).
Shuttling: traiettoria centro quintica, 201 profili DC interpolati
cubic spline, DOP853 per equazioni del moto assiale di tutti gli ioni,
inizio/fine a riposo del centro richiesto. Energia residua armonica
calcolata dai vettori propri finali e divisa per hbar*omega_k:
quanti equivalenti classici, non misura di popolazione quantistica.
Il test di convergenza raddoppia i frame (201->401).

## Fonti metodologiche
- D.F.V. James, *Quantum dynamics of cold trapped ions*, arXiv:quant-ph/9702053
  https://arxiv.org/abs/quant-ph/9702053
- V. Kaushal et al., *Shuttling-based trapped-ion quantum information processing*,
  AVS Quantum Science 2, 014101 (2020), https://doi.org/10.1116/1.5126186
- Todaro, *Improved State Detection and Transport of Trapped Ion*, NIST,
  https://www.nist.gov/system/files/documents/2022/04/14/SusannaTodaro_2020.pdf
Queste fonti non attestano le quote o i parametri del modello.
## Limiti
Niente micromoto RF, campi residui 3D misurati, riscaldamento stocastico,
raffreddamento dinamico, risoluzione e tempi dei DAC, filtri analogici,
ottica, splitting/merging o gate Mølmer–Sørensen. Il 100 µs è un risultato
della simulazione, non una durata ottimale verificata di neQxt.
Le tensioni proxy non sono trasferibili a V2.17 o alla scheda fisica.
