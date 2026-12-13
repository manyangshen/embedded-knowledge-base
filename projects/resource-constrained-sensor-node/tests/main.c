#include "node.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
/* Link-only ticks must drain the FIFO even when the sampling timer is idle. */
static void test_recovery(void) {
    Node n = {0};
    uint8_t out[6];
    const uint16_t samples[] = {0, 0xffff, 0xffff, 0x1234};
    size_t len;
    for (size_t i = 0; i < RING_CAP; ++i) {
        len = sizeof out; node_tick(&n, 1, 0, 0, out, &len);
        len = sizeof out; node_tick(&n, 0, samples[i], 0, out, &len);
        len = sizeof out; node_tick(&n, 0, 0, 0, out, &len);
        assert(!len && n.ring.count == i + 1);
    }
    memset(out, 0x5a, sizeof out);
    len = sizeof out; node_tick(&n, 0, 0, 1, NULL, &len);
    assert(!len && n.ring.count == RING_CAP);
    len = sizeof out - 1; node_tick(&n, 0, 0, 1, out, &len);
    assert(!len && n.ring.count == RING_CAP);
    for (size_t j = 0; j < sizeof out; ++j) assert(out[j] == 0x5a);
    for (size_t i = 0; i < RING_CAP; ++i) {
        len = sizeof out; node_tick(&n, 0, 0, 1, out, &len);
        assert(len == sizeof out && out[0] == 0xa5 && out[1] == 2);
        assert(((unsigned)out[2] << 8 | out[3]) == samples[i]);
        assert(((unsigned)out[4] << 8 | out[5]) == crc16(out, 4));
        assert(n.ring.count == RING_CAP - i - 1 && !n.dropped);
    }
    len = sizeof out; node_tick(&n, 0, 0, 1, out, &len);
    assert(!len && !n.ring.count && !n.dropped);
}

int main(void) {
    test_recovery();
    assert(crc16((const uint8_t *)"123456789", 9) == 0x29b1);
    Ring r = {0}; uint16_t x;
    for (int i = 0; i < RING_CAP; ++i) assert(ring_push(&r, (uint16_t)i));
    assert(!ring_push(&r, 9));
    assert(ring_pop(&r, &x) && x == 0); assert(ring_push(&r, 9));
    for (int i = 1; i < RING_CAP; ++i) assert(ring_pop(&r, &x) && x == i);
    assert(ring_pop(&r, &x) && x == 9); assert(!ring_pop(&r, &x));
    Node n = {0}; uint8_t out[6]; size_t len;
    len = sizeof out; node_tick(&n, 1, 0, 0, out, &len); assert(n.state == NODE_SAMPLE && !len);
    len = sizeof out; node_tick(&n, 0, 0x1234, 0, out, &len); assert(n.state == NODE_REPORT && n.ring.count == 1);
    len = sizeof out; node_tick(&n, 0, 0, 0, out, &len); assert(!len && n.ring.count == 1);
    len = sizeof out; node_tick(&n, 1, 0, 1, out, &len);
    len = sizeof out; node_tick(&n, 0, 0x5678, 1, out, &len);
    len = 5; node_tick(&n, 0, 0, 1, out, &len); assert(!len && n.ring.count == 2);
    len = sizeof out; node_tick(&n, 1, 0, 1, out, &len);
    len = sizeof out; node_tick(&n, 0, 0x9999, 1, out, &len);
    len = sizeof out; node_tick(&n, 0, 0, 1, out, &len);
    assert(len == 6 && out[0] == 0xa5 && out[1] == 2 && out[2] == 0x12 && out[3] == 0x34);
    assert(((unsigned)out[4] << 8 | out[5]) == crc16(out, 4));
    for (int i = 0; i < 4; ++i) {
        len = sizeof out; node_tick(&n, 1, 0, 0, out, &len);
        len = sizeof out; node_tick(&n, 0, 42, 0, out, &len);
        len = sizeof out; node_tick(&n, 0, 0, 0, out, &len);
    }
    assert(n.ring.count == RING_CAP && n.dropped == 2);
    puts("传感器节点测试通过：CRC、环形缓冲、状态转换、离线缓存与丢弃计数");
    return 0;
}
