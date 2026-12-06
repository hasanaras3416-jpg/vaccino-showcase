/*
 * SEM-G4 motor control core: hardware-independent.
 *
 * The board layer (or the simulator) calls:
 *   mc_init()                 once
 *   mc_fast(&in)              every PWM period (20 kHz, from the ADC injected-conversion ISR)
 *                             -> returns phase duties and bridge enable
 *   mc_slow(now_ms, &slow_in) every 1 ms (temperatures, protections, state machine)
 *   mc_on_packet(pkt, now_ms) for every valid protocol packet from the UART
 *   mc_take_tx(buf, cap)      to fetch bytes queued for UART transmission
 */
#ifndef MC_H
#define MC_H

#include <stdint.h>
#include "mc_config.h"
#include "../../common/sem_proto.h"

typedef struct {
    float v_ia, v_ib, v_ic;   /* current-sense amplifier outputs, volts at ADC pin */
    float v_bus_adc;          /* bus divider, volts at ADC pin */
    uint8_t hall;             /* bit0 = H1, bit1 = H2, bit2 = H3 (logic level) */
    uint8_t hw_break;         /* 1 if TIM1 break (COMP OCP or ESTOP) is active */
} mc_fast_in_t;

typedef struct {
    float duty[3];            /* 0..1, phase A/B/C */
    uint8_t enable;           /* 1: bridge switching, 0: all gates off (coast) */
} mc_fast_out_t;

typedef struct {
    float temp_fet_C;
    float temp_motor_C;
    uint8_t estop_ok;         /* ESTOP_OK input level */
} mc_slow_in_t;

/* hall calibration result: electrical angle (rad) at the centre of each hall state, NaN if unused */
typedef struct {
    float angle[8];
    uint8_t valid;
    int8_t direction;         /* +1 if hall sequence advances with positive rotation */
} mc_hall_table_t;

typedef struct {
    /* configuration (runtime adjustable via SET_PARAM) */
    float i_max, i_regen, ibus_max, ramp, rpm_max, spd_kp, spd_ki;
    mc_hall_table_t hall_tab;

    /* state */
    uint8_t state;
    uint16_t faults;
    uint8_t warnings;
    float offs[3];
    uint32_t calib_n;
    float calib_acc[3];

    /* command */
    uint8_t mode, flags, last_seq;
    int16_t setpoint;
    uint32_t last_cmd_ms;
    uint8_t enable_armed;     /* enable flag seen low since last fault/power-up */
    uint8_t prev_enable;

    /* measurements */
    float ia, ib, ic, vbus, id, iq, rpm, theta_e, omega_e;
    float temp_fet, temp_mot;

    /* control */
    float iq_ref, iq_ref_target, id_ref;
    float int_d, int_q, spd_int;
    float vd, vq, duty_mag;
    float kp, ki;
    float derate;
    float i_lim;              /* present positive current limit after I2t fold-back (A) */
    float i2t;                /* I2t accumulator above MC_I_CONT^2 (A^2 s) */
    float i_avg;              /* 1 s average phase current magnitude, fan decision (A) */
    uint8_t fan;              /* heat-sink fan request, the board drives FAN_PWM (PD15) */
    uint32_t fan_on_ms;       /* time the fan was last switched on */

    /* hall tracking */
    uint8_t hall_prev;
    uint32_t hall_t_last;     /* fast ticks at last valid transition */
    uint32_t hall_bad_ticks;
    float hall_period_ticks;  /* fast ticks between transitions */
    int8_t hall_dir;
    uint32_t hall_count;

    /* stall */
    uint32_t stall_ms;

    /* energy */
    double energy_J, charge_C;
    float ibus;

    /* time */
    uint32_t ticks;           /* fast ticks */
    uint32_t now_ms;

    /* telemetry tx queue */
    uint8_t tx[256];
    uint16_t tx_head, tx_tail;
    uint8_t tlm_div;

    /* hall learning (state CALIB with mode HALL_LEARN) */
    uint8_t learning;
    float learn_theta;
    float learn_sin[8], learn_cos[8];
    uint32_t learn_cnt[8];
    volatile uint8_t hall_table_updated;   /* set when learning finished OK; board layer saves to flash */
} mc_t;

extern mc_t mc;

void mc_init(void);
void mc_fast(const mc_fast_in_t *in, mc_fast_out_t *out);
void mc_slow(uint32_t now_ms, const mc_slow_in_t *in);
void mc_on_packet(const sem_packet_t *pkt, uint32_t now_ms);
uint16_t mc_take_tx(uint8_t *buf, uint16_t cap);
void mc_set_hall_table(const mc_hall_table_t *t);

/* bench helper: start automatic hall learning (open-loop rotation at low current) */
void mc_start_hall_learning(void);

#endif
