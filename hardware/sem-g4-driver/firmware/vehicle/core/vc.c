/* Vehicle controller core: throttle arbitration, driver link, host link. */
#include "vc.h"
#include <string.h>

static float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }

void vc_init(vc_t *v)
{
    memset(v, 0, sizeof(*v));
    v->pedal_v_min = 0.55f;      /* typical hall pedal 0.8..4.2 V through 2:3 divider */
    v->pedal_v_max = 2.75f;
    v->pedal_v_fault_lo = 0.25f;
    v->pedal_v_fault_hi = 3.10f;
    v->deadband_pm = 50;
    v->override_pm = 150;
    v->slew_pm_per_s = 2000.0f;  /* 0 -> 100 % in 0.5 s */
    v->host_timeout_ms = 200;
    v->driver_timeout_ms = 200;
    v->drive_period_ms = 20;     /* 50 Hz */
    v->mode = VC_MODE_MANUAL;
    sem_rx_init(&v->rx_drv);
    sem_rx_init(&v->rx_host);
}

static void q_frame(uint8_t *q, uint16_t *n, uint16_t cap, uint8_t type, const uint8_t *pl, uint8_t len)
{
    uint8_t fr[SEM_MAX_FRAME];
    size_t k = sem_frame_build(type, pl, len, fr, sizeof fr);
    if (k && *n + k <= cap) {
        memcpy(q + *n, fr, k);
        *n = (uint16_t)(*n + k);
    }
}

uint8_t vc_pack_host_cmd(const vc_host_cmd_t *c, uint8_t *b)
{
    b[0] = (uint8_t)c->throttle_pm; b[1] = (uint8_t)((uint16_t)c->throttle_pm >> 8);
    b[2] = c->enable; b[3] = c->regen;
    return 4;
}
int vc_unpack_host_cmd(const uint8_t *b, uint8_t len, vc_host_cmd_t *c)
{
    if (len != 4) return 0;
    c->throttle_pm = (int16_t)(b[0] | (b[1] << 8)); c->enable = b[2]; c->regen = b[3];
    return 1;
}
uint8_t vc_pack_status(const vc_status_t *s, uint8_t *b)
{
    b[0] = s->mode; b[1] = s->faults; b[2] = s->override_active;
    b[3] = (uint8_t)s->throttle_out_pm; b[4] = (uint8_t)((uint16_t)s->throttle_out_pm >> 8);
    b[5] = (uint8_t)s->pedal_pm; b[6] = (uint8_t)((uint16_t)s->pedal_pm >> 8);
    b[7] = s->brake; b[8] = s->driver_state;
    b[9] = (uint8_t)s->driver_faults; b[10] = (uint8_t)(s->driver_faults >> 8);
    return 11;
}
int vc_unpack_status(const uint8_t *b, uint8_t len, vc_status_t *s)
{
    if (len != 11) return 0;
    s->mode = b[0]; s->faults = b[1]; s->override_active = b[2];
    s->throttle_out_pm = (int16_t)(b[3] | (b[4] << 8)); s->pedal_pm = (int16_t)(b[5] | (b[6] << 8));
    s->brake = b[7]; s->driver_state = b[8]; s->driver_faults = (uint16_t)(b[9] | (b[10] << 8));
    return 1;
}

void vc_get_status(const vc_t *v, vc_status_t *s)
{
    s->mode = v->mode;
    s->faults = v->faults;
    s->override_active = v->override_active;
    s->throttle_out_pm = (int16_t)v->throttle;
    s->pedal_pm = v->pedal_pm;
    s->brake = v->brake;
    s->driver_state = v->have_fast ? v->drv_fast.state : 0xFF;
    s->driver_faults = v->have_fast ? v->drv_fast.faults : 0;
}

void vc_rx_driver(vc_t *v, uint8_t byte, uint32_t now_ms)
{
    sem_packet_t p;
    if (!sem_rx_feed(&v->rx_drv, byte, &p))
        return;
    if (p.type == SEM_MSG_TLM_FAST && sem_unpack_tlm_fast(p.payload, p.len, &v->drv_fast)) {
        v->have_fast = 1;
        v->drv_last_ms = now_ms;
    } else if (p.type == SEM_MSG_TLM_SLOW && sem_unpack_tlm_slow(p.payload, p.len, &v->drv_slow)) {
        v->have_slow = 1;
    }
    /* forward every driver telemetry packet to the host unchanged */
    if (p.type == SEM_MSG_TLM_FAST || p.type == SEM_MSG_TLM_SLOW || p.type == SEM_MSG_PARAM_ACK)
        q_frame(v->to_host, &v->to_host_n, sizeof v->to_host, p.type, p.payload, p.len);
}

void vc_rx_host(vc_t *v, uint8_t byte, uint32_t now_ms)
{
    sem_packet_t p;
    if (!sem_rx_feed(&v->rx_host, byte, &p))
        return;
    if (p.type == VC_MSG_HOST_CMD) {
        vc_host_cmd_t c;
        if (vc_unpack_host_cmd(p.payload, p.len, &c)) {
            v->host = c;
            v->host_last_ms = now_ms;
        }
    } else if (p.type == VC_MSG_HOST_MODE && p.len == 1) {
        /* AUTO is only entered with the pedal released and the brake off */
        if (p.payload[0] == VC_MODE_AUTO && v->pedal_pm == 0 && !v->brake) {
            v->mode = VC_MODE_AUTO;
            v->override_active = 0;
            v->host_last_ms = now_ms;
        } else if (p.payload[0] == VC_MODE_MANUAL) {
            v->mode = VC_MODE_MANUAL;
        }
    } else if (p.type == SEM_MSG_SET_PARAM || p.type == SEM_MSG_CLEAR_FAULT) {
        /* parameter / fault-clear requests pass through to the driver */
        q_frame(v->to_drv, &v->to_drv_n, sizeof v->to_drv, p.type, p.payload, p.len);
    }
}

void vc_tick(vc_t *v, uint32_t now_ms)
{
    /* ---- pedal ---- */
    uint8_t f = 0;
    if (v->pedal_v < v->pedal_v_fault_lo || v->pedal_v > v->pedal_v_fault_hi) {
        f |= VC_F_PEDAL_RANGE;
        v->pedal_pm = 0;
    } else {
        float x = (v->pedal_v - v->pedal_v_min) / (v->pedal_v_max - v->pedal_v_min) * 1000.0f;
        x = clampf(x, 0, 1000);
        /* dead band then rescale to full range */
        x = x < v->deadband_pm ? 0 : (x - v->deadband_pm) * 1000.0f / (1000.0f - v->deadband_pm);
        v->pedal_pm = (int16_t)x;
    }

    /* ---- host link ---- */
    int host_alive = now_ms - v->host_last_ms <= v->host_timeout_ms;
    if (v->mode == VC_MODE_AUTO && !host_alive)
        f |= VC_F_HOST_TIMEOUT;

    /* ---- driver link ---- */
    if (now_ms > 1000 && now_ms - v->drv_last_ms > v->driver_timeout_ms)
        f |= VC_F_DRIVER_TIMEOUT;
    if (v->have_fast && v->drv_fast.faults)
        f |= VC_F_DRIVER_FAULT;

    /* ---- arbitration ---- */
    if (v->mode == VC_MODE_AUTO && v->pedal_pm >= v->override_pm) {
        v->mode = VC_MODE_MANUAL;              /* safety driver takes over */
        v->override_active = 1;
    }
    float target;
    int enable;
    if (v->mode == VC_MODE_AUTO) {
        target = host_alive ? (float)v->host.throttle_pm : 0;
        enable = v->key_on && host_alive && v->host.enable;
        if (target < 0 && !v->host.regen)
            target = 0;
    } else {
        target = (float)v->pedal_pm;
        enable = v->key_on;
    }
    if (v->brake || (f & VC_F_PEDAL_RANGE && v->mode == VC_MODE_MANUAL))
        target = 0;
    target = clampf(target, -1000, 1000);

    /* rate limit on increase, immediate on decrease */
    float up = v->slew_pm_per_s * 0.001f;
    if (target > v->throttle)
        v->throttle = (target - v->throttle > up) ? v->throttle + up : target;
    else
        v->throttle = target;

    /* the driver refuses enable with non-zero setpoint: send enable only after throttle reached 0 once */
    if (!enable)
        v->sent_enable = 0;
    else if (!v->sent_enable && v->throttle <= 0.5f)
        v->sent_enable = 1;
    /* a driver fault needs enable released before it can re-arm */
    if (f & VC_F_DRIVER_FAULT)
        v->sent_enable = 0;
    v->faults = f;

    /* ---- periodic DRIVE ---- */
    if (now_ms - v->last_drive_ms >= v->drive_period_ms) {
        v->last_drive_ms = now_ms;
        sem_drive_t d;
        d.seq = ++v->seq;
        d.mode = SEM_MODE_TORQUE;
        d.flags = (uint8_t)((v->sent_enable ? SEM_DRV_FLAG_ENABLE : 0) |
                            ((v->mode == VC_MODE_AUTO && v->host.regen) ? SEM_DRV_FLAG_REGEN : 0));
        d.setpoint = v->sent_enable ? (int16_t)v->throttle : 0;
        uint8_t pl[8];
        q_frame(v->to_drv, &v->to_drv_n, sizeof v->to_drv, SEM_MSG_DRIVE, pl, sem_pack_drive(&d, pl));
    }
    /* ---- status to host, 20 Hz ---- */
    if (now_ms - v->last_status_ms >= 50) {
        v->last_status_ms = now_ms;
        vc_status_t s;
        uint8_t pl[16];
        vc_get_status(v, &s);
        q_frame(v->to_host, &v->to_host_n, sizeof v->to_host, VC_MSG_STATUS, pl, vc_pack_status(&s, pl));
    }
}

uint16_t vc_take_driver_tx(vc_t *v, uint8_t *buf, uint16_t cap)
{
    uint16_t n = v->to_drv_n < cap ? v->to_drv_n : cap;
    memcpy(buf, v->to_drv, n);
    memmove(v->to_drv, v->to_drv + n, v->to_drv_n - n);
    v->to_drv_n = (uint16_t)(v->to_drv_n - n);
    return n;
}

uint16_t vc_take_host_tx(vc_t *v, uint8_t *buf, uint16_t cap)
{
    uint16_t n = v->to_host_n < cap ? v->to_host_n : cap;
    memcpy(buf, v->to_host, n);
    memmove(v->to_host, v->to_host + n, v->to_host_n - n);
    v->to_host_n = (uint16_t)(v->to_host_n - n);
    return n;
}
