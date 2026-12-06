/*
 * Software-in-the-loop tests: real firmware cores (driver mc.c + vehicle vc.c + protocol)
 * against the plant model (battery, inverter, PMSM, vehicle, sensors).
 *
 * Every test prints PASS/FAIL lines; test 16 also writes build/drive_cycle.csv.
 */
#include "test_util.h"
#include "plant.h"
#include "../driver/core/mc.h"
#include "../vehicle/core/vc.h"
#include <string.h>

#define PI 3.14159265358979

/* ------------------------------------------------------------------ world */
typedef struct {
    plant_param_t pp;
    plant_state_t ps;
    vc_t vc;
    sem_rx_t drv_rx;               /* driver board-layer receiver */
    uint32_t ms;                   /* simulated time */
    double ber;                    /* UART bit error rate */
    int link_cut;                  /* 1: vehicle -> driver wire cut */
    int estop_ok;
    double t_motor;
    double force_t_fet;            /* >0: override FET temperature */
    int fet_ntc_open;              /* 1: bar NTC unplugged (ADC reads the open-circuit value) */
    int vc_in_loop;                /* 0: test injects DRIVE frames itself */
    /* stats */
    double iq_err_acc; long iq_err_n;
    double max_abs_i, max_ibus;
    FILE *csv;
} world_t;

static world_t W;

static uint8_t corrupt(uint8_t b)
{
    if (W.ber <= 0) return b;
    for (int bit = 0; bit < 8; bit++)
        if ((double)(trand() % 1000000) < W.ber * 1e6) b ^= (uint8_t)(1u << bit);
    return b;
}

static void world_init(int learn_halls)
{
    memset(&W, 0, sizeof W);
    plant_default(&W.pp);
    plant_reset(&W.ps, &W.pp);
    mc_init();
    vc_init(&W.vc);
    sem_rx_init(&W.drv_rx);
    W.estop_ok = 1;
    W.t_motor = 40.0;
    W.vc_in_loop = 1;
    W.vc.pedal_v = 0.55f;            /* released */
    (void)learn_halls;
}

/* one PWM period */
static void world_pwm_tick(void)
{
    double v[3];
    plant_csa(&W.ps, &W.pp, v);
    mc_fast_in_t in = {(float)v[0], (float)v[1], (float)v[2], (float)plant_vbus_adc(&W.ps),
                       plant_hall(&W.ps, &W.pp), 0};
    if (fabs(W.ps.ia) > 90.0) in.hw_break = 1;     /* comparator threshold ~ 90 A (DAC) */
    mc_fast_out_t out;
    mc_fast(&in, &out);
    double d[3] = {out.duty[0], out.duty[1], out.duty[2]};
    for (int k = 0; k < 5; k++)
        plant_step(&W.ps, &W.pp, d, out.enable, 1e-5);
    if (out.enable && mc.state == SEM_ST_RUN) {
        W.iq_err_acc += (mc.iq_ref - mc.iq) * (mc.iq_ref - mc.iq);
        W.iq_err_n++;
    }
    double imax = fmax(fabs(W.ps.ia), fmax(fabs(W.ps.ib), fabs(W.ps.ic)));
    if (imax > W.max_abs_i) W.max_abs_i = imax;
    if (W.ps.i_bus > W.max_ibus) W.max_ibus = W.ps.i_bus;
}

/* one millisecond: 20 PWM periods + slow loops + UART exchange */
static void world_ms(void)
{
    for (int k = 0; k < 20; k++)
        world_pwm_tick();
    W.ms++;
    mc_slow_in_t si = {(float)(W.fet_ntc_open ? -60.0 : W.force_t_fet > 0 ? W.force_t_fet : W.ps.t_fet), (float)W.t_motor, (uint8_t)W.estop_ok};
    mc_slow(W.ms, &si);
    if (W.vc_in_loop)
        vc_tick(&W.vc, W.ms);
    /* UART vehicle -> driver (23 bytes per ms at 230400 baud) */
    uint8_t buf[64];
    sem_packet_t pkt;
    if (W.vc_in_loop) {
        uint16_t n = vc_take_driver_tx(&W.vc, buf, 23);
        for (uint16_t i = 0; i < n; i++)
            if (!W.link_cut && sem_rx_feed(&W.drv_rx, corrupt(buf[i]), &pkt))
                mc_on_packet(&pkt, W.ms);
    }
    /* UART driver -> vehicle */
    uint16_t n = mc_take_tx(buf, 23);
    for (uint16_t i = 0; i < n; i++)
        if (W.vc_in_loop)
            vc_rx_driver(&W.vc, corrupt(buf[i]), W.ms);
    /* host tx is not consumed by a host in these tests: drain it */
    uint8_t hb[256];
    vc_take_host_tx(&W.vc, hb, sizeof hb);
    if (W.csv && W.ms % 10 == 0)
        fprintf(W.csv, "%.3f,%.3f,%.2f,%.2f,%.2f,%.2f,%.2f,%.3f,%d,%d,%.1f\n", W.ms / 1000.0,
                plant_speed_kmh(&W.ps, &W.pp), W.ps.v_bus, W.ps.i_bus, mc.iq, mc.iq_ref,
                mc.rpm, W.vc.throttle / 1000.0, mc.state, mc.faults, W.ps.t_fet);
}

static void run_ms(uint32_t n) { for (uint32_t i = 0; i < n; i++) world_ms(); }

/* send a DRIVE frame directly (tests without the vehicle controller) */
static void inject_drive(uint8_t mode, uint8_t flags, int16_t sp)
{
    static uint8_t seq;
    uint8_t pl[8], fr[SEM_MAX_FRAME];
    sem_drive_t d = {++seq, mode, flags, sp};
    size_t n = sem_frame_build(SEM_MSG_DRIVE, pl, sem_pack_drive(&d, pl), fr, sizeof fr);
    sem_packet_t pkt;
    for (size_t i = 0; i < n; i++)
        if (sem_rx_feed(&W.drv_rx, fr[i], &pkt))
            mc_on_packet(&pkt, W.ms);
}

static void host_send(uint8_t type, const uint8_t *pl, uint8_t len)
{
    uint8_t fr[SEM_MAX_FRAME];
    size_t n = sem_frame_build(type, pl, len, fr, sizeof fr);
    for (size_t i = 0; i < n; i++)
        vc_rx_host(&W.vc, fr[i], W.ms);
}

static void host_cmd(int16_t thr, uint8_t en)
{
    vc_host_cmd_t c = {thr, en, 0};
    uint8_t pl[8];
    host_send(VC_MSG_HOST_CMD, pl, vc_pack_host_cmd(&c, pl));
}

static void pedal(double frac) { W.vc.pedal_v = (float)(0.55 + frac * (2.75 - 0.55)); }

/* calibrate offsets, learn halls with the wheels lifted, then put the car on the ground */
static mc_hall_table_t g_learned;
static int g_have_table;
static void bringup(void)
{
    world_init(1);
    run_ms(150);                                   /* offset calibration (2000 PWM periods) */
    if (!g_have_table) {
        double mass = W.pp.mass, crr = W.pp.crr;
        W.pp.mass = 3.0; W.pp.crr = 0.0;           /* wheels lifted */
        mc_start_hall_learning();
        run_ms(4000);
        g_learned = mc.hall_tab;
        g_have_table = 1;
        W.pp.mass = mass; W.pp.crr = crr;
    }
    /* fresh world, learned table applied (as if loaded from flash) */
    world_init(0);
    run_ms(150);
    mc_set_hall_table(&g_learned);
    W.vc.key_on = 1;
    run_ms(100);
}

/* ================================================================== tests */
static void t01_calibration(void)
{
    SECTION("T01 current-sense offset calibration");
    world_init(0);
    run_ms(150);
    for (int k = 0; k < 3; k++) {
        double truth = 1.65 + W.pp.csa_offset[k];
        CHECK(fabs(mc.offs[k] - truth) < 0.002, "phase %d offset %.4f vs %.4f", k, mc.offs[k], truth);
    }
    CHECK(mc.state == SEM_ST_IDLE, "state %d after calibration", mc.state);
}

static void t02_hall_learning(void)
{
    SECTION("T02 hall table auto-learning (unknown sensor offset)");
    world_init(1);
    run_ms(150);
    W.pp.mass = 3.0; W.pp.crr = 0;
    mc_start_hall_learning();
    run_ms(4000);
    CHECK(mc.hall_tab.valid && mc.state == SEM_ST_IDLE, "learning failed state=%d faults=%x", mc.state, mc.faults);
    /* true centre of each hall state: plant codes are defined relative to theta + offset */
    double worst = 0;
    for (int h = 1; h <= 6; h++) {
        /* find the true centre numerically */
        double sx = 0, sy = 0;
        plant_state_t s; memset(&s, 0, sizeof s);
        for (int i = 0; i < 3600; i++) {
            double th = i * 2 * PI / 3600;
            s.theta_m = th / W.pp.pole_pairs;
            if (plant_hall(&s, &W.pp) == h) { sx += cos(th); sy += sin(th); }
        }
        double truth = atan2(sy, sx);
        double err = fabs(atan2(sin(mc.hall_tab.angle[h] - truth), cos(mc.hall_tab.angle[h] - truth))) * 180 / PI;
        if (err > worst) worst = err;
    }
    printf("  worst hall centre error %.1f deg\n", worst);
    CHECK(worst < 8.0, "hall table error %.1f deg", worst);
    g_learned = mc.hall_tab;
    g_have_table = 1;
}

static void t03_enable_interlock(void)
{
    SECTION("T03 enable refused while throttle is applied (anti-runaway)");
    world_init(0);
    run_ms(150);
    mc_set_hall_table(&g_learned);
    W.vc_in_loop = 0;
    for (int i = 0; i < 10; i++) { inject_drive(SEM_MODE_TORQUE, 0, 0); run_ms(20); }
    for (int i = 0; i < 25; i++) { inject_drive(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 500); run_ms(20); }
    CHECK(mc.state != SEM_ST_RUN && (mc.faults & SEM_F_THROTTLE_AT_EN), "state %d faults %x", mc.state, mc.faults);
    CHECK(fabs(W.ps.omega_m) < 0.01, "motor moved");
    /* release, re-arm with zero throttle, then apply */
    for (int i = 0; i < 5; i++) { inject_drive(SEM_MODE_TORQUE, 0, 0); run_ms(20); }
    for (int i = 0; i < 5; i++) { inject_drive(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 0); run_ms(20); }
    for (int i = 0; i < 50; i++) { inject_drive(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 300); run_ms(20); }
    CHECK(mc.state == SEM_ST_RUN && W.ps.omega_m > 1.0, "did not start after proper arming: st %d f %x w %.2f",
          mc.state, mc.faults, W.ps.omega_m);
}

static void t04_acceleration(void)
{
    SECTION("T04 pedal acceleration: current tracking, limits");
    bringup();
    W.iq_err_acc = 0; W.iq_err_n = 0; W.max_abs_i = 0; W.max_ibus = 0;
    pedal(0.6);
    run_ms(15000);
    double rms = sqrt(W.iq_err_acc / fmax(1, W.iq_err_n));
    double v = plant_speed_kmh(&W.ps, &W.pp);
    printf("  after 15 s: %.1f km/h, iq rms tracking error %.2f A, peak phase %.1f A, peak Ibus %.1f A, Tfet %.1f C\n",
           v, rms, W.max_abs_i, W.max_ibus, W.ps.t_fet);
    CHECK(mc.faults == 0 && mc.state == SEM_ST_RUN, "faults %x state %d", mc.faults, mc.state);
    CHECK(v > 12.0, "speed only %.1f km/h", v);   /* 170 kg, ~0.3 m/s2 at 58 % throttle */
    CHECK(rms < 2.0, "iq tracking rms %.2f A", rms);
    CHECK(W.max_abs_i < MC_I_MAX_DEFAULT * 1.25, "phase current %.1f A", W.max_abs_i);
    CHECK(W.max_ibus < MC_IBUS_MAX_DEFAULT * 1.15, "bus current %.1f A", W.max_ibus);
}

static void t05_current_step(void)
{
    SECTION("T05 current loop step response (ramp limiter bypassed)");
    bringup();
    W.vc_in_loop = 0;
    mc.ramp = 1e6f;
    for (int i = 0; i < 5; i++) { inject_drive(SEM_MODE_TORQUE, 0, 0); run_ms(20); }
    for (int i = 0; i < 5; i++) { inject_drive(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 0); run_ms(20); }
    const double target = 0.5 * MC_I_MAX_DEFAULT;               /* 500 per-mille */
    inject_drive(SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 500);
    /* sample iq every PWM period for 5 ms */
    double peak = 0, t_rise = -1;
    for (int k = 0; k < 20 * 5; k++) {
        if (k % 20 == 0) { W.ms++; mc_slow_in_t si = {30, 40, 1}; mc_slow(W.ms, &si); }
        world_pwm_tick();
        if (mc.iq > peak) peak = mc.iq;
        if (t_rise < 0 && mc.iq > 0.9 * target) t_rise = (k + 1) * 50e-6;
    }
    printf("  step to %.0f A: 10-90 %% rise ~ %.2f ms, overshoot %.1f %%\n", target, t_rise * 1000,
           (peak / target - 1) * 100);
    CHECK(t_rise > 0 && t_rise < 1.5e-3, "rise time %.2f ms", t_rise * 1000);
    CHECK(peak < target * 1.2, "overshoot %.1f %%", (peak / target - 1) * 100);
}

static void t06_comm_loss(void)
{
    SECTION("T06 UART cut while driving -> bridge off <= 200 ms, no restart until pedal released");
    bringup();
    pedal(0.5);
    run_ms(3000);
    CHECK(mc.state == SEM_ST_RUN, "not running before cut");
    W.link_cut = 1;
    uint32_t t0 = W.ms, t_off = 0;
    for (int i = 0; i < 400; i++) {
        world_ms();
        if (!t_off && mc.state != SEM_ST_RUN) t_off = W.ms - t0;
    }
    printf("  bridge disabled %u ms after cut (faults %x)\n", t_off, mc.faults);
    CHECK(t_off > 0 && t_off <= SEM_COMM_TIMEOUT_MS + 5, "disable time %u ms", t_off);
    W.link_cut = 0;
    run_ms(1000);                                  /* link back, pedal still pressed */
    CHECK(mc.state != SEM_ST_RUN, "restarted with pedal pressed (state %d)", mc.state);
    pedal(0.0);
    run_ms(500);
    pedal(0.4);
    run_ms(1000);
    CHECK(mc.state == SEM_ST_RUN, "did not resume after pedal release (state %d faults %x)", mc.state, mc.faults);
}

static void t07_auto_mode(void)
{
    SECTION("T07 autonomous mode: host throttle, host silence, safety-driver override");
    bringup();
    uint8_t m = VC_MODE_AUTO;
    host_send(VC_MSG_HOST_MODE, &m, 1);
    CHECK(W.vc.mode == VC_MODE_AUTO, "AUTO not entered");
    for (int i = 0; i < 300; i++) { host_cmd(i < 10 ? 0 : 400, 1); run_ms(10); }
    double v1 = plant_speed_kmh(&W.ps, &W.pp);
    CHECK(mc.state == SEM_ST_RUN && v1 > 1.0, "AUTO drive: state %d, %.1f km/h", mc.state, v1);
    /* host goes silent */
    run_ms(250);
    CHECK(W.vc.throttle == 0 && (W.vc.faults & VC_F_HOST_TIMEOUT), "throttle %.0f after host timeout", W.vc.throttle);
    /* host back, then safety driver presses the pedal */
    for (int i = 0; i < 100; i++) { host_cmd(300, 1); run_ms(10); }
    pedal(0.3);
    for (int i = 0; i < 20; i++) { host_cmd(300, 1); run_ms(10); }
    CHECK(W.vc.mode == VC_MODE_MANUAL && W.vc.override_active, "override did not switch to MANUAL");
}

static void t08_brake(void)
{
    SECTION("T08 brake switch forces zero throttle");
    bringup();
    pedal(0.7);
    run_ms(2000);
    W.vc.brake = 1;
    run_ms(5);
    CHECK(W.vc.throttle == 0, "vc throttle %.0f", W.vc.throttle);
    run_ms(60);
    CHECK(fabs(mc.iq_ref) < 0.5, "driver iq_ref %.1f A after brake", mc.iq_ref);
}

static void t09_pedal_wire(void)
{
    SECTION("T09 pedal wire break -> fault, zero throttle");
    bringup();
    pedal(0.5);
    run_ms(2000);
    W.vc.pedal_v = 0.05f;                          /* signal wire open, pulled to ground */
    run_ms(60);
    CHECK((W.vc.faults & VC_F_PEDAL_RANGE) && fabs(mc.iq_ref) < 0.5, "vc faults %x iq_ref %.1f", W.vc.faults, mc.iq_ref);
}

static void t10_overcurrent(void)
{
    SECTION("T10 phase short / overcurrent -> trip within one PWM period, latched");
    bringup();
    pedal(0.4);
    run_ms(2000);
    W.ps.phase_short = 1;
    world_pwm_tick();
    world_pwm_tick();
    CHECK(mc.state == SEM_ST_FAULT && (mc.faults & (SEM_F_OVERCURRENT_SW | SEM_F_OVERCURRENT_HW)),
          "state %d faults %x", mc.state, mc.faults);
    W.ps.phase_short = 0;
    pedal(0);
    run_ms(1000);
    CHECK(mc.state == SEM_ST_FAULT, "latched fault cleared by itself");
    uint8_t dummy = 0;
    host_send(SEM_MSG_CLEAR_FAULT, &dummy, 0);     /* host asks the vc to forward CLEAR_FAULT */
    run_ms(500);
    CHECK(mc.state != SEM_ST_FAULT, "fault not cleared (faults %x)", mc.faults);
}

static void t11_hall_fault(void)
{
    SECTION("T11 hall connector unplugged while driving -> hall fault");
    bringup();
    pedal(0.4);
    run_ms(2000);
    W.ps.hall_disconnected = 1;
    run_ms(20);
    CHECK((mc.faults & SEM_F_HALL) && mc.state == SEM_ST_FAULT, "faults %x", mc.faults);
}

static void t12_overtemp(void)
{
    SECTION("T12 FET over-temperature: derate, then trip");
    bringup();
    pedal(0.8);
    run_ms(1000);
    W.force_t_fet = 95.0;
    run_ms(300);
    double i95 = mc.iq_ref;
    printf("  iq_ref at 95 C: %.1f A (limit %.1f)\n", i95, MC_I_MAX_DEFAULT);
    CHECK(i95 < MC_I_MAX_DEFAULT * 0.6 && mc.state == SEM_ST_RUN, "derating not applied: %.1f A", i95);
    W.force_t_fet = 110.0;
    run_ms(10);
    CHECK(mc.faults & SEM_F_OVERTEMP_FET, "no overtemp trip");
}

static void t13_undervoltage(void)
{
    SECTION("T13 battery sag -> derate then undervoltage trip");
    bringup();
    pedal(0.5);
    run_ms(1000);
    W.pp.v_oc = 36.0;
    run_ms(100);
    CHECK(mc.derate < 1.0 && mc.state == SEM_ST_RUN, "no voltage derating (derate %.2f)", mc.derate);
    W.pp.v_oc = 30.0;
    run_ms(50);
    CHECK(mc.faults & SEM_F_UNDERVOLTAGE, "no UV trip, vbus %.1f", mc.vbus);
}

static void t14_stall(void)
{
    SECTION("T14 stalled wheel (stuck brake) -> stall fault after 3 s");
    bringup();
    W.ps.extra_load_Nm = 400.0;
    pedal(1.0);
    int seen = 0, seen_vc = 0;
    for (int i = 0; i < 4500; i++) {
        world_ms();
        seen |= (mc.faults & SEM_F_STALL) != 0;
        seen_vc |= (W.vc.faults & VC_F_DRIVER_FAULT) != 0;
    }
    CHECK(seen && seen_vc, "stall fault seen by driver %d / reported to vc %d", seen, seen_vc);
    CHECK(mc.state != SEM_ST_RUN && fabs(mc.iq) < 1.0, "motor still energised after stall (state %d iq %.1f)", mc.state, mc.iq);
}

static void t15_noisy_uart(void)
{
    SECTION("T15 noisy UART (BER 1e-4 both directions) while driving");
    bringup();
    W.ber = 1e-4;
    pedal(0.5);
    run_ms(10000);
    printf("  driver rx: ok %u crc %u framing %u | vc rx: ok %u crc %u\n", W.drv_rx.frames_ok, W.drv_rx.crc_errors,
           W.drv_rx.framing_errors, W.vc.rx_drv.frames_ok, W.vc.rx_drv.crc_errors);
    CHECK(mc.state == SEM_ST_RUN && mc.faults == 0, "faults %x", mc.faults);
}

static void t16_drive_cycle(void)
{
    SECTION("T16 Shell Eco-marathon style pulse-and-glide, 2 km");
    bringup();
    W.csv = fopen("build/drive_cycle.csv", "w");
    if (W.csv) fprintf(W.csv, "t_s,speed_kmh,vbus_V,ibus_A,iq_A,iq_ref_A,rpm,throttle,state,faults,t_fet_C\n");
    W.iq_err_acc = 0; W.iq_err_n = 0;
    int pulse = 1;
    while (W.ps.distance < 2000.0 && W.ms < 600000) {
        double v = plant_speed_kmh(&W.ps, &W.pp);
        if (pulse && v > 30.0) pulse = 0;
        if (!pulse && v < 20.0) pulse = 1;
        pedal(pulse ? 0.55 : 0.0);
        world_ms();
    }
    if (W.csv) fclose(W.csv);
    double t = W.ms / 1000.0;
    double wh = W.ps.energy_batt_J / 3600.0;
    double eff = W.ps.energy_mech_J / W.ps.energy_batt_J * 100.0;
    printf("  distance %.0f m in %.0f s (avg %.1f km/h), battery %.2f Wh (%.2f Wh/km), drive efficiency %.1f %%, "
           "driver energy counter %.2f Wh, max Tfet %.1f C\n",
           W.ps.distance, t, W.ps.distance / t * 3.6, wh, wh / (W.ps.distance / 1000.0), eff,
           mc.energy_J / 3600.0, W.ps.t_fet);
    CHECK(mc.faults == 0, "faults %x", mc.faults);
    CHECK(fabs(mc.energy_J / 3600.0 - wh) / wh < 0.05, "energy counter off by more than 5 %%");
    CHECK(eff > 80.0, "drive efficiency %.1f %%", eff);
}


/* rev 0.3.1: 40 A boost for MC_I2T_BOOST_S, then fold-back to the 30 A continuous limit (motor held
 * at 300 rpm by a dynamometer so the current is not limited by back-EMF or the battery limit) */
static void t17_i2t_boost(void)
{
    SECTION("T17 I2t boost: 40 A peak, fold-back to 30 A continuous, recovery");
    bringup();
    W.ps.dyno_omega = 300.0 * 2.0 * PI / 60.0;
    mc.ibus_max = 30.0f;
    pedal(1.0);
    run_ms(3000);
    double i3 = mc.iq;
    int fan3 = mc.fan;
    run_ms(17000);
    double i20 = mc.iq;
    double t_fold = -1;
    for (int i = 0; i < 30000; i++) {
        world_ms();
        if (t_fold < 0 && mc.i_lim < MC_I_PEAK - 0.5f) t_fold = 20.0 + i / 1000.0;
    }
    double i50 = mc.iq, lim50 = mc.i_lim;
    printf("  iq at 3 s %.1f A, 20 s %.1f A, fold-back starts at %.1f s, iq at 50 s %.1f A (limit %.1f A), fan %d\n",
           i3, i20, t_fold, i50, lim50, fan3);
    double t80 = 0.8 * MC_I2T_BOOST_S;
    CHECK(i3 > 38.0 && i20 > 38.0, "boost current not delivered (%.1f / %.1f A)", i3, i20);
    CHECK(t_fold > t80 && t_fold < MC_I2T_BOOST_S + 2.0, "fold-back time %.1f s", t_fold);
    CHECK(fabs(i50 - MC_I_CONT) < 1.5 && fabs(lim50 - MC_I_CONT) < 0.3, "continuous limit %.1f A", i50);
    CHECK(fan3 == 1, "fan not started under high current");
    CHECK(mc.state == SEM_ST_RUN && mc.faults == 0, "faults %x", mc.faults);
    /* lift off for 60 s (I2t budget refills at 900 A^2 per s), the boost comes back */
    pedal(0.0);
    run_ms(60000);
    CHECK(mc.i_lim > MC_I_PEAK - 0.1f, "boost not restored after rest (limit %.1f A)", mc.i_lim);
}

static void t18_fan_and_ntc(void)
{
    SECTION("T18 heat-sink fan thermostat + bar NTC unplugged");
    bringup();
    pedal(0.0);
    W.force_t_fet = 35.0;
    run_ms(200);
    int f35 = mc.fan;
    W.force_t_fet = 50.0;
    run_ms(10);
    int f50 = mc.fan;
    W.force_t_fet = 42.0;                           /* inside the hysteresis band: stays on */
    run_ms(15000);
    int f42 = mc.fan;
    W.force_t_fet = 38.0;
    run_ms(11000);
    int f38 = mc.fan;
    printf("  fan at 35 C %d, 50 C %d, 42 C %d, 38 C (after hold) %d\n", f35, f50, f42, f38);
    CHECK(!f35 && f50 && f42 && !f38, "thermostat sequence %d %d %d %d", f35, f50, f42, f38);
    /* bar NTC unplugged while driving: fan forced on, current limited to MC_I_SENSOR_OPEN */
    W.force_t_fet = 0;
    W.ps.dyno_omega = 300.0 * 2.0 * PI / 60.0;
    pedal(1.0);
    run_ms(2000);
    W.fet_ntc_open = 1;
    run_ms(1000);
    printf("  NTC open: iq %.1f A (limit %.1f A), fan %d\n", mc.iq, mc.i_lim, mc.fan);
    CHECK(mc.fan && mc.i_lim <= MC_I_SENSOR_OPEN + 0.01f && fabs(mc.iq) < MC_I_SENSOR_OPEN + 1.5,
          "open NTC not handled (iq %.1f, fan %d)", mc.iq, mc.fan);
}

int main(void)
{
    t01_calibration();
    t02_hall_learning();
    t03_enable_interlock();
    t04_acceleration();
    t05_current_step();
    t06_comm_loss();
    t07_auto_mode();
    t08_brake();
    t09_pedal_wire();
    t10_overcurrent();
    t11_hall_fault();
    t12_overtemp();
    t13_undervoltage();
    t14_stall();
    t15_noisy_uart();
    t16_drive_cycle();
    t17_i2t_boost();
    t18_fan_and_ntc();
    return TEST_SUMMARY("test_sil");
}
