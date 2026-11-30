#include "hall_store.h"
#include <string.h>
#include <stddef.h>
#include <math.h>

void hall_record_from_table(const mc_hall_table_t *t, hall_record_t *r)
{
    memset(r, 0, sizeof(*r));
    r->magic = HALL_STORE_MAGIC;
    r->version = HALL_STORE_VERSION;
    memcpy(r->angle, t->angle, sizeof r->angle);
    r->direction = t->direction;
    r->crc = sem_crc16((const uint8_t *)r, offsetof(hall_record_t, crc));
}

int hall_record_to_table(const hall_record_t *r, mc_hall_table_t *t)
{
    if (r->magic != HALL_STORE_MAGIC || r->version != HALL_STORE_VERSION)
        return 0;
    if (r->crc != sem_crc16((const uint8_t *)r, offsetof(hall_record_t, crc)))
        return 0;
    int n = 0;
    for (int h = 0; h < 8; h++) {
        t->angle[h] = r->angle[h];
        if (!isnan(r->angle[h])) {
            if (h == 0 || h == 7 || r->angle[h] < 0.0f || r->angle[h] > 6.3f)
                return 0;
            n++;
        }
    }
    t->direction = (int8_t)r->direction;
    t->valid = (n == 6);
    return t->valid;
}
