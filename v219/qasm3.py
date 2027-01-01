"""Small bounded OpenQASM 3 compiler; MicroPython, integer angles only."""
class QASMError(ValueError):
    pass

class _QASM:
    def __init__(self, source):
        if type(source) is not str or len(source)>4096:
            raise QASMError("source must be text <=4096 characters")
        self.s=source
        self.i=0
        self.t=""
        self.qregs={}
        self.cregs={}
        self.nq=0
        self.nc=0
        self.mapping=[]
        self.approx=0
        self.next()

    def fail(self,msg):
        raise QASMError(msg+" at character "+str(self.i))

    def next(self):
        s=self.s
        i=self.i
        while i<len(s):
            if s[i] in " \t\r\n":
                i+=1
            elif s[i:i+2]=="//":
                while i<len(s) and s[i]!="\n": i+=1
            elif s[i:i+2]=="/*":
                end=s.find("*/",i+2)
                if end<0: self.fail("unterminated comment")
                i=end+2
            else: break
        start=i
        if i==len(s):
            self.t=""
        else:
            c=s[i]
            i+=1
            if ("a"<=c<="z") or ("A"<=c<="Z") or c=="_":
                while i<len(s):
                    c=s[i]
                    if not (("a"<=c<="z") or ("A"<=c<="Z") or ("0"<=c<="9") or c=="_"): break
                    i+=1
            elif "0"<=c<="9":
                while i<len(s) and "0"<=s[i]<="9": i+=1
            elif c=='"':
                end=s.find('"',i)
                if end<0: self.fail("unterminated string")
                i=end+1
            elif c=="-" and s[i:i+1]==">":
                i+=1
            self.t=s[start:i]
        self.i=i

    def take(self,t):
        if self.t!=t: self.fail("expected "+t)
        self.next()

    def integer(self):
        t=self.t
        if not t or not ("0"<=t[0]<="9") or len(t)>5: self.fail("bounded integer required")
        v=int(t)
        if v>32768: self.fail("integer too large")
        self.next()
        return v

    def name(self):
        t=self.t
        if not t or not (("a"<=t[0]<="z") or ("A"<=t[0]<="Z") or t[0]=="_") or len(t)>32:
            self.fail("identifier required")
        self.next()
        return t

    def declare(self):
        kind=self.t
        self.next()
        size=1
        array=False
        if self.t=="[":
            self.next()
            size=self.integer()
            self.take("]")
            array=True
        name=self.name()
        if name in self.qregs or name in self.cregs or name in ("pi","measure","qubit","bit","barrier"):
            self.fail("duplicate or reserved register")
        self.take(";")
        if kind=="qubit":
            regs=self.qregs
            base=self.nq
        else:
            regs=self.cregs
            base=self.nc
        if size<1 or base+size>12: self.fail("register capacity 12")
        regs[name]=(base,size,array)
        if kind=="qubit": self.nq+=size
        else: self.nc+=size

    def ref(self,regs):
        name=self.name()
        if name not in regs: self.fail("unknown register "+name)
        base,size,array=regs[name]
        if self.t=="[":
            self.next()
            i=self.integer()
            self.take("]")
            if not array or i>=size: self.fail("register index")
            return [base+i]
        return list(range(base,base+size))

    def angle(self):
        sign=1
        if self.t in ("+","-"):
            if self.t=="-": sign=-1
            self.next()
        if self.t=="pi":
            a=1
            self.next()
            if self.t=="*":
                self.next()
                a=self.integer()
        else:
            a=self.integer()
            if self.t=="*":
                self.next()
                self.take("pi")
            elif a==0 and self.t==")":
                return 0
            else:
                self.fail("angle must be rational multiple of pi")
        b=1
        if self.t=="/":
            self.next()
            b=self.integer()
        if b==0 or a>8*b: self.fail("angle outside +/-8pi or zero denominator")
        value=a*4096
        if value%b: self.approx+=1
        return sign*((value+b//2)//b)

    def measure(self,qs,cs):
        if len(qs)!=len(cs): self.fail("measurement size mismatch")
        for q,c in zip(qs,cs):
            for oldq,oldc in self.mapping:
                if q==oldq or c==oldc: self.fail("repeated measurement")
            self.program.measure(q)
            self.mapping.append((q,c))

    def gate(self):
        g=self.name()
        angle=None
        if g in ("rx","ry","rz","p"):
            self.take("(")
            angle=self.angle()
            self.take(")")
        elif g not in ("id","x","y","z","h","s","sdg","t","tdg","sx","cx","cz","ccx","swap"):
            self.fail("unsupported gate "+g)
        if self.mapping: self.fail("only terminal measurement supported")
        operands=[self.ref(self.qregs)]
        while self.t==",":
            self.next()
            operands.append(self.ref(self.qregs))
            if len(operands)>3: self.fail("too many operands")
        self.take(";")
        q=self.program
        arity=3 if g=="ccx" else 2 if g in ("cx","cz","swap") else 1
        if len(operands)!=arity: self.fail("gate arity")
        if arity==1:
            for a in operands[0]:
                if g=="id": pass
                elif g=="x": q.x(a)
                elif g=="y": q.y(a)
                elif g=="z": q.z(a)
                elif g=="h": q.h(a)
                elif g=="sx": q.rx(a,2048)
                elif g=="s": q.rz(a,2048)
                elif g=="sdg": q.rz(a,-2048)
                elif g=="t": q.rz(a,1024)
                elif g=="tdg": q.rz(a,-1024)
                elif g=="rx": q.rx(a,angle)
                elif g=="ry": q.ry(a,angle)
                else: q.rz(a,angle)
        else:
            if len(operands[0])!=1 or len(operands[1])!=1 or (arity==3 and len(operands[2])!=1):
                self.fail("multi-qubit gates require scalar operands")
            a,b=operands[0][0],operands[1][0]
            if g=="cx": q.cnot(a,b)
            elif g=="cz":
                q._pair(a,b)
                q._add(q._cz(a,b))
            elif g=="swap":
                q.cnot(a,b)
                q.cnot(b,a)
                q.cnot(a,b)
            else: q.toffoli(a,b,operands[2][0])

    def parse(self):
        self.take("OPENQASM")
        self.take("3")
        if self.t==".":
            self.next()
            self.take("0")
        self.take(";")
        self.take("include")
        self.take('"stdgates.inc"')
        self.take(";")
        while self.t in ("qubit","bit"): self.declare()
        if not self.nq: self.fail("missing qubit declaration")
        self.program=QuantumProgram(self.nq)
        while self.t:
            if self.t in self.cregs:
                cs=self.ref(self.cregs)
                self.take("=")
                self.take("measure")
                qs=self.ref(self.qregs)
                self.take(";")
                self.measure(qs,cs)
            elif self.t=="measure":
                self.next()
                qs=self.ref(self.qregs)
                self.take("->")
                cs=self.ref(self.cregs)
                self.take(";")
                self.measure(qs,cs)
            elif self.t=="barrier":
                self.next()
                self.ref(self.qregs)
                while self.t==",":
                    self.next()
                    self.ref(self.qregs)
                self.take(";")
            else:
                self.gate()
        return self

def compile_qasm(source):
    return _QASM(source).parse()

def qasm_timeline(compiled, prepare=False):
    """Plan with synthetic V2.17 profiles only; never submit RTIO events."""
    q=QuantumProgram(compiled.nq)
    if prepare:
        q.load()
        q.cool()
        q.cool("sideband")
        q.prepare()
        q.shuttle(0,"logic")
    for op in compiled.program.native():
        if op[0]=="XX" and not ((op[1]==0 and op[2]==1) or (op[1]==1 and op[2]==0)):
            raise QASMError("XX pair absent from V2.17 fixture")
        q._add((op,))
    return compile_timeline(q,fixture_calibration())
