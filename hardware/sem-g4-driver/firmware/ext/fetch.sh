#!/usr/bin/env bash
# Fetch third-party sources (not stored in this repository):
#   ST CMSIS device headers + LL drivers (BSD-3-Clause), ARM CMSIS core headers (Apache-2.0)
set -euo pipefail
cd "$(dirname "$0")"
clone() { [ -d "$2" ] || git clone -q --depth 1 "https://github.com/$1" "$2"; }
clone STMicroelectronics/cmsis_device_f4 cmsis_device_f4
clone STMicroelectronics/stm32f4xx_hal_driver stm32f4xx_hal_driver
clone STMicroelectronics/cmsis_device_f1 cmsis_device_f1
clone STMicroelectronics/stm32f1xx_hal_driver stm32f1xx_hal_driver
if [ ! -d CMSIS_5 ]; then
  git clone -q --depth 1 --filter=blob:none --sparse https://github.com/ARM-software/CMSIS_5
  (cd CMSIS_5 && git sparse-checkout set CMSIS/Core/Include)
fi
echo "ext ready"
