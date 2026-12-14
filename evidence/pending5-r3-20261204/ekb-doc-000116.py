"""Replay two ideal digital pulses at two sampling intervals."""


def sample_edges(step_us):
    # Two 2 us high intervals give the paper example's rising edges.
    high_intervals = ((10, 12), (18, 20))
    samples = [
        (time_us, int(any(start <= time_us < end for start, end in high_intervals)))
        for time_us in range(0, 25, step_us)
    ]
    rising = [
        time_us for (_, previous), (time_us, current) in zip(samples, samples[1:])
        if previous == 0 and current == 1
    ]
    print(f"interval={step_us} us (time_us, level): {samples}")
    print(f"rising edges (us): {rising}")
    return rising


def main():
    edges = sample_edges(1)
    assert edges == [10, 18]
    period = edges[1] - edges[0]
    frequency = 1_000_000 / period
    print(f"period={period} us frequency={frequency:g} Hz")
    assert frequency == 125_000

    coarse_edges = sample_edges(4)
    assert coarse_edges == []
    print("period unavailable at 4 us sampling with this sampling phase")


if __name__ == "__main__":
    main()
