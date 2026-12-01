/* Plant model for software-in-the-loop tests: battery + inverter + PMSM + vehicle + sensors. */
#ifndef PLANT_H
#define PLANT_H
#include <stdint.h>

typedef struct {
    /* motor (true values; firmware config may differ on purpose) */
    double R, L, flux, J_motor;
    int pole_pairs;
    double hall_offset;      /* electrical rad: unknown mounting offset of the hall sensors */
    /* vehicle */
    double mass, wheel_r, gear, gear_eff, crr, cda, rho, slope;
    /* battery */
    double v_oc, r_batt;
    /* inverter */
    double deadtime, r_ds_on, f_pwm, t_sw;
    /* thermal */
    double rth_fet, cth_fet, t_amb;
    /* sensing non-idealities */
    double csa_offset[3], csa_gain_err[3], adc_noise_v;
} plant_param_t;

typedef struct {
    double id, iq;           /* rotor-frame currents */
    double theta_m, omega_m; /* motor shaft angle (rad), speed (rad/s) */
    double v_bus, i_bus;
    double t_fet;
    double distance, energy_batt_J, energy_mech_J, energy_loss_J;
    /* injected faults */
    int hall_disconnected;   /* hall lines pulled high -> code 7 */
    double extra_load_Nm;    /* external torque on the wheel side (e.g. stuck brake) */
    int phase_short;         /* phase A shorted to GND: huge current */
    double ia, ib, ic;       /* phase currents (A), into motor */
    double dyno_omega;       /* >0: dynamometer mode, motor shaft held at this speed (rad/s) */
    double te;               /* electromagnetic torque (Nm), for reports */
} plant_state_t;

void plant_default(plant_param_t *p);
void plant_reset(plant_state_t *s, const plant_param_t *p);
/* advance by dt with phase duties (0..1) and bridge enable */
void plant_step(plant_state_t *s, const plant_param_t *p, const double duty[3], int enable, double dt);
/* sensor views */
uint8_t plant_hall(const plant_state_t *s, const plant_param_t *p);
void plant_csa(const plant_state_t *s, const plant_param_t *p, double v_out[3]);  /* amplifier output volts */
double plant_vbus_adc(const plant_state_t *s);
double plant_speed_kmh(const plant_state_t *s, const plant_param_t *p);
#endif
