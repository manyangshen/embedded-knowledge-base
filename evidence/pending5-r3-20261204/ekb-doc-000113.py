"""Replay the serial display example over a Linux pseudo-terminal."""

import os
import pty
import select
import termios
import time
import tty


def read_bytes(fd, count):
    result = bytearray()
    deadline = time.monotonic() + 2
    while len(result) < count:
        remaining = max(0, deadline - time.monotonic())
        if not select.select([fd], [], [], remaining)[0]:
            raise TimeoutError(f"received only {result.hex(' ')}")
        chunk = os.read(fd, count - len(result))
        if not chunk:
            raise EOFError("pseudo-terminal closed")
        result.extend(chunk)
    return bytes(result)


def main():
    sent = bytes.fromhex("41 0D 0A")
    master, slave = pty.openpty()
    try:
        print(f"TX hex: {sent.hex(' ').upper()}")
        tty.setraw(slave)
        os.write(master, sent)
        raw = read_bytes(slave, len(sent))
        text = raw.decode("ascii").replace("\r\n", "\n")
        print(f"raw PTY RX hex: {raw.hex(' ').upper()}")
        print(f"text view with CRLF rendered as one newline: {text!r}")
        assert raw == sent and text == "A\n"

        attrs = termios.tcgetattr(slave)
        attrs[0] |= termios.ICRNL
        termios.tcsetattr(slave, termios.TCSANOW, attrs)
        os.write(master, sent)
        translated = read_bytes(slave, len(sent))
        print(f"PTY RX hex with ICRNL enabled: {translated.hex(' ').upper()}")
        assert translated == bytes.fromhex("41 0A 0A")
    finally:
        os.close(slave)
        os.close(master)


if __name__ == "__main__":
    main()
