/* SEM-G4 motor control core (see mc.h). Single precision float, runs on Cortex-M4F. */
#include "mc.h"
#include <math.h>
#include <string.h>
#include <stdlib.h>

#define PI_F      3.14159265f
#define TWO_PI_F  6.28318531f
#define SQRT3_F   1.73205081f
#define INV_SQRT3 0.57735027f

mc_t mc;

/* ------------------------------------------------------------------ helpers */
static float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }
static float wrap_pi(float a)
{
    while (a > PI_F) a -= TWO_PI_F;
    while (a <= -PI_F) a += TWO_PI_F;
    return a;
}
static float wrap_2pi(float a)
{
    while (a >= TWO_PI_F) a -= TWO_PI_F;
    while (a < 0.0f) a += TWO_PI_F;
    return a;
}
static int hall_valid(uint8_t h) { return h >= 1 && h <= 6; }

/* ---------------------------------------------------------------- tx queue */
static void tx_put(const uint8_t *b, uint16_t n)
{
    for (uint16_t i = 0; i < n; i++) {
        uint16_t next = (uint16_t)((mc.tx_head + 1u) % sizeof(mc.tx));
        if (next == mc.tx_tail)
            return;                                   /* full: drop rest of frame */
        mc.tx[mc.tx_head] = b[i];
        mc.tx_head = next;
    }
}

uint16_t mc_take_tx(uint8_t *buf, uint16_t cap)
{
    uint16_t n = 0;
    while (n < cap && mc.tx_tail != mc.tx_head) {
        buf[n++] = mc.tx[mc.tx_tail];
        mc.tx_tail = (uint16_t)((mc.tx_tail + 1u) % sizeof(mc.tx));
    }
    return n;
}

static void send(uint8_t type, const uint8_t *pl, uint8_t len)
{
    uint8_t fr[SEM_MAX_FRAME];
    size_t n = sem_frame_build(type, pl, len, fr, sizeof fr);
    if (n)
        tx_put(fr, (uint16_t)n);
}

/* --------------------------------------------------------------------- init */
static void default_hall_table(mc_hall_table_t *t)
{
    /* Typical 120-degree hall placement; replaced by learned table. Sequence 1,3,2,6,4,5. */
    static const uint8_t seq[6] = {1, 3, 2, 6, 4, 5};
    for (int i = 0; i < 8; i++) t->angle[i] = NAN;
    for (int k = 0; k < 6; k++) t->angle[seq[k]] = wrap_2pi((float)k * (PI_F / 3.0f));
    t->valid = 1;
    t->direction = 1;
}

void mc_init(void)
{
    memset(&mc, 0, sizeof(mc));
    mc.i_max = MC_I_MAX_DEFAULT;
    mc.i_regen = MC_I_REGEN_DEFAULT;
    mc.ibus_max = MC_IBUS_MAX_DEFAULT;
    mc.ramp = MC_RAMP_DEFAULT;
    mc.rpm_max = MC_RPM_MAX_DEFAULT;
    mc.spd_kp = MC_SPEED_KP_DEFAULT;
    mc.spd_ki = MC_SPEED_KI_DEFAULT;
    default_hall_table(&mc.hall_tab);
    float wc = TWO_PI_F * MC_CURRENT_BW_HZ;
    mc.kp = MC_L_PHASE * wc;
    mc.ki = MC_R_PHASE * wc;
    mc.state = SEM_ST_CALIB;
    mc.derate = 1.0f;
    mc.i_lim = MC_I_MAX_DEFAULT;
    mc.temp_fet = mc.temp_mot = 25.0f;
}

void mc_set_hall_table(const mc_hall_table_t *t) { mc.hall_tab = *t; }

/* ------------------------------------------------------------- hall sensing */
static void hall_update(uint8_t h)
{
    const float *ang = mc.hall_tab.angle;
    if (!hall_valid(h) || isnan(ang[h])) {
        if (++mc.hall_bad_ticks > (uint32_t)(MC_HALL_FAULT_MS * MC_PWM_HZ / 1000.0f))
            mc.faults |= SEM_F_HALL;
        return;
    }
    mc.hall_bad_ticks = 0;

    if (h != mc.hall_prev && hall_valid(mc.hall_prev) && !isnan(ang[mc.hall_prev])) {
        float step = wrap_pi(ang[h] - ang[mc.hall_prev]);
        int8_t dir = step > 0 ? 1 : -1;
        if (fabsf(fabsf(step) - PI_F / 3.0f) > 0.6f) {
            mc.warnings |= SEM_W_HALL_GLITCH;       /* skipped a state: keep going, no speed update */
        } else {
            uint32_t dt = mc.ticks - mc.hall_t_last;
            if (dir == mc.hall_dir && dt > 0 && mc.hall_t_last != 0)
                mc.hall_period_ticks = mc.hall_period_ticks > 0
                                     ? 0.7f * mc.hall_period_ticks + 0.3f * (float)dt
                                     : (float)dt;
            else
                mc.hall_period_ticks = 0;            /* direction change: restart estimate */
            mc.hall_dir = dir;
        }
        mc.hall_t_last = mc.ticks;
        mc.hall_count++;
        /* angle at the boundary between the two states */
        mc.theta_e = wrap_2pi(ang[mc.hall_prev] + 0.5f * step);
    }
    mc.hall_prev = h;

    uint32_t since = mc.ticks - mc.hall_t_last;
    if (mc.hall_period_ticks <= 0 || (float)since > 3.0f * mc.hall_period_ticks ||
        since > (uint32_t)(0.25f * MC_PWM_HZ)) {
        mc.omega_e = 0;                             /* stopped / very slow */
        mc.hall_period_ticks = (float)since > 3.0f * mc.hall_period_ticks ? 0 : mc.hall_period_ticks;
    } else {
        mc.omega_e = (float)mc.hall_dir * (PI_F / 3.0f) / (mc.hall_period_ticks * MC_TS);
    }
    mc.rpm = mc.omega_e / TWO_PI_F * 60.0f / (float)MC_POLE_PAIRS;

    if (fabsf(mc.rpm) < MC_HALL_INTERP_MIN_RPM) {
        mc.theta_e = ang[h];                        /* sector centre at standstill */
    } else {
        /* interpolate from last boundary, never beyond the sector */
        float adv = mc.omega_e * (float)since * MC_TS;
        float lim = PI_F / 3.0f;
        adv = clampf(adv, -lim, lim);
        float boundary = wrap_2pi(ang[h] - (float)mc.hall_dir * PI_F / 6.0f);
        mc.theta_e = wrap_2pi(boundary + adv);
    }
}

/* ------------------------------------------------------- hall table learning */
void mc_start_hall_learning(void)
{
    mc.learning = 1;
    mc.learn_theta = 0;
    memset(mc.learn_sin, 0, sizeof mc.learn_sin);
    memset(mc.learn_cos, 0, sizeof mc.learn_cos);
    memset(mc.learn_cnt, 0, sizeof mc.learn_cnt);
    mc.int_d = mc.int_q = 0;
    mc.state = SEM_ST_CALIB;
}

static void learning_finish(void)
{
    mc_hall_table_t t;
    int n = 0;
    for (int h = 0; h < 8; h++) {
        if (hall_valid((uint8_t)h) && mc.learn_cnt[h] > 50) {
            t.angle[h] = wrap_2pi(atan2f(mc.learn_sin[h], mc.learn_cos[h]));
            n++;
        } else {
            t.angle[h] = NAN;
        }
    }
    t.valid = n == 6;
    t.direction = 1;
    mc.learning = 0;
    if (t.valid) {
        mc.hall_tab = t;
        mc.hall_table_updated = 1;
        mc.state = SEM_ST_IDLE;
    } else {
        mc.faults |= SEM_F_HALL;
        mc.state = SEM_ST_FAULT;
    }
}

/* ---------------------------------------------------------------- fast loop */
void mc_fast(const mc_fast_in_t *in, mc_fast_out_t *out)
{
    mc.ticks++;
    const float k = 1.0f / (MC_CSA_GAIN * MC_SHUNT_OHM);
    /* low-side shunt: amplifier output falls when current flows into the motor */
    mc.ia = (mc.offs[0] - in->v_ia) * k;
    mc.ib = (mc.offs[1] - in->v_ib) * k;
    mc.ic = (mc.offs[2] - in->v_ic) * k;
    mc.vbus = in->v_bus_adc * MC_VBUS_DIV;

    out->enable = 0;
    out->duty[0] = out->duty[1] = out->duty[2] = 0.5f;

    /* current-sense offset calibration at start-up (bridge off) */
    if (mc.state == SEM_ST_CALIB && !mc.learning) {
        mc.calib_acc[0] += in->v_ia;
        mc.calib_acc[1] += in->v_ib;
        mc.calib_acc[2] += in->v_ic;
        if (++mc.calib_n >= 2000) {
            int ok = 1;
            for (int i = 0; i < 3; i++) {
                mc.offs[i] = mc.calib_acc[i] / (float)mc.calib_n;
                if (fabsf(mc.offs[i] - MC_CURRENT_OFFSET_NOM) > MC_CURRENT_OFFSET_TOL)
                    ok = 0;
            }
            if (!ok)
                mc.faults |= SEM_F_CALIBRATION;
            mc.state = ok ? SEM_ST_IDLE : SEM_ST_FAULT;
        }
        return;
    }

    if (!mc.learning)
        hall_update(in->hall);

    /* protections that must act within one PWM period */
    if (in->hw_break)
        mc.faults |= SEM_F_OVERCURRENT_HW;
    if (fabsf(mc.ia) > MC_I_OC_SW || fabsf(mc.ib) > MC_I_OC_SW || fabsf(mc.ic) > MC_I_OC_SW)
        mc.faults |= SEM_F_OVERCURRENT_SW;
    if (mc.faults & SEM_F_LATCHED_MASK) {
        mc.state = SEM_ST_FAULT;
        mc.learning = 0;
    }

    /* measured dq currents (also when the bridge is off, for telemetry) */
    {
        float s0 = sinf(mc.theta_e), c0 = cosf(mc.theta_e);
        float al = (2.0f * mc.ia - mc.ib - mc.ic) * (1.0f / 3.0f);
        float be = (mc.ib - mc.ic) * INV_SQRT3;
        mc.id = al * c0 + be * s0;
        mc.iq = -al * s0 + be * c0;
    }

    int running = (mc.state == SEM_ST_RUN) || mc.learning;
    if (!running || mc.vbus < 5.0f) {
        mc.int_d = mc.int_q = 0;
        mc.vd = mc.vq = 0;
        mc.duty_mag = 0;
        mc.ibus = 0;
        return;
    }

    float theta = mc.theta_e;
    float id_ref = mc.id_ref, iq_ref = mc.iq_ref;
    if (mc.learning) {
        /* rotate a d-axis current vector slowly; the rotor follows it */
        mc.learn_theta = mc.learn_theta + TWO_PI_F * 2.0f * MC_TS;   /* 2 electrical rev/s */
        theta = wrap_2pi(mc.learn_theta);
        id_ref = 8.0f;
        iq_ref = 0;
        uint8_t h = in->hall;
        if (hall_valid(h) && mc.learn_theta > TWO_PI_F) {           /* skip first turn (settling) */
            mc.learn_sin[h] += sinf(theta);
            mc.learn_cos[h] += cosf(theta);
            mc.learn_cnt[h]++;
        }
        if (mc.learn_theta > TWO_PI_F * 7.0f)
            learning_finish();
    }

    /* Clarke + Park */
    float s = sinf(theta), c = cosf(theta);
    float alpha = (2.0f * mc.ia - mc.ib - mc.ic) * (1.0f / 3.0f);
    float beta = (mc.ib - mc.ic) * INV_SQRT3;
    mc.id = alpha * c + beta * s;
    mc.iq = -alpha * s + beta * c;

    float vmax = mc.vbus * INV_SQRT3 * MC_VMAX_FACTOR;
    float vd, vq;
    if (mc.mode == SEM_MODE_DUTY && !mc.learning) {
        vd = 0;
        vq = (float)mc.setpoint * 0.001f * vmax;
    } else {
        /* PI current controllers with decoupling and back-calculation anti-windup */
        float ed = id_ref - mc.id, eq = iq_ref - mc.iq;
        float ff_d = -mc.omega_e * MC_L_PHASE * mc.iq;
        float ff_q = mc.omega_e * (MC_L_PHASE * mc.id + MC_FLUX_LINKAGE);
        float vd_u = mc.kp * ed + mc.int_d + ff_d;
        float vq_u = mc.kp * eq + mc.int_q + ff_q;
        vd = clampf(vd_u, -vmax, vmax);
        float vq_lim = sqrtf(fmaxf(vmax * vmax - vd * vd, 0.0f));
        vq = clampf(vq_u, -vq_lim, vq_lim);
        mc.int_d += mc.ki * MC_TS * ed + (vd - vd_u) * 0.5f;
        mc.int_q += mc.ki * MC_TS * eq + (vq - vq_u) * 0.5f;
        if (vq != vq_u)
            mc.warnings |= SEM_W_CURRENT_LIMIT;
    }
    mc.vd = vd;
    mc.vq = vq;
    mc.duty_mag = sqrtf(vd * vd + vq * vq) / (mc.vbus * INV_SQRT3);

    /* inverse Park + min/max (SVPWM-equivalent) modulation */
    float va = vd * c - vq * s;
    float vb_ = vd * s + vq * c;
    float v[3] = {va, -0.5f * va + 0.5f * SQRT3_F * vb_, -0.5f * va - 0.5f * SQRT3_F * vb_};
    float vmx = fmaxf(v[0], fmaxf(v[1], v[2])), vmn = fminf(v[0], fminf(v[1], v[2]));
    float off = 0.5f * (vmx + vmn);
    for (int i = 0; i < 3; i++)
        out->duty[i] = clampf(0.5f + (v[i] - off) / mc.vbus, 0.02f, 0.97f);  /* min off-time for bootstrap */
    out->enable = 1;

    /* power / energy (positive = from battery) */
    float p = 1.5f * (vd * mc.id + vq * mc.iq);
    mc.ibus = p / mc.vbus;
    mc.energy_J += (double)(p * MC_TS);
    mc.charge_C += (double)(mc.ibus * MC_TS);
}

/* ---------------------------------------------------------------- slow loop */
static void build_tlm(void)
{
    uint8_t pl[32];
    sem_tlm_fast_t f;
    f.seq_echo = mc.last_seq;
    f.state = mc.state;
    f.faults = mc.faults;
    f.warnings = mc.warnings;
    f.vbus_mV = (uint16_t)clampf(mc.vbus * 1000.0f, 0, 65535);
    f.ibus_mA = (int16_t)clampf(mc.ibus * 1000.0f, -32768, 32767);
    f.iq_mA = (int16_t)clampf(mc.iq * 1000.0f, -32768, 32767);
    f.iq_ref_mA = (int16_t)clampf(mc.iq_ref * 1000.0f, -32768, 32767);
    f.rpm = (int16_t)clampf(mc.rpm, -32768, 32767);
    f.duty_permille = (int16_t)clampf(mc.duty_mag * 1000.0f, -32768, 32767);
    send(SEM_MSG_TLM_FAST, pl, sem_pack_tlm_fast(&f, pl));
    mc.warnings = 0;                                  /* warnings are reported once */
    if (++mc.tlm_div >= 10) {
        mc.tlm_div = 0;
        sem_tlm_slow_t s;
        s.temp_fet_dC = (int16_t)(mc.temp_fet * 10.0f);
        s.temp_motor_dC = (int16_t)(mc.temp_mot * 10.0f);
        s.energy_mWh = (uint32_t)(fmax(mc.energy_J, 0.0) / 3.6);
        s.charge_mAh = (uint32_t)(fmax(mc.charge_C, 0.0) / 3.6);
        s.uptime_ms = mc.now_ms;
        s.odometer_halls = mc.hall_count;
        s.fw_major = MC_FW_MAJOR;
        s.fw_minor = MC_FW_MINOR;
        s.proto_version = SEM_PROTO_VERSION;
        send(SEM_MSG_TLM_SLOW, pl, sem_pack_tlm_slow(&s, pl));
    }
}

void mc_on_packet(const sem_packet_t *pkt, uint32_t now_ms)
{
    uint8_t pl[16];
    switch (pkt->type) {
    case SEM_MSG_DRIVE: {
        sem_drive_t d;
        if (!sem_unpack_drive(pkt->payload, pkt->len, &d))
            return;
        mc.last_cmd_ms = now_ms;
        mc.faults &= (uint16_t)~SEM_F_COMM_TIMEOUT;
        mc.last_seq = d.seq;
        mc.mode = d.mode;
        mc.flags = d.flags;
        mc.setpoint = (int16_t)clampf(d.setpoint, d.mode == SEM_MODE_SPEED ? -32767 : -1000,
                                      d.mode == SEM_MODE_SPEED ? 32767 : 1000);
        if (!(d.flags & SEM_DRV_FLAG_ENABLE))
            mc.enable_armed = 1;
        build_tlm();
        break;
    }
    case SEM_MSG_SET_PARAM: {
        sem_param_t p;
        sem_param_ack_t a = {0};
        if (!sem_unpack_param(pkt->payload, pkt->len, &p))
            return;
        a.id = p.id;
        a.ok = 1;
        float v = (float)p.value;
        switch (p.id) {
        case SEM_P_MAX_PHASE_CURRENT_mA: mc.i_max = clampf(v * 0.001f, 0, MC_I_PEAK); a.value = (int32_t)(mc.i_max * 1000); break;
        case SEM_P_MAX_REGEN_CURRENT_mA: mc.i_regen = clampf(v * 0.001f, 0, 30.0f); a.value = (int32_t)(mc.i_regen * 1000); break;
        case SEM_P_MAX_BUS_CURRENT_mA:   mc.ibus_max = clampf(v * 0.001f, 0, 30.0f); a.value = (int32_t)(mc.ibus_max * 1000); break;
        case SEM_P_RAMP_mA_PER_MS:       mc.ramp = clampf(v, 1.0f, 2000.0f); a.value = (int32_t)mc.ramp; break;
        case SEM_P_MAX_RPM:              mc.rpm_max = clampf(v, 0, 6000.0f); a.value = (int32_t)mc.rpm_max; break;
        case SEM_P_SPEED_KP_x1000:       mc.spd_kp = clampf(v * 0.001f, 0, 10.0f); a.value = (int32_t)(mc.spd_kp * 1000); break;
        case SEM_P_SPEED_KI_x1000:       mc.spd_ki = clampf(v * 0.001f, 0, 100.0f); a.value = (int32_t)(mc.spd_ki * 1000); break;
        case SEM_P_HALL_LEARN:
            a.ok = (p.value == 1 && mc.state == SEM_ST_IDLE);
            if (a.ok) mc_start_hall_learning();
            a.value = p.value;
            break;
        default: a.ok = 0; break;
        }
        send(SEM_MSG_PARAM_ACK, pl, sem_pack_param_ack(&a, pl));
        break;
    }
    case SEM_MSG_CLEAR_FAULT:
        mc.faults &= (uint16_t)~SEM_F_LATCHED_MASK;
        mc.hall_bad_ticks = 0;
        break;
    default:
        break;
    }
}

void mc_slow(uint32_t now_ms, const mc_slow_in_t *in)
{
    mc.now_ms = now_ms;
    mc.temp_fet = in->temp_fet_C;
    mc.temp_mot = in->temp_motor_C;
    int motor_sensor = mc.temp_mot > MC_T_SENSOR_OPEN;

    /* ---- non-latched faults (re-evaluated every ms) ---- */
    uint16_t f = mc.faults & (SEM_F_LATCHED_MASK | SEM_F_COMM_TIMEOUT | SEM_F_THROTTLE_AT_EN | SEM_F_STALL);
    if (mc.vbus > MC_VBUS_OV || ((mc.faults & SEM_F_OVERVOLTAGE) && mc.vbus > MC_VBUS_OV_CLEAR))
        f |= SEM_F_OVERVOLTAGE;
    if (mc.state != SEM_ST_CALIB &&
        (mc.vbus < MC_VBUS_UV || ((mc.faults & SEM_F_UNDERVOLTAGE) && mc.vbus < MC_VBUS_UV_CLEAR)))
        f |= SEM_F_UNDERVOLTAGE;
    if (mc.temp_fet > MC_TFET_TRIP || ((mc.faults & SEM_F_OVERTEMP_FET) && mc.temp_fet > MC_TFET_TRIP - 10.0f))
        f |= SEM_F_OVERTEMP_FET;
    if (motor_sensor && (mc.temp_mot > MC_TMOT_TRIP ||
                         ((mc.faults & SEM_F_OVERTEMP_MOTOR) && mc.temp_mot > MC_TMOT_TRIP - 10.0f)))
        f |= SEM_F_OVERTEMP_MOTOR;
    if (!in->estop_ok)
        f |= SEM_F_ESTOP;
    if (mc.state == SEM_ST_RUN && now_ms - mc.last_cmd_ms > SEM_COMM_TIMEOUT_MS)
        f |= SEM_F_COMM_TIMEOUT;
    /* stall: high torque, no rotation */
    if (mc.state == SEM_ST_RUN && fabsf(mc.iq) > 0.75f * mc.i_lim && fabsf(mc.rpm) < 10.0f) {
        if (++mc.stall_ms > MC_STALL_MS)
            f |= SEM_F_STALL;
    } else {
        mc.stall_ms = 0;
    }
    int en_req = (mc.flags & SEM_DRV_FLAG_ENABLE) && mc.mode != SEM_MODE_OFF;
    if (!en_req) {
        f &= (uint16_t)~(SEM_F_THROTTLE_AT_EN | SEM_F_STALL);   /* cleared by releasing enable */
        if (!(f & SEM_F_COMM_TIMEOUT) || now_ms - mc.last_cmd_ms <= SEM_COMM_TIMEOUT_MS)
            f &= (uint16_t)~SEM_F_COMM_TIMEOUT;
    }
    mc.faults = f;

    /* ---- derating ---- */
    float d = 1.0f;
    d = fminf(d, clampf((MC_TFET_TRIP - mc.temp_fet) / (MC_TFET_TRIP - MC_TFET_DERATE), 0, 1));
    if (motor_sensor)
        d = fminf(d, clampf((MC_TMOT_TRIP - mc.temp_mot) / (MC_TMOT_TRIP - MC_TMOT_DERATE), 0, 1));
    float dv = clampf((mc.vbus - MC_VBUS_UV) / (MC_VBUS_DERATE_LO - MC_VBUS_UV), 0, 1);
    if (d < 1.0f) mc.warnings |= SEM_W_DERATE_TEMP;
    if (dv < 1.0f) mc.warnings |= SEM_W_DERATE_VOLTAGE;
    mc.derate = fminf(d, dv);

    /* ---- I2t boost limiter ----
     * The FETs, the DC-link capacitors and the motor take MC_I_CONT continuously (with the fan).
     * Above it the excess i^2 is integrated; MC_I_PEAK is allowed for MC_I2T_BOOST_S from cold, then
     * the limit folds back linearly (over the last 20 % of the budget) to MC_I_CONT.  Below MC_I_CONT
     * the budget refills.  Regen current counts as well: it heats the same parts. */
    {
        float imag = sqrtf(mc.id * mc.id + mc.iq * mc.iq);
        const float budget = (MC_I_PEAK * MC_I_PEAK - MC_I_CONT * MC_I_CONT) * MC_I2T_BOOST_S;
        mc.i2t = clampf(mc.i2t + (imag * imag - MC_I_CONT * MC_I_CONT) * 0.001f, 0, budget);
        float frac = mc.i2t / budget;
        float lim = frac < 0.8f ? MC_I_PEAK : MC_I_CONT + (MC_I_PEAK - MC_I_CONT) * (1.0f - frac) / 0.2f;
        int fet_sensor = mc.temp_fet > MC_T_SENSOR_OPEN;
        if (!fet_sensor) {
            lim = fminf(lim, MC_I_SENSOR_OPEN);      /* bar NTC unplugged: no thermal protection left */
            mc.warnings |= SEM_W_DERATE_TEMP;
        }
        mc.i_lim = fminf(mc.i_max, lim);
        if (mc.i_lim < mc.i_max) mc.warnings |= SEM_W_CURRENT_LIMIT;

        /* ---- heat-sink fan: thermostat with hysteresis + early start on high current ---- */
        mc.i_avg += (imag - mc.i_avg) * 0.001f;       /* 1 s time constant */
        int want = !fet_sensor || mc.temp_fet > MC_FAN_ON_C || mc.i_avg > MC_FAN_ON_A ||
                   (mc.faults & SEM_F_OVERTEMP_FET);
        int may_stop = fet_sensor && mc.temp_fet < MC_FAN_OFF_C && mc.i_avg < 0.7f * MC_FAN_ON_A &&
                       now_ms - mc.fan_on_ms > MC_FAN_HOLD_MS;
        if (want && !mc.fan) {
            mc.fan = 1;
            mc.fan_on_ms = now_ms;
        } else if (want) {
            mc.fan_on_ms = now_ms;                     /* keep the hold timer running while needed */
        } else if (mc.fan && may_stop) {
            mc.fan = 0;
        }
    }

    /* ---- state machine ---- */
    if (mc.state == SEM_ST_CALIB)
        return;
    if (mc.faults) {
        mc.state = SEM_ST_FAULT;
        mc.enable_armed = 0;
        mc.iq_ref = mc.iq_ref_target = 0;
        mc.spd_int = 0;
    } else if (mc.state == SEM_ST_FAULT) {
        mc.state = SEM_ST_IDLE;
    }
    if (mc.state == SEM_ST_IDLE && en_req) {
        if (abs(mc.setpoint) > MC_ENABLE_MAX_SETPOINT && mc.mode != SEM_MODE_SPEED) {
            mc.faults |= SEM_F_THROTTLE_AT_EN;
            mc.state = SEM_ST_FAULT;
            mc.enable_armed = 0;
        } else if (mc.enable_armed && now_ms - mc.last_cmd_ms <= SEM_COMM_TIMEOUT_MS) {
            mc.state = SEM_ST_RUN;
            mc.iq_ref = 0;
            mc.spd_int = 0;
        }
    } else if (mc.state == SEM_ST_RUN && !en_req) {
        mc.state = SEM_ST_IDLE;
    }

    /* ---- current reference ---- */
    float target = 0;
    if (mc.state == SEM_ST_RUN) {
        if (mc.mode == SEM_MODE_TORQUE) {
            target = (float)mc.setpoint * 0.001f * mc.i_max;
        } else if (mc.mode == SEM_MODE_SPEED) {
            float err = (float)mc.setpoint - mc.rpm;
            mc.spd_int = clampf(mc.spd_int + mc.spd_ki * err * 0.001f, -mc.i_regen, mc.i_lim);
            target = mc.spd_kp * err + mc.spd_int;
        }
        if (target < 0 && !(mc.flags & SEM_DRV_FLAG_REGEN))
            target = 0;
        target = clampf(target, -fminf(mc.i_regen, mc.i_lim), mc.i_lim);
        /* speed limit */
        if (fabsf(mc.rpm) > mc.rpm_max && target * mc.rpm > 0)
            target *= clampf(1.0f - (fabsf(mc.rpm) - mc.rpm_max) / 200.0f, 0, 1);
        /* battery current limit (estimated) */
        if (mc.ibus > mc.ibus_max && target > 0)
            target *= clampf(mc.ibus_max / mc.ibus, 0, 1);
        target *= mc.derate;
    }
    mc.iq_ref_target = target;
    /* slew limit when torque magnitude grows; 10x faster when it shrinks (brake, pedal release) */
    float step = mc.ramp * 0.001f;
    if (fabsf(target) < fabsf(mc.iq_ref) || target * mc.iq_ref < 0)
        step *= 10.0f;
    if (mc.state != SEM_ST_RUN)
        mc.iq_ref = 0;
    else
        mc.iq_ref += clampf(target - mc.iq_ref, -step, step);
    mc.id_ref = 0;
}
