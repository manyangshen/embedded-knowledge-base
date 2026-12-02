#ifndef CONTROL_H
#define CONTROL_H
typedef struct { double kp, ki, kd, dt, integral, previous_error, min, max; } PID;
double pid_step(PID *p, double target, double measured);
double plant_step(double speed, double drive, double dt);
#endif
