#include "control.h"
static double clamp(double v, double lo, double hi) { return v < lo ? lo : v > hi ? hi : v; }
double pid_step(PID *p, double target, double measured) {
    double error = target - measured;
    double derivative = (error - p->previous_error) / p->dt;
    const double delta = error * p->dt;
    const double delta_output = p->ki * delta;
    const double candidate = p->integral + delta;
    const double raw = p->kp * error + p->ki * candidate + p->kd * derivative;
    /* 判断积分对输出的方向；Ki 为零时不累积隐藏状态。 */
    if (p->ki != 0 && ((raw <= p->max && raw >= p->min) ||
        (raw > p->max && delta_output < 0) || (raw < p->min && delta_output > 0)))
        p->integral = candidate;
    p->previous_error = error;
    return clamp(p->kp * error + p->ki * p->integral + p->kd * derivative, p->min, p->max);
}
/* 一阶离散模型：稳态增益 1，时间常数 0.2 s。 */
double plant_step(double speed, double drive, double dt) { return speed + dt * (drive - speed) / 0.2; }
