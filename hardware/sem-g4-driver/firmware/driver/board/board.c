/*
 * SEM-G4 rev 0.2 board layer for STM32G474RET6 (LL drivers).
 *
 * Pin map (verified against ST open pin data, see docs/PLAN.md section 4):
 *   PA8/PA9/PA10  TIM1_CH1/2/3   -> PWM_xH_M -> 74LVC1G08 gate -> LM5109 HI
 *   PB13/14/15    TIM1_CH1N/2N/3N-> PWM_xL_M -> 74LVC1G08 gate -> LM5109 LI
 *   PB12          TIM1_BKIN      <- ESTOP_OK (active low = break)
 *   PA1/PA3/PA2   OPAMP1 VINP0/VINM0/VOUT  (phase A current)    PA2 = ADC1_IN3
 *   PA7/PA5/PA6   OPAMP2 VINP0/VINM0/VOUT  (phase B current)    PA6 = ADC2_IN3
 *   PB0/PB2/PB1   OPAMP3 VINP0/VINM0/VOUT  (phase C current)    PB1 = ADC1_IN12
 *   PA1->COMP1_INP, PA7->COMP2_INP, PB0->COMP4_INP; INM = DAC3 -> TIM1_BKIN2 (hardware OCP)
 *   PA0  ADC1_IN1 VBUS      PC3 ADC2_IN9 TEMP_FET      PA4 ADC2_IN17 TEMP_MOTOR
 *   PC6/PC7/PC8   hall 1/2/3 (GPIO input, external pull-ups)
 *   PB10/PB11     USART3 TX/RX  (vehicle controller link, sem_proto)
 *   PC13 DRV_EN_MCU  PC11 LED_STATUS  PC12 LED_FAULT
 */
#include "board.h"
#include "stm32g4xx.h"
#include "stm32g4xx_ll_bus.h"
#include "stm32g4xx_ll_rcc.h"
#include "stm32g4xx_ll_pwr.h"
#include "stm32g4xx_ll_system.h"
#include "stm32g4xx_ll_gpio.h"
#include "stm32g4xx_ll_tim.h"
#include "stm32g4xx_ll_adc.h"
#include "stm32g4xx_ll_opamp.h"
#include "stm32g4xx_ll_comp.h"
#include "stm32g4xx_ll_dac.h"
#include "stm32g4xx_ll_usart.h"
#include "stm32g4xx_ll_cortex.h"
#include "stm32g4xx_ll_utils.h"
#include "ntc.h"
#include "hall_store.h"
#include <string.h>

#define SYSCLK_HZ      170000000u
#define PWM_ARR        (SYSCLK_HZ / (2u * 20000u))     /* center-aligned 20 kHz -> 4250 */
#define DEADTIME_TICKS 51u                              /* 51 / 170 MHz = 300 ns */
#define OCP_DAC_CODE   170u                             /* ~60 A on the shunt, see docs/FIRMWARE.md */
#define HALL_FLASH_ADDR 0x0807F800u                     /* last 2 KB page of bank 2 (dual-bank) */

volatile uint32_t g_ms;
static volatile uint8_t rx_ring[256];
static volatile uint8_t rx_head, rx_tail;
static volatile uint8_t tx_buf[256];
static volatile uint16_t tx_len, tx_pos;

/* ------------------------------------------------------------------ clock */
static void clock_init(void)
{
    LL_FLASH_SetLatency(LL_FLASH_LATENCY_4);
    while (LL_FLASH_GetLatency() != LL_FLASH_LATENCY_4) {}
    LL_PWR_EnableRange1BoostMode();
    LL_RCC_HSE_Enable();
    while (!LL_RCC_HSE_IsReady()) {}
    /* 8 MHz / 2 * 85 / 2 = 170 MHz */
    LL_RCC_PLL_ConfigDomain_SYS(LL_RCC_PLLSOURCE_HSE, LL_RCC_PLLM_DIV_2, 85, LL_RCC_PLLR_DIV_2);
    LL_RCC_PLL_EnableDomain_SYS();
    LL_RCC_PLL_Enable();
    while (!LL_RCC_PLL_IsReady()) {}
    /* AN5130: go through AHB/2 when switching to > 80 MHz */
    LL_RCC_SetAHBPrescaler(LL_RCC_SYSCLK_DIV_2);
    LL_RCC_SetSysClkSource(LL_RCC_SYS_CLKSOURCE_PLL);
    while (LL_RCC_GetSysClkSource() != LL_RCC_SYS_CLKSOURCE_STATUS_PLL) {}
    for (volatile int i = 0; i < 1000; i++) {}
    LL_RCC_SetAHBPrescaler(LL_RCC_SYSCLK_DIV_1);
    LL_RCC_SetAPB1Prescaler(LL_RCC_APB1_DIV_1);
    LL_RCC_SetAPB2Prescaler(LL_RCC_APB2_DIV_1);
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
    LL_AHB2_GRP1_EnableClock(LL_AHB2_GRP1_PERIPH_GPIOA | LL_AHB2_GRP1_PERIPH_GPIOB | LL_AHB2_GRP1_PERIPH_GPIOC);
    /* outputs first set low: driver enable off, LEDs off */
    LL_GPIO_ResetOutputPin(GPIOC, LL_GPIO_PIN_13 | LL_GPIO_PIN_11 | LL_GPIO_PIN_12);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_13, LL_GPIO_MODE_OUTPUT);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_11, LL_GPIO_MODE_OUTPUT);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_12, LL_GPIO_MODE_OUTPUT);
    /* halls: inputs, external 4.7k pull-ups */
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_6, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_7, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_8, LL_GPIO_MODE_INPUT);
    /* TIM1 */
    gpio_af(GPIOA, LL_GPIO_PIN_8, LL_GPIO_AF_6);
    gpio_af(GPIOA, LL_GPIO_PIN_9, LL_GPIO_AF_6);
    gpio_af(GPIOA, LL_GPIO_PIN_10, LL_GPIO_AF_6);
    gpio_af(GPIOB, LL_GPIO_PIN_13, LL_GPIO_AF_6);
    gpio_af(GPIOB, LL_GPIO_PIN_14, LL_GPIO_AF_6);
    gpio_af(GPIOB, LL_GPIO_PIN_15, LL_GPIO_AF_4);
    gpio_af(GPIOB, LL_GPIO_PIN_12, LL_GPIO_AF_6);              /* TIM1_BKIN */
    /* USART3 */
    gpio_af(GPIOB, LL_GPIO_PIN_10, LL_GPIO_AF_7);
    gpio_af(GPIOB, LL_GPIO_PIN_11, LL_GPIO_AF_7);
    LL_GPIO_SetPinPull(GPIOB, LL_GPIO_PIN_11, LL_GPIO_PULL_UP);
    /* analog pins */
    const uint32_t pa = LL_GPIO_PIN_0 | LL_GPIO_PIN_1 | LL_GPIO_PIN_2 | LL_GPIO_PIN_3 | LL_GPIO_PIN_4 |
                        LL_GPIO_PIN_5 | LL_GPIO_PIN_6 | LL_GPIO_PIN_7;
    for (uint32_t b = 0; b < 16; b++)
        if (pa & (1u << b)) LL_GPIO_SetPinMode(GPIOA, 1u << b, LL_GPIO_MODE_ANALOG);
    LL_GPIO_SetPinMode(GPIOB, LL_GPIO_PIN_0, LL_GPIO_MODE_ANALOG);
    LL_GPIO_SetPinMode(GPIOB, LL_GPIO_PIN_1, LL_GPIO_MODE_ANALOG);
    LL_GPIO_SetPinMode(GPIOB, LL_GPIO_PIN_2, LL_GPIO_MODE_ANALOG);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_3, LL_GPIO_MODE_ANALOG);
}

/* ---------------------------------------------------- opamp / comp / dac */
static void analog_frontend_init(void)
{
    LL_APB2_GRP1_EnableClock(LL_APB2_GRP1_PERIPH_SYSCFG);   /* OPAMP and COMP are on SYSCFG clock */
    OPAMP_TypeDef *op[3] = {OPAMP1, OPAMP2, OPAMP3};
    for (int i = 0; i < 3; i++) {
        /* standalone: external 1k/20k difference amplifier (gain 20, Vref 1.65 V) */
        LL_OPAMP_SetFunctionalMode(op[i], LL_OPAMP_MODE_STANDALONE);
        LL_OPAMP_SetInputNonInverting(op[i], LL_OPAMP_INPUT_NONINVERT_IO0);
        LL_OPAMP_SetInputInverting(op[i], LL_OPAMP_INPUT_INVERT_IO0);
        LL_OPAMP_SetPowerMode(op[i], LL_OPAMP_POWERMODE_HIGHSPEED);
        LL_OPAMP_Enable(op[i]);
    }
    /* DAC3: internal reference for the comparators */
    LL_AHB2_GRP1_EnableClock(LL_AHB2_GRP1_PERIPH_DAC3);
    LL_DAC_SetOutputConnection(DAC3, LL_DAC_CHANNEL_1, LL_DAC_OUTPUT_CONNECT_INTERNAL);
    LL_DAC_SetOutputConnection(DAC3, LL_DAC_CHANNEL_2, LL_DAC_OUTPUT_CONNECT_INTERNAL);
    LL_DAC_ConvertData12RightAligned(DAC3, LL_DAC_CHANNEL_1, OCP_DAC_CODE);
    LL_DAC_ConvertData12RightAligned(DAC3, LL_DAC_CHANNEL_2, OCP_DAC_CODE);
    LL_DAC_Enable(DAC3, LL_DAC_CHANNEL_1);
    LL_DAC_Enable(DAC3, LL_DAC_CHANNEL_2);
    /* comparators on the OPAMP non-inverting inputs (shunt signal, see docs) */
    struct { COMP_TypeDef *c; uint32_t inm; } cmp[3] = {
        {COMP1, LL_COMP_INPUT_MINUS_DAC3_CH1}, {COMP2, LL_COMP_INPUT_MINUS_DAC3_CH2}, {COMP4, LL_COMP_INPUT_MINUS_DAC3_CH2}};
    for (int i = 0; i < 3; i++) {
        LL_COMP_SetInputPlus(cmp[i].c, LL_COMP_INPUT_PLUS_IO1);
        LL_COMP_SetInputMinus(cmp[i].c, cmp[i].inm);
        LL_COMP_SetInputHysteresis(cmp[i].c, LL_COMP_HYSTERESIS_20MV);
        LL_COMP_SetOutputPolarity(cmp[i].c, LL_COMP_OUTPUTPOL_NONINVERTED);
        LL_COMP_Enable(cmp[i].c);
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
    for (int i = 0; i < 3; i++) {
        LL_TIM_OC_SetMode(TIM1, ch[i], LL_TIM_OCMODE_PWM1);
        LL_TIM_OC_EnablePreload(TIM1, ch[i]);
        LL_TIM_OC_SetPolarity(TIM1, ch[i], LL_TIM_OCPOLARITY_HIGH);
        LL_TIM_OC_SetPolarity(TIM1, ch[i] << 2, LL_TIM_OCPOLARITY_HIGH);   /* CHxN */
        LL_TIM_OC_SetIdleState(TIM1, ch[i], LL_TIM_OCIDLESTATE_LOW);
        LL_TIM_OC_SetIdleState(TIM1, ch[i] << 2, LL_TIM_OCIDLESTATE_LOW);
    }
    LL_TIM_OC_SetCompareCH1(TIM1, PWM_ARR / 2);
    LL_TIM_OC_SetCompareCH2(TIM1, PWM_ARR / 2);
    LL_TIM_OC_SetCompareCH3(TIM1, PWM_ARR / 2);
    /* CH4: ADC trigger just before the counter top (low-side FETs conducting) */
    LL_TIM_OC_SetMode(TIM1, LL_TIM_CHANNEL_CH4, LL_TIM_OCMODE_PWM2);
    LL_TIM_OC_SetCompareCH4(TIM1, PWM_ARR - 40);
    LL_TIM_SetTriggerOutput2(TIM1, LL_TIM_TRGO2_OC4);
    LL_TIM_OC_SetDeadTime(TIM1, DEADTIME_TICKS);
    LL_TIM_SetOffStates(TIM1, LL_TIM_OSSI_ENABLE, LL_TIM_OSSR_ENABLE);
    /* break 1: ESTOP_OK pin, active low, filtered */
    LL_TIM_ConfigBRK(TIM1, LL_TIM_BREAK_POLARITY_LOW, LL_TIM_BREAK_FILTER_FDIV1_N8, LL_TIM_BREAK_AFMODE_INPUT);
    LL_TIM_EnableBRK(TIM1);
    /* break 2: overcurrent comparators */
    LL_TIM_EnableBreakInputSource(TIM1, LL_TIM_BREAK_INPUT_BKIN2, LL_TIM_BKIN_SOURCE_BKCOMP1);
    LL_TIM_EnableBreakInputSource(TIM1, LL_TIM_BREAK_INPUT_BKIN2, LL_TIM_BKIN_SOURCE_BKCOMP2);
    LL_TIM_EnableBreakInputSource(TIM1, LL_TIM_BREAK_INPUT_BKIN2, LL_TIM_BKIN_SOURCE_BKCOMP4);
    LL_TIM_ConfigBRK2(TIM1, LL_TIM_BREAK2_POLARITY_HIGH, LL_TIM_BREAK2_FILTER_FDIV1_N2, LL_TIM_BREAK2_AFMODE_INPUT);
    LL_TIM_EnableBRK2(TIM1);
    LL_TIM_DisableAutomaticOutput(TIM1);
    LL_TIM_CC_EnableChannel(TIM1, LL_TIM_CHANNEL_CH1 | LL_TIM_CHANNEL_CH1N | LL_TIM_CHANNEL_CH2 |
                                      LL_TIM_CHANNEL_CH2N | LL_TIM_CHANNEL_CH3 | LL_TIM_CHANNEL_CH3N |
                                      LL_TIM_CHANNEL_CH4);
    LL_TIM_GenerateEvent_UPDATE(TIM1);
    LL_TIM_EnableCounter(TIM1);
    /* MOE stays off until mc_fast() asks for the bridge */
}

/* --------------------------------------------------------------------- adc */
static void adc_enable(ADC_TypeDef *adc)
{
    LL_ADC_DisableDeepPowerDown(adc);
    LL_ADC_EnableInternalRegulator(adc);
    for (volatile uint32_t i = 0; i < SYSCLK_HZ / 1000000u * LL_ADC_DELAY_INTERNAL_REGUL_STAB_US; i++) {}
    LL_ADC_StartCalibration(adc, LL_ADC_SINGLE_ENDED);
    while (LL_ADC_IsCalibrationOnGoing(adc)) {}
    for (volatile int i = 0; i < 200; i++) {}
    LL_ADC_Enable(adc);
    while (!LL_ADC_IsActiveFlag_ADRDY(adc)) {}
}

static void adc_init(void)
{
    LL_AHB2_GRP1_EnableClock(LL_AHB2_GRP1_PERIPH_ADC12);
    LL_ADC_SetCommonClock(__LL_ADC_COMMON_INSTANCE(ADC1), LL_ADC_CLOCK_SYNC_PCLK_DIV4);   /* 42.5 MHz */
    adc_enable(ADC1);
    adc_enable(ADC2);
    LL_ADC_SetChannelSamplingTime(ADC1, LL_ADC_CHANNEL_3, LL_ADC_SAMPLINGTIME_6CYCLES_5);
    LL_ADC_SetChannelSamplingTime(ADC1, LL_ADC_CHANNEL_12, LL_ADC_SAMPLINGTIME_6CYCLES_5);
    LL_ADC_SetChannelSamplingTime(ADC1, LL_ADC_CHANNEL_1, LL_ADC_SAMPLINGTIME_24CYCLES_5);
    LL_ADC_SetChannelSamplingTime(ADC2, LL_ADC_CHANNEL_3, LL_ADC_SAMPLINGTIME_6CYCLES_5);
    LL_ADC_SetChannelSamplingTime(ADC2, LL_ADC_CHANNEL_9, LL_ADC_SAMPLINGTIME_92CYCLES_5);
    LL_ADC_SetChannelSamplingTime(ADC2, LL_ADC_CHANNEL_17, LL_ADC_SAMPLINGTIME_92CYCLES_5);
    LL_ADC_INJ_SetQueueMode(ADC1, LL_ADC_INJ_QUEUE_DISABLE);
    LL_ADC_INJ_SetQueueMode(ADC2, LL_ADC_INJ_QUEUE_DISABLE);
    /* injected: phase currents at PWM top, triggered by TIM1 TRGO2 */
    LL_ADC_INJ_ConfigQueueContext(ADC1, LL_ADC_INJ_TRIG_EXT_TIM1_TRGO2, LL_ADC_INJ_TRIG_EXT_RISING,
                                  LL_ADC_INJ_SEQ_SCAN_ENABLE_3RANKS, LL_ADC_CHANNEL_3, LL_ADC_CHANNEL_12,
                                  LL_ADC_CHANNEL_1, LL_ADC_CHANNEL_1);
    LL_ADC_INJ_ConfigQueueContext(ADC2, LL_ADC_INJ_TRIG_EXT_TIM1_TRGO2, LL_ADC_INJ_TRIG_EXT_RISING,
                                  LL_ADC_INJ_SEQ_SCAN_DISABLE, LL_ADC_CHANNEL_3, LL_ADC_CHANNEL_3,
                                  LL_ADC_CHANNEL_3, LL_ADC_CHANNEL_3);
    /* regular (software): ADC2 temperatures, converted from the 1 ms loop */
    LL_ADC_REG_SetSequencerLength(ADC2, LL_ADC_REG_SEQ_SCAN_DISABLE);
    LL_ADC_ClearFlag_JEOS(ADC1);
    LL_ADC_EnableIT_JEOS(ADC1);
    NVIC_SetPriority(ADC1_2_IRQn, 0);
    NVIC_EnableIRQ(ADC1_2_IRQn);
    LL_ADC_INJ_StartConversion(ADC1);
    LL_ADC_INJ_StartConversion(ADC2);
}

static float adc_read_regular(ADC_TypeDef *adc, uint32_t channel)
{
    LL_ADC_REG_SetSequencerRanks(adc, LL_ADC_REG_RANK_1, channel);
    LL_ADC_REG_StartConversion(adc);
    uint32_t guard = 100000;
    while (!LL_ADC_IsActiveFlag_EOC(adc) && --guard) {}
    return (float)LL_ADC_REG_ReadConversionData12(adc) * (3.3f / 4095.0f);
}

/* ------------------------------------------------------------------- uart */
static void usart_init(void)
{
    LL_APB1_GRP1_EnableClock(LL_APB1_GRP1_PERIPH_USART3);
    LL_USART_SetBaudRate(USART3, SYSCLK_HZ, LL_USART_PRESCALER_DIV1, LL_USART_OVERSAMPLING_16, SEM_UART_BAUD);
    LL_USART_SetDataWidth(USART3, LL_USART_DATAWIDTH_8B);
    LL_USART_SetStopBitsLength(USART3, LL_USART_STOPBITS_1);
    LL_USART_SetParity(USART3, LL_USART_PARITY_NONE);
    LL_USART_SetTransferDirection(USART3, LL_USART_DIRECTION_TX_RX);
    LL_USART_EnableIT_RXNE_RXFNE(USART3);
    LL_USART_Enable(USART3);
    NVIC_SetPriority(USART3_IRQn, 2);
    NVIC_EnableIRQ(USART3_IRQn);
}

void USART3_IRQHandler(void)
{
    if (LL_USART_IsActiveFlag_ORE(USART3)) LL_USART_ClearFlag_ORE(USART3);
    if (LL_USART_IsActiveFlag_FE(USART3)) LL_USART_ClearFlag_FE(USART3);
    if (LL_USART_IsActiveFlag_NE(USART3)) LL_USART_ClearFlag_NE(USART3);
    while (LL_USART_IsActiveFlag_RXNE_RXFNE(USART3)) {
        uint8_t b = LL_USART_ReceiveData8(USART3);
        uint8_t next = (uint8_t)(rx_head + 1u);
        if (next != rx_tail) { rx_ring[rx_head] = b; rx_head = next; }
    }
    if (LL_USART_IsEnabledIT_TXE_TXFNF(USART3) && LL_USART_IsActiveFlag_TXE_TXFNF(USART3)) {
        if (tx_pos < tx_len) LL_USART_TransmitData8(USART3, tx_buf[tx_pos++]);
        else LL_USART_DisableIT_TXE_TXFNF(USART3);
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
    if (LL_USART_IsEnabledIT_TXE_TXFNF(USART3)) return;      /* previous burst still going */
    uint8_t tmp[sizeof tx_buf];
    uint16_t n = mc_take_tx(tmp, sizeof tmp);
    if (!n) return;
    memcpy((void *)tx_buf, tmp, n);
    tx_len = n;
    tx_pos = 0;
    LL_USART_EnableIT_TXE_TXFNF(USART3);
}

/* --------------------------------------------------------------- fast ISR */
static inline void bridge(int on)
{
    if (on) {
        if (!LL_TIM_IsEnabledAllOutputs(TIM1) && !LL_TIM_IsActiveFlag_BRK(TIM1) && !LL_TIM_IsActiveFlag_BRK2(TIM1)) {
            LL_GPIO_SetOutputPin(GPIOC, LL_GPIO_PIN_13);       /* DRV_EN_MCU -> AND gates */
            LL_TIM_EnableAllOutputs(TIM1);
        }
    } else {
        LL_TIM_DisableAllOutputs(TIM1);
        LL_GPIO_ResetOutputPin(GPIOC, LL_GPIO_PIN_13);
    }
}

void ADC1_2_IRQHandler(void)
{
    if (!LL_ADC_IsActiveFlag_JEOS(ADC1)) return;
    LL_ADC_ClearFlag_JEOS(ADC1);
    const float k = 3.3f / 4095.0f;
    mc_fast_in_t in;
    in.v_ia = (float)LL_ADC_INJ_ReadConversionData12(ADC1, LL_ADC_INJ_RANK_1) * k;
    in.v_ic = (float)LL_ADC_INJ_ReadConversionData12(ADC1, LL_ADC_INJ_RANK_2) * k;
    in.v_bus_adc = (float)LL_ADC_INJ_ReadConversionData12(ADC1, LL_ADC_INJ_RANK_3) * k;
    in.v_ib = (float)LL_ADC_INJ_ReadConversionData12(ADC2, LL_ADC_INJ_RANK_1) * k;
    in.hall = (uint8_t)((LL_GPIO_ReadInputPort(GPIOC) >> 6) & 7u);
    in.hw_break = (uint8_t)(LL_TIM_IsActiveFlag_BRK2(TIM1) ? 1 : 0);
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
    float vf = adc_read_regular(ADC2, LL_ADC_CHANNEL_9);
    float vm = adc_read_regular(ADC2, LL_ADC_CHANNEL_17);
    s->temp_fet_C = ntc_temp_c(vf, 3.3f, 10000.0f, 10000.0f, 3380.0f);
    s->temp_motor_C = ntc_temp_c(vm, 3.3f, 10000.0f, 10000.0f, 3950.0f);   /* 10k pull-up; 1k series carries no DC. Motor NTC beta: check datasheet */
    s->estop_ok = (uint8_t)(LL_GPIO_IsInputPinSet(GPIOB, LL_GPIO_PIN_12) ? 1 : 0);
    /* clear a TIM1 break once the cause is gone; the core decides whether to re-enable */
    if (LL_TIM_IsActiveFlag_BRK(TIM1) && s->estop_ok) LL_TIM_ClearFlag_BRK(TIM1);
    if (LL_TIM_IsActiveFlag_BRK2(TIM1) && !(mc.faults & SEM_F_OVERCURRENT_HW)) LL_TIM_ClearFlag_BRK2(TIM1);
}

void board_leds(uint8_t state, uint32_t ms)
{
    int blink = (state == SEM_ST_RUN) ? 1 : ((ms / 500u) & 1u);
    if (blink) LL_GPIO_SetOutputPin(GPIOC, LL_GPIO_PIN_11); else LL_GPIO_ResetOutputPin(GPIOC, LL_GPIO_PIN_11);
    if (state == SEM_ST_FAULT) LL_GPIO_SetOutputPin(GPIOC, LL_GPIO_PIN_12); else LL_GPIO_ResetOutputPin(GPIOC, LL_GPIO_PIN_12);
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
    FLASH->SR = FLASH->SR;                                     /* clear error flags */
    /* erase page 127 of bank 2 */
    FLASH->CR = FLASH_CR_PER | FLASH_CR_BKER | (127u << FLASH_CR_PNB_Pos);
    FLASH->CR |= FLASH_CR_STRT;
    while (FLASH->SR & FLASH_SR_BSY) {}
    FLASH->CR = FLASH_CR_PG;
    const uint32_t *src = (const uint32_t *)&r;
    volatile uint32_t *dst = (volatile uint32_t *)HALL_FLASH_ADDR;
    for (uint32_t i = 0; i < sizeof(r) / 4u; i += 2) {
        dst[i] = src[i];
        dst[i + 1] = src[i + 1];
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
    analog_frontend_init();
    usart_init();
    adc_init();
    tim1_init();
}
