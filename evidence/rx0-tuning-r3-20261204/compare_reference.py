#!/usr/bin/env python3
"""Compare reference-screen coverage at individual samples on refilled boards."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

import pcbnew as pcb

from tune_rx0 import TARGET, TUNING_INTERVALS, replacement_segments


LAYERS = (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.In5_Cu, pcb.In6_Cu, pcb.B_Cu)


def point_tuple(point):
    return point.x, point.y


def sample_track(track, adjacent_zones):
    start, end = track.GetStart(), track.GetEnd()
    count = max(1, math.ceil(pcb.ToMM(track.GetLength()) / 0.1))
    points = []
    hits = []
    for index in range(count):
        fraction = (index + 0.5) / count
        point = pcb.VECTOR2I(
            round(start.x + (end.x - start.x) * fraction),
            round(start.y + (end.y - start.y) * fraction),
        )
        points.append(point_tuple(point))
        hits.append(any(zone.HitTestFilledArea(layer, point) for layer, zone in adjacent_zones))
    return points, hits


def screen(board_path, official_path):
    board = pcb.LoadBoard(str(board_path))
    zones = {
        layer: [(layer, zone) for zone in board.Zones()
                if zone.GetNetname() == "/GND" and zone.IsOnLayer(layer) and zone.IsFilled()]
        for layer in LAYERS
    }
    layers = defaultdict(lambda: {"samples": 0, "covered": 0})
    tracks = {}
    skipped_arcs = 0
    for track in board.GetTracks():
        net = track.GetNetname()
        if isinstance(track, pcb.PCB_VIA) or not net.startswith(("/PCIE0_", "/C_PCIE0_")):
            continue
        if isinstance(track, pcb.PCB_ARC):
            skipped_arcs += 1
            continue
        layer = track.GetLayer()
        index = LAYERS.index(layer)
        adjacent = LAYERS[max(0, index - 1):index] + LAYERS[index + 1:index + 2]
        points, hits = sample_track(track, [entry for neighbor in adjacent for entry in zones[neighbor]])
        name = board.GetLayerName(layer)
        layers[name]["samples"] += len(points)
        layers[name]["covered"] += sum(hits)
        uid = track.m_Uuid.AsString()
        tracks[uid] = {
            "geometry": (net, name, point_tuple(track.GetStart()), point_tuple(track.GetEnd()), track.GetWidth()),
            "points": points,
            "hits": hits,
        }
    official = json.loads(official_path.read_text())
    if (dict(layers) != official["layers"] or len(tracks) != official["track_segments"]
            or skipped_arcs != official["arcs_skipped"] or skipped_arcs):
        raise ValueError(f"Sample totals differ from the official straight-segment screen: {board_path}")
    return tracks, official


def totals(hits):
    return {"samples": len(hits), "covered": sum(hits), "missing": len(hits) - sum(hits)}


def retained_portion(old_points, old_hits, new_track):
    new_points, new_hits = new_track["points"], new_track["hits"]
    max_displacement_nm = None
    if len(old_points) == len(new_points):
        max_displacement_nm = max(math.dist(a, b) for a, b in zip(old_points, new_points))
    return {
        "before": totals(old_hits),
        "after": totals(new_hits),
        "max_sample_coordinate_displacement_nm": max_displacement_nm,
        "sample_hits_identical": bool(max_displacement_nm is not None and max_displacement_nm <= 1
                                      and old_hits == new_hits),
    }


def summarize_nets(tracks):
    hits_by_net = defaultdict(list)
    for track in tracks.values():
        hits_by_net[track["geometry"][0]].extend(track["hits"])
    return {net: totals(hits) for net, hits in sorted(hits_by_net.items())}


def compare(before, after, before_official, after_official):
    removed = sorted(before.keys() - after.keys())
    added = sorted(after.keys() - before.keys())
    expected = [str(uid) for uid, _, _ in replacement_segments()]
    if removed != [str(TARGET)] or added != sorted(expected):
        raise ValueError("Unexpected PCIe track IDs in the reference-screen comparison")

    old = before[str(TARGET)]
    head, tail = TUNING_INTERVALS
    leading = retained_portion(old["points"][:head], old["hits"][:head], after[expected[0]])
    trailing = retained_portion(old["points"][tail:], old["hits"][tail:], after[expected[-1]])
    original_span = totals(old["hits"][head:tail])
    detour = {uid: totals(after[uid]["hits"]) for uid in expected[1:-1]}
    unchanged = sorted(before.keys() & after.keys())
    changed_common = [uid for uid in unchanged if before[uid] != after[uid]]
    before_nets, after_nets = summarize_nets(before), summarize_nets(after)
    missing_before = sum(item["missing"] for item in before_nets.values())
    missing_after = sum(item["missing"] for item in after_nets.values())
    no_regression = (
        not changed_common
        and leading["sample_hits_identical"] and trailing["sample_hits_identical"]
        and original_span["missing"] == 0
        and all(segment["missing"] == 0 for segment in detour.values())
        and missing_before == missing_after
    )
    return {
        "match_official_sample_totals": True,
        "no_reference_screen_regression": no_regression,
        "official_result": {"before": before_official["result"], "after": after_official["result"]},
        "common_segments_compared": len(unchanged),
        "common_segments_with_changed_geometry_or_hits": changed_common,
        "leading_retained_portion": leading,
        "trailing_retained_portion": trailing,
        "original_span_before_tuning": original_span,
        "detour_segments_in_route_order": detour,
        "detour_total": totals([hit for uid in expected[1:-1] for hit in after[uid]["hits"]]),
        "whole_board": {
            "before": totals([hit for track in before.values() for hit in track["hits"]]),
            "after": totals([hit for track in after.values() for hit in track["hits"]]),
        },
        "nets": {net: {"before": before_nets[net], "after": after_nets[net]} for net in before_nets},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before_board", type=Path)
    parser.add_argument("after_board", type=Path)
    parser.add_argument("before_official_screen", type=Path)
    parser.add_argument("after_official_screen", type=Path)
    args = parser.parse_args()
    before, before_official = screen(args.before_board, args.before_official_screen)
    after, after_official = screen(args.after_board, args.after_official_screen)
    result = compare(before, after, before_official, after_official)
    print(json.dumps(result, indent=2))
    return int(not result["no_reference_screen_regression"])


if __name__ == "__main__":
    raise SystemExit(main())
