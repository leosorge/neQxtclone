CROSS_COMPILE = riscv64-unknown-elf-
CFLAGS += -specs=picolibc.specs -march=rv32imc_zicsr -mabi=ilp32
include $(MICROPYTHON_TOP)/ports/embed/embed.mk
