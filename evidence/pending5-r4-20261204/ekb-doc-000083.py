"""Compare peak-to-peak ripple with synthetic probe pickup."""
from math import isclose


def peak_to_peak_mv(samples):
    return (max(samples) - min(samples)) * 1000


if __name__ == "__main__":
    rail = [3.300, 3.310, 3.300, 3.290]
    pickup = [0.0, 0.030, 0.0, -0.030]
    with_pickup = [voltage + noise for voltage, noise in zip(rail, pickup)]
    clean_mv = peak_to_peak_mv(rail)
    noisy_mv = peak_to_peak_mv(with_pickup)
    assert isclose(clean_mv, 20)
    assert isclose(noisy_mv, 80)
    limit_mv = 50
    assert clean_mv < limit_mv < noisy_mv
    print(f"same rail: {clean_mv:.1f} mVpp without pickup, {noisy_mv:.1f} mVpp with pickup")
    print(f"example {limit_mv} mVpp budget: PASS without pickup, FAIL with pickup")
