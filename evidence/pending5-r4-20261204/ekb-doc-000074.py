"""Simulate active-high edge-aligned PWM timer ticks."""


def output_levels(auto_reload, compare, *, main_output_enabled=True):
    return [
        int(main_output_enabled and counter < compare)
        for counter in range(auto_reload + 1)
    ]


if __name__ == "__main__":
    timer_hz, prescaler, auto_reload = 1_000_000, 9, 99
    frequency = timer_hz / ((prescaler + 1) * (auto_reload + 1))
    normal = output_levels(auto_reload, 25)
    disabled = output_levels(auto_reload, 25, main_output_enabled=False)
    assert frequency == 1000
    assert normal == [1] * 25 + [0] * 75
    assert disabled == output_levels(auto_reload, 0) == [0] * 100
    print(f"frequency: {frequency:g} Hz")
    print(f"enabled: {sum(normal)}/{len(normal)} high ticks")
    print(f"main output disabled: {sum(disabled)} high ticks")
