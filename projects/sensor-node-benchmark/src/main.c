#include <stdio.h>
#include <string.h>

/* Deterministic, single-threaded model: no physical UART or I2C. */
enum { CAPACITY = 2, SAMPLE = 42 };
typedef struct { int values[CAPACITY]; unsigned head, count, dropped; } Queue;
static int push(Queue *q, int value) {
    if (q->count == CAPACITY) { ++q->dropped; return 0; }
    q->values[(q->head + q->count) % CAPACITY] = value;
    ++q->count;
    return 1;
}
static int pop(Queue *q, int *value) {
    if (!q->count) return 0;
    *value = q->values[q->head];
    q->head = (q->head + 1) % CAPACITY;
    --q->count;
    return 1;
}
/* Model sensor returns a value and its complement; mismatches are rejected. */
static int read_sensor(int corrupt, int *value) {
    unsigned byte = SAMPLE, complement = 255U - byte;
    if (corrupt) byte ^= 1U;
    if (byte + complement != 255U) return 0;
    *value = (int)byte;
    return 1;
}
/* Frame [marker, value, complement]; a dropped byte makes it incomplete. */
static int send_uart(int value, int drop, unsigned *received) {
    unsigned char frame[] = {0xa5, (unsigned char)value, (unsigned char)(255 - value)};
    unsigned char rx[3];
    unsigned n = 0;
    for (unsigned i = 0; i < sizeof frame; ++i)
        if (!(drop && i == 1)) rx[n++] = frame[i];
    *received = n;
    return n == 3 && rx[0] == 0xa5 && (unsigned)rx[1] + rx[2] == 255U;
}
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); return 1; } } while (0)
static int run(const char *mode) {
    Queue q = {0};
    int value = 0;
    unsigned received = 0;
    if (!strcmp(mode, "uart-loss")) {
        CHECK(read_sensor(0, &value) && push(&q, value) && pop(&q, &value));
        CHECK(!send_uart(value, 1, &received) && received == 2);
        printf("fault=uart-loss sent=3 received=%u frame=invalid\n", received);
        CHECK(send_uart(value, 0, &received) && received == 3);
        printf("recovery=uart-loss sent=3 received=%u frame=valid sample=%d\n", received, value);
    } else if (!strcmp(mode, "i2c-error")) {
        CHECK(!read_sensor(1, &value) && q.count == 0);
        printf("fault=i2c-error sensor=invalid enqueued=%u\n", q.count);
        CHECK(read_sensor(0, &value) && push(&q, value) && pop(&q, &value));
        CHECK(send_uart(value, 0, &received));
        printf("recovery=i2c-error sensor=valid sample=%d frame=valid\n", value);
    } else if (!strcmp(mode, "queue-full")) {
        CHECK(push(&q, 10) && push(&q, 20) && !push(&q, 30));
        CHECK(q.count == 2 && q.dropped == 1);
        printf("fault=queue-full queued=%u dropped=%u policy=drop-new\n", q.count, q.dropped);
        CHECK(pop(&q, &value) && value == 10);
        CHECK(push(&q, 40));
        CHECK(pop(&q, &value) && value == 20);
        CHECK(pop(&q, &value) && value == 40 && q.count == 0 && q.dropped == 1);
        printf("recovery=queue-full drained=10,20,40 queued=%u dropped=%u\n", q.count, q.dropped);
    } else if (!strcmp(mode, "none")) {
        CHECK(read_sensor(0, &value) && push(&q, value) && pop(&q, &value));
        CHECK(send_uart(value, 0, &received) && q.count == 0);
        printf("baseline sensor=valid sample=%d frame=valid received=%u queued=%u\n", value, received, q.count);
    } else {
        fprintf(stderr, "usage: sensor-node-benchmark {none|uart-loss|i2c-error|queue-full}\n");
        return 2;
    }
    return 0;
}
int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s {none|uart-loss|i2c-error|queue-full}\n", argv[0]); return 2; }
    return run(argv[1]);
}
