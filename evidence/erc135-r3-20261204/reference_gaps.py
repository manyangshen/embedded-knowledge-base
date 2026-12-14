#!/usr/bin/env python3
"""Locate failures of product reference_screen.py with the same midpoint rule."""

import argparse
import collections
import csv
import itertools
import json
import math
from pathlib import Path

import pcbnew as pcb


LAYERS = (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.In5_Cu, pcb.In6_Cu, pcb.B_Cu)
NO_ZONE = "no_adjacent_filled_zone"
OUTSIDE = "outside_adjacent_zone_outline"
NO_COPPER = "inside_outline_without_filled_ground"


def uuid(item):
    return item.m_Uuid.AsString()


def mm(point):
    return [pcb.ToMM(point.x), pcb.ToMM(point.y)]


def midpoint(start, end, index, count):
    fraction = (index + 0.5) / count
    return pcb.VECTOR2I(
        round(start.x + (end.x - start.x) * fraction),
        round(start.y + (end.y - start.y) * fraction),
    )


def miss_reason(point, adjacent_zones):
    if not adjacent_zones:
        return NO_ZONE
    if any(zone.Outline().Contains(point) for _, zone in adjacent_zones):
        return NO_COPPER
    return OUTSIDE


def locations(board, original):
    zones = {
        layer: [zone for zone in board.Zones() if zone.GetNetname() == "/GND" and zone.IsOnLayer(layer)]
        for layer in LAYERS
    }
    layer_counts = collections.defaultdict(lambda: {"samples": 0, "covered": 0})
    reasons = collections.Counter()
    net_counts = collections.defaultdict(collections.Counter)
    segments = []
    gaps = []
    skipped_arcs = 0
    for track in board.GetTracks():
        net = track.GetNetname()
        if isinstance(track, pcb.PCB_VIA) or not net.startswith(("/PCIE0_", "/C_PCIE0_")):
            continue
        if isinstance(track, pcb.PCB_ARC):
            skipped_arcs += 1
            continue
        index = LAYERS.index(track.GetLayer())
        neighbors = LAYERS[max(0, index - 1):index] + LAYERS[index + 1:index + 2]
        layer = board.GetLayerName(track.GetLayer())
        adjacent_zones = [(neighbor, zone) for neighbor in neighbors for zone in zones[neighbor] if zone.IsFilled()]
        start, end = track.GetStart(), track.GetEnd()
        samples = max(1, math.ceil(pcb.ToMM(track.GetLength()) / 0.1))
        points = [midpoint(start, end, i, samples) for i in range(samples)]
        misses = [
            None if any(zone.HitTestFilledArea(neighbor, point) for neighbor, zone in adjacent_zones)
            else miss_reason(point, adjacent_zones)
            for point in points
        ]
        misses_by_reason = collections.Counter(reason for reason in misses if reason)
        covered = samples - misses_by_reason.total()
        layer_counts[layer]["samples"] += samples
        layer_counts[layer]["covered"] += covered
        reasons.update(misses_by_reason)
        net_counts[net].update({"segments": 1, "samples": samples, "covered": covered, **misses_by_reason})
        segments.append({
            "uuid": uuid(track),
            "net": net,
            "layer": layer,
            "neighbors": [board.GetLayerName(neighbor) for neighbor in neighbors],
            "filled_zone_layers": list(dict.fromkeys(board.GetLayerName(neighbor) for neighbor, _ in adjacent_zones)),
            "start_mm": mm(start),
            "end_mm": mm(end),
            "samples": samples,
            "covered": covered,
            **misses_by_reason,
        })
        for reason, indices in itertools.groupby(range(samples), key=misses.__getitem__):
            if reason is None:
                continue
            run = list(indices)
            first, last = run[0], run[-1]
            gaps.append([
                uuid(track), net, layer, "/".join(board.GetLayerName(neighbor) for neighbor in neighbors),
                *mm(start), *mm(end), reason, first, last, len(run), *mm(points[first]), *mm(points[last]),
            ])

    assert dict(layer_counts) == original["layers"]
    assert len(segments) == original["track_segments"]
    assert skipped_arcs == original["arcs_skipped"]
    assert reasons.total() == sum(count["samples"] - count["covered"] for count in layer_counts.values())
    assert sum(gap[11] for gap in gaps) == reasons.total()
    return {
        "rule": "Product 1788fa5:evidence/step3-baseline-adoption-20261203/reference_screen.py:5-18",
        "official_result": original["result"],
        "layers": dict(layer_counts),
        "ground_zones": {
            board.GetLayerName(layer): [
                {
                    "uuid": uuid(zone),
                    "filled": zone.IsFilled(),
                    "outline_vertices_mm": [
                        mm(zone.Outline().COutline(0).CPoint(i))
                        for i in range(zone.Outline().COutline(0).PointCount())
                    ],
                }
                for zone in zones[layer]
            ]
            for layer in LAYERS
        },
        "misses_by_reason": dict(reasons),
        "segments_with_misses": sum(segment["samples"] > segment["covered"] for segment in segments),
        "net_summary": {net: dict(count) for net, count in sorted(net_counts.items())},
        "segments": sorted(segments, key=lambda segment: (segment["net"], segment["layer"], segment["uuid"])),
    }, sorted(gaps, key=lambda gap: (gap[1], gap[2], gap[0], gap[9]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path, help="board saved after KiCad DRC refill")
    parser.add_argument("official_screen", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    board = pcb.LoadBoard(str(args.board))
    summary, gaps = locations(board, json.loads(args.official_screen.read_text()))
    (args.directory / "reference-segments.json").write_text(json.dumps(summary, indent=2) + "\n")
    with (args.directory / "reference-gaps.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "segment_uuid", "net", "signal_layer", "adjacent_layers", "start_x_mm", "start_y_mm",
            "end_x_mm", "end_y_mm", "reason", "first_sample_index", "last_sample_index",
            "missed_samples", "first_x_mm", "first_y_mm", "last_x_mm", "last_y_mm",
        ])
        writer.writerows(gaps)


if __name__ == "__main__":
    main()
