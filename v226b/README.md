# V2.26b — FreeRTOS driver integration
Actual pinned FreeRTOS port, static four-entry request queue, two client tasks
with separate reply queues, one driver task (sole MMIO producer), background
task and timer preemption. Firmware calls V2.26a DC/ADC/SPAD and checks refusal
of uninitialized DDS and out-of-range ion; UART, external IRQ, and latched
interlock are part of the integrated simulation. DDS board initialization
remains a separate V2.25a RTL regression. No actuator outputs enabled.
CI pending; actual hardware still unvalidated. No task cancellation of queued
RTIO events; independent interlock required.
