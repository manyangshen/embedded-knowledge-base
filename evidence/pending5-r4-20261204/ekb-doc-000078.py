"""Decode an ideal UART 8N1 waveform at two receiver baud rates."""
from math import isclose


def decode(frame, tx_baud, rx_baud):
    def level_at(time_s):
        bit_index = int(time_s * tx_baud)
        return frame[bit_index] if bit_index < len(frame) else 1

    assert level_at(0.5 / rx_baud) == 0, "start bit missing at sample point"
    assert level_at(9.5 / rx_baud) == 1, "stop bit low"
    return sum(level_at((bit + 1.5) / rx_baud) << bit for bit in range(8))


if __name__ == "__main__":
    byte = 0x55
    frame = [0] + [(byte >> bit) & 1 for bit in range(8)] + [1]
    bit_width_us = 1_000_000 / 115200
    assert isclose(bit_width_us, 8.680556, abs_tol=0.000001)
    matched = decode(frame, 115200, 115200)
    mismatched = decode(frame, 115200, 9600)
    assert matched == byte
    assert mismatched == 0xFF
    print(f"115200 baud: {bit_width_us:.6f} us/bit, decoded 0x{matched:02X}")
    print(f"9600 baud: decoded 0x{mismatched:02X} from the same frame")
