/*
 * Vehicle controller core (runs on the vehicle-side STM32F).
 *
 *   pedal potentiometer --ADC-->  \
 *   brake switch        --GPIO-->  >  vc  --UART (sem_proto)-->  SEM-G4 motor driver
 *   main computer       --UART-->  /       <--telemetry---------
 *                                  \--> telemetry forwarded to the main computer
 *
 * Host (main computer) link uses the same framing (sem_proto) with message types below.
 */
#ifndef VC_H
#define VC_H
#include <stdint.h>
#include "../../common/sem_proto.h"

/* host <-> vehicle controller messages (same COBS/CRC framing) */
enum {
    VC_MSG_HOST_CMD   = 0x10,   /* host -> vc: autonomous throttle command, >= 10 Hz */
    VC_MSG_HOST_MODE  = 0x11,   /* host -> vc: request mode change */
    VC_MSG_STATUS     = 0x90,   /* vc -> host: vehicle controller status, 20 Hz */
    /* driver telemetry (TLM_FAST / TLM_SLOW) is forwarded to the host unchanged */
};

enum { VC_MODE_MANUAL = 0, VC_MODE_AUTO = 1 };

/* vc fault bits */
#define VC_F_PEDAL_RANGE     (1u << 0)  /* pedal wire open / short */
#define VC_F_HOST_TIMEOUT    (1u << 1)  /* AUTO mode and host silent */
#define VC_F_DRIVER_TIMEOUT  (1u << 2)  /* no telemetry from the driver */
#define VC_F_DRIVER_FAULT    (1u << 3)  /* driver reports a fault */

typedef struct {
    int16_t throttle_pm;     /* 0..1000 per-mille (negative = regen request, if allowed) */
    uint8_t enable;          /* host wants propulsion enabled */
    uint8_t regen;
} vc_host_cmd_t;

typedef struct {
    uint8_t mode;            /* VC_MODE_* */
    uint8_t faults;
    uint8_t override_active; /* safety driver took over */
    int16_t throttle_out_pm; /* what is being sent to the driver */
    int16_t pedal_pm;
    uint8_t brake;
    uint8_t driver_state;
    uint16_t driver_faults;
} vc_status_t;

typedef struct {
    /* configuration */
    float pedal_v_min, pedal_v_max;   /* ADC volts at released / fully pressed */
    float pedal_v_fault_lo, pedal_v_fault_hi;
    int16_t deadband_pm;
    int16_t override_pm;              /* pedal level that overrides AUTO */
    float slew_pm_per_s;              /* throttle rate limit (rise) */
    uint32_t host_timeout_ms, driver_timeout_ms, drive_period_ms;

    /* inputs */
    float pedal_v;
    uint8_t brake;
    uint8_t key_on;                   /* ignition / arm switch */

    /* state */
    uint8_t mode;
    uint8_t faults;
    uint8_t override_active;
    vc_host_cmd_t host;
    uint32_t host_last_ms, drv_last_ms, last_drive_ms, last_status_ms;
    float throttle;                   /* rate-limited per-mille */
    int16_t pedal_pm;
    uint8_t seq;
    uint8_t sent_enable;

    sem_tlm_fast_t drv_fast;
    sem_tlm_slow_t drv_slow;
    uint8_t have_fast, have_slow;

    sem_rx_t rx_drv, rx_host;

    /* output byte queues */
    uint8_t to_drv[128];  uint16_t to_drv_n;
    uint8_t to_host[256]; uint16_t to_host_n;
} vc_t;

void vc_init(vc_t *v);
/* call every 1 ms */
void vc_tick(vc_t *v, uint32_t now_ms);
/* bytes received from the driver UART / host link */
void vc_rx_driver(vc_t *v, uint8_t byte, uint32_t now_ms);
void vc_rx_host(vc_t *v, uint8_t byte, uint32_t now_ms);
/* fetch bytes to transmit (returns count, clears queue) */
uint16_t vc_take_driver_tx(vc_t *v, uint8_t *buf, uint16_t cap);
uint16_t vc_take_host_tx(vc_t *v, uint8_t *buf, uint16_t cap);
void vc_get_status(const vc_t *v, vc_status_t *s);

/* helpers for the host side (also used by the PC tool / tests) */
uint8_t vc_pack_host_cmd(const vc_host_cmd_t *c, uint8_t *b);
int vc_unpack_host_cmd(const uint8_t *b, uint8_t len, vc_host_cmd_t *c);
uint8_t vc_pack_status(const vc_status_t *s, uint8_t *b);
int vc_unpack_status(const uint8_t *b, uint8_t len, vc_status_t *s);
#endif
