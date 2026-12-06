/* SEM-G4 motor driver firmware entry point. */
#include "../board/board.h"
#include "../core/mc.h"

int main(void)
{
    mc_init();
    board_init();                      /* starts PWM timer + ADC ISR; bridge stays off (MOE = 0) */

    mc_hall_table_t t;
    if (board_load_hall_table(&t))
        mc_set_hall_table(&t);         /* otherwise the default table is used until learning is run */

    sem_rx_t rx;
    sem_rx_init(&rx);
    uint32_t last = g_ms;
    for (;;) {
        uint8_t b;
        sem_packet_t pkt;
        while (board_uart_getc(&b))
            if (sem_rx_feed(&rx, b, &pkt))
                mc_on_packet(&pkt, g_ms);
        board_uart_pump_tx();

        if (g_ms != last) {            /* 1 kHz slow loop */
            last = g_ms;
            mc_slow_in_t s;
            board_read_slow(&s);
            mc_slow(last, &s);
            board_leds(mc.state, last);
            board_fan(mc.fan);
            if (mc.hall_table_updated) {
                mc.hall_table_updated = 0;
                board_save_hall_table(&mc.hall_tab);
            }
        }
    }
}
