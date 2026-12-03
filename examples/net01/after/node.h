#ifndef NODE_H
#define NODE_H
#include <stddef.h>
#include <stdint.h>
#define RING_CAP 4
typedef struct { uint16_t data[RING_CAP]; size_t head, count; } Ring;
typedef enum { NODE_SLEEP, NODE_SAMPLE, NODE_REPORT } NodeState;
typedef struct { NodeState state; Ring ring; unsigned dropped; } Node;
int ring_push(Ring *r, uint16_t value);
int ring_pop(Ring *r, uint16_t *value);
uint16_t crc16(const uint8_t *data, size_t n);
size_t make_frame(uint16_t value, uint8_t *out, size_t cap);
void node_tick(Node *n, int timer, uint16_t sample, int link_ready,
               uint8_t *out, size_t *len);
#endif
