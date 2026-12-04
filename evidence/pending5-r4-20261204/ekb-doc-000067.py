"""Simulate sample-and-hold settling after a channel change."""
from math import exp


def sample(input_v, previous_v, acquisition_us, time_constant_us):
    return input_v + (previous_v - input_v) * exp(-acquisition_us / time_constant_us)


if __name__ == "__main__":
    short = sample(1.0, 3.0, 1, 2)
    long = sample(1.0, 3.0, 20, 2)
    stable = sample(1.0, 1.0, 1, 2)
    assert short - 1.0 > 1.0
    assert 0 < long - 1.0 < 0.001
    assert stable == 1.0
    print(f"1 us acquisition: {short:.6f} V")
    print(f"20 us acquisition: {long:.6f} V")
    print(f"same-channel control: {stable:.6f} V")
