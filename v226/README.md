# V2.26a — typed, single-owner driver
Portable C driver over the V2.25 MMIO contract; a host fixture verifies argument
bounds, 64-bit timestamp rollover, DC and DDS staging, ADC/SPAD data, timeout and
sticky software fault. This is not yet a FreeRTOS port and not an independent
hardware safety mechanism. Timeout/fault prevents further software submissions
but does not revoke already queued hardware events; external interlock remains
mandatory. MMIO callbacks must not be shared by multiple producers.
Next: FreeRTOS single-owner task/queue and actual Ibex regression, then MicroPython.
