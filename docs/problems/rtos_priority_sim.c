#include <stdio.h>
#include <string.h>

/* 单核、固定优先级、一个互斥锁。唤醒事件在 t=1 到达，ISR 交接本身不耗时。 */
enum { EVENT = 1 };
typedef struct { int ready, acquired, done; } Trace;

static Trace run(int inherit, int irq_busy) {
    int l_work = 2, m_work = 3, owner = 1, blocked = 0;
    Trace trace = { -1, -1, -1 };
    printf("继承%s\n", inherit ? "开" : "关");
    for (int t = 0; t < 16 && trace.done < 0; ++t) {
        if (t >= EVENT && t < EVENT + irq_busy) {
            printf("t=%d..%d 更高优先级中断运行，唤醒中断等待\n", t, t + 1);
            continue;
        }
        if (t >= EVENT && trace.ready < 0) {
            trace.ready = t;
            if (owner) {
                blocked = 1;
                printf("t=%d H请求锁，持有者L，H阻塞\n", t);
            }
        }
        int effective_l = (inherit && blocked && owner) ? 3 : 1;
        if (trace.ready >= 0 && !blocked) {
            trace.acquired = t;
            trace.done = t + 1;
            printf("t=%d..%d H运行并完成\n", t, t + 1);
        } else if (t >= EVENT && m_work > 0 && effective_l < 2) {
            --m_work;
            printf("t=%d..%d M运行，L有效优先级=%d\n", t, t + 1, effective_l);
        } else if (l_work > 0) {
            --l_work;
            printf("t=%d..%d L运行，持有锁，有效优先级=%d\n", t, t + 1, effective_l);
            if (!l_work) {
                owner = 0;
                blocked = 0;
                printf("t=%d L释放锁，H就绪\n", t + 1);
            }
        }
    }
    printf("H完成时刻=%d\n", trace.done);
    return trace;
}

int main(int argc, char **argv) {
    int compare = argc == 2 && !strcmp(argv[1], "--compare");
    if (argc != 1 && !compare) {
        fprintf(stderr, "usage: %s [--compare]\n", argv[0]);
        return 2;
    }
    for (int busy = 0; busy <= (compare ? 3 : 0); busy += 3) {
        for (int inherit = 0; inherit <= 1; ++inherit) {
            Trace t = run(inherit, busy);
            if (compare) {
                printf("busy=%d inherit=%d ready=%d acquired=%d done=%d release_delay=%d lock_wait=%d\n",
                       busy, inherit, t.ready, t.acquired, t.done,
                       t.ready - EVENT, t.acquired - t.ready);
            }
            if (t.ready != EVENT + busy || t.acquired != (inherit ? 2 : 5) + busy ||
                t.done != t.acquired + 1) return 1;
        }
    }
    return 0;
}
