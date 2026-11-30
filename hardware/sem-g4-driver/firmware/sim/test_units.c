/* Unit tests: NTC conversion, hall-table flash record, vehicle-controller pedal and arbitration logic. */
#include "test_util.h"
#include "../driver/board/ntc.h"
#include "../driver/board/hall_store.h"
#include "../vehicle/core/vc.h"
#include <string.h>

static float node_v(float t_c, float beta)
{
    float r = 10000.0f * expf(beta * (1.0f / (t_c + 273.15f) - 1.0f / 298.15f));
    return 3.3f * r / (10000.0f + r);
}

int main(void)
{
    SECTION("NTC conversion");
    for (int t = -20; t <= 120; t += 20) {
        float got = ntc_temp_c(node_v((float)t, 3380.0f), 3.3f, 10000.0f, 10000.0f, 3380.0f);
        CHECK(fabsf(got - (float)t) < 0.05f, "%d C -> %.2f", t, got);
    }
    CHECK(ntc_temp_c(3.299f, 3.3f, 10000, 10000, 3380) < -40, "open circuit not detected");
    CHECK(ntc_temp_c(0.001f, 3.3f, 10000, 10000, 3380) > 150, "short not detected");

    SECTION("hall table flash record");
    {
        mc_hall_table_t t, u;
        for (int i = 0; i < 8; i++) t.angle[i] = NAN;
        for (int h = 1; h <= 6; h++) t.angle[h] = 0.3f + h;
        t.direction = 1; t.valid = 1;
        hall_record_t r;
        hall_record_from_table(&t, &r);
        CHECK(sizeof(hall_record_t) % 8 == 0, "record size %zu not double-word aligned", sizeof(hall_record_t));
        CHECK(hall_record_to_table(&r, &u) && u.valid && u.angle[3] == t.angle[3], "round trip");
        hall_record_t bad = r; ((uint8_t *)&bad)[13] ^= 0x40;
        CHECK(!hall_record_to_table(&bad, &u), "corrupted record accepted");
        hall_record_t erased; memset(&erased, 0xFF, sizeof erased);
        CHECK(!hall_record_to_table(&erased, &u), "erased flash accepted");
    }

    SECTION("vehicle controller: pedal mapping, dead band, slew");
    {
        static vc_t v;
        vc_init(&v);
        v.key_on = 1;
        uint32_t ms = 1;
        v.pedal_v = 0.55f + 0.04f * 2.2f;           /* 4 % pedal: inside dead band */
        vc_tick(&v, ms++);
        CHECK(v.pedal_pm == 0, "dead band: %d", v.pedal_pm);
        v.pedal_v = 2.75f;                          /* full */
        vc_tick(&v, ms++);
        CHECK(v.pedal_pm == 1000, "full pedal %d", v.pedal_pm);
        CHECK(v.throttle <= 2.0f + 1e-3f, "slew not applied: %.1f", v.throttle);
        for (int i = 0; i < 600; i++) vc_tick(&v, ms++);
        CHECK(v.throttle == 1000.0f, "throttle after 0.6 s %.1f", v.throttle);
        v.pedal_v = 0.55f;
        vc_tick(&v, ms++);
        CHECK(v.throttle == 0.0f, "release must be immediate: %.1f", v.throttle);
        v.pedal_v = 3.25f;                          /* shorted to supply */
        vc_tick(&v, ms++);
        CHECK((v.faults & VC_F_PEDAL_RANGE) && v.throttle == 0, "range fault");
    }

    SECTION("vehicle controller: AUTO entry rules");
    {
        static vc_t v;
        vc_init(&v);
        v.key_on = 1;
        v.pedal_v = 1.5f;                           /* pedal pressed */
        vc_tick(&v, 1);
        uint8_t pl[1] = {VC_MODE_AUTO}, fr[16];
        size_t n = sem_frame_build(VC_MSG_HOST_MODE, pl, 1, fr, sizeof fr);
        for (size_t i = 0; i < n; i++) vc_rx_host(&v, fr[i], 2);
        CHECK(v.mode == VC_MODE_MANUAL, "AUTO entered while pedal pressed");
        v.pedal_v = 0.55f;
        vc_tick(&v, 3);
        for (size_t i = 0; i < n; i++) vc_rx_host(&v, fr[i], 4);
        CHECK(v.mode == VC_MODE_AUTO, "AUTO not entered with pedal released");
        vc_status_t s, s2; uint8_t b[16];
        vc_get_status(&v, &s);
        CHECK(vc_unpack_status(b, vc_pack_status(&s, b), &s2) && s2.mode == s.mode, "status pack");
    }
    return TEST_SUMMARY("test_units");
}
