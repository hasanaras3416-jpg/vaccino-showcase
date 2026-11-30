/* Prints protocol frames produced by the C implementation (hex, one per line) for the Python cross-check. */
#include <stdio.h>
#include "../common/sem_proto.h"
#include "../vehicle/core/vc.h"

static void dump(const char *name, uint8_t type, const uint8_t *pl, uint8_t n)
{
    uint8_t fr[SEM_MAX_FRAME];
    size_t k = sem_frame_build(type, pl, n, fr, sizeof fr);
    printf("%s ", name);
    for (size_t i = 0; i < k; i++) printf("%02x", fr[i]);
    printf("\n");
}

int main(void)
{
    uint8_t pl[32];
    sem_tlm_fast_t f = {7, SEM_ST_RUN, 0x0090, 3, 54600, -1200, 25000, 26000, -3000, 950};
    dump("TLM_FAST", SEM_MSG_TLM_FAST, pl, sem_pack_tlm_fast(&f, pl));
    sem_tlm_slow_t s = {853, -100, 123456, 789, 3600000, 42, 0, 2, 1};
    dump("TLM_SLOW", SEM_MSG_TLM_SLOW, pl, sem_pack_tlm_slow(&s, pl));
    sem_drive_t d = {9, SEM_MODE_TORQUE, SEM_DRV_FLAG_ENABLE, 0};
    dump("DRIVE", SEM_MSG_DRIVE, pl, sem_pack_drive(&d, pl));
    vc_status_t v = {1, 2, 0, 400, 0, 0, 2, 0};
    dump("VC_STATUS", VC_MSG_STATUS, pl, vc_pack_status(&v, pl));
    return 0;
}
