#include "node.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static size_t tick(Node *n, int timer, uint16_t sample, int ready, uint8_t out[6]) {
    size_t len = 6;
    node_tick(n, timer, sample, ready, out, &len);
    return len;
}
static void emit(const uint8_t *out, size_t len) {
    for (size_t i = 0; i < len; ++i) printf("%02x", out[i]);
    putchar('\n');
}
int main(int argc, char **argv) {
    static const uint16_t samples[2][4] = {{101,202,303,404},{65535,0,0x1234,0xa502}};
    if (argc != 3) return 2;
    int group = atoi(argv[1]), online = atoi(argv[2]);
    if (group < 0 || group > 1 || (online != 0 && online != 1)) return 2;
    Node n = {0}; uint8_t out[6]; size_t len;
    for (int i = 0; i < 4; ++i) {
        assert(tick(&n, 1, 0, online, out) == 0);
        assert(tick(&n, 0, samples[group][i], online, out) == 0);
        len = tick(&n, 0, 0, online, out);
        if (online) { assert(len == 6); emit(out, len); }
        else assert(len == 0);
    }
    if (!online) {
        assert(n.ring.count == 4 && n.dropped == 0);
        fprintf(stderr, "offline queue=4 dropped=0 frames=0\n");
        for (int i = 0; i < 4; ++i) {
            len = tick(&n, 0, 0, 1, out);
            assert(len == 6); emit(out, len);
        }
        assert(tick(&n, 0, 0, 1, out) == 0);
    }
    assert(n.ring.count == 0 && n.dropped == 0);
    fprintf(stderr, "final queue=0 dropped=0\n");
    return 0;
}
