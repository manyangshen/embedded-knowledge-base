#!/usr/bin/env python3
"""Inspect the J2 RX0 pair and compare KiCad 10 zone and DRC evidence."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
import json
import math
from pathlib import Path
import re
import sys


PAIR = {
    "/PCIE0_RX0_P": {("J15", "133"), ("J2", "43")},
    "/PCIE0_RX0_N": {("J15", "131"), ("J2", "41")},
}
# Frozen design: P3767 PCIe0 Gen3 x4 Root Port to J2 M.2 NVMe.
# Apply the PCB trace-length limit to the planar pad-to-pad mismatch.
RX0_MAX_SKEW_MM = 0.15
RX0_SKEW_SOURCE = (
    "NVIDIA Jetson-Orin-NX-Nano-Design-Guide_DG-10931-001_v1.5.pdf, "
    "section 7.2.1, Table 7-10, printed p. 39 (PDF p. 49), PCB within pair (intra-pair) skew"
)
NM_PER_MM = 1_000_000
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+')


def read_board(path):
    stack = [[]]
    for match in TOKEN.finditer(path.read_text(encoding="utf-8")):
        token = match.group()
        if token == "(":
            node = []
            stack[-1].append(node)
            stack.append(node)
        elif token == ")":
            if len(stack) == 1:
                raise ValueError(f"Unbalanced KiCad PCB: {path}")
            stack.pop()
        else:
            stack[-1].append(token[1:-1] if token.startswith('"') else token)
    if len(stack) != 1 or len(stack[0]) != 1 or stack[0][0][0] != "kicad_pcb":
        raise ValueError(f"Invalid KiCad PCB: {path}")
    return stack[0][0]


def children(node, name):
    return [item for item in node if isinstance(item, list) and item[0] == name]


def field(node, name):
    return next(iter(children(node, name)), [name])[1:]


def uid(node):
    return field(node, "uuid")[0]


def ref(footprint):
    return next(prop[2] for prop in children(footprint, "property") if prop[1] == "Reference")


def pcb_net(node):
    values = field(node, "net")
    return values[-1] if values else None


def xy(values):
    x, y = values[:2]
    return int(Decimal(x) * NM_PER_MM), int(Decimal(y) * NM_PER_MM)


def point_mm(point):
    return [value / NM_PER_MM for value in point]


def pad_point(footprint, pad):
    # KiCad file pad offsets are already mirrored for back-side footprints.
    if pad[2:4] != ["smd", "rect"]:
        raise ValueError("RX0 checks require rectangular SMD pads")
    position = field(footprint, "at")
    origin_x, origin_y = xy(position)
    x, y = xy(field(pad, "at"))
    rotation = Decimal(position[2]) % 360 if len(position) == 3 else 0
    if rotation % 90:
        raise ValueError("RX0 checks require a cardinal footprint rotation")
    dx, dy = [(x, y), (y, -x), (-x, -y), (-y, x)][int(rotation / 90) % 4]
    layer, = [name for name in field(pad, "layers") if name.endswith(".Cu")]
    return layer, (origin_x + dx, origin_y + dy)


def copper_midplanes(board):
    stackup, = children(children(board, "setup")[0], "stackup")
    height = Decimal(0)
    depths = {}
    for layer in children(stackup, "layer"):
        # Sublayers are additional thickness fields in the same layer expression.
        thickness = sum((Decimal(item[1]) for item in children(layer, "thickness")), Decimal(0))
        if layer[1].endswith(".Cu"):
            if not thickness:
                raise ValueError(f"Missing copper thickness: {layer[1]}")
            depths[layer[1]] = height + thickness / 2
        height += thickness
    return depths


@dataclass(frozen=True)
class Track:
    uuid: str
    layer: str
    start: tuple
    end: tuple
    width_mm: float

    def summary(self):
        return {"uuid": self.uuid, "layer": self.layer, "start_mm": point_mm(self.start),
                "end_mm": point_mm(self.end), "width_mm": self.width_mm}


def read_tracks(board, net):
    if any(pcb_net(arc) == net for arc in children(board, "arc")):
        raise ValueError(f"Arc geometry on {net} is outside the RX0 checker scope")
    return [
        Track(uid(item), field(item, "layer")[0], xy(field(item, "start")),
              xy(field(item, "end")), float(field(item, "width")[0]))
        for item in children(board, "segment") if pcb_net(item) == net
    ]


def leg_report(board, net, tracks, depths):
    graph = defaultdict(list)

    def join(a, b):
        graph[a].append(b)
        graph[b].append(a)

    pads = []
    for footprint in children(board, "footprint"):
        for pad in children(footprint, "pad"):
            if pcb_net(pad) == net:
                identity = (ref(footprint), pad[1])
                layer, point = pad_point(footprint, pad)
                pads.append((identity, (layer, point), uid(pad)))
                graph.setdefault((layer, point), [])
    pads.sort()

    for track in tracks:
        join((track.layer, track.start), (track.layer, track.end))
    contacts = defaultdict(set)
    for layer, point in graph:
        contacts[point].add(layer)

    vias = []
    via_length = Decimal(0)
    incomplete_vias = 0
    for via in children(board, "via"):
        if pcb_net(via) != net:
            continue
        if not isinstance(via[1], list) or children(via, "padstack"):
            raise ValueError(f"Unsupported via kind on {net}: {uid(via)}")
        point = xy(field(via, "at"))
        first, last = field(via, "layers")
        low, high = sorted((depths[first], depths[last]))
        used = sorted((layer for layer in contacts[point] if low <= depths[layer] <= high),
                      key=depths.__getitem__)
        incomplete_vias += len(used) < 2
        for a, b in zip(used, used[1:]):
            join((a, point), (b, point))
        traversed = depths[used[-1]] - depths[used[0]] if used else Decimal(0)
        via_length += traversed
        vias.append({"uuid": uid(via), "at_mm": point_mm(point), "drill_mm": float(field(via, "drill")[0]),
                     "span": [first, last], "contact_layers": used, "traversed_mm": float(traversed)})

    remaining = set(graph)
    components = []
    while remaining:
        frontier = [remaining.pop()]
        component = set(frontier)
        while frontier:
            for node in graph[frontier.pop()]:
                if node in remaining:
                    remaining.remove(node)
                    frontier.append(node)
                    component.add(node)
        components.append(component)

    term_nodes = {node for _, node, _ in pads}
    expected_pads = len(pads) == 2 and {identity for identity, _, _ in pads} == PAIR[net]
    connected = expected_pads and any(term_nodes <= component for component in components)
    simple_path = (connected and len(term_nodes) == 2 and len(components) == 1
                   and not incomplete_vias and all(len(edges) == (1 if node in term_nodes else 2)
                                                   for node, edges in graph.items()))
    planar = math.fsum(math.dist(track.start, track.end) / NM_PER_MM for track in tracks)
    return {
        "net": net,
        "pads": [{"ref": identity[0], "pad": identity[1], "uuid": pad_uuid,
                  "layer": layer, "at_mm": point_mm(point)}
                 for identity, (layer, point), pad_uuid in pads],
        "expected_pad_mapping": expected_pads,
        "pad_to_pad_connected": connected,
        "graph_components": len(components),
        "single_unbranched_path": simple_path,
        "segment_count": len(tracks),
        "widths_mm": sorted({track.width_mm for track in tracks}),
        "vias": sorted(vias, key=lambda via: via["uuid"]),
        "all_segment_length_mm": round(planar, 6),
        "pad_to_pad_planar_mm": round(planar, 6) if simple_path else None,
        "pad_to_pad_via_mm": float(via_length) if simple_path else None,
        "pad_to_pad_with_vias_mm": round(planar + float(via_length), 6) if simple_path else None,
    }


def orientation(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def point_segment_distance(point, start, end):
    dx, dy = end[0] - start[0], end[1] - start[1]
    length_squared = dx * dx + dy * dy
    if not length_squared:
        return math.dist(point, start)
    projection = ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / length_squared
    along = max(0, min(1, projection))
    return math.hypot(point[0] - start[0] - along * dx, point[1] - start[1] - along * dy)


def edge_gap(p, n):
    a, b, c, d = p.start, p.end, n.start, n.end
    if orientation(a, b, c) * orientation(a, b, d) < 0 and orientation(c, d, a) * orientation(c, d, b) < 0:
        center = 0.0
    else:
        center = min(point_segment_distance(a, c, d), point_segment_distance(b, c, d),
                     point_segment_distance(c, a, b), point_segment_distance(d, a, b))
    return center / NM_PER_MM - (p.width_mm + n.width_mm) / 2


def project_constraints(project_path):
    project = json.loads(project_path.read_text(encoding="utf-8"))
    settings = project["net_settings"]
    default, = settings["classes"]
    if default["name"] != "Default" or settings["netclass_assignments"] or settings["netclass_patterns"]:
        raise ValueError("RX0 checker expects the verified Default-only netclass configuration")
    rules = project["board"]["design_settings"]["rules"]
    return {
        "project": project_path.name,
        "min_track_width_mm": rules["min_track_width"],
        "board_min_clearance_mm": rules["min_clearance"],
        "default_clearance_mm": default["clearance"],
        "default_diff_pair_width_opt_mm": default["diff_pair_width"],
        "default_diff_pair_gap_opt_mm": default["diff_pair_gap"],
        "default_diff_pair_via_gap_opt_mm": default["diff_pair_via_gap"],
        "rx0_specific_diff_pair_limits": None,
        "rx0_skew_or_matched_length_limit_mm": RX0_MAX_SKEW_MM,
        "rx0_skew_limit_source": RX0_SKEW_SOURCE,
        "rx0_skew_limit_metric": "planar_skew_abs_mm",
    }


def check(board_path, project_path):
    board = read_board(board_path)
    constraints = project_constraints(project_path)
    depths = copper_midplanes(board)
    tracks = {net: read_tracks(board, net) for net in PAIR}
    legs = {net: leg_report(board, net, tracks[net], depths) for net in PAIR}
    violations = []
    min_width = constraints["min_track_width_mm"]
    for net, leg in legs.items():
        if not leg["single_unbranched_path"]:
            violations.append({"rule": "endpoint_graph", "net": net, "pads": leg["pads"],
                               "components": leg["graph_components"]})
        for track in tracks[net]:
            if track.width_mm + 1e-12 < min_width:
                violations.append({"rule": "board_min_track_width", "net": net,
                                   "minimum_mm": min_width, **track.summary()})

    p_tracks, n_tracks = tracks.values()
    clearance = max(constraints["board_min_clearance_mm"], constraints["default_clearance_mm"])
    layer_gaps = {}
    for p in p_tracks:
        for n in n_tracks:
            if p.layer != n.layer:
                continue
            gap = edge_gap(p, n)
            witness = {"gap_mm": gap, "p_uuid": p.uuid, "n_uuid": n.uuid}
            if p.layer not in layer_gaps or gap < layer_gaps[p.layer]["gap_mm"]:
                layer_gaps[p.layer] = witness
            if gap + 1e-12 < clearance:
                violations.append({"rule": "default_track_to_track_clearance", "layer": p.layer,
                                   "minimum_mm": clearance, **witness})
    p_leg, n_leg = legs.values()
    planar_skew = skew = None
    skew_status = "not_measurable"
    if all(leg["single_unbranched_path"] for leg in legs.values()):
        planar_skew = round(abs(p_leg["pad_to_pad_planar_mm"] - n_leg["pad_to_pad_planar_mm"]), 6)
        skew = round(abs(p_leg["pad_to_pad_with_vias_mm"] - n_leg["pad_to_pad_with_vias_mm"]), 6)
        skew_status = "pass_planar_skew"
        skew_limit = constraints["rx0_skew_or_matched_length_limit_mm"]
        if planar_skew > skew_limit:
            skew_status = "violation"
            violations.append({"rule": "rx0_intra_pair_skew", "nets": list(PAIR),
                               "planar_skew_abs_mm": planar_skew, "maximum_mm": skew_limit})
    return {
        "board": board_path.name,
        "constraints": constraints,
        "legs": legs,
        "min_opposite_track_edge_gap_by_layer": layer_gaps,
        "track_clearance_minimum_mm": clearance,
        "planar_skew_abs_mm": planar_skew,
        "with_vias_skew_abs_mm": skew,
        "skew_status": skew_status,
        "status": "violation" if violations else "pass_checked_constraints",
        "violations": violations,
    }


def zone_inventory(board_path):
    board = read_board(board_path)
    scopes = [("board", board)] + [(f"footprint:{uid(fp)}", fp) for fp in children(board, "footprint")]
    zones = {}
    for scope, node in scopes:
        for zone in children(node, "zone"):
            key = f"{scope}:{uid(zone)}"
            if key in zones:
                raise ValueError(f"Duplicate zone identifier: {key}")
            cached = [item for item in zone[1:] if isinstance(item, list)
                      and item[0] in {"filled_polygon", "fill_segments"}]
            definition = [item for item in zone[1:] if item not in cached]
            zones[key] = (bool(children(zone, "keepout")), definition, cached)
    return zones


def compare_zones(original_path, candidate_path):
    original, candidate = map(zone_inventory, (original_path, candidate_path))
    common = sorted(original.keys() & candidate.keys())
    return {
        "original": {"zones": len(original), "keepouts": sum(item[0] for item in original.values())},
        "candidate": {"zones": len(candidate), "keepouts": sum(item[0] for item in candidate.values())},
        "added": sorted(candidate.keys() - original.keys()),
        "removed": sorted(original.keys() - candidate.keys()),
        "changed_definitions": [key for key in common if original[key][:2] != candidate[key][:2]],
        "changed_cached_fill": [key for key in common if original[key][2] != candidate[key][2]],
        "zone_ids": common,
    }


def drc_entries(report, section):
    counts = Counter()
    for entry in report[section]:
        canonical = {**entry, "items": sorted(entry.get("items", []), key=canonical_json)}
        counts[canonical_json(canonical)] += 1
    return counts


def canonical_json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def drc_counts(entries):
    counts = Counter()
    for key, count in entries.items():
        entry = json.loads(key)
        counts[(entry["type"], entry["severity"])] += count
    return [{"type": kind, "severity": severity, "count": count}
            for (kind, severity), count in sorted(counts.items())]


def compare_drc(original_path, candidate_path):
    original, candidate = [json.loads(path.read_text(encoding="utf-8"))
                           for path in (original_path, candidate_path)]
    result = {}
    for key in ("kicad_version", "coordinate_units", "included_severities", "ignored_checks"):
        if original[key] != candidate[key]:
            raise ValueError(f"DRC reports differ in {key}")
        result[key] = original[key]
    for section in ("violations", "unconnected_items", "schematic_parity"):
        before = drc_entries(original, section)
        after = drc_entries(candidate, section)
        result[section] = {
            "original_counts": drc_counts(before),
            "candidate_counts": drc_counts(after),
            "unchanged": [json.loads(entry) for entry in sorted((before & after).elements())],
            "added": [json.loads(entry) for entry in sorted((after - before).elements())],
            "removed": [json.loads(entry) for entry in sorted((before - after).elements())],
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("check")
    inspect.add_argument("board", type=Path)
    inspect.add_argument("--project", type=Path, help="defaults to a .kicad_pro with the board basename")
    for name in ("compare-zones", "compare-drc"):
        compare = commands.add_parser(name)
        compare.add_argument("original", type=Path)
        compare.add_argument("candidate", type=Path)
    args = parser.parse_args()
    if args.command == "check":
        result = check(args.board, args.project or args.board.with_suffix(".kicad_pro"))
        status = int(bool(result["violations"]))
    elif args.command == "compare-zones":
        result = compare_zones(args.original, args.candidate)
        status = int(any(result[key] for key in ("added", "removed", "changed_definitions")))
    else:
        result = compare_drc(args.original, args.candidate)
        status = 0
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return status


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, IndexError, KeyError, StopIteration) as error:
        print(f"Invalid or unsupported input: {error}", file=sys.stderr)
        sys.exit(2)
