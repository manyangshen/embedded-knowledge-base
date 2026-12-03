#include "node.h"
int ring_push(Ring *r, uint16_t value) {
    if (r->count == RING_CAP) return 0;
    r->data[(r->head + r->count) % RING_CAP] = value;
    ++r->count;
    return 1;
}
int ring_pop(Ring *r, uint16_t *value) {
    if (!r->count || !value) return 0;
    *value = r->data[r->head];
    r->head = (r->head + 1) % RING_CAP;
    --r->count;
    return 1;
}
/* CRC-16/CCITT-FALSE：多项式 0x1021，初值 0xffff，无反射，无异或。 */
uint16_t crc16(const uint8_t *data, size_t n) {
    uint16_t crc = 0xffff;
    for (size_t i = 0; i < n; ++i) {
        crc ^= (uint16_t)data[i] << 8;
        for (int b = 0; b < 8; ++b)
            crc = (uint16_t)((crc & 0x8000) ? (crc << 1) ^ 0x1021 : crc << 1);
    }
    return crc;
}
size_t make_frame(uint16_t value, uint8_t *out, size_t cap) {
    if (!out || cap < 6) return 0;
    out[0] = 0xa5; out[1] = 2; out[2] = (uint8_t)(value >> 8); out[3] = (uint8_t)value;
    uint16_t c = crc16(out, 4);
    out[4] = (uint8_t)(c >> 8); out[5] = (uint8_t)c;
    return 6;
}
/* 每次只执行一个状态；len 输入为容量、输出为长度。链路未就绪时保留队列。 */
void node_tick(Node *n, int timer, uint16_t sample, int link_ready,
               uint8_t *out, size_t *len) {
    size_t cap = *len;
    *len = 0;
    switch (n->state) {
    case NODE_SLEEP: if (timer) n->state = NODE_SAMPLE; break;
    case NODE_SAMPLE:
        if (!ring_push(&n->ring, sample)) ++n->dropped;
        n->state = NODE_REPORT;
        break;
    case NODE_REPORT:
        if (link_ready && n->ring.count && out && cap >= 6) {
            uint16_t value;
            (void)ring_pop(&n->ring, &value);
            *len = make_frame(value, out, cap);
        }
        n->state = NODE_SLEEP;
        break;
    }
}
