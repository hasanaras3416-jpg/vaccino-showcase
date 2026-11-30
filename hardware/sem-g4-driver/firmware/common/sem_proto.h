/*
 * SEM-G4 UART protocol (vehicle controller <-> motor driver)
 *
 * Physical : UART 3.3 V TTL, 230400 8N1 (driver USART3 PB10/PB11, JST-PH "UART")
 * Framing  : COBS-encoded packet terminated by 0x00.
 *            packet = [type u8][len u8][payload len bytes][crc16 lo][crc16 hi]
 *            CRC-16/CCITT-FALSE over type..payload.
 * Endianness: little endian, all multi-byte fields.
 *
 * Rate     : vehicle sends SEM_MSG_DRIVE at 50-100 Hz. The driver answers every
 *            DRIVE with TLM_FAST and sends TLM_SLOW every 10th answer.
 * Safety   : the driver disables the bridge when no valid DRIVE arrives for
 *            SEM_COMM_TIMEOUT_MS, and only (re)starts when enable goes 0 -> 1
 *            while the throttle command is zero.
 *
 * This file is shared verbatim by both firmwares and the simulator.
 */
#ifndef SEM_PROTO_H
#define SEM_PROTO_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SEM_PROTO_VERSION      1u
#define SEM_UART_BAUD          230400u
#define SEM_COMM_TIMEOUT_MS    200u
#define SEM_MAX_PAYLOAD        48u
#define SEM_MAX_FRAME          (SEM_MAX_PAYLOAD + 4u + 2u + 2u) /* hdr+crc+cobs overhead+delim */

/* ---- message types ---------------------------------------------------- */
enum {
    SEM_MSG_DRIVE      = 0x01, /* vehicle -> driver */
    SEM_MSG_SET_PARAM  = 0x02, /* vehicle -> driver */
    SEM_MSG_CLEAR_FAULT= 0x03, /* vehicle -> driver */
    SEM_MSG_TLM_FAST   = 0x81, /* driver -> vehicle */
    SEM_MSG_TLM_SLOW   = 0x82, /* driver -> vehicle */
    SEM_MSG_PARAM_ACK  = 0x83, /* driver -> vehicle */
};

/* control modes in DRIVE */
enum {
    SEM_MODE_OFF      = 0,  /* bridge off (coast) */
    SEM_MODE_TORQUE   = 1,  /* setpoint = per-mille of max phase current (q-axis) */
    SEM_MODE_SPEED    = 2,  /* setpoint = motor rpm (mechanical) */
    SEM_MODE_DUTY     = 3,  /* setpoint = per-mille voltage (open loop, test only) */
};

/* DRIVE flags */
#define SEM_DRV_FLAG_ENABLE   0x01u /* request bridge enable */
#define SEM_DRV_FLAG_REGEN    0x02u /* allow negative torque (regenerative braking) */
#define SEM_DRV_FLAG_REVERSE  0x04u /* reverse direction (only accepted at standstill) */

/* driver states */
enum {
    SEM_ST_INIT = 0, SEM_ST_IDLE = 1, SEM_ST_RUN = 2, SEM_ST_FAULT = 3, SEM_ST_CALIB = 4,
};

/* fault bits (TLM_FAST.faults) */
#define SEM_F_OVERCURRENT_HW  (1u << 0)  /* comparator / TIM1 break */
#define SEM_F_OVERCURRENT_SW  (1u << 1)
#define SEM_F_OVERVOLTAGE     (1u << 2)
#define SEM_F_UNDERVOLTAGE    (1u << 3)
#define SEM_F_OVERTEMP_FET    (1u << 4)
#define SEM_F_OVERTEMP_MOTOR  (1u << 5)
#define SEM_F_HALL            (1u << 6)  /* invalid hall code / sequence */
#define SEM_F_COMM_TIMEOUT    (1u << 7)
#define SEM_F_ESTOP           (1u << 8)  /* hardware enable line low */
#define SEM_F_CALIBRATION     (1u << 9)  /* current-sense offset out of range */
#define SEM_F_THROTTLE_AT_EN  (1u << 10) /* enable requested with non-zero setpoint */
#define SEM_F_STALL           (1u << 11)
#define SEM_F_LATCHED_MASK    (SEM_F_OVERCURRENT_HW | SEM_F_OVERCURRENT_SW | SEM_F_HALL | SEM_F_CALIBRATION)

/* warning bits (TLM_FAST.warnings) */
#define SEM_W_DERATE_TEMP     (1u << 0)
#define SEM_W_DERATE_VOLTAGE  (1u << 1)
#define SEM_W_CURRENT_LIMIT   (1u << 2)
#define SEM_W_HALL_GLITCH     (1u << 3)

/* parameter ids for SET_PARAM */
enum {
    SEM_P_MAX_PHASE_CURRENT_mA = 1, /* q-axis current at 1000 per-mille */
    SEM_P_MAX_REGEN_CURRENT_mA = 2,
    SEM_P_MAX_BUS_CURRENT_mA   = 3,
    SEM_P_RAMP_mA_PER_MS       = 4, /* current setpoint slew rate */
    SEM_P_MAX_RPM              = 5,
    SEM_P_SPEED_KP_x1000       = 6,
    SEM_P_SPEED_KI_x1000       = 7,
    SEM_P_HALL_LEARN           = 20, /* value 1: start hall-table learning (wheels lifted!), saved to flash */
    SEM_P_COUNT
};

/* ---- payloads (packed manually, see sem_proto.c) ------------------------ */
typedef struct {
    uint8_t  seq;        /* increments every message, echoed in TLM_FAST */
    uint8_t  mode;       /* SEM_MODE_* */
    uint8_t  flags;      /* SEM_DRV_FLAG_* */
    int16_t  setpoint;   /* see mode */
} sem_drive_t;           /* 5 bytes */

typedef struct {
    uint8_t  id;
    int32_t  value;
} sem_param_t;           /* 5 bytes */

typedef struct {
    uint8_t  seq_echo;
    uint8_t  state;          /* SEM_ST_* */
    uint16_t faults;         /* SEM_F_* */
    uint8_t  warnings;       /* SEM_W_* */
    uint16_t vbus_mV;
    int16_t  ibus_mA;        /* estimated battery current, + = discharge */
    int16_t  iq_mA;          /* measured torque current */
    int16_t  iq_ref_mA;
    int16_t  rpm;            /* mechanical motor rpm (signed) */
    int16_t  duty_permille;  /* voltage vector magnitude */
} sem_tlm_fast_t;            /* 18 bytes */

typedef struct {
    int16_t  temp_fet_dC;    /* 0.1 degC */
    int16_t  temp_motor_dC;
    uint32_t energy_mWh;     /* battery energy used since power-up (net) */
    uint32_t charge_mAh;
    uint32_t uptime_ms;
    uint32_t odometer_halls; /* hall transitions since power-up */
    uint8_t  fw_major, fw_minor;
    uint8_t  proto_version;
} sem_tlm_slow_t;            /* 23 bytes */

typedef struct {
    uint8_t  id;
    uint8_t  ok;
    int32_t  value;          /* value now in effect */
} sem_param_ack_t;

/* ---- CRC / COBS -------------------------------------------------------- */
uint16_t sem_crc16(const uint8_t *data, size_t len);
size_t   sem_cobs_encode(const uint8_t *in, size_t len, uint8_t *out);  /* no delimiter */
size_t   sem_cobs_decode(const uint8_t *in, size_t len, uint8_t *out);  /* 0 on error */

/* Build a full frame (COBS + trailing 0x00) into out; returns frame length, 0 on error. */
size_t sem_frame_build(uint8_t type, const uint8_t *payload, uint8_t len, uint8_t *out, size_t out_cap);

/* ---- payload pack / unpack (return byte count, 0 on size error) -------- */
uint8_t sem_pack_drive(const sem_drive_t *m, uint8_t *buf);
int     sem_unpack_drive(const uint8_t *buf, uint8_t len, sem_drive_t *m);
uint8_t sem_pack_param(const sem_param_t *m, uint8_t *buf);
int     sem_unpack_param(const uint8_t *buf, uint8_t len, sem_param_t *m);
uint8_t sem_pack_tlm_fast(const sem_tlm_fast_t *m, uint8_t *buf);
int     sem_unpack_tlm_fast(const uint8_t *buf, uint8_t len, sem_tlm_fast_t *m);
uint8_t sem_pack_tlm_slow(const sem_tlm_slow_t *m, uint8_t *buf);
int     sem_unpack_tlm_slow(const uint8_t *buf, uint8_t len, sem_tlm_slow_t *m);
uint8_t sem_pack_param_ack(const sem_param_ack_t *m, uint8_t *buf);
int     sem_unpack_param_ack(const uint8_t *buf, uint8_t len, sem_param_ack_t *m);

/* ---- streaming receiver ------------------------------------------------- */
typedef struct {
    uint8_t  buf[SEM_MAX_FRAME];
    uint16_t n;
    uint8_t  overflow;
    /* statistics */
    uint32_t frames_ok, crc_errors, framing_errors;
} sem_rx_t;

typedef struct {
    uint8_t type;
    uint8_t len;
    uint8_t payload[SEM_MAX_PAYLOAD];
} sem_packet_t;

void sem_rx_init(sem_rx_t *rx);
/* Feed one received byte. Returns 1 and fills *pkt when a valid packet completed. */
int  sem_rx_feed(sem_rx_t *rx, uint8_t byte, sem_packet_t *pkt);

#ifdef __cplusplus
}
#endif
#endif /* SEM_PROTO_H */
