#!/usr/bin/env python3
"""Replay one read-only FC03 liquid-level example on a synthetic clock."""

import argparse
from pathlib import Path
from runpy import run_path


ROOT = Path(__file__).resolve().parents[2]
crc16 = run_path(str(ROOT / "skills/review-protocol-boundaries/protocol.py"))["crc16"]

COMM_TIMEOUT_MS = 200
MAX_SAMPLE_AGE_MS = 250
HIGH_LEVEL_CM = 80
LOW_REPLY = "01 03 02 00 2A 39 9B"
HIGH_REPLY = "01 03 02 00 55 78 7B"
BAD_CRC_REPLY = "01 03 02 00 2A 38 9B"

# Event, poll time (ms), RTU response, sample time (ms), display, retained level (cm).
CASES = (
    ("initial", 10, LOW_REPLY, 0, "NORMAL", 42),
    ("before_timeout", 209, None, None, "NORMAL", 42),
    ("at_timeout", 210, None, None, "COMM_TIMEOUT", 42),
    ("cached_after_reconnect", 250, LOW_REPLY, 0, "SAMPLE_STALE", 42),
    ("no_sample_time", 260, LOW_REPLY, None, "SAMPLE_UNKNOWN", 42),
    ("bad_crc", 459, BAD_CRC_REPLY, 455, "SAMPLE_UNKNOWN", 42),
    ("timeout_after_bad_crc", 460, None, None, "COMM_TIMEOUT", 42),
    ("fresh_same_value", 470, LOW_REPLY, 465, "NORMAL", 42),
    ("fresh_high", 480, HIGH_REPLY, 475, "HIGH_ALARM", 85),
)


def check_vectors():
    vectors = (
        ("serial_guide_crc", "02 07 41 12"),
        ("article_fc03_request", "01 03 00 00 00 01 84 0A"),
    )
    for name, raw in vectors:
        frame = bytes.fromhex(raw)
        calculated = crc16(frame[:-2]).to_bytes(2, "little")
        print(f"{name}: {raw} calculated_crc={calculated.hex(' ').upper()}")
        if calculated != frame[-2:]:
            raise SystemExit(f"CRC vector failed: {name}")


def measure_reply(raw):
    if raw is None:
        return "no_reply", None
    frame = bytes.fromhex(raw)
    if len(frame) != 7 or frame[:3] != bytes.fromhex("01 03 02"):
        return "unexpected_response", None
    if crc16(frame[:-2]) != int.from_bytes(frame[-2:], "little"):
        return "invalid_crc", None
    return "accepted", int.from_bytes(frame[3:5], "big")


def display_state(now_ms, reply_ms, sample_ms, level_cm):
    if reply_ms is None or now_ms - reply_ms >= COMM_TIMEOUT_MS:
        return "COMM_TIMEOUT"
    if sample_ms is None or sample_ms > reply_ms:
        return "SAMPLE_UNKNOWN"
    if now_ms - sample_ms >= MAX_SAMPLE_AGE_MS:
        return "SAMPLE_STALE"
    return "HIGH_ALARM" if level_cm > HIGH_LEVEL_CM else "NORMAL"


def replay(receive_time_only):
    reply_ms = sample_ms = level_cm = None
    failures = 0
    for name, now_ms, raw, input_sample_ms, expected, expected_cm in CASES:
        reply, decoded_cm = measure_reply(raw)
        if reply == "accepted":
            reply_ms = now_ms
            sample_ms = now_ms if receive_time_only else input_sample_ms
            level_cm = decoded_cm
        actual = display_state(now_ms, reply_ms, sample_ms, level_cm)
        failures += (actual, level_cm) != (expected, expected_cm)
        print(
            f"{name}: now_ms={now_ms} frame={raw!r} input_sample_ms={input_sample_ms} "
            f"reply={reply} last_reply_ms={reply_ms} used_sample_ms={sample_ms} "
            f"last_level_cm={level_cm} expected_level_cm={expected_cm} "
            f"expected={expected} actual={actual}"
        )
    print(f"{len(CASES) - failures}/{len(CASES)} display checks passed")
    return int(failures != 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receive-time-only", action="store_true",
                        help="reproduce the ambiguous receive-time interpretation")
    args = parser.parse_args()
    print(f"host model: comm_timeout_ms={COMM_TIMEOUT_MS} "
          f"max_sample_age_ms={MAX_SAMPLE_AGE_MS} high_level_cm={HIGH_LEVEL_CM} "
          f"receive_time_only={args.receive_time_only}")
    check_vectors()
    return replay(args.receive_time_only)


if __name__ == "__main__":
    raise SystemExit(main())
