#!/usr/bin/env python3
"""Replace one verified RX0 P segment on a scratch copy of the product PCB."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from uuid import UUID, uuid5


SOURCE_SHA256 = "5925439af7175d7157183853117303d93822262ad0d08a1a7650ca57b48f99e5"
TARGET = UUID("5e84c4a9-fc29-4b40-ae57-84a27308566b")
NET = "/PCIE0_RX0_P"
LAYER = "In4.Cu"
WIDTH_MM = 0.2
NM_PER_MM = 1_000_000
START = (55_165_800, 25_167_200)
END = (73_489_700, 25_167_200)
LENGTH_TO_ADD_MM = 1.664115
PLATEAU_NM = 450_000

# Use boundaries of the original reference screen's midpoint intervals.
# The unchanged straight portions retain the original sample lattice to 1 nm.
ORIGINAL_INTERVALS = 184
TUNING_INTERVALS = (65, 119)


def replacement_points():
    x, right = [
        round(START[0] + (END[0] - START[0]) * index / ORIGINAL_INTERVALS)
        for index in TUNING_INTERVALS
    ]
    y = START[1]
    total_height = round(LENGTH_TO_ADD_MM * NM_PER_MM / (2 * (math.sqrt(2) - 1)))
    first_height = total_height // 2
    second_height = total_height - first_height
    plateau = PLATEAU_NM
    return (
        START,
        (x, y),
        (x + first_height, y + first_height),
        (x + first_height + plateau, y + first_height),
        (x + 2 * first_height + plateau, y),
        (right - 2 * second_height - plateau, y),
        (right - second_height - plateau, y - second_height),
        (right - second_height, y - second_height),
        (right, y),
        END,
    )


def replacement_segments():
    points = replacement_points()
    return [
        (uuid5(TARGET, f"rx0-round3-segment-{index}"), start, end)
        for index, (start, end) in enumerate(zip(points, points[1:]))
    ]


def coord_mm(value):
    return f"{value / NM_PER_MM:.6f}".rstrip("0").rstrip(".")


def segment_text(uid, start, end):
    start_xy = " ".join(map(coord_mm, start))
    end_xy = " ".join(map(coord_mm, end))
    return (
        f'\t(segment\n\t\t(start {start_xy})\n\t\t(end {end_xy})\n'
        f'\t\t(width {WIDTH_MM:g})\n\t\t(layer "{LAYER}")\n\t\t(net "{NET}")\n'
        f'\t\t(uuid "{uid}")\n\t)\n'
    ).encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="unrefilled PCB copied to /tmp")
    parser.add_argument("candidate", type=Path, help="new PCB file under /tmp")
    args = parser.parse_args()
    if any(not path.resolve().is_relative_to(Path("/tmp")) for path in (args.source, args.candidate)):
        parser.error("source and candidate must be scratch files under /tmp")

    try:
        source = args.source.read_bytes()
        if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
            parser.error("source PCB SHA-256 does not match the verified product snapshot")
        target = segment_text(TARGET, START, END)
        if source.count(target) != 1:
            parser.error("expected exactly one matching P-leg segment")

        segments = replacement_segments()
        replacement = b"".join(segment_text(*segment) for segment in segments)
        candidate = source.replace(target, replacement, 1)
        with args.candidate.open("xb") as output:
            output.write(candidate)
    except OSError as error:
        parser.error(str(error))

    length = math.fsum(math.dist(start, end) for _, start, end in segments)
    print(json.dumps({
        "source_sha256": SOURCE_SHA256,
        "candidate_before_refill_sha256": hashlib.sha256(candidate).hexdigest(),
        "removed_segment_uuid": str(TARGET),
        "added_segment_uuids_in_route_order": [str(uid) for uid, _, _ in segments],
        "net": NET,
        "layer": LAYER,
        "width_mm": WIDTH_MM,
        "vertices_mm": [[x / NM_PER_MM, y / NM_PER_MM] for x, y in replacement_points()],
        "replaced_length_mm": math.dist(START, END) / NM_PER_MM,
        "replacement_length_mm": length / NM_PER_MM,
        "added_length_mm": (length - math.dist(START, END)) / NM_PER_MM,
    }, indent=2))


if __name__ == "__main__":
    main()
