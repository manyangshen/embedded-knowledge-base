#include <stdio.h>

/* 单核、固定优先级、每单位时间重新调度；只模拟一个互斥锁。 */
static int run(int inherit) {
    int t, l_work = 2, m_work = 3, h_work = 1, owner = 1;
    int blocked = 0, h_done = -1;
    printf("继承%s\n", inherit ? "开" : "关");
    for (t = 0; t < 16 && h_done < 0; ++t) {
        int h_ready = t >= 1 && h_work > 0;
        int m_ready = t >= 1 && m_work > 0;
        int effective_l;
        if (h_ready && owner == 1 && !blocked) {
            blocked = 1;
            printf("t=%d H请求锁，持有者L，H阻塞\n", t);
        }
        effective_l = (inherit && blocked && owner == 1) ? 3 : 1;
        if (h_ready && !blocked) {
            --h_work;
            h_done = t + 1;
            printf("t=%d..%d H运行并完成\n", t, t + 1);
        } else if (m_ready && effective_l < 2) {
            --m_work;
            printf("t=%d..%d M运行，L有效优先级=%d\n", t, t + 1, effective_l);
        } else if (l_work > 0) {
            --l_work;
            printf("t=%d..%d L运行，持有锁，有效优先级=%d\n", t, t + 1, effective_l);
            if (!l_work) {
                owner = 0; blocked = 0;
                printf("t=%d L释放锁，H就绪\n", t + 1);
            }
        }
    }
    printf("H完成时刻=%d\n", h_done);
    return h_done;
}
int main(void) {
    int off = run(0), on = run(1);
    return !(off == 6 && on == 3);
}
