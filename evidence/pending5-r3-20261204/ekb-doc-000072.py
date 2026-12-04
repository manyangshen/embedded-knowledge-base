"""Replay ideal I2C address-phase samples using the paper example's ACK criterion."""


def report(label, start_pair, clock_high_sda):
    # Input starts with two samples at SCL high, followed by one per clock high.
    if start_pair != (1, 0) or len(clock_high_sda) != 9:
        print(f"{label}: START samples={start_pair}, SDA samples={clock_high_sda!r}, incomplete")
        return None
    address_byte = int(clock_high_sda[:8], 2)
    ack = clock_high_sda[8] == "0"
    print(
        f"{label}: START samples={start_pair}, SDA samples={clock_high_sda!r}, "
        f"address_byte=0x{address_byte:02X}, address_7bit=0x{address_byte >> 1:02X}, "
        f"R/W={address_byte & 1}, ninth_SDA={clock_high_sda[8]}, "
        f"{'ACK' if ack else 'NACK'}"
    )
    return address_byte >> 1, address_byte & 1, ack


def main():
    start_pair = (1, 0)
    missing_ack = report("paper case", start_pair, "101000001")
    present_ack = report("ACK control", start_pair, "101000000")
    incomplete = report("truncated capture", start_pair, "10100000")
    assert missing_ack == (0x50, 0, False)
    assert present_ack == (0x50, 0, True)
    assert incomplete is None


if __name__ == "__main__":
    main()
