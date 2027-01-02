# V2.33 — 12-ion sequential digital addressing
Candidate conceptual topology: reuse the existing 12 DDS laser channels
as six pairs time-multiplexed among 12 logical ion positions. Pair q%6,
logical selector 1<<q (RTIO event 0x9040); q0/q1 XX keeps mask 3.
No new DDS boards/EEM or actual optical hardware is assumed. The explicit
logical candidate output must match the programmed physical DDS mask.
The RTL rejects nonzero gate masks incompatible with the selected ion(s),
selection while gate/window active, invalid selectors, and SPAD requests
that disagree with active optical selection. Physical gates remain zero.
Readout uses the existing single TTL input via a conceptual external
sequential ROI selector. The C++ frontend produces deterministic q+1
counts for selected ROI q, not a physical detector or quantum outcome.
Actual frontend/AOD and optical switch routing, beam alignment, timing
and calibration are not verified; no claim of physical addressing.
Firmware returns 12 counts in order; unmeasured entries are zero.
Verification: 12 distinct rotations, alternating aliased DDS pairs,
reverse-order readout; q11-only isolation; protected Bell and OpenQASM
regressions; unsupported XX pair, invalid ion, repeated measurement.
QV-12 digital fixture is the scope; full physical entanglement QV-XX
and actual hardware remain open. The older V2.32.3 custom workflow is
unchanged until V2.33 is verified and migrated.
