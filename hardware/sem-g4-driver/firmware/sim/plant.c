/* Plant model: averaged inverter, dq PMSM, vehicle road load, battery, FET thermal, sensors. */
#include "plant.h"
#include "../driver/core/mc_config.h"
#include "test_util.h"
#include <math.h>
#include <string.h>

#define PI 3.14159265358979

void plant_default(plant_param_t *p)
{
    memset(p, 0, sizeof(*p));
    p->R = 0.11; p->L = 0.00027; p->flux = 0.0185; p->pole_pairs = 4; p->J_motor = 2.0e-4;
    p->hall_offset = 0.47;                     /* ~27 deg: deliberately not the default table */
    p->mass = 170.0; p->wheel_r = 0.254; p->gear = 6.67; p->gear_eff = 0.95;
    p->crr = 0.0060; p->cda = 0.30; p->rho = 1.2; p->slope = 0.0;
    p->v_oc = 50.4; p->r_batt = 0.12;          /* 13S, ~3.9 V/cell */
    p->deadtime = 400e-9; p->r_ds_on = 0.0055; p->f_pwm = 20000; p->t_sw = 120e-9;  /* rev0.3.1: TIM1 dead time 400 ns, IRFB4110 hot Rds(on), IR2110S edges (SPICE: ~100 ns) */
    p->rth_fet = 2.5; p->cth_fet = 15.0; p->t_amb = 30.0;
    p->csa_offset[0] = 0.012; p->csa_offset[1] = -0.008; p->csa_offset[2] = 0.004;
    p->csa_gain_err[0] = 0.004; p->csa_gain_err[1] = -0.003; p->csa_gain_err[2] = 0.002;
    p->adc_noise_v = 0.004;
}

void plant_reset(plant_state_t *s, const plant_param_t *p)
{
    memset(s, 0, sizeof(*s));
    s->v_bus = p->v_oc;
    s->t_fet = p->t_amb;
}

static double road_torque_motor(const plant_state_t *s, const plant_param_t *p)
{
    double v = s->omega_m / p->gear * p->wheel_r;
    double f_roll = p->mass * 9.81 * p->crr * (fabs(v) > 0.01 ? (v > 0 ? 1 : -1) : v / 0.01);
    double f_aero = 0.5 * p->rho * p->cda * v * fabs(v);
    double f_grade = p->mass * 9.81 * sin(p->slope);
    double t_wheel = (f_roll + f_aero + f_grade) * p->wheel_r + s->extra_load_Nm * (v >= 0 ? 1 : -1);
    return t_wheel / p->gear / p->gear_eff;
}

static double j_eq(const plant_param_t *p)
{
    return p->J_motor + p->mass * p->wheel_r * p->wheel_r / (p->gear * p->gear);
}

void plant_step(plant_state_t *s, const plant_param_t *p, const double duty[3], int enable, double dt)
{
    double th_e = s->theta_m * p->pole_pairs;
    double we = s->omega_m * p->pole_pairs;
    double c = cos(th_e), sn = sin(th_e);
    /* phase currents from dq */
    double ia = s->id * c - s->iq * sn;
    double ib = s->id * cos(th_e - 2 * PI / 3) - s->iq * sin(th_e - 2 * PI / 3);
    double ic = -ia - ib;
    double i[3] = {ia, ib, ic};

    double vph[3];
    if (enable) {
        /* averaged phase-to-neutral voltages incl. dead-time error */
        double vn[3], mean = 0;
        for (int k = 0; k < 3; k++) {
            double dterr = p->deadtime * p->f_pwm * (i[k] > 0.2 ? 1 : (i[k] < -0.2 ? -1 : i[k] / 0.2));
            vn[k] = (duty[k] - dterr) * s->v_bus - i[k] * p->r_ds_on;
            mean += vn[k] / 3;
        }
        for (int k = 0; k < 3; k++) vph[k] = vn[k] - mean;
    } else {
        /* bridge off: body diodes clamp to the rails only if back-EMF exceeds Vbus; at our speeds
           (line peak < Vbus) currents decay to zero -> model as current forced to zero quickly */
        vph[0] = vph[1] = vph[2] = 0;
    }
    if (s->phase_short && enable)
        vph[0] -= 0.0;                        /* handled below as a current spike */

    double vd = 2.0 / 3.0 * (vph[0] * c + vph[1] * cos(th_e - 2 * PI / 3) + vph[2] * cos(th_e + 2 * PI / 3));
    double vq = -2.0 / 3.0 * (vph[0] * sn + vph[1] * sin(th_e - 2 * PI / 3) + vph[2] * sin(th_e + 2 * PI / 3));

    if (enable) {
        double did = (vd - p->R * s->id + we * p->L * s->iq) / p->L;
        double diq = (vq - p->R * s->iq - we * p->L * s->id - we * p->flux) / p->L;
        s->id += did * dt;
        s->iq += diq * dt;
    } else {
        double tau = 50e-6;                   /* freewheel decay through diodes */
        s->id -= s->id * dt / tau;
        s->iq -= s->iq * dt / tau;
    }

    double te = 1.5 * p->pole_pairs * p->flux * s->iq;
    s->te = te;
    if (s->dyno_omega > 0) {
        s->omega_m = s->dyno_omega;            /* dynamometer holds the speed */
    } else {
        double tl = road_torque_motor(s, p);
        s->omega_m += (te - tl) / j_eq(p) * dt;
        if (fabs(s->omega_m) < 1e-4 && fabs(te) < fabs(tl)) s->omega_m = 0;  /* static friction */
    }
    s->theta_m += s->omega_m * dt;

    /* power flows */
    double p_elec = 1.5 * (vd * s->id + vq * s->iq);
    double p_cond = 1.5 * (s->id * s->id + s->iq * s->iq) * p->r_ds_on;  /* one FET conducting per phase */
    double i_rms_ph = sqrt(0.5 * (s->id * s->id + s->iq * s->iq) * 2.0);
    double p_sw = enable ? 3 * 0.5 * s->v_bus * i_rms_ph * 0.9 * 2 * p->t_sw * p->f_pwm : 0;
    double p_in = enable ? p_elec + p_cond + p_sw : 0;
    s->i_bus = p_in / s->v_bus;
    s->v_bus = p->v_oc - s->i_bus * p->r_batt;
    s->energy_batt_J += p_in * dt;
    s->energy_mech_J += te * s->omega_m * dt;
    s->energy_loss_J += (p_cond + p_sw + 1.5 * p->R * (s->id * s->id + s->iq * s->iq)) * dt;
    s->distance += s->omega_m / p->gear * p->wheel_r * dt;

    /* FET temperature: 6 FETs share losses, one lumped node */
    double p_fet = enable ? (p_cond + p_sw) : 0;
    s->t_fet += (p_fet - (s->t_fet - p->t_amb) / p->rth_fet) / p->cth_fet * dt;

    s->ia = ia; s->ib = ib; s->ic = ic;
    if (s->phase_short && enable)
        s->ia = 200.0;                         /* fault injection: shoot-through like spike */
}

uint8_t plant_hall(const plant_state_t *s, const plant_param_t *p)
{
    if (s->hall_disconnected)
        return 7;
    double th = fmod(s->theta_m * p->pole_pairs + p->hall_offset, 2 * PI);
    if (th < 0) th += 2 * PI;
    /* three sensors 120 deg apart, each high for half an electrical turn */
    uint8_t h = 0;
    for (int k = 0; k < 3; k++) {
        double a = fmod(th - k * 2 * PI / 3 + 2 * PI, 2 * PI);
        if (a < PI) h |= (uint8_t)(1u << k);
    }
    return h;
}

void plant_csa(const plant_state_t *s, const plant_param_t *p, double v[3])
{
    double i[3] = {s->ia, s->ib, s->ic};
    for (int k = 0; k < 3; k++) {
        /* low-side shunt, sign: amplifier output falls for current into the motor */
        double vv = 1.65 + p->csa_offset[k] - i[k] * MC_SHUNT_OHM * MC_CSA_GAIN * (1 + p->csa_gain_err[k]);
        vv += p->adc_noise_v * tnoise();
        vv = fmin(fmax(vv, 0.0), 3.3);
        v[k] = round(vv / 3.3 * 4095.0) / 4095.0 * 3.3;     /* 12-bit ADC */
    }
}

double plant_vbus_adc(const plant_state_t *s)
{
    double v = s->v_bus * 5.1 / 105.1;
    return round(v / 3.3 * 4095.0) / 4095.0 * 3.3;
}

double plant_speed_kmh(const plant_state_t *s, const plant_param_t *p)
{
    return s->omega_m / p->gear * p->wheel_r * 3.6;
}
