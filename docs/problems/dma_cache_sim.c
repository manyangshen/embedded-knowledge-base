#include <stdio.h>
#include <stdlib.h>

/* 一个写回缓存行的逻辑模型；不访问真实缓存或 DMA。 */
typedef struct { int ram, cache, valid, dirty; } Line;
static int cpu_read(Line *l) {
    if (!l->valid) { l->cache = l->ram; l->valid = 1; }
    return l->cache;
}
static void cpu_write(Line *l, int value) {
    (void)cpu_read(l); l->cache = value; l->dirty = 1;
}
static void clean(Line *l) {
    if (l->valid && l->dirty) { l->ram = l->cache; l->dirty = 0; }
}
static void invalidate(Line *l) {
    if (l->dirty) { fprintf(stderr, "拒绝丢弃脏行\n"); exit(2); }
    l->valid = 0;
}
int main(void) {
    Line rx = { .ram = 1 }, tx = { .ram = 10 };
    int old_rx, new_rx, old_tx, new_tx;
    (void)cpu_read(&rx); /* CPU 预先缓存序号 1 */
    rx.ram = 2;         /* 模拟 DMA 写入内存 */
    old_rx = cpu_read(&rx);
    invalidate(&rx);
    new_rx = cpu_read(&rx);
    cpu_write(&tx, 11);
    old_tx = tx.ram;    /* 模拟 DMA 从内存读取 */
    clean(&tx);
    new_tx = tx.ram;
    printf("DMA写入2: invalidate前CPU=%d, invalidate后CPU=%d\n", old_rx, new_rx);
    printf("CPU写入11: clean前DMA=%d, clean后DMA=%d\n", old_tx, new_tx);
    return !(old_rx == 1 && new_rx == 2 && old_tx == 10 && new_tx == 11);
}
