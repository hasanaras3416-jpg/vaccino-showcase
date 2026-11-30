/* Unit tests for the shared UART protocol. */
#include "test_util.h"
#include "../common/sem_proto.h"
#include <string.h>

static int feed_frame(sem_rx_t *rx, const uint8_t *f, size_t n, sem_packet_t *pkt)
{
    int got = 0;
    for (size_t i = 0; i < n; i++)
        got += sem_rx_feed(rx, f[i], pkt);
    return got;
}

int main(void)
{
    SECTION("CRC-16/CCITT-FALSE known vector");
    CHECK(sem_crc16((const uint8_t *)"123456789", 9) == 0x29B1, "crc=%04x", sem_crc16((const uint8_t *)"123456789", 9));

    SECTION("COBS round trip, all lengths 0..300, with zeros");
    for (int len = 0; len <= 300; len++) {
        uint8_t in[300], enc[320], dec[320];
        for (int i = 0; i < len; i++) in[i] = (trand() % 4 == 0) ? 0 : (uint8_t)trand();
        size_t e = sem_cobs_encode(in, (size_t)len, enc);
        int has_zero = 0;
        for (size_t i = 0; i < e; i++) has_zero |= enc[i] == 0;
        size_t d = sem_cobs_decode(enc, e, dec);
        CHECK(!has_zero, "zero in COBS output len=%d", len);
        CHECK(d == (size_t)len && memcmp(in, dec, (size_t)len) == 0, "round trip len=%d d=%zu", len, d);
    }

    SECTION("pack/unpack every message type");
    {
        uint8_t b[64];
        sem_drive_t d = {.seq = 200, .mode = SEM_MODE_TORQUE, .flags = SEM_DRV_FLAG_ENABLE | SEM_DRV_FLAG_REGEN, .setpoint = -321}, d2;
        CHECK(sem_unpack_drive(b, sem_pack_drive(&d, b), &d2) && d2.seq == d.seq && d2.mode == d.mode &&
              d2.flags == d.flags && d2.setpoint == d.setpoint, "drive");
        sem_param_t p = {.id = SEM_P_MAX_RPM, .value = -123456}, p2;
        CHECK(sem_unpack_param(b, sem_pack_param(&p, b), &p2) && p2.id == p.id && p2.value == p.value, "param");
        sem_tlm_fast_t f = {.seq_echo = 7, .state = SEM_ST_RUN, .faults = 0x0A0B, .warnings = 3, .vbus_mV = 54600,
                            .ibus_mA = -12000, .iq_mA = 25000, .iq_ref_mA = -30000, .rpm = -2999, .duty_permille = 950}, f2;
        CHECK(sem_unpack_tlm_fast(b, sem_pack_tlm_fast(&f, b), &f2) && f2.seq_echo == f.seq_echo && f2.state == f.state &&
              f2.faults == f.faults && f2.warnings == f.warnings && f2.vbus_mV == f.vbus_mV && f2.ibus_mA == f.ibus_mA &&
              f2.iq_mA == f.iq_mA && f2.iq_ref_mA == f.iq_ref_mA && f2.rpm == f.rpm && f2.duty_permille == f.duty_permille,
              "tlm_fast");
        sem_tlm_slow_t s = {.temp_fet_dC = 853, .temp_motor_dC = -100, .energy_mWh = 4000000000u, .charge_mAh = 77,
                            .uptime_ms = 123456789, .odometer_halls = 42, .fw_major = 0, .fw_minor = 2, .proto_version = 1}, s2;
        CHECK(sem_unpack_tlm_slow(b, sem_pack_tlm_slow(&s, b), &s2) && s2.temp_fet_dC == s.temp_fet_dC &&
              s2.temp_motor_dC == s.temp_motor_dC && s2.energy_mWh == s.energy_mWh && s2.charge_mAh == s.charge_mAh &&
              s2.uptime_ms == s.uptime_ms && s2.odometer_halls == s.odometer_halls && s2.fw_minor == s.fw_minor &&
              s2.proto_version == s.proto_version, "tlm_slow");
        CHECK(!sem_unpack_drive(b, 4, &d2), "length check");
    }

    SECTION("frame -> streaming receiver");
    {
        uint8_t pl[5], fr[SEM_MAX_FRAME];
        sem_drive_t d = {.seq = 1, .mode = SEM_MODE_TORQUE, .flags = 1, .setpoint = 0};  /* contains zeros */
        uint8_t n = sem_pack_drive(&d, pl);
        size_t fl = sem_frame_build(SEM_MSG_DRIVE, pl, n, fr, sizeof fr);
        sem_rx_t rx; sem_packet_t pkt; sem_rx_init(&rx);
        CHECK(feed_frame(&rx, fr, fl, &pkt) == 1 && pkt.type == SEM_MSG_DRIVE && pkt.len == 5, "valid frame");
        /* every single-bit error must be rejected */
        int accepted = 0;
        for (size_t i = 0; i + 1 < fl; i++)
            for (int bit = 0; bit < 8; bit++) {
                uint8_t c[SEM_MAX_FRAME]; memcpy(c, fr, fl); c[i] ^= (uint8_t)(1u << bit);
                sem_rx_t r2; sem_rx_init(&r2);
                if (feed_frame(&r2, c, fl, &pkt) && pkt.type == SEM_MSG_DRIVE &&
                    memcmp(pkt.payload, pl, 5) != 0) accepted++;
            }
        CHECK(accepted == 0, "%d corrupted frames accepted", accepted);
    }

    SECTION("noisy stream: resync after garbage, 10000 frames at 1e-3 bit error rate");
    {
        sem_rx_t rx; sem_packet_t pkt; sem_rx_init(&rx);
        int sent = 0, good = 0, wrong = 0;
        for (int k = 0; k < 10000; k++) {
            uint8_t pl[18], fr[SEM_MAX_FRAME];
            sem_tlm_fast_t f = {.seq_echo = (uint8_t)k, .vbus_mV = (uint16_t)(48000 + k), .rpm = (int16_t)k};
            uint8_t n = sem_pack_tlm_fast(&f, pl);
            size_t fl = sem_frame_build(SEM_MSG_TLM_FAST, pl, n, fr, sizeof fr);
            for (size_t i = 0; i < fl; i++) {
                uint8_t byte = fr[i];
                for (int bit = 0; bit < 10; bit++)          /* 10 bits per UART char */
                    if (trand() % 1000 == 0 && bit < 8) byte ^= (uint8_t)(1u << bit);
                if (sem_rx_feed(&rx, byte, &pkt)) {
                    sem_tlm_fast_t g;
                    if (sem_unpack_tlm_fast(pkt.payload, pkt.len, &g)) {
                        if (g.vbus_mV == (uint16_t)(48000 + k) && g.seq_echo == (uint8_t)k) good++; else wrong++;
                    }
                }
            }
            sent++;
            if (trand() % 50 == 0) { /* random garbage burst between frames */
                for (int j = 0; j < 7; j++) sem_rx_feed(&rx, (uint8_t)trand(), &pkt);
            }
        }
        printf("  sent %d, received ok %d (%.1f%%), wrong payload accepted %d, crc err %u, framing err %u\n",
               sent, good, 100.0 * good / sent, wrong, rx.crc_errors, rx.framing_errors);
        CHECK(wrong == 0, "corrupted payload accepted");
        CHECK(good > sent * 0.75, "too many frames lost");
    }
    return TEST_SUMMARY("test_proto");
}
