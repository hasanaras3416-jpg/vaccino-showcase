/*
 * Capability report: what the SEM-G4 driver + motor + vehicle can do (simulated with the real
 * firmware core).  Writes build/capability.json.
 *
 * Motor and vehicle parameters are the model estimates in plant.c / mc_config.h; replace them by
 * measured values to get numbers for the real car.
 */
#include "test_util.h"
#include "plant.h"
#include "../driver/core/mc.h"
#include <string.h>

#define PI 3.14159265358979

static plant_param_t P;
static plant_state_t S;
static sem_rx_t RX;
static uint32_t MS;
static uint8_t SEQ;

static void pwm_tick(void)
{
    double v[3];
    plant_csa(&S, &P, v);
    mc_fast_in_t in = {(float)v[0], (float)v[1], (float)v[2], (float)plant_vbus_adc(&S), plant_hall(&S, &P), 0};
    mc_fast_out_t out;
    mc_fast(&in, &out);
    double d[3] = {out.duty[0], out.duty[1], out.duty[2]};
    for (int k = 0; k < 5; k++)
        plant_step(&S, &P, d, out.enable, 1e-5);
}

static void drive(uint8_t mode, uint8_t flags, int16_t sp)
{
    uint8_t pl[8], fr[SEM_MAX_FRAME];
    sem_drive_t dd = {++SEQ, mode, flags, sp};
    size_t n = sem_frame_build(SEM_MSG_DRIVE, pl, sem_pack_drive(&dd, pl), fr, sizeof fr);
    sem_packet_t pkt;
    for (size_t i = 0; i < n; i++)
        if (sem_rx_feed(&RX, fr[i], &pkt))
            mc_on_packet(&pkt, MS);
    uint8_t junk[256];
    mc_take_tx(junk, sizeof junk);
}

/* 1 ms step; a DRIVE frame every 20 ms keeps the comm watchdog fed */
static uint8_t cur_mode, cur_flags;
static int16_t cur_sp;
static void ms_step(void)
{
    for (int k = 0; k < 20; k++)
        pwm_tick();
    MS++;
    mc_slow_in_t si = {(float)S.t_fet, 40.0f, 1};
    mc_slow(MS, &si);
    if (MS % 20 == 0)
        drive(cur_mode, cur_flags, cur_sp);
}
static void run(uint32_t ms) { while (ms--) ms_step(); }
static void cmd(uint8_t mode, uint8_t flags, int16_t sp) { cur_mode = mode; cur_flags = flags; cur_sp = sp; drive(mode, flags, sp); }

static void arm(void)
{
    cmd(SEM_MODE_TORQUE, 0, 0);
    run(60);
    cmd(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 0);
    run(60);
}

static double kmh(void) { return plant_speed_kmh(&S, &P); }
static double rpm_from_kmh(double v) { return v / 3.6 / P.wheel_r * 60.0 / (2 * PI) * P.gear; }

static mc_hall_table_t TAB;
static void fresh(void)
{
    plant_default(&P);
    plant_reset(&S, &P);
    mc_init();
    sem_rx_init(&RX);
    MS = 0;
    run(150);                          /* offset calibration */
    mc_set_hall_table(&TAB);
    mc.ramp = 400.0f;
}

int main(void)
{
    FILE *js = fopen("build/capability.json", "w");
    if (!js) return 1;
    /* hall learning once (wheels lifted) */
    plant_default(&P); plant_reset(&S, &P); mc_init(); sem_rx_init(&RX); MS = 0;
    run(150);
    P.mass = 3.0; P.crr = 0;
    mc_start_hall_learning();
    run(4000);
    TAB = mc.hall_tab;

    fprintf(js, "{\n \"vehicle\": {\"mass_kg\": %.0f, \"wheel_r_m\": %.3f, \"gear\": %.2f, \"crr\": %.4f, \"cda\": %.2f},\n",
            170.0, 0.254, 6.67, 0.006, 0.30);
    fprintf(js, " \"motor\": {\"pole_pairs\": %d, \"R\": %.3f, \"L_mH\": %.3f, \"flux_Wb\": %.4f, \"i_max_A\": %.0f},\n",
            4, 0.11, 0.27, 0.0185, (double)MC_I_MAX_DEFAULT);

    /* ---- A. dynamometer: full-throttle torque/power curve and efficiency map ---- */
    printf("A) dinamometre taraması\n");
    fprintf(js, " \"dyno\": [\n");
    int first = 1;
    for (int thr = 100; thr <= 1000; thr += 100) {
        for (int rpm = 200; rpm <= 3600; rpm += 200) {
            fresh();
            S.dyno_omega = rpm * 2 * PI / 60.0;
            arm();
            cmd(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, (int16_t)thr);
            run(250);
            double e0 = S.energy_batt_J, m0 = S.energy_mech_J, te = 0, duty = 0, ib = 0;
            int n = 0;
            for (int k = 0; k < 200; k++) { ms_step(); te += S.te; duty += mc.duty_mag; ib += S.i_bus; n++; }
            double pin = (S.energy_batt_J - e0) / 0.2, pout = (S.energy_mech_J - m0) / 0.2;
            te /= n; duty /= n; ib /= n;
            double eff = pin > 1 ? pout / pin : 0;
            fprintf(js, "%s  {\"thr\": %d, \"rpm\": %d, \"kmh\": %.2f, \"torque_Nm\": %.3f, \"wheel_Nm\": %.2f, "
                        "\"p_in_W\": %.1f, \"p_out_W\": %.1f, \"eff\": %.4f, \"ibus_A\": %.2f, \"duty\": %.3f, \"fault\": %d}",
                    first ? "" : ",\n", thr, rpm, rpm / P.gear * 2 * PI / 60 * P.wheel_r * 3.6, te,
                    te * P.gear * P.gear_eff, pin, pout, eff, ib, duty, mc.faults);
            first = 0;
        }
    }
    fprintf(js, "\n ],\n");

    /* ---- B. acceleration ---- */
    printf("B) hızlanma\n");
    fprintf(js, " \"accel\": [\n");
    int thrs[3] = {1000, 600, 300};
    for (int i = 0; i < 3; i++) {
        fresh();
        arm();
        cmd(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, (int16_t)thrs[i]);
        double t10 = -1, t20 = -1, t30 = -1;
        double e0 = S.energy_batt_J;
        while (MS < 120000) {
            ms_step();
            double v = kmh();
            if (t10 < 0 && v >= 10) t10 = MS / 1000.0;
            if (t20 < 0 && v >= 20) t20 = MS / 1000.0;
            if (t30 < 0 && v >= 30) { t30 = MS / 1000.0; break; }
        }
        double t0 = 0.27;   /* arm time */
        fprintf(js, "%s  {\"thr\": %d, \"t10_s\": %.2f, \"t20_s\": %.2f, \"t30_s\": %.2f, \"wh_to_30\": %.3f, \"dist_m\": %.1f}",
                i ? ",\n" : "", thrs[i], t10 - t0, t20 - t0, t30 > 0 ? t30 - t0 : -1, (S.energy_batt_J - e0) / 3600,
                S.distance);
    }
    fprintf(js, "\n ],\n");

    /* ---- C. top speed (flat) and climbing (3/4/5/6 % grade, full throttle from standstill) ----
     * Climbs report the speed after 20 s (inside the 40 A boost window) and after 150 s (continuous
     * 30 A limit).  A negative end speed means the car cannot hold the grade and rolls back. */
    printf("C) azami hız ve eğim\n");
    fprintf(js, " \"top_speed\": [\n");
    double grades[5] = {0, 3, 4, 5, 6};
    for (int i = 0; i < 5; i++) {
        fresh();
        P.slope = atan(grades[i] / 100.0);
        arm();
        cmd(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 1000);
        run(20000);
        double v20 = kmh(), i20 = mc.iq;
        run(130000);
        double v = kmh();
        const char *lim = v < 0.5 ? "cannot hold (motor torque at 30 A)" :
                          fabs(mc.rpm) >= MC_RPM_MAX_DEFAULT - 30 ? "rpm limit" :
                          (mc.duty_mag > 0.9 ? "voltage" : "torque");
        fprintf(js, "%s  {\"grade_pct\": %.0f, \"kmh_20s\": %.2f, \"iq_20s_A\": %.1f, \"kmh\": %.2f, \"iq_A\": %.1f, "
                    "\"motor_rpm\": %.0f, \"limited_by\": \"%s\", \"ibus_A\": %.2f}",
                i ? ",\n" : "", grades[i], v20, i20, v, mc.iq, mc.rpm, lim, S.i_bus);
    }
    fprintf(js, "\n ],\n");

    /* ---- D. constant speed consumption (speed mode) ---- */
    printf("D) sabit hız tüketimi\n");
    fprintf(js, " \"cruise\": [\n");
    double speeds[6] = {10, 15, 20, 25, 30, 35};
    for (int i = 0; i < 6; i++) {
        fresh();
        arm();
        mc.spd_kp = 0.05f; mc.spd_ki = 0.5f;
        cmd(SEM_MODE_SPEED, SEM_DRV_FLAG_ENABLE, 0);
        run(40);
        cmd(SEM_MODE_SPEED, SEM_DRV_FLAG_ENABLE, (int16_t)rpm_from_kmh(speeds[i]));
        run(60000);
        double e0 = S.energy_batt_J, d0 = S.distance, l0 = S.energy_loss_J;
        double verr = 0;
        for (int k = 0; k < 60000; k++) { ms_step(); verr += fabs(kmh() - speeds[i]); }
        double wh = (S.energy_batt_J - e0) / 3600, km = (S.distance - d0) / 1000;
        fprintf(js, "%s  {\"kmh\": %.0f, \"wh_per_km\": %.3f, \"p_batt_W\": %.1f, \"loss_W\": %.1f, \"speed_err_kmh\": %.3f}",
                i ? ",\n" : "", speeds[i], wh / km, (S.energy_batt_J - e0) / 60.0, (S.energy_loss_J - l0) / 60.0,
                verr / 60000);
    }
    fprintf(js, "\n ],\n");

    /* ---- E. regenerative braking 30 -> 10 km/h ---- */
    printf("E) rejeneratif fren\n");
    fresh();
    arm();
    cmd(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 1000);
    while (kmh() < 30 && MS < 120000) ms_step();
    double ekin0 = 0.5 * P.mass * pow(kmh() / 3.6, 2);
    cmd(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE | SEM_DRV_FLAG_REGEN, 0);
    run(100);
    double e0 = S.energy_batt_J;
    uint32_t t0 = MS;
    cmd(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE | SEM_DRV_FLAG_REGEN, -1000);
    while (kmh() > 10 && MS - t0 < 60000) ms_step();
    double ekin1 = 0.5 * P.mass * pow(kmh() / 3.6, 2);
    double back = -(S.energy_batt_J - e0);
    fprintf(js, " \"regen\": {\"from_kmh\": 30, \"to_kmh\": 10, \"time_s\": %.2f, \"kinetic_J\": %.0f, \"recovered_J\": %.0f, "
                "\"recovered_pct\": %.1f, \"decel_ms2\": %.3f},\n",
            (MS - t0) / 1000.0, ekin0 - ekin1, back, back / (ekin0 - ekin1) * 100, (30 - 10) / 3.6 / ((MS - t0) / 1000.0));

    /* ---- F. torque response ---- */
    printf("F) tork tepkisi\n");
    fprintf(js, " \"response\": [\n");
    float ramps[2] = {MC_RAMP_DEFAULT, 1e5f};
    for (int i = 0; i < 2; i++) {
        fresh();
        mc.ramp = ramps[i];
        S.dyno_omega = 1500 * 2 * PI / 60.0;
        arm();
        uint32_t tc = MS;
        cmd(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 500);
        double target = 0.5 * MC_I_MAX_DEFAULT, t90 = -1;
        for (int k = 0; k < 2000 && t90 < 0; k++) {
            for (int j = 0; j < 20 && t90 < 0; j++) {
                pwm_tick();
                if (mc.iq > 0.9 * target) t90 = (MS - tc) + j * 0.05;
            }
            if (t90 < 0) { MS++; mc_slow_in_t si = {(float)S.t_fet, 40.0f, 1}; mc_slow(MS, &si); }
        }
        fprintf(js, "%s  {\"ramp_A_per_s\": %.0f, \"t90_ms\": %.2f}", i ? ",\n" : "", (double)ramps[i], t90);
    }
    fprintf(js, "\n ]\n}\n");
    fclose(js);
    printf("-> build/capability.json\n");
    return 0;
}
