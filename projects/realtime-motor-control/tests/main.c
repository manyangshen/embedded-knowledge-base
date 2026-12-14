#include "control.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

/* samples[0] is the initial state; samples[i] is measured at i * dt. */
static double settling_time(const double *samples, int count, double dt, double target) {
    const double band = 0.02 * fabs(target);
    int last_outside = -1;
    for (int i = 0; i < count; ++i)
        if (fabs(samples[i] - target) > band) last_outside = i;
    return last_outside == count - 1 ? -1 : (last_outside + 1) * dt;
}

static void test_settling_time(void) {
    const double first_step[] = {0.0, 1.0};
    const double reexit[] = {0.0, 1.0, 0.8, 1.0};
    const double never_settled[] = {0.0, 1.0, 0.8};
    const double already_settled[] = {1.0, 1.0};
    assert(settling_time(first_step, 2, 0.25, 1) == 0.25);
    assert(settling_time(reexit, 4, 0.25, 1) == 0.75);
    assert(settling_time(never_settled, 3, 0.25, 1) == -1);
    assert(settling_time(already_settled, 2, 0.25, 1) == 0);
}

static void test_integrator(void) {
    PID upper = {.ki = 1, .dt = 0.125, .integral = 1.5, .min = 0, .max = 1};
    PID lower = {.ki = 1, .dt = 0.125, .integral = -0.5, .min = 0, .max = 1};
    PID reverse = {.ki = -1, .dt = 0.125, .integral = -1.5, .min = 0, .max = 1};
    PID disabled = {.kp = 0.25, .dt = 0.125, .min = 0, .max = 1};
    assert(pid_step(&upper, 0, 1) == 1 && upper.integral == 1.375);
    assert(pid_step(&lower, 1, 0) == 0 && lower.integral == -0.375);
    assert(pid_step(&reverse, 0, 1) == 1 && reverse.integral == -1.5);
    assert(pid_step(&reverse, 1, 0) == 1 && reverse.integral == -1.375);
    assert(pid_step(&disabled, 1, 0) == 0.25 && disabled.integral == 0);
}

int main(void) {
    test_settling_time();
    test_integrator();
    const double dt = 0.001, target = 0.8;
    PID p = {2.0, 8.0, 0.0, dt, 0, 0, 0, 1};
    enum { STEPS = 5000 };
    double samples[STEPS + 1] = {0};
    double speed = 0, peak = 0;
    for (int i = 0; i < STEPS; ++i) {
        double drive = pid_step(&p, target, speed);
        assert(isfinite(drive) && drive >= 0 && drive <= 1);
        speed = plant_step(speed, drive, dt);
        if (speed > peak) peak = speed;
        samples[i + 1] = speed;
    }
    double final_error = fabs(target - speed);
    double settling = settling_time(samples, STEPS + 1, dt, target);
    double overshoot = fmax(0, (peak - target) / target * 100);
    printf("阶跃目标: %.3f，最终速度: %.6f，稳态误差: %.6f\n", target, speed, final_error);
    printf("超调: %.3f%%，2%% 调节时间: %.3f s（5 s 观测窗）\n", overshoot, settling);
    assert(final_error < 0.001 && overshoot < 5.0 && settling >= 0 && settling < 2.0);
    PID saturated = {1, 5, 0, dt, 0, 0, 0, 1};
    for (int i = 0; i < 1000; ++i) assert(pid_step(&saturated, 10, 0) == 1);
    assert(saturated.integral == 0);
    assert(pid_step(&saturated, 0, 0.5) == 0);
    puts("电机控制测试通过：阶跃指标、采样时间轴、输出限幅与积分防饱和");
    return 0;
}
