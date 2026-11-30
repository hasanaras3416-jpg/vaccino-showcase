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

/* ---- board (SEM-G4 rev 0.2) ---- */
#define MC_SHUNT_OHM         0.001f
#define MC_CSA_GAIN          20.0f          /* G4 OPAMP + 1k/20k network */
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
#define MC_I_MAX_DEFAULT     40.0f          /* A, q-axis current at 1000 per-mille */
#define MC_I_REGEN_DEFAULT   15.0f
#define MC_IBUS_MAX_DEFAULT  25.0f          /* A battery */
#define MC_RAMP_DEFAULT      200.0f         /* A/s setpoint slew */
#define MC_RPM_MAX_DEFAULT   3300.0f        /* motor rpm */
#define MC_I_OC_SW           70.0f          /* A instantaneous software trip */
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
#define MC_FW_MINOR 2
#endif
