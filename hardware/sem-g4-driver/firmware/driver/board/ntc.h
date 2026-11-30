/* NTC thermistor conversion (portable). */
#ifndef NTC_H
#define NTC_H

/* Divider: Vref -- R_pull -- node(ADC) -- NTC -- GND.
 * Returns temperature in degC; returns -50 for open circuit (node near Vref) and 200 for short. */
float ntc_temp_c(float v_node, float v_ref, float r_pull, float r25, float beta);

#endif
