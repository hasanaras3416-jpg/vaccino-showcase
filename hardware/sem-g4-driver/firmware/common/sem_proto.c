/* SEM-G4 UART protocol implementation (see sem_proto.h). No dynamic memory, no libc beyond string.h. */
#include "sem_proto.h"
#include <string.h>

uint16_t sem_crc16(const uint8_t *data, size_t len)
{
    uint16_t crc = 0xFFFFu;                      /* CRC-16/CCITT-FALSE, poly 0x1021 */
    for (size_t i = 0; i < len; i++) {
        crc ^= (uint16_t)data[i] << 8;
        for (int b = 0; b < 8; b++)
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ 0x1021u) : (uint16_t)(crc << 1);
    }
    return crc;
}

size_t sem_cobs_encode(const uint8_t *in, size_t len, uint8_t *out)
{
    size_t read = 0, write = 1, code_pos = 0;
    uint8_t code = 1;
    while (read < len) {
        if (in[read] == 0) {
            out[code_pos] = code;
            code = 1;
            code_pos = write++;
            read++;
        } else {
            out[write++] = in[read++];
            if (++code == 0xFF) {
                out[code_pos] = code;
                code = 1;
                code_pos = write++;
            }
        }
    }
    out[code_pos] = code;
    return write;
}

size_t sem_cobs_decode(const uint8_t *in, size_t len, uint8_t *out)
{
    size_t read = 0, write = 0;
    while (read < len) {
        uint8_t code = in[read];
        /* a block = code byte + (code-1) data bytes; it must fit in the input */
        if (code == 0 || read + code > len)
            return 0;
        read++;
        for (uint8_t i = 1; i < code; i++) {
            if (in[read] == 0)
                return 0;
            out[write++] = in[read++];
        }
        if (code != 0xFF && read != len)
            out[write++] = 0;
    }
    return write;
}

size_t sem_frame_build(uint8_t type, const uint8_t *payload, uint8_t len, uint8_t *out, size_t out_cap)
{
    uint8_t raw[SEM_MAX_PAYLOAD + 4];
    if (len > SEM_MAX_PAYLOAD || out_cap < (size_t)len + 7u)
        return 0;
    raw[0] = type;
    raw[1] = len;
    if (len)
        memcpy(&raw[2], payload, len);
    uint16_t crc = sem_crc16(raw, (size_t)len + 2u);
    raw[len + 2] = (uint8_t)(crc & 0xFF);
    raw[len + 3] = (uint8_t)(crc >> 8);
    size_t n = sem_cobs_encode(raw, (size_t)len + 4u, out);
    out[n++] = 0x00;
    return n;
}

/* ---- little-endian helpers ---- */
static void put16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void put32(uint8_t *p, uint32_t v) { put16(p, (uint16_t)v); put16(p + 2, (uint16_t)(v >> 16)); }
static uint16_t get16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static uint32_t get32(const uint8_t *p) { return (uint32_t)get16(p) | ((uint32_t)get16(p + 2) << 16); }

uint8_t sem_pack_drive(const sem_drive_t *m, uint8_t *b)
{
    b[0] = m->seq; b[1] = m->mode; b[2] = m->flags; put16(&b[3], (uint16_t)m->setpoint);
    return 5;
}
int sem_unpack_drive(const uint8_t *b, uint8_t len, sem_drive_t *m)
{
    if (len != 5) return 0;
    m->seq = b[0]; m->mode = b[1]; m->flags = b[2]; m->setpoint = (int16_t)get16(&b[3]);
    return 1;
}
uint8_t sem_pack_param(const sem_param_t *m, uint8_t *b)
{
    b[0] = m->id; put32(&b[1], (uint32_t)m->value);
    return 5;
}
int sem_unpack_param(const uint8_t *b, uint8_t len, sem_param_t *m)
{
    if (len != 5) return 0;
    m->id = b[0]; m->value = (int32_t)get32(&b[1]);
    return 1;
}
uint8_t sem_pack_tlm_fast(const sem_tlm_fast_t *m, uint8_t *b)
{
    b[0] = m->seq_echo; b[1] = m->state; put16(&b[2], m->faults); b[4] = m->warnings;
    put16(&b[5], m->vbus_mV); put16(&b[7], (uint16_t)m->ibus_mA); put16(&b[9], (uint16_t)m->iq_mA);
    put16(&b[11], (uint16_t)m->iq_ref_mA); put16(&b[13], (uint16_t)m->rpm); put16(&b[15], (uint16_t)m->duty_permille);
    b[17] = 0; /* reserved */
    return 18;
}
int sem_unpack_tlm_fast(const uint8_t *b, uint8_t len, sem_tlm_fast_t *m)
{
    if (len != 18) return 0;
    m->seq_echo = b[0]; m->state = b[1]; m->faults = get16(&b[2]); m->warnings = b[4];
    m->vbus_mV = get16(&b[5]); m->ibus_mA = (int16_t)get16(&b[7]); m->iq_mA = (int16_t)get16(&b[9]);
    m->iq_ref_mA = (int16_t)get16(&b[11]); m->rpm = (int16_t)get16(&b[13]); m->duty_permille = (int16_t)get16(&b[15]);
    return 1;
}
uint8_t sem_pack_tlm_slow(const sem_tlm_slow_t *m, uint8_t *b)
{
    put16(&b[0], (uint16_t)m->temp_fet_dC); put16(&b[2], (uint16_t)m->temp_motor_dC);
    put32(&b[4], m->energy_mWh); put32(&b[8], m->charge_mAh); put32(&b[12], m->uptime_ms);
    put32(&b[16], m->odometer_halls); b[20] = m->fw_major; b[21] = m->fw_minor; b[22] = m->proto_version;
    return 23;
}
int sem_unpack_tlm_slow(const uint8_t *b, uint8_t len, sem_tlm_slow_t *m)
{
    if (len != 23) return 0;
    m->temp_fet_dC = (int16_t)get16(&b[0]); m->temp_motor_dC = (int16_t)get16(&b[2]);
    m->energy_mWh = get32(&b[4]); m->charge_mAh = get32(&b[8]); m->uptime_ms = get32(&b[12]);
    m->odometer_halls = get32(&b[16]); m->fw_major = b[20]; m->fw_minor = b[21]; m->proto_version = b[22];
    return 1;
}
uint8_t sem_pack_param_ack(const sem_param_ack_t *m, uint8_t *b)
{
    b[0] = m->id; b[1] = m->ok; put32(&b[2], (uint32_t)m->value);
    return 6;
}
int sem_unpack_param_ack(const uint8_t *b, uint8_t len, sem_param_ack_t *m)
{
    if (len != 6) return 0;
    m->id = b[0]; m->ok = b[1]; m->value = (int32_t)get32(&b[2]);
    return 1;
}

/* ---- streaming receiver ---- */
void sem_rx_init(sem_rx_t *rx) { memset(rx, 0, sizeof(*rx)); }

int sem_rx_feed(sem_rx_t *rx, uint8_t byte, sem_packet_t *pkt)
{
    if (byte != 0x00) {
        if (rx->n < sizeof(rx->buf))
            rx->buf[rx->n++] = byte;
        else
            rx->overflow = 1;
        return 0;
    }
    /* delimiter: try to decode what we collected */
    int ok = 0;
    if (rx->n > 0 && !rx->overflow) {
        uint8_t raw[SEM_MAX_FRAME];
        size_t n = sem_cobs_decode(rx->buf, rx->n, raw);
        if (n >= 4 && raw[1] <= SEM_MAX_PAYLOAD && (size_t)raw[1] + 4u == n) {
            uint16_t crc = (uint16_t)(raw[n - 2] | (raw[n - 1] << 8));
            if (crc == sem_crc16(raw, n - 2)) {
                pkt->type = raw[0];
                pkt->len = raw[1];
                memcpy(pkt->payload, &raw[2], raw[1]);
                rx->frames_ok++;
                ok = 1;
            } else {
                rx->crc_errors++;
            }
        } else {
            rx->framing_errors++;
        }
    } else if (rx->n > 0) {
        rx->framing_errors++;
    }
    rx->n = 0;
    rx->overflow = 0;
    return ok;
}
