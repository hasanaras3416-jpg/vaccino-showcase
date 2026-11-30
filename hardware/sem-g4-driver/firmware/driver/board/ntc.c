#include "ntc.h"
#include <math.h>

float ntc_temp_c(float v_node, float v_ref, float r_pull, float r25, float beta)
{
    if (v_node > v_ref * 0.985f)
        return -50.0f;                       /* open: sensor missing or wire broken */
    if (v_node < v_ref * 0.005f)
        return 200.0f;                       /* short: treat as hot -> forces derate/trip */
    float r = r_pull * v_node / (v_ref - v_node);
    float inv_t = 1.0f / 298.15f + logf(r / r25) / beta;
    return 1.0f / inv_t - 273.15f;
}
