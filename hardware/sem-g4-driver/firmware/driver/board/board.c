/*
 * SEM-G4 rev 0.3.1 board layer for STM32F407VGT6 (LL drivers).
 *
 * Pin map (tools/design.py, sheet "mcu"):
 *   PA8/PA9/PA10  TIM1_CH1/2/3  (AF1) -> PWM_A/B/C  -> IR2110S HIN (high = high-side FET on)
 *   PE8/PE10/PE12 TIM1_CH1N/2N/3N (AF1) -> PWMN_A/B/C -> IR2110S LIN (high = low-side FET on)
 *                 The IR2110S has NO internal dead time: TIM1 BDTR inserts MC_DEADTIME_NS (400 ns)
 *                 between the two edges.  10k pull-downs hold HIN/LIN low while the pins are Hi-Z.
 *   PB12          TIM1_BKIN (AF1) <- BRK_N = ESTOP_OK & OCP_N   (active low)
 *   PB13          ESTOP_OK input      PB14  OCP_N input (EXTI falling edge latches a hardware trip)
 *   PD14          DRV_EN_MCU output -> 74HC00 -> SD_HW -> IR2110S SD (high = all six FETs off)
 *                 SD_HW = NOT(DRV_EN_MCU AND ESTOP_OK AND OCP_N); 10k pull-down on DRV_EN_MCU and
 *                 10k pull-up on SD_HW keep the bridge off while the MCU is in reset / unprogrammed
 *   PD15          FAN_PWM output -> AO3400A -> 12 V heat-sink fan (on/off thermostat in mc_slow)
 *   PC0/PC1/PC2   ISA/ISB/ISC_OUT  ADC123_IN10/11/12  (TLV9062, 1.65 V +- 23.5 mV/A, +-66 A)
 *   PA4  VBUS_SENSE ADC12_IN4      PA5 TEMP_FET ADC12_IN5 (M3 ring NTC on the heat-sink bar, J "NTC BAR")      PA6 TEMP_MOTOR ADC12_IN6
 *   PB0  VREF_IS ADC12_IN8 (1.65 V reference of the current amplifiers, diagnostics)
 *   PC6/PC7/PC8   hall 1/2/3 (GPIO input, external pull-ups)
 *   PB10/PB11     USART3 TX/RX (AF7) vehicle controller link, sem_proto
 *   PB8/PB9       CAN1 RX/TX (AF9) — transceiver fitted, protocol to be added
 *   PD12 LED_STATUS  PD13 LED_FAULT
 *
 * Current sampling: ADC1, ADC2 and ADC3 run independent injected sequences started by the same
 * TIM1 TRGO (= OC4REF, just before the counter top while the low-side FETs conduct), so the three
 * phase currents are sampled at the same instant.  ADC1 also converts VBUS after its current.
 */
#include "board.h"
#include "stm32f4xx.h"
#include "stm32f4xx_ll_bus.h"
#include "stm32f4xx_ll_rcc.h"
#include "stm32f4xx_ll_pwr.h"
#include "stm32f4xx_ll_system.h"
#include "stm32f4xx_ll_gpio.h"
#include "stm32f4xx_ll_exti.h"
#include "stm32f4xx_ll_tim.h"
#include "stm32f4xx_ll_adc.h"
#include "stm32f4xx_ll_usart.h"
#include "stm32f4xx_ll_cortex.h"
#include "stm32f4xx_ll_utils.h"
#include "ntc.h"
#include "hall_store.h"
#include <string.h>

#define SYSCLK_HZ      168000000u
#define APB1_HZ        (SYSCLK_HZ / 4u)                 /* 42 MHz: USART3 */
#define TIM1_HZ        SYSCLK_HZ                        /* APB2 = 84 MHz, timer clock x2 */
#define PWM_ARR        (TIM1_HZ / (2u * 20000u))        /* center-aligned 20 kHz -> 4200 */
#define MC_DEADTIME_NS 400u                              /* IR2110S: ton 120 / toff 94 ns + FET Miller tail */
#define PWM_DTG        ((MC_DEADTIME_NS * (TIM1_HZ / 1000000u)) / 1000u)   /* 67 -> 399 ns, must be < 128 */
_Static_assert(PWM_DTG < 128u, "dead time needs the DTG[7:5] ranges");
#define HALL_FLASH_ADDR   0x080E0000u                   /* sector 11 (128 KB), kept out of the image */
#define HALL_FLASH_SECTOR 11u

volatile uint32_t g_ms;
static volatile uint8_t ocp_latched;                    /* LM393 trip seen since the last clear */
static volatile uint8_t rx_ring[256];
static volatile uint8_t rx_head, rx_tail;
static volatile uint8_t tx_buf[256];
static volatile uint16_t tx_len, tx_pos;

/* ------------------------------------------------------------------ clock */
static void clock_init(void)
{
    LL_FLASH_SetLatency(LL_FLASH_LATENCY_5);
    while (LL_FLASH_GetLatency() != LL_FLASH_LATENCY_5) {}
    LL_FLASH_EnablePrefetch();
    LL_FLASH_EnableInstCache();
    LL_FLASH_EnableDataCache();
    LL_APB1_GRP1_EnableClock(LL_APB1_GRP1_PERIPH_PWR);
    LL_PWR_SetRegulVoltageScaling(LL_PWR_REGU_VOLTAGE_SCALE1);
    LL_RCC_HSE_Enable();
    while (!LL_RCC_HSE_IsReady()) {}
    /* 8 MHz / 8 * 336 / 2 = 168 MHz, 48 MHz domain = 336 / 7 */
    LL_RCC_PLL_ConfigDomain_SYS(LL_RCC_PLLSOURCE_HSE, LL_RCC_PLLM_DIV_8, 336, LL_RCC_PLLP_DIV_2);
    LL_RCC_PLL_Enable();
    while (!LL_RCC_PLL_IsReady()) {}
    LL_RCC_SetAHBPrescaler(LL_RCC_SYSCLK_DIV_1);
    LL_RCC_SetAPB1Prescaler(LL_RCC_APB1_DIV_4);
    LL_RCC_SetAPB2Prescaler(LL_RCC_APB2_DIV_2);
    LL_RCC_SetSysClkSource(LL_RCC_SYS_CLKSOURCE_PLL);
    while (LL_RCC_GetSysClkSource() != LL_RCC_SYS_CLKSOURCE_STATUS_PLL) {}
    SystemCoreClock = SYSCLK_HZ;
    SysTick_Config(SYSCLK_HZ / 1000u);
    NVIC_SetPriority(SysTick_IRQn, 3);
}

/* ------------------------------------------------------------------- gpio */
static void gpio_af(GPIO_TypeDef *port, uint32_t pin, uint32_t af)
{
    LL_GPIO_SetPinMode(port, pin, LL_GPIO_MODE_ALTERNATE);
    LL_GPIO_SetPinSpeed(port, pin, LL_GPIO_SPEED_FREQ_HIGH);
    LL_GPIO_SetPinOutputType(port, pin, LL_GPIO_OUTPUT_PUSHPULL);
    if (pin < LL_GPIO_PIN_8) LL_GPIO_SetAFPin_0_7(port, pin, af);
    else LL_GPIO_SetAFPin_8_15(port, pin, af);
}

static void gpio_init(void)
{
    LL_AHB1_GRP1_EnableClock(LL_AHB1_GRP1_PERIPH_GPIOA | LL_AHB1_GRP1_PERIPH_GPIOB |
                             LL_AHB1_GRP1_PERIPH_GPIOC | LL_AHB1_GRP1_PERIPH_GPIOD |
                             LL_AHB1_GRP1_PERIPH_GPIOE);
    /* outputs first set low: driver enable off, LEDs off */
    LL_GPIO_ResetOutputPin(GPIOD, LL_GPIO_PIN_12 | LL_GPIO_PIN_13 | LL_GPIO_PIN_14);
    LL_GPIO_SetPinMode(GPIOD, LL_GPIO_PIN_12, LL_GPIO_MODE_OUTPUT);
    LL_GPIO_SetPinMode(GPIOD, LL_GPIO_PIN_13, LL_GPIO_MODE_OUTPUT);
    LL_GPIO_SetPinMode(GPIOD, LL_GPIO_PIN_14, LL_GPIO_MODE_OUTPUT);
    LL_GPIO_SetPinMode(GPIOD, LL_GPIO_PIN_15, LL_GPIO_MODE_OUTPUT);   /* FAN_PWM */
    /* halls, ESTOP_OK, OCP_N: inputs (external pull-ups / dividers) */
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_6, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_7, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_8, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinMode(GPIOB, LL_GPIO_PIN_13, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinMode(GPIOB, LL_GPIO_PIN_14, LL_GPIO_MODE_INPUT);
    /* TIM1 CH1..3, CH1N..3N + BKIN */
    gpio_af(GPIOA, LL_GPIO_PIN_8, LL_GPIO_AF_1);
    gpio_af(GPIOA, LL_GPIO_PIN_9, LL_GPIO_AF_1);
    gpio_af(GPIOA, LL_GPIO_PIN_10, LL_GPIO_AF_1);
    gpio_af(GPIOE, LL_GPIO_PIN_8, LL_GPIO_AF_1);
    gpio_af(GPIOE, LL_GPIO_PIN_10, LL_GPIO_AF_1);
    gpio_af(GPIOE, LL_GPIO_PIN_12, LL_GPIO_AF_1);
    gpio_af(GPIOB, LL_GPIO_PIN_12, LL_GPIO_AF_1);
    /* USART3 */
    gpio_af(GPIOB, LL_GPIO_PIN_10, LL_GPIO_AF_7);
    gpio_af(GPIOB, LL_GPIO_PIN_11, LL_GPIO_AF_7);
    LL_GPIO_SetPinPull(GPIOB, LL_GPIO_PIN_11, LL_GPIO_PULL_UP);
    /* analog pins */
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_0, LL_GPIO_MODE_ANALOG);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_1, LL_GPIO_MODE_ANALOG);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_2, LL_GPIO_MODE_ANALOG);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_3, LL_GPIO_MODE_ANALOG);
    const uint32_t pa = LL_GPIO_PIN_0 | LL_GPIO_PIN_1 | LL_GPIO_PIN_4 | LL_GPIO_PIN_5 | LL_GPIO_PIN_6 | LL_GPIO_PIN_7;
    for (uint32_t b = 0; b < 16; b++)
        if (pa & (1u << b)) LL_GPIO_SetPinMode(GPIOA, 1u << b, LL_GPIO_MODE_ANALOG);
    LL_GPIO_SetPinMode(GPIOB, LL_GPIO_PIN_0, LL_GPIO_MODE_ANALOG);
}

/* OCP_N (PB14) falling edge: the LM393 saw > ~60 A or > ~57.5 V.  The hardware has already cut the
 * drivers (SD_HW) and TIM1 (BKIN); this only remembers the cause for the fault report. */
static void ocp_exti_init(void)
{
    LL_APB2_GRP1_EnableClock(LL_APB2_GRP1_PERIPH_SYSCFG);
    LL_SYSCFG_SetEXTISource(LL_SYSCFG_EXTI_PORTB, LL_SYSCFG_EXTI_LINE14);
    LL_EXTI_EnableIT_0_31(LL_EXTI_LINE_14);
    LL_EXTI_EnableFallingTrig_0_31(LL_EXTI_LINE_14);
    NVIC_SetPriority(EXTI15_10_IRQn, 0);
    NVIC_EnableIRQ(EXTI15_10_IRQn);
}

void EXTI15_10_IRQHandler(void)
{
    if (LL_EXTI_IsActiveFlag_0_31(LL_EXTI_LINE_14)) {
        LL_EXTI_ClearFlag_0_31(LL_EXTI_LINE_14);
        ocp_latched = 1;
        LL_TIM_DisableAllOutputs(TIM1);
        LL_GPIO_ResetOutputPin(GPIOD, LL_GPIO_PIN_14);
    }
}

/* --------------------------------------------------------------------- pwm */
static void tim1_init(void)
{
    LL_APB2_GRP1_EnableClock(LL_APB2_GRP1_PERIPH_TIM1);
    LL_TIM_SetCounterMode(TIM1, LL_TIM_COUNTERMODE_CENTER_UP_DOWN);
    LL_TIM_SetPrescaler(TIM1, 0);
    LL_TIM_SetAutoReload(TIM1, PWM_ARR);
    LL_TIM_SetRepetitionCounter(TIM1, 1);                     /* update once per PWM period (at the top) */
    LL_TIM_EnableARRPreload(TIM1);
    const uint32_t ch[3] = {LL_TIM_CHANNEL_CH1, LL_TIM_CHANNEL_CH2, LL_TIM_CHANNEL_CH3};
    const uint32_t chn[3] = {LL_TIM_CHANNEL_CH1N, LL_TIM_CHANNEL_CH2N, LL_TIM_CHANNEL_CH3N};
    for (int i = 0; i < 3; i++) {
        LL_TIM_OC_SetMode(TIM1, ch[i], LL_TIM_OCMODE_PWM1);
        LL_TIM_OC_EnablePreload(TIM1, ch[i]);
        LL_TIM_OC_SetPolarity(TIM1, ch[i], LL_TIM_OCPOLARITY_HIGH);
        LL_TIM_OC_SetIdleState(TIM1, ch[i], LL_TIM_OCIDLESTATE_LOW);
        LL_TIM_OC_SetPolarity(TIM1, chn[i], LL_TIM_OCPOLARITY_HIGH);       /* CHxN: LIN, active high */
        LL_TIM_OC_SetIdleState(TIM1, chn[i], LL_TIM_OCIDLESTATE_LOW);
    }
    /* dead time: tDTS = 1/168 MHz = 5.95 ns, DTG < 128 -> DT = DTG * tDTS */
    LL_TIM_OC_SetDeadTime(TIM1, PWM_DTG);
    LL_TIM_OC_SetCompareCH1(TIM1, PWM_ARR / 2);
    LL_TIM_OC_SetCompareCH2(TIM1, PWM_ARR / 2);
    LL_TIM_OC_SetCompareCH3(TIM1, PWM_ARR / 2);
    /* CH4: ADC trigger just before the counter top (IN low -> low-side FETs conducting) */
    LL_TIM_OC_SetMode(TIM1, LL_TIM_CHANNEL_CH4, LL_TIM_OCMODE_PWM2);
    LL_TIM_OC_SetCompareCH4(TIM1, PWM_ARR - 60);
    LL_TIM_SetTriggerOutput(TIM1, LL_TIM_TRGO_OC4REF);
    /* MOE = 0: all six outputs Hi-Z (OSSI = 0), 10k pull-downs hold HIN/LIN low, and SD_HW is high
     * because DRV_EN_MCU is low.  OSSR = 1: with MOE = 1 a disabled channel drives its idle level. */
    LL_TIM_SetOffStates(TIM1, LL_TIM_OSSI_DISABLE, LL_TIM_OSSR_ENABLE);
    /* break: BRK_N = ESTOP_OK & OCP_N, active low */
    LL_TIM_DisableAutomaticOutput(TIM1);
    LL_TIM_ConfigBRK(TIM1, LL_TIM_BREAK_POLARITY_LOW);
    LL_TIM_EnableBRK(TIM1);
    LL_TIM_CC_EnableChannel(TIM1, LL_TIM_CHANNEL_CH1 | LL_TIM_CHANNEL_CH1N | LL_TIM_CHANNEL_CH2 |
                                      LL_TIM_CHANNEL_CH2N | LL_TIM_CHANNEL_CH3 | LL_TIM_CHANNEL_CH3N |
                                      LL_TIM_CHANNEL_CH4);
    LL_TIM_GenerateEvent_UPDATE(TIM1);
    LL_TIM_EnableCounter(TIM1);
    /* MOE stays off until mc_fast() asks for the bridge */
}

/* --------------------------------------------------------------------- adc */
static void adc_inj(ADC_TypeDef *adc, uint32_t seq, uint32_t ch1, uint32_t ch2)
{
    LL_ADC_SetResolution(adc, LL_ADC_RESOLUTION_12B);
    LL_ADC_SetSequencersScanMode(adc, LL_ADC_SEQ_SCAN_ENABLE);
    LL_ADC_INJ_SetTriggerSource(adc, LL_ADC_INJ_TRIG_EXT_TIM1_TRGO);
    LL_ADC_INJ_StartConversionExtTrig(adc, LL_ADC_INJ_TRIG_EXT_RISING);
    LL_ADC_INJ_SetSequencerLength(adc, seq);
    LL_ADC_INJ_SetSequencerRanks(adc, LL_ADC_INJ_RANK_1, ch1);
    if (seq == LL_ADC_INJ_SEQ_SCAN_ENABLE_2RANKS)
        LL_ADC_INJ_SetSequencerRanks(adc, LL_ADC_INJ_RANK_2, ch2);
    LL_ADC_Enable(adc);
}

static void adc_init(void)
{
    LL_APB2_GRP1_EnableClock(LL_APB2_GRP1_PERIPH_ADC1 | LL_APB2_GRP1_PERIPH_ADC2 | LL_APB2_GRP1_PERIPH_ADC3);
    LL_ADC_SetCommonClock(__LL_ADC_COMMON_INSTANCE(ADC1), LL_ADC_CLOCK_SYNC_PCLK_DIV4);   /* 21 MHz */
    /* 15 cycles sampling + 12 conversion = 1.3 us: TLV9062 output is low impedance */
    const uint32_t fast[] = {LL_ADC_CHANNEL_10, LL_ADC_CHANNEL_11, LL_ADC_CHANNEL_12, LL_ADC_CHANNEL_4};
    ADC_TypeDef *const owner[] = {ADC1, ADC2, ADC3, ADC1};
    for (int i = 0; i < 4; i++)
        LL_ADC_SetChannelSamplingTime(owner[i], fast[i], LL_ADC_SAMPLINGTIME_15CYCLES);
    LL_ADC_SetChannelSamplingTime(ADC2, LL_ADC_CHANNEL_5, LL_ADC_SAMPLINGTIME_144CYCLES);
    LL_ADC_SetChannelSamplingTime(ADC2, LL_ADC_CHANNEL_6, LL_ADC_SAMPLINGTIME_144CYCLES);
    LL_ADC_SetChannelSamplingTime(ADC2, LL_ADC_CHANNEL_8, LL_ADC_SAMPLINGTIME_144CYCLES);
    adc_inj(ADC1, LL_ADC_INJ_SEQ_SCAN_ENABLE_2RANKS, LL_ADC_CHANNEL_10, LL_ADC_CHANNEL_4);   /* IA, VBUS */
    adc_inj(ADC2, LL_ADC_INJ_SEQ_SCAN_DISABLE, LL_ADC_CHANNEL_11, 0);                       /* IB */
    adc_inj(ADC3, LL_ADC_INJ_SEQ_SCAN_DISABLE, LL_ADC_CHANNEL_12, 0);                       /* IC */
    /* regular (software): ADC2 temperatures and the 1.65 V reference, from the 1 ms loop */
    LL_ADC_REG_SetTriggerSource(ADC2, LL_ADC_REG_TRIG_SOFTWARE);
    LL_ADC_REG_SetSequencerLength(ADC2, LL_ADC_REG_SEQ_SCAN_DISABLE);
    LL_ADC_ClearFlag_JEOS(ADC1);
    LL_ADC_EnableIT_JEOS(ADC1);
    NVIC_SetPriority(ADC_IRQn, 0);
    NVIC_EnableIRQ(ADC_IRQn);
}

static float adc_read_regular(ADC_TypeDef *adc, uint32_t channel)
{
    LL_ADC_REG_SetSequencerRanks(adc, LL_ADC_REG_RANK_1, channel);
    LL_ADC_ClearFlag_EOCS(adc);
    LL_ADC_REG_StartConversionSWStart(adc);
    uint32_t guard = 100000;
    while (!LL_ADC_IsActiveFlag_EOCS(adc) && --guard) {}
    return (float)LL_ADC_REG_ReadConversionData12(adc) * (3.3f / 4095.0f);
}

/* ------------------------------------------------------------------- uart */
static void usart_init(void)
{
    LL_APB1_GRP1_EnableClock(LL_APB1_GRP1_PERIPH_USART3);
    LL_USART_SetBaudRate(USART3, APB1_HZ, LL_USART_OVERSAMPLING_16, SEM_UART_BAUD);
    LL_USART_SetDataWidth(USART3, LL_USART_DATAWIDTH_8B);
    LL_USART_SetStopBitsLength(USART3, LL_USART_STOPBITS_1);
    LL_USART_SetParity(USART3, LL_USART_PARITY_NONE);
    LL_USART_SetTransferDirection(USART3, LL_USART_DIRECTION_TX_RX);
    LL_USART_EnableIT_RXNE(USART3);
    LL_USART_Enable(USART3);
    NVIC_SetPriority(USART3_IRQn, 2);
    NVIC_EnableIRQ(USART3_IRQn);
}

void USART3_IRQHandler(void)
{
    /* F4: ORE/FE/NE are cleared by reading SR then DR, which the RXNE path does */
    if (LL_USART_IsActiveFlag_ORE(USART3) || LL_USART_IsActiveFlag_FE(USART3) || LL_USART_IsActiveFlag_NE(USART3))
        (void)LL_USART_ReceiveData8(USART3);
    while (LL_USART_IsActiveFlag_RXNE(USART3)) {
        uint8_t b = LL_USART_ReceiveData8(USART3);
        uint8_t next = (uint8_t)(rx_head + 1u);
        if (next != rx_tail) { rx_ring[rx_head] = b; rx_head = next; }
    }
    if (LL_USART_IsEnabledIT_TXE(USART3) && LL_USART_IsActiveFlag_TXE(USART3)) {
        if (tx_pos < tx_len) LL_USART_TransmitData8(USART3, tx_buf[tx_pos++]);
        else LL_USART_DisableIT_TXE(USART3);
    }
}

int board_uart_getc(uint8_t *b)
{
    if (rx_tail == rx_head) return 0;
    *b = rx_ring[rx_tail];
    rx_tail = (uint8_t)(rx_tail + 1u);
    return 1;
}

void board_uart_pump_tx(void)
{
    if (LL_USART_IsEnabledIT_TXE(USART3)) return;            /* previous burst still going */
    uint8_t tmp[sizeof tx_buf];
    uint16_t n = mc_take_tx(tmp, sizeof tmp);
    if (!n) return;
    memcpy((void *)tx_buf, tmp, n);
    tx_len = n;
    tx_pos = 0;
    LL_USART_EnableIT_TXE(USART3);
}

/* --------------------------------------------------------------- fast ISR */
static inline void bridge(int on)
{
    if (on) {
        if (!LL_TIM_IsEnabledAllOutputs(TIM1) && !LL_TIM_IsActiveFlag_BRK(TIM1) && !ocp_latched) {
            LL_GPIO_SetOutputPin(GPIOD, LL_GPIO_PIN_14);       /* DRV_EN_MCU -> 74HC00 -> SD_HW low */
            LL_TIM_EnableAllOutputs(TIM1);
        }
    } else {
        LL_TIM_DisableAllOutputs(TIM1);
        LL_GPIO_ResetOutputPin(GPIOD, LL_GPIO_PIN_14);
    }
}

void ADC_IRQHandler(void)
{
    if (!LL_ADC_IsActiveFlag_JEOS(ADC1)) return;
    LL_ADC_ClearFlag_JEOS(ADC1);
    const float k = 3.3f / 4095.0f;
    mc_fast_in_t in;
    in.v_ia = (float)LL_ADC_INJ_ReadConversionData12(ADC1, LL_ADC_INJ_RANK_1) * k;
    in.v_bus_adc = (float)LL_ADC_INJ_ReadConversionData12(ADC1, LL_ADC_INJ_RANK_2) * k;
    in.v_ib = (float)LL_ADC_INJ_ReadConversionData12(ADC2, LL_ADC_INJ_RANK_1) * k;
    in.v_ic = (float)LL_ADC_INJ_ReadConversionData12(ADC3, LL_ADC_INJ_RANK_1) * k;
    in.hall = (uint8_t)((LL_GPIO_ReadInputPort(GPIOC) >> 6) & 7u);
    in.hw_break = ocp_latched;
    mc_fast_out_t out;
    mc_fast(&in, &out);
    LL_TIM_OC_SetCompareCH1(TIM1, (uint32_t)(out.duty[0] * (float)PWM_ARR));
    LL_TIM_OC_SetCompareCH2(TIM1, (uint32_t)(out.duty[1] * (float)PWM_ARR));
    LL_TIM_OC_SetCompareCH3(TIM1, (uint32_t)(out.duty[2] * (float)PWM_ARR));
    bridge(out.enable);
}

void SysTick_Handler(void) { g_ms++; }

/* ------------------------------------------------------------ slow inputs */
void board_read_slow(mc_slow_in_t *s)
{
    float vf = adc_read_regular(ADC2, LL_ADC_CHANNEL_5);
    float vm = adc_read_regular(ADC2, LL_ADC_CHANNEL_6);
    s->temp_fet_C = ntc_temp_c(vf, 3.3f, 10000.0f, 10000.0f, 3950.0f);    /* 10k B3950 ring NTC on the bar */
    s->temp_motor_C = ntc_temp_c(vm, 3.3f, 10000.0f, 10000.0f, 3950.0f);  /* motor NTC beta: check datasheet */
    s->estop_ok = (uint8_t)(LL_GPIO_IsInputPinSet(GPIOB, LL_GPIO_PIN_13) ? 1 : 0);
    /* clear the TIM1 break once its causes are gone; the core decides whether to re-enable */
    if (ocp_latched && !(mc.faults & SEM_F_OVERCURRENT_HW) && LL_GPIO_IsInputPinSet(GPIOB, LL_GPIO_PIN_14))
        ocp_latched = 0;
    if (LL_TIM_IsActiveFlag_BRK(TIM1) && s->estop_ok && !ocp_latched) LL_TIM_ClearFlag_BRK(TIM1);
}

void board_fan(uint8_t on)
{
    if (on) LL_GPIO_SetOutputPin(GPIOD, LL_GPIO_PIN_15); else LL_GPIO_ResetOutputPin(GPIOD, LL_GPIO_PIN_15);
}

void board_leds(uint8_t state, uint32_t ms)
{
    int blink = (state == SEM_ST_RUN) ? 1 : ((ms / 500u) & 1u);
    if (blink) LL_GPIO_SetOutputPin(GPIOD, LL_GPIO_PIN_12); else LL_GPIO_ResetOutputPin(GPIOD, LL_GPIO_PIN_12);
    if (state == SEM_ST_FAULT) LL_GPIO_SetOutputPin(GPIOD, LL_GPIO_PIN_13); else LL_GPIO_ResetOutputPin(GPIOD, LL_GPIO_PIN_13);
}

/* ------------------------------------------------------------ flash store */
static void flash_unlock(void)
{
    if (FLASH->CR & FLASH_CR_LOCK) {
        FLASH->KEYR = 0x45670123u;
        FLASH->KEYR = 0xCDEF89ABu;
    }
}

int board_save_hall_table(const mc_hall_table_t *t)
{
    hall_record_t r;
    hall_record_from_table(t, &r);
    __disable_irq();                                           /* bridge is off while learning finished */
    flash_unlock();
    while (FLASH->SR & FLASH_SR_BSY) {}
    FLASH->SR = FLASH_SR_EOP | FLASH_SR_OPERR | FLASH_SR_WRPERR | FLASH_SR_PGAERR | FLASH_SR_PGPERR | FLASH_SR_PGSERR;
    /* erase sector 11, 32-bit parallelism (VDD 2.7-3.6 V) */
    FLASH->CR = FLASH_CR_SER | FLASH_CR_PSIZE_1 | (HALL_FLASH_SECTOR << FLASH_CR_SNB_Pos);
    FLASH->CR |= FLASH_CR_STRT;
    while (FLASH->SR & FLASH_SR_BSY) {}
    FLASH->CR = FLASH_CR_PG | FLASH_CR_PSIZE_1;
    const uint32_t *src = (const uint32_t *)&r;
    volatile uint32_t *dst = (volatile uint32_t *)HALL_FLASH_ADDR;
    for (uint32_t i = 0; i < sizeof(r) / 4u; i++) {
        dst[i] = src[i];
        while (FLASH->SR & FLASH_SR_BSY) {}
    }
    FLASH->CR = FLASH_CR_LOCK;
    __enable_irq();
    mc_hall_table_t chk;
    return hall_record_to_table((const hall_record_t *)HALL_FLASH_ADDR, &chk);
}

int board_load_hall_table(mc_hall_table_t *t)
{
    return hall_record_to_table((const hall_record_t *)HALL_FLASH_ADDR, t);
}

/* ------------------------------------------------------------------- init */
void board_init(void)
{
    clock_init();
    gpio_init();
    ocp_exti_init();
    usart_init();
    adc_init();
    tim1_init();
}
