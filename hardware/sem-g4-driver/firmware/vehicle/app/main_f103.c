/*
 * Vehicle controller firmware for STM32F103C8 ("Blue Pill" or equivalent).
 *
 *   PA9 / PA10   USART1 TX/RX -> SEM-G4 driver UART connector (TX->RX, RX->TX, GND), 230400 8N1
 *   PA2 / PA3    USART2 TX/RX -> main computer (UART or USB-serial adapter), 230400 8N1
 *   PA0          ADC1_IN0 pedal potentiometer / hall pedal (0.8-4.2 V through a 2:3 divider -> 0.55-2.75 V)
 *   PB12         brake switch, active low (internal pull-up)
 *   PB13         key / arm switch, active low (internal pull-up)
 *   PC13         on-board LED (active low): on = drive enabled, blinking = fault
 *
 * The control logic (vc.c) is portable; only this file is MCU specific.
 */
#include "stm32f1xx.h"
#include "stm32f1xx_ll_bus.h"
#include "stm32f1xx_ll_rcc.h"
#include "stm32f1xx_ll_system.h"
#include "stm32f1xx_ll_gpio.h"
#include "stm32f1xx_ll_adc.h"
#include "stm32f1xx_ll_usart.h"
#include "../core/vc.h"

static vc_t vc;
static volatile uint32_t g_ms;

typedef struct {
    volatile uint8_t buf[256];
    volatile uint8_t head, tail;
} ring_t;
static ring_t rx1, rx2, tx1, tx2;

static int ring_put(ring_t *r, uint8_t b)
{
    uint8_t n = (uint8_t)(r->head + 1u);
    if (n == r->tail) return 0;
    r->buf[r->head] = b;
    r->head = n;
    return 1;
}
static int ring_get(ring_t *r, uint8_t *b)
{
    if (r->tail == r->head) return 0;
    *b = r->buf[r->tail];
    r->tail = (uint8_t)(r->tail + 1u);
    return 1;
}

static void clock_init(void)
{
    LL_FLASH_SetLatency(LL_FLASH_LATENCY_2);
    LL_RCC_HSE_Enable();
    while (!LL_RCC_HSE_IsReady()) {}
    LL_RCC_PLL_ConfigDomain_SYS(LL_RCC_PLLSOURCE_HSE_DIV_1, LL_RCC_PLL_MUL_9);   /* 72 MHz */
    LL_RCC_PLL_Enable();
    while (!LL_RCC_PLL_IsReady()) {}
    LL_RCC_SetAHBPrescaler(LL_RCC_SYSCLK_DIV_1);
    LL_RCC_SetAPB1Prescaler(LL_RCC_APB1_DIV_2);                                  /* 36 MHz */
    LL_RCC_SetAPB2Prescaler(LL_RCC_APB2_DIV_1);                                  /* 72 MHz */
    LL_RCC_SetSysClkSource(LL_RCC_SYS_CLKSOURCE_PLL);
    while (LL_RCC_GetSysClkSource() != LL_RCC_SYS_CLKSOURCE_STATUS_PLL) {}
    SystemCoreClock = 72000000u;
    SysTick_Config(72000u);
}

static void uart_init(USART_TypeDef *u, uint32_t clk, IRQn_Type irq)
{
    LL_USART_SetBaudRate(u, clk, SEM_UART_BAUD);              /* F103: fixed 16x oversampling */
    LL_USART_SetDataWidth(u, LL_USART_DATAWIDTH_8B);
    LL_USART_SetStopBitsLength(u, LL_USART_STOPBITS_1);
    LL_USART_SetParity(u, LL_USART_PARITY_NONE);
    LL_USART_SetTransferDirection(u, LL_USART_DIRECTION_TX_RX);
    LL_USART_EnableIT_RXNE(u);
    LL_USART_Enable(u);
    NVIC_SetPriority(irq, 1);
    NVIC_EnableIRQ(irq);
}

static void periph_init(void)
{
    LL_APB2_GRP1_EnableClock(LL_APB2_GRP1_PERIPH_GPIOA | LL_APB2_GRP1_PERIPH_GPIOB | LL_APB2_GRP1_PERIPH_GPIOC |
                             LL_APB2_GRP1_PERIPH_AFIO | LL_APB2_GRP1_PERIPH_USART1 | LL_APB2_GRP1_PERIPH_ADC1);
    LL_APB1_GRP1_EnableClock(LL_APB1_GRP1_PERIPH_USART2);
    /* UART pins */
    LL_GPIO_SetPinMode(GPIOA, LL_GPIO_PIN_9, LL_GPIO_MODE_ALTERNATE);
    LL_GPIO_SetPinSpeed(GPIOA, LL_GPIO_PIN_9, LL_GPIO_SPEED_FREQ_HIGH);
    LL_GPIO_SetPinOutputType(GPIOA, LL_GPIO_PIN_9, LL_GPIO_OUTPUT_PUSHPULL);
    LL_GPIO_SetPinMode(GPIOA, LL_GPIO_PIN_10, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinPull(GPIOA, LL_GPIO_PIN_10, LL_GPIO_PULL_UP);
    LL_GPIO_SetPinMode(GPIOA, LL_GPIO_PIN_2, LL_GPIO_MODE_ALTERNATE);
    LL_GPIO_SetPinSpeed(GPIOA, LL_GPIO_PIN_2, LL_GPIO_SPEED_FREQ_HIGH);
    LL_GPIO_SetPinOutputType(GPIOA, LL_GPIO_PIN_2, LL_GPIO_OUTPUT_PUSHPULL);
    LL_GPIO_SetPinMode(GPIOA, LL_GPIO_PIN_3, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinPull(GPIOA, LL_GPIO_PIN_3, LL_GPIO_PULL_UP);
    /* switches */
    LL_GPIO_SetPinMode(GPIOB, LL_GPIO_PIN_12, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinPull(GPIOB, LL_GPIO_PIN_12, LL_GPIO_PULL_UP);
    LL_GPIO_SetPinMode(GPIOB, LL_GPIO_PIN_13, LL_GPIO_MODE_INPUT);
    LL_GPIO_SetPinPull(GPIOB, LL_GPIO_PIN_13, LL_GPIO_PULL_UP);
    /* LED */
    LL_GPIO_SetOutputPin(GPIOC, LL_GPIO_PIN_13);
    LL_GPIO_SetPinMode(GPIOC, LL_GPIO_PIN_13, LL_GPIO_MODE_OUTPUT);
    LL_GPIO_SetPinSpeed(GPIOC, LL_GPIO_PIN_13, LL_GPIO_SPEED_FREQ_LOW);
    /* pedal ADC */
    LL_GPIO_SetPinMode(GPIOA, LL_GPIO_PIN_0, LL_GPIO_MODE_ANALOG);
    LL_RCC_SetADCClockSource(LL_RCC_ADC_CLKSRC_PCLK2_DIV_6);                    /* 12 MHz */
    LL_ADC_REG_SetTriggerSource(ADC1, LL_ADC_REG_TRIG_SOFTWARE);
    LL_ADC_SetChannelSamplingTime(ADC1, LL_ADC_CHANNEL_0, LL_ADC_SAMPLINGTIME_239CYCLES_5);
    LL_ADC_REG_SetSequencerRanks(ADC1, LL_ADC_REG_RANK_1, LL_ADC_CHANNEL_0);
    LL_ADC_Enable(ADC1);
    for (volatile int i = 0; i < 10000; i++) {}
    LL_ADC_StartCalibration(ADC1);
    while (LL_ADC_IsCalibrationOnGoing(ADC1)) {}

    uart_init(USART1, 72000000u, USART1_IRQn);
    uart_init(USART2, 36000000u, USART2_IRQn);
}

static void uart_irq(USART_TypeDef *u, ring_t *rx, ring_t *tx)
{
    if (LL_USART_IsActiveFlag_RXNE(u) || LL_USART_IsActiveFlag_ORE(u)) {
        uint8_t b = LL_USART_ReceiveData8(u);                 /* reading DR also clears ORE */
        ring_put(rx, b);
    }
    if (LL_USART_IsEnabledIT_TXE(u) && LL_USART_IsActiveFlag_TXE(u)) {
        uint8_t b;
        if (ring_get(tx, &b)) LL_USART_TransmitData8(u, b);
        else LL_USART_DisableIT_TXE(u);
    }
}
void USART1_IRQHandler(void) { uart_irq(USART1, &rx1, &tx1); }
void USART2_IRQHandler(void) { uart_irq(USART2, &rx2, &tx2); }
void SysTick_Handler(void) { g_ms++; }

static void uart_send(USART_TypeDef *u, ring_t *tx, const uint8_t *b, uint16_t n)
{
    for (uint16_t i = 0; i < n; i++)
        if (!ring_put(tx, b[i])) break;
    LL_USART_EnableIT_TXE(u);
}

static float read_pedal_v(void)
{
    LL_ADC_REG_StartConversionSWStart(ADC1);
    uint32_t guard = 100000;
    while (!LL_ADC_IsActiveFlag_EOS(ADC1) && --guard) {}
    LL_ADC_ClearFlag_EOS(ADC1);
    return (float)LL_ADC_REG_ReadConversionData12(ADC1) * (3.3f / 4095.0f);
}

int main(void)
{
    clock_init();
    periph_init();
    vc_init(&vc);
    uint32_t last = g_ms;
    for (;;) {
        uint8_t b;
        while (ring_get(&rx1, &b)) vc_rx_driver(&vc, b, g_ms);
        while (ring_get(&rx2, &b)) vc_rx_host(&vc, b, g_ms);
        if (g_ms != last) {
            last = g_ms;
            /* 4-sample average against pedal noise */
            float v = 0;
            for (int i = 0; i < 4; i++) v += read_pedal_v();
            vc.pedal_v = v * 0.25f;
            vc.brake = !LL_GPIO_IsInputPinSet(GPIOB, LL_GPIO_PIN_12);
            vc.key_on = !LL_GPIO_IsInputPinSet(GPIOB, LL_GPIO_PIN_13);
            vc_tick(&vc, last);
            uint8_t out[128];
            uint16_t n = vc_take_driver_tx(&vc, out, sizeof out);
            if (n) uart_send(USART1, &tx1, out, n);
            n = vc_take_host_tx(&vc, out, sizeof out);
            if (n) uart_send(USART2, &tx2, out, n);
            /* LED: solid when driving, 2 Hz blink on fault, off when idle */
            int led = vc.faults ? (int)((last / 250u) & 1u) : vc.sent_enable;
            if (led) LL_GPIO_ResetOutputPin(GPIOC, LL_GPIO_PIN_13); else LL_GPIO_SetOutputPin(GPIOC, LL_GPIO_PIN_13);
        }
    }
}
