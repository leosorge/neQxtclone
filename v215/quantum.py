"""neQxt V2.15: MicroPython-compatible logical compiler, no physical backend.

Angles are integers in units pi/4096. RX/RY/RZ and XX use exp(-i angle P/2).
RZ is a virtual-frame candidate; calibration is deliberately not assumed.
"""
PI = 4096
MAX_OPS = 192

class QuantumProgram:
    def __init__(self, n=12):
        if type(n) is not int or n < 1 or n > 12:
            raise ValueError("qubit count 1..12")
        self.n = n
        self._ops = []

    def _q(self, q):
        if type(q) is not int or q < 0 or q >= self.n:
            raise ValueError("qubit index")

    def _pair(self, a, b):
        self._q(a)
        self._q(b)
        if a == b:
            raise ValueError("distinct qubits required")

    def _angle(self, a):
        if type(a) is not int or a < -8*PI or a > 8*PI:
            raise ValueError("integer angle in pi/4096 units")

    def _add(self, ops):
        if len(self._ops) + len(ops) > MAX_OPS:
            raise ValueError("program too long")
        self._ops.extend(ops)

    def native(self):
        return tuple(self._ops)

    def rx(self, q, angle):
        self._q(q)
        self._angle(angle)
        self._add((("RX", q, angle),))

    def ry(self, q, angle):
        self._q(q)
        self._angle(angle)
        self._add((("RY", q, angle),))

    def rz(self, q, angle):
        self._q(q)
        self._angle(angle)
        self._add((("RZ", q, angle),))

    def xx(self, a, b, angle):
        self._pair(a, b)
        self._angle(angle)
        self._add((("XX", a, b, angle),))

    # Pauli sigma matrices, equivalent modulo a global phase.
    def x(self, q):
        self.rx(q, PI)
    def y(self, q):
        self.ry(q, PI)
    def z(self, q):
        self.rz(q, PI)

    sigma_x = x
    sigma_y = y
    sigma_z = z

    # Chronological list; Ry(pi/2) Rz(pi) = -i H.
    def _h(self, q):
        return [("RZ", q, PI), ("RY", q, PI//2)]

    def h(self, q):
        self._q(q)
        self._add(self._h(q))

    # CZ = Rz(a,pi/2) Rz(b,pi/2) Rzz(-pi/2) up to global phase.
    # Rotate XX into ZZ with opposite chronological Ry pulses.
    def _cz(self, a, b):
        return [("RY", a, -PI//2), ("RY", b, -PI//2),
                ("XX", a, b, -PI//2),
                ("RY", a, PI//2), ("RY", b, PI//2),
                ("RZ", a, PI//2), ("RZ", b, PI//2)]

    def _cx(self, a, b):
        return self._h(b) + self._cz(a,b) + self._h(b)

    def cnot(self, a, b):
        self._pair(a,b)
        self._add(self._cx(a,b))

    def toffoli(self, a, b, t):
        self._pair(a,b)
        self._pair(a,t)
        self._pair(b,t)
        # Exact CCX decomposition up to a global phase; T/Tdg = Rz(+-pi/4).
        # Build locally; no partial mutation if maximum length is exceeded.
        p = PI//4
        ops = self._h(t)
        ops += self._cx(b,t)
        ops += [("RZ",t,-p)]
        ops += self._cx(a,t)
        ops += [("RZ",t,p)]
        ops += self._cx(b,t)
        ops += [("RZ",t,-p)]
        ops += self._cx(a,t)
        ops += [("RZ",b,p),("RZ",t,p)]
        ops += self._h(t)
        ops += self._cx(a,b)
        ops += [("RZ",a,p),("RZ",b,-p)]
        ops += self._cx(a,b)
        self._add(ops)

    # Symbolic experiment requests, not calibrated pulse sequences.
    def load(self):
        self._add((("LOAD",self.n),))

    def cool(self, mode="doppler"):
        if mode not in ("doppler","sideband"):
            raise ValueError("cooling mode")
        self._add((("COOL",mode),))

    def prepare(self):
        self._add((("PREPARE_ZERO",self.n),))

    def shuttle(self, q, zone):
        self._q(q)
        if type(zone) is not str or len(zone)<1 or len(zone)>24:
            raise ValueError("symbolic zone name")
        self._add((("SHUTTLE",q,zone),))

    def measure(self, q):
        self._q(q)
        self._add((("MEASURE",q),))

    def summary(self):
        single=0
        entangle=0
        sequence=0
        measurement=0
        for op in self._ops:
            name=op[0]
            if name in ("RX","RY","RZ"):
                single+=1
            elif name=="XX":
                entangle+=1
            elif name=="MEASURE":
                measurement+=1
            else:
                sequence+=1
        return (self.n,single,entangle,sequence,measurement)

    def run(self):
        # No uncalibrated translation to actual laser/DAC/RTIO settings.
        raise RuntimeError("no calibrated quantum backend")
