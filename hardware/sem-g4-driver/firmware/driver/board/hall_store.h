/* Hall table persistence format (portable part; flash access is in board.c). */
#ifndef HALL_STORE_H
#define HALL_STORE_H
#include <stdint.h>
#include "../core/mc.h"

#define HALL_STORE_MAGIC   0x48414C4Cu   /* "HALL" */
#define HALL_STORE_VERSION 1u

typedef struct {
    uint32_t magic;
    uint32_t version;
    float angle[8];
    int32_t direction;
    uint32_t crc;          /* sem_crc16 over everything before this field */
    uint32_t pad[2];       /* keep size a multiple of 8 bytes (flash double-word programming) */
} hall_record_t;
_Static_assert(sizeof(hall_record_t) % 8 == 0, "hall_record_t must be a multiple of 8 bytes");

void hall_record_from_table(const mc_hall_table_t *t, hall_record_t *r);
/* returns 1 and fills *t if the record is valid */
int hall_record_to_table(const hall_record_t *r, mc_hall_table_t *t);
#endif
