"""Esercizio neQxtclone: Bell vs miscela classica — MicroPython/CPython.
Solo interi, senza numpy, float, complex, hardware o moduli esterni.
Ordine degli stati: 00, 01, 10, 11 (q0 a sinistra).
Un H viene rappresentato senza 1/sqrt(2): il denominatore comune
si ricava dalla norma. Funziona per questo piccolo circuito reale.
"""

LABELS = ("00", "01", "10", "11")

def h(a, q):
    out = list(a)
    mask = 2 if q == 0 else 1
    for i in range(4):
        if not i & mask:
            j = i | mask
            out[i] = a[i] + a[j]
            out[j] = a[i] - a[j]
    return out

def cnot(a):
    # q0 controllo, q1 bersaglio: scambia 10 e 11.
    return [a[0], a[1], a[3], a[2]]

def weights(a, basis):
    if basis == "X":
        a = h(h(a, 0), 1)
    elif basis != "Z":
        raise ValueError("base X o Z")
    return [x*x for x in a]

def distribution(state, basis):
    if state == "Bell":
        a = cnot(h([1, 0, 0, 0], 0))
        w = weights(a, basis)
    elif state == "Miscela":
        # Media incoerente equiprobabile di |00> e |11>.
        u = weights([1, 0, 0, 0], basis)
        v = weights([0, 0, 0, 1], basis)
        w = [u[i]+v[i] for i in range(4)]
    else:
        raise ValueError("stato non riconosciuto")
    return w, sum(w)

def shots(w, denom, n=256, seed=217):
    # PRNG deterministico per ripetere l'esercizio (non casualita quantistica).
    # I denominatori di questo esercizio sono potenze di 2 e <= 16.
    out = [0]*4
    for _ in range(n):
        # Equivalente modulo 65536, ma senza intermedi > 30 bit:
        # richiesto dal port RV32 privo di interi lunghi.
        seed = (25173*(seed & 255) + (85*(seed >> 8) << 8) + 13849) & 65535
        r = (seed*denom)//65536
        for i in range(4):
            if r < w[i]:
                out[i] += 1
                break
            r -= w[i]
    return out

def correlation(w, d):
    # <ZZ> o <XX>: +1 stessi bit, -1 bit diversi.
    return w[0]+w[3]-w[1]-w[2], d

def run():
    for state in ("Bell","Miscela"):
        for basis in ("Z","X"):
            w,d = distribution(state,basis)
            print(state, "BASE", basis)
            print("  esiti:", LABELS)
            print("  probabilita:", [str(x)+"/"+str(d) for x in w])
            print("  256 misure simulate:", shots(w,d))
            print("  correlazione (numeratore, denominatore):",correlation(w,d))
    w,d = distribution("Bell","Z")
    assert w[0]*2==d and w[3]*2==d and w[1]==w[2]==0
    w,d = distribution("Bell","X")
    assert correlation(w,d)==(d,d)
    w,d = distribution("Miscela","X")
    assert w[0]==w[1]==w[2]==w[3] and correlation(w,d)==(0,d)
    print("PASS: Bell e miscela distinguibili in base X")

if __name__ == "__main__":
    run()
