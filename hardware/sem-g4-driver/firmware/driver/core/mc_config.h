/*
 * SEM-G4 motor control configuration.
 *
 * Motor values below are ESTIMATES for the 48 V / 1000 W / 450 rpm / 20 A hall-sensored
 * gear-motor (integrated differential). They must be replaced by measured values
 * (motor identification: phase R, L, flux linkage, pole pairs, hall table) before
 * the first powered run. See docs/FIRMWARE.md.
 */
#ifndef MC_CONFIG_H
#define MC_CONFIG_H

/* ---- timing ---- */
#define MC_PWM_HZ            20000.0f
#define MC_TS                (1.0f / MC_PWM_HZ)
#define MC_SLOW_HZ           1000.0f

/* ---- board (SEM-G4 rev 0.3.1: STM32F407, 5 mOhm shunts, external TLV9062 difference amps) ---- */
#define MC_SHUNT_OHM         0.005f
#define MC_CSA_GAIN          4.7f           /* TLV9062 + 1k/4.7k network: 23.5 mV/A, +-66 A range */
#define MC_ADC_VREF          3.3f
#define MC_VBUS_DIV          ((100.0f + 5.1f) / 5.1f)
#define MC_CURRENT_OFFSET_NOM 1.65f         /* V at 0 A */
#define MC_CURRENT_OFFSET_TOL 0.10f         /* V, calibration accepts +-0.1 V */

/* ---- motor (ESTIMATES, see header) ---- */
#define MC_POLE_PAIRS        4
#define MC_R_PHASE           0.10f          /* ohm */
#define MC_L_PHASE           0.00025f       /* H  (Ld = Lq assumed) */
#define MC_FLUX_LINKAGE      0.0189f        /* Wb, peak phase */
#define MC_GEAR_RATIO        6.67f          /* motor rpm / wheel rpm (internal reduction, assumed) */

/* ---- limits ---- */
#define MC_I_MAX_DEFAULT     40.0f          /* A, q-axis current at 1000 per-mille = short boost peak */
#define MC_I_PEAK            40.0f          /* A, highest settable phase current (SET_PARAM clamp) */
#define MC_I_CONT            30.0f          /* A, what the I2t limiter folds back to (motor rated 20 A) */
#define MC_I2T_BOOST_S       30.0f          /* s at MC_I_PEAK from cold before folding back to MC_I_CONT.
                                               * The FETs are guarded by the bar NTC; this budget protects
                                               * the parts without a sensor (DC-link caps, motor winding),
                                               * whose thermal time constants are minutes */
#define MC_I_SENSOR_OPEN     12.0f          /* A, limit when the FET/bar NTC reads open (no thermal info) */
#define MC_I_REGEN_DEFAULT   15.0f
#define MC_IBUS_MAX_DEFAULT  25.0f          /* A battery */
#define MC_RAMP_DEFAULT      200.0f         /* A/s setpoint slew */
#define MC_RPM_MAX_DEFAULT   3300.0f        /* motor rpm */
#define MC_I_OC_SW           52.0f          /* A instantaneous software trip (hardware LM393 trip ~60 A) */
#define MC_VBUS_OV           58.0f
#define MC_VBUS_OV_CLEAR     56.0f
#define MC_VBUS_UV           32.0f
#define MC_VBUS_UV_CLEAR     35.0f
#define MC_VBUS_DERATE_LO    38.0f          /* below: linear current derating to UV */
#define MC_TFET_DERATE       85.0f
#define MC_TFET_TRIP         105.0f
#define MC_TMOT_DERATE       100.0f
#define MC_TMOT_TRIP         125.0f
#define MC_T_SENSOR_OPEN     (-35.0f)       /* NTC open circuit reads below this */
#define MC_FAN_ON_C          45.0f          /* heat-sink fan: on above this bar temperature ... */
#define MC_FAN_OFF_C         40.0f          /* ... off below this one (hysteresis) */
#define MC_FAN_ON_A          12.0f          /* ... or when the 1 s average phase current exceeds this */
#define MC_FAN_HOLD_MS       10000u         /* minimum on time once started */
#define MC_HALL_FAULT_MS     5u
#define MC_STALL_MS          3000u
#define MC_ENABLE_MAX_SETPOINT 20           /* per-mille, anti-runaway on enable */

/* ---- control ---- */
#define MC_CURRENT_BW_HZ     1000.0f        /* current loop bandwidth */
#define MC_VMAX_FACTOR       0.95f          /* usable fraction of Vbus/sqrt(3) */
#define MC_SPEED_KP_DEFAULT  0.02f          /* A per rpm */
#define MC_SPEED_KI_DEFAULT  0.2f           /* A per rpm*s */
#define MC_HALL_INTERP_MIN_RPM 60.0f        /* below: use sector centre angle */

#define MC_FW_MAJOR 0
#define MC_FW_MINOR 4
#endif
