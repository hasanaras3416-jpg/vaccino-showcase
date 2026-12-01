# SEM-G4 firmware build
#   make test        host unit + software-in-the-loop tests (gcc)
#   make driver      STM32G474 motor driver firmware  (arm-none-eabi-gcc)
#   make vehicle     STM32F103 vehicle controller firmware
#   make all         everything
# Third-party sources: run ext/fetch.sh once (or set EXT=/path/to/sources).

EXT      ?= ext
BUILD    := build
CC_HOST  := gcc
CC       := arm-none-eabi-gcc
OBJCOPY  := arm-none-eabi-objcopy
SIZE     := arm-none-eabi-size

HOST_CFLAGS := -std=c11 -O2 -Wall -Wextra -Werror -g
ARM_COMMON  := -std=c11 -Os -g3 -Wall -Wextra -ffunction-sections -fdata-sections -fno-common

# ---------------------------------------------------------------- host tests
CORE_SRC := common/sem_proto.c driver/core/mc.c vehicle/core/vc.c
HDRS     := $(wildcard common/*.h driver/core/*.h driver/board/*.h vehicle/core/*.h sim/*.h)
test: $(BUILD)/test_proto $(BUILD)/test_sil $(BUILD)/test_units $(BUILD)/gen_vectors
	./$(BUILD)/test_proto
	./$(BUILD)/test_units
	./$(BUILD)/test_sil
	python3 tools/test_cross.py $(BUILD)/gen_vectors
	python3 tools/plot_svg.py $(BUILD)/drive_cycle.csv docs/drive_cycle.svg

$(BUILD)/test_proto: sim/test_proto.c common/sem_proto.c $(HDRS) | $(BUILD)
	$(CC_HOST) $(HOST_CFLAGS) -o $@ $(filter %.c,$^) -lm
$(BUILD)/test_sil: sim/test_sil.c sim/plant.c $(CORE_SRC) $(HDRS) | $(BUILD)
	$(CC_HOST) $(HOST_CFLAGS) -o $@ $(filter %.c,$^) -lm
$(BUILD)/gen_vectors: sim/gen_vectors.c common/sem_proto.c vehicle/core/vc.c $(HDRS) | $(BUILD)
	$(CC_HOST) $(HOST_CFLAGS) -o $@ $(filter %.c,$^)
$(BUILD)/test_units: sim/test_units.c driver/board/ntc.c driver/board/hall_store.c $(CORE_SRC) $(HDRS) | $(BUILD)
	$(CC_HOST) $(HOST_CFLAGS) -o $@ $(filter %.c,$^) -lm

# ------------------------------------------------------------ STM32G474 driver
G4_DEFS  := -DSTM32G474xx -DUSE_FULL_LL_DRIVER
G4_FLAGS := -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard
G4_INC   := -I$(EXT)/CMSIS_5/CMSIS/Core/Include -I$(EXT)/cmsis_device_g4/Include -I$(EXT)/stm32g4xx_hal_driver/Inc
G4_SRC   := driver/app/main.c driver/board/board.c driver/board/ntc.c driver/board/hall_store.c \
            driver/core/mc.c common/sem_proto.c \
            $(EXT)/cmsis_device_g4/Source/Templates/system_stm32g4xx.c \
            $(EXT)/stm32g4xx_hal_driver/Src/stm32g4xx_ll_usart.c \
            $(EXT)/stm32g4xx_hal_driver/Src/stm32g4xx_ll_rcc.c
G4_ASM   := $(EXT)/cmsis_device_g4/Source/Templates/gcc/startup_stm32g474xx.s

driver: $(BUILD)/sem_g4_driver.bin
$(BUILD)/sem_g4_driver.elf: $(G4_SRC) $(G4_ASM) driver/stm32g474re.ld $(HDRS) | $(BUILD)
	$(CC) $(ARM_COMMON) $(G4_FLAGS) $(G4_DEFS) $(G4_INC) -Tdriver/stm32g474re.ld \
	  -Wl,--gc-sections -Wl,-Map=$(BUILD)/sem_g4_driver.map --specs=nano.specs --specs=nosys.specs \
	  -o $@ $(G4_SRC) $(G4_ASM) -lm
	$(SIZE) $@
$(BUILD)/sem_g4_driver.bin: $(BUILD)/sem_g4_driver.elf
	$(OBJCOPY) -O binary $< $@

# ----------------------------------------------------- STM32F103 vehicle unit
F1_DEFS  := -DSTM32F103xB -DUSE_FULL_LL_DRIVER
F1_FLAGS := -mcpu=cortex-m3 -mthumb
F1_INC   := -I$(EXT)/CMSIS_5/CMSIS/Core/Include -I$(EXT)/cmsis_device_f1/Include -I$(EXT)/stm32f1xx_hal_driver/Inc
F1_SRC   := vehicle/app/main_f103.c vehicle/core/vc.c common/sem_proto.c \
            $(EXT)/cmsis_device_f1/Source/Templates/system_stm32f1xx.c \
            $(EXT)/stm32f1xx_hal_driver/Src/stm32f1xx_ll_usart.c \
            $(EXT)/stm32f1xx_hal_driver/Src/stm32f1xx_ll_rcc.c
F1_ASM   := $(EXT)/cmsis_device_f1/Source/Templates/gcc/startup_stm32f103xb.s

vehicle: $(BUILD)/sem_vehicle_f103.bin
$(BUILD)/sem_vehicle_f103.elf: $(F1_SRC) $(F1_ASM) vehicle/stm32f103c8.ld $(HDRS) | $(BUILD)
	$(CC) $(ARM_COMMON) $(F1_FLAGS) $(F1_DEFS) $(F1_INC) -Tvehicle/stm32f103c8.ld \
	  -Wl,--gc-sections -Wl,-Map=$(BUILD)/sem_vehicle_f103.map --specs=nano.specs --specs=nosys.specs \
	  -o $@ $(F1_SRC) $(F1_ASM) -lm
	$(SIZE) $@
$(BUILD)/sem_vehicle_f103.bin: $(BUILD)/sem_vehicle_f103.elf
	$(OBJCOPY) -O binary $< $@

capability: $(BUILD)/capability
	./$(BUILD)/capability
$(BUILD)/capability: sim/capability.c sim/plant.c driver/core/mc.c common/sem_proto.c $(HDRS) | $(BUILD)
	$(CC_HOST) $(HOST_CFLAGS) -o $@ $(filter %.c,$^) -lm

all: test driver vehicle

$(BUILD):
	mkdir -p $(BUILD)

clean:
	rm -rf $(BUILD)

.PHONY: test driver vehicle all clean capability
