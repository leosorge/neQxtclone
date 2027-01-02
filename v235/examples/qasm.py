q = compile_qasm("""OPENQASM 3.0;
include "stdgates.inc";
qubit[2] q;
bit[2] c;
h q[1];
cx q[1], q[0];
c = measure q;
""").program
print("QASM_USER")
