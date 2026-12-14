"""Screen adjacent filled /GND along PCIe trace centerlines, with drill-only exclusions."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

import pcbnew as pcb

PREFIXES = ("/PCIE0_", "/C_PCIE0_")
STEP_MM = 0.1


def xy(point):
    return point.x, point.y


def screen(path):
    board = pcb.LoadBoard(str(path))
    layer_count = board.GetCopperLayerCount()
    layers = [pcb.F_Cu, *[getattr(pcb, f"In{i}_Cu") for i in range(1, layer_count - 1)], pcb.B_Cu]
    zones = {
        layer: [zone for zone in board.Zones() if zone.GetNetname() == "/GND"
                and zone.IsOnLayer(layer) and zone.IsFilled()]
        for layer in layers
    }
    tracks = []
    through_vias = defaultdict(list)
    arcs = 0
    for item in board.GetTracks():
        if isinstance(item, pcb.PCB_VIA):
            if item.GetViaType() == pcb.VIATYPE_THROUGH and (item.TopLayer(), item.BottomLayer()) == (
                layers[0], layers[-1]
            ):
                through_vias[(item.GetNetCode(), xy(item.GetPosition()))].append(item)
        elif item.GetNetname().startswith(PREFIXES):
            if isinstance(item, pcb.PCB_ARC):
                arcs += 1
            elif item.GetLength() > 0:
                tracks.append(item)

    counts = defaultdict(Counter)
    skipped_by_via = Counter()
    missing_segments = []
    for track in tracks:
        index = layers.index(track.GetLayer())
        adjacent = layers[max(index - 1, 0):index] + layers[index + 1:index + 2]
        layer_name = board.GetLayerName(track.GetLayer())
        start, end = track.GetStart(), track.GetEnd()
        vias = [via for endpoint in {xy(start), xy(end)}
                for via in through_vias[(track.GetNetCode(), endpoint)]]
        raw = max(1, math.ceil(pcb.ToMM(track.GetLength()) / STEP_MM))
        counts[layer_name]["raw_samples"] += raw
        missing = []
        for i in range(raw):
            t = (i + 0.5) / raw
            point = pcb.VECTOR2I(round(start.x + (end.x - start.x) * t),
                                  round(start.y + (end.y - start.y) * t))
            hit = any(zone.HitTestFilledArea(layer, point) for layer in adjacent for zone in zones[layer])
            counts[layer_name]["raw_uncovered"] += int(not hit)
            drilled = next((via for via in vias if (2 * (point.x - via.GetPosition().x)) ** 2
                           + (2 * (point.y - via.GetPosition().y)) ** 2 < via.GetDrillValue() ** 2), None)
            if drilled is not None:
                counts[layer_name]["excluded_drill"] += 1
                skipped_by_via[drilled.m_Uuid.AsString()] += 1
                continue
            counts[layer_name]["samples"] += 1
            counts[layer_name]["covered"] += int(hit)
            if not hit:
                counts[layer_name]["uncovered"] += 1
                missing.append([pcb.ToMM(point.x), pcb.ToMM(point.y)])
        if missing:
            missing_segments.append({
                "net": track.GetNetname(), "uuid": track.m_Uuid.AsString(), "layer": layer_name,
                "uncovered": len(missing), "points_mm": missing,
            })

    keys = ("raw_samples", "raw_uncovered", "excluded_drill", "samples", "covered", "uncovered")
    totals = {key: sum(layer[key] for layer in counts.values()) for key in keys}
    result = "SCREEN_ONLY" if tracks and not arcs and totals["samples"] and not totals["uncovered"] else "FAIL"
    return {
        "result": result, "track_segments": len(tracks), "arcs_skipped": arcs, **totals,
        "layers": {name: {key: counts[name][key] for key in keys}
                   for name in sorted(counts, key=board.GetLayerID)},
        "drill_exclusions_by_via": dict(sorted(skipped_by_via.items())),
        "uncovered_segments": sorted(missing_segments, key=lambda row: (row["net"], row["uuid"])),
        "method": "Adjacent filled /GND; same <=0.1 mm centerline midpoint grid. Only sample points strictly "
                  "inside the physical drill of a same-net through via at a trace endpoint are excluded. "
                  "Annulus, antipad, other vias, pad and area clearances remain in the screen. "
                  "No verification of three-dimensional return path, impedance, or signal integrity.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    report = screen(parser.parse_args().board)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["result"] == "SCREEN_ONLY" else 1)
