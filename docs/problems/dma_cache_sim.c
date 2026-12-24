#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* 逻辑上的写回缓存行，两个字段代表同一行中互不重叠的两个对象。 */
typedef struct { int seq, counter; } Values;
typedef struct { Values ram, cache; int valid, dirty; } Line;

static Values cpu_read(Line *l) {
    if (!l->valid) { l->cache = l->ram; l->valid = 1; }
    return l->cache;
}
static void cpu_write(Line *l, Values value) {
    l->cache = value;
    l->valid = l->dirty = 1;
}
static void clean(Line *l) {
    if (l->valid && l->dirty) { l->ram = l->cache; l->dirty = 0; }
}
static void invalidate(Line *l) {
    if (l->dirty) { fprintf(stderr, "拒绝丢弃脏行\n"); exit(2); }
    l->valid = 0;
}

static int directions(void) {
    Line rx = { .ram = {1, 0} }, tx = { .ram = {10, 0} };
    (void)cpu_read(&rx);
    rx.ram.seq = 2;
    int old_rx = cpu_read(&rx).seq;
    invalidate(&rx);
    int new_rx = cpu_read(&rx).seq;
    cpu_write(&tx, (Values){11, 0});
    int old_tx = tx.ram.seq;
    clean(&tx);
    int new_tx = tx.ram.seq;
    printf("DMA写入2: invalidate前CPU=%d, invalidate后CPU=%d\n", old_rx, new_rx);
    printf("CPU写入11: clean前DMA=%d, clean后DMA=%d\n", old_tx, new_tx);
    return !(old_rx == 1 && new_rx == 2 && old_tx == 10 && new_tx == 11);
}

enum Layout { DISCARD_DIRTY, WRITE_BACK, ISOLATED };

static int sharing(enum Layout mode) {
    Line rx = { .ram = {1, 0} }, other = {0};
    Line *stats = mode == ISOLATED ? &other : &rx;
    invalidate(&rx);                     /* 交出干净接收行 */
    Values v = cpu_read(stats);          /* CPU 更新计数器，若同一行也读回旧序号 */
    ++v.counter;
    cpu_write(stats, v);
    rx.ram.seq = 2;                      /* DMA 只改序号，随后完成 */

    if (mode == DISCARD_DIRTY) {
        /* 故意注入错误：模拟无条件丢弃脏行，正常的 invalidate 会拒绝。 */
        rx.valid = rx.dirty = 0;
    } else {
        clean(stats);                    /* 同行时，旧序号随计数器一起写回 */
        invalidate(&rx);
    }
    int seq = cpu_read(&rx).seq;
    int count = cpu_read(stats).counter;
    const char *labels[] = {"discard", "writeback", "isolated"};
    printf("%s: seq=%d counter=%d\n", labels[mode], seq, count);
    return seq != (mode == WRITE_BACK ? 1 : 2) || count != (mode == DISCARD_DIRTY ? 0 : 1);
}

int main(int argc, char **argv) {
    if (argc == 1) return directions();
    if (argc == 2 && !strcmp(argv[1], "--sharing")) {
        int failed = sharing(DISCARD_DIRTY);
        failed |= sharing(WRITE_BACK);
        failed |= sharing(ISOLATED);
        return failed;
    }
    fprintf(stderr, "usage: %s [--sharing]\n", argv[0]);
    return 2;
}
