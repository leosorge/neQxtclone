# V2.32.3: protected runtime MicroPython programs
One build, many independent Verilator runs: the existing V2.32.1 Ibex PMP
firmware and executable are shared by all cases and verified by SHA-256.
The loader writes only the 4096-byte preboot source slot in the read-only,
non-executable ELF segment. Seven PMP boot markers are required for every
run, before MicroPython begins evaluating user code. No user source is
executed on the host. The suite includes an independently checked distinct
program sent through the Base64 decoder, the four existing valid fixtures,
two expected rejections and a timeout. The arbitrary manual input path
reports actual observed traces, not an independently predicted circuit.
The workflow is not privilege isolation, a secure sandbox, or a physical
controller. Timeout terminates Verilator; it is not a hardware watchdog.
The mapping remains two ions, q0 and q1, and SPAD counts are synthetic.
