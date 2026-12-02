#include "control.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
int main(void) {
    const double dt = 0.001, target = 0.8;
    PID p = {2.0, 8.0, 0.0, dt, 0, 0, 0, 1};
    double speed = 0, peak = 0, final_error, settling = -1;
    int last_outside = -1;
    for (int i = 0; i < 5000; ++i) {
        double drive = pid_step(&p, target, speed);
        assert(isfinite(drive) && drive >= 0 && drive <= 1);
        speed = plant_step(speed, drive, dt);
        if (speed > peak) peak = speed;
        if (fabs(speed - target) > 0.02 * target) last_outside = i;
    }
    final_error = fabs(target - speed);
    if (last_outside < 4999) settling = (last_outside + 1) * dt;
    double overshoot = fmax(0, (peak - target) / target * 100);
    printf("阶跃目标: %.3f，最终速度: %.6f，稳态误差: %.6f\n", target, speed, final_error);
    printf("超调: %.3f%%，2%% 调节时间: %.3f s（5 s 观测窗）\n", overshoot, settling);
    assert(final_error < 0.001 && overshoot < 5.0 && settling >= 0 && settling < 2.0);
    PID saturated = {1, 5, 0, dt, 0, 0, 0, 1};
    for (int i = 0; i < 1000; ++i) assert(pid_step(&saturated, 10, 0) == 1);
    assert(saturated.integral == 0);
    assert(pid_step(&saturated, 0, 0.5) == 0);
    puts("电机控制测试通过：阶跃指标、输出限幅与积分防饱和");
    return 0;
}
