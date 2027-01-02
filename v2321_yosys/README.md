# V2.32.2 — controlled cost of PMP (synthesis only)
Compare full optimized SoC with PMP disabled versus four locked TOR regions
enabled. Same V2.32.1 protected firmware image, built once in one job;
PMP-off is a synthesis control, not a bootable configuration. All other
RTL input hashes must match. XC7 mapping follows V2.30 (Yosys/slang,
flatten, no I/O pads or clock buffers), and produces EDIF and resource
reports. Counts are nominal device resources, not placed/routed utilization.
The V2.32.1 Bell simulation independently established the protected
configuration's boot and fault-probe behavior.
