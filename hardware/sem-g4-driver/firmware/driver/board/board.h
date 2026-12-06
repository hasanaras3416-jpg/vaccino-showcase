#ifndef BOARD_H
#define BOARD_H
#include <stdint.h>
#include "../core/mc.h"

extern volatile uint32_t g_ms;

void board_init(void);
int  board_uart_getc(uint8_t *b);
void board_uart_pump_tx(void);
void board_read_slow(mc_slow_in_t *s);
void board_leds(uint8_t state, uint32_t ms);
void board_fan(uint8_t on);
int  board_save_hall_table(const mc_hall_table_t *t);
int  board_load_hall_table(mc_hall_table_t *t);
#endif
