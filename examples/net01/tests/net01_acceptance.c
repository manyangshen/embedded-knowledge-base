#include "node.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>

static int failures;

/* Independent bitwise CRC-16/CCITT-FALSE; do not call production crc16. */
static uint16_t reference_crc(const uint8_t *data, size_t size)
{
    uint16_t crc = 0xffff;
    for (size_t i = 0; i < size; ++i) {
        crc ^= (uint16_t)data[i] << 8;
        for (int bit = 0; bit < 8; ++bit) {
            unsigned shifted = (unsigned)crc << 1;
            crc = (uint16_t)((crc & 0x8000u) ? shifted ^ 0x1021u : shifted);
        }
    }
    return crc;
}

static void check(int condition, const char *message)
{
    if (!condition) {
        printf("FAIL: %s\n", message);
        ++failures;
    }
}

static size_t tick(Node *node, int timer, uint16_t sample, int ready,
                   uint8_t out[6])
{
    size_t length = 6;
    memset(out, 0, 6);
    node_tick(node, timer, sample, ready, out, &length);
    return length;
}

static int valid_frame(const uint8_t *frame, size_t length, uint16_t value)
{
    if (length != 6) return 0;
    return frame[0] == 0xa5 && frame[1] == 2 &&
           frame[2] == (uint8_t)(value >> 8) && frame[3] == (uint8_t)value &&
           (((unsigned)frame[4] << 8) | frame[5]) == reference_crc(frame, 4);
}

static void cache_sample(Node *node, uint16_t value)
{
    uint8_t out[6];
    check(tick(node, 1, 0, 0, out) == 0, "offline timer produced a frame");
    check(tick(node, 0, value, 0, out) == 0, "offline sample produced a frame");
    check(tick(node, 0, 0, 0, out) == 0, "offline report produced a frame");
}

static void recovery(const char *name, const uint16_t values[4])
{
    Node node = {0};
    uint8_t out[6];
    unsigned frames = 0, valid = 0;
    for (size_t i = 0; i < 4; ++i) cache_sample(&node, values[i]);
    check(node.ring.count == 4, "four offline samples were not retained");
    check(node.dropped == 0, "offline sample was dropped");
    for (size_t i = 0; i < 4; ++i) {
        size_t length = tick(&node, 0, 0, 1, out);
        if (length) ++frames;
        if (valid_frame(out, length, values[i])) ++valid;
        printf("%s opportunity %zu: len=%zu", name, i + 1, length);
        for (size_t j = 0; j < length && j < sizeof out; ++j) printf(" %02x", out[j]);
        printf(" queue=%zu dropped=%u\n", node.ring.count, node.dropped);
    }
    printf("%s after four: frames=%u/4 valid_ordered=%u/4 queue=%zu dropped=%u\n",
           name, frames, valid, node.ring.count, node.dropped);
    check(frames == 4, "four opportunities must produce four frames");
    check(valid == 4, "frames must be valid and in FIFO order");
    check(node.ring.count == 0, "queue must be empty after four opportunities");
    check(node.dropped == 0, "drop counter must stay zero");
    size_t length = tick(&node, 0, 0, 1, out);
    printf("%s fifth: len=%zu queue=%zu dropped=%u\n", name, length,
           node.ring.count, node.dropped);
    check(length == 0, "fifth opportunity must not duplicate a frame");
    check(node.ring.count == 0 && node.dropped == 0,
          "fifth opportunity changed empty queue or drop counter");
}

/* Sampling wins simultaneous readiness; the next report sends the oldest. */
static void simultaneous(void)
{
    Node node = {0};
    uint8_t out[6];
    cache_sample(&node, 0x1234);
    size_t length = tick(&node, 1, 0, 1, out);
    check(length == 0 && node.state == NODE_SAMPLE && node.ring.count == 1,
          "simultaneous timer/readiness must start sampling without a send");
    length = tick(&node, 0, 0xabcd, 1, out);
    check(length == 0 && node.ring.count == 2 && node.dropped == 0,
          "simultaneous sample/readiness must enqueue the sample before reporting");
    length = tick(&node, 0, 0, 1, out);
    check(valid_frame(out, length, 0x1234), "first simultaneous-case frame must be oldest");
    length = tick(&node, 0, 0, 1, out);
    check(valid_frame(out, length, 0xabcd), "second simultaneous-case frame must be new sample");
    check(node.ring.count == 0 && node.dropped == 0,
          "simultaneous case must drain without a drop");
    length = tick(&node, 0, 0, 1, out);
    check(length == 0, "simultaneous case must not duplicate a frame");
    printf("simultaneous final: len=%zu queue=%zu dropped=%u\n", length,
           node.ring.count, node.dropped);
}

static void short_buffer(void)
{
    Node node = {0};
    uint8_t out[6] = {0};
    cache_sample(&node, 0x4567);
    size_t length = 5;
    node_tick(&node, 0, 0, 1, out, &length);
    check(length == 0 && node.ring.count == 1 && node.dropped == 0,
          "short output buffer must preserve queued sample");
    length = tick(&node, 0, 0, 1, out);
    check(valid_frame(out, length, 0x4567) && node.ring.count == 0,
          "sample retained after short buffer must send on next opportunity");
    printf("short-buffer retry: len=%zu queue=%zu dropped=%u\n", length,
           node.ring.count, node.dropped);
}

int main(void)
{
    static const uint16_t requested[] = {101, 202, 303, 404};
    static const uint16_t alternate[] = {0xffff, 0, 0x1234, 0xa502};
    check(reference_crc((const uint8_t *)"123456789", 9) == 0x29b1,
          "reference CRC check vector");
    recovery("requested", requested);
    recovery("alternate", alternate);
    simultaneous();
    short_buffer();
    printf("NET-01 acceptance: %s (%d failures)\n", failures ? "FAIL" : "PASS", failures);
    return failures ? 1 : 0;
}
