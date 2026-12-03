#!/usr/bin/env python3
"""Test one overlapping trace's effect on fill in a disposable PCB copy."""

import json
import math
import sys

from reference_gaps import midpoint, mm, uuid
import pcbnew as pcb


BLOCKER = "6a05ab47-c93c-4e4b-9449-6e6590788736"
TARGET = "40006c60-ca43-4549-8f3f-74b2177af14e"


def segment(board, identity):
    track, = (track for track in board.GetTracks() if uuid(track) == identity)
    return track


def coverage(board):
    target = segment(board, TARGET)
    assert target.GetLayer() == pcb.B_Cu and target.GetNetname() == "/PCIE0_RX1_P"
    zone, = (zone for zone in board.Zones() if zone.IsOnLayer(pcb.In6_Cu) and zone.GetNetname() == "/GND")
    start, end = target.GetStart(), target.GetEnd()
    count = math.ceil(pcb.ToMM(target.GetLength()) / 0.1)
    points = [midpoint(start, end, index, count) for index in range(count)]
    return {
        "segment_uuid": TARGET,
        "net": target.GetNetname(),
        "signal_layer": "B.Cu",
        "ground_zone_uuid": uuid(zone),
        "ground_layer": "In6.Cu",
        "start_mm": mm(start),
        "end_mm": mm(end),
        "samples": count,
        "uncovered_mm": [mm(point) for point in points if not zone.HitTestFilledArea(pcb.In6_Cu, point)],
    }


def main():
    command, path, *rest = sys.argv[1:]
    original = pcb.LoadBoard(path)
    blocker = segment(original, BLOCKER)
    assert blocker.GetLayer() == pcb.In6_Cu and blocker.GetNetname() == "/PCIE0_RX3_N"
    if command == "remove":
        original.Remove(blocker)
        pcb.SaveBoard(path, original)
        return

    assert command == "compare" and len(rest) == 1
    control = pcb.LoadBoard(rest[0])
    assert {uuid(track) for track in control.GetTracks()} == {uuid(track) for track in original.GetTracks()} - {BLOCKER}
    before, after = coverage(original), coverage(control)
    before_misses = before.pop("uncovered_mm")
    after_misses = after.pop("uncovered_mm")
    assert before == after and before["samples"] == len(before_misses) == 17 and len(after_misses) == 7
    print(json.dumps({
        "target": before,
        "removed_from_diagnostic_copy": {
            "uuid": BLOCKER,
            "net": blocker.GetNetname(),
            "layer": "In6.Cu",
            "start_mm": mm(blocker.GetStart()),
            "end_mm": mm(blocker.GetEnd()),
            "width_mm": pcb.ToMM(blocker.GetWidth()),
        },
        "before_uncovered_mm": before_misses,
        "after_uncovered_mm": after_misses,
        "before_covered": 0,
        "after_covered": 10,
    }, indent=2))


if __name__ == "__main__":
    main()
