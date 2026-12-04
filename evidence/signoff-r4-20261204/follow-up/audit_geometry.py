"""Audit unchanged PCIe routes, the recovery connection and remaining through-hole clearances."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

import pcbnew as pcb

PREFIXES = ("/PCIE0_", "/C_PCIE0_")
PCIE_NAMES = ("/PCIE0_", "/C_PCIE0_", "/PCIE_WAKE")


def uid(item):
    return item.m_Uuid.AsString()


def xy_mm(point):
    return [pcb.ToMM(point.x), pcb.ToMM(point.y)]


def pcie_geometry(board):
    geometry = {}
    annuli = {}
    for item in board.GetTracks():
        if not item.GetNetname().startswith(PCIE_NAMES):
            continue
        if isinstance(item, pcb.PCB_VIA):
            geometry[uid(item)] = (item.GetNetname(), xy_mm(item.GetPosition()),
                                   item.TopLayer(), item.BottomLayer(), item.GetDrillValue(), (item.GetWidth(item.TopLayer()), item.GetWidth(item.BottomLayer())))
            annuli[uid(item)] = item.Padstack().UnconnectedLayerMode()
        else:
            assert type(item) is pcb.PCB_TRACK
            geometry[uid(item)] = (item.GetNetname(), item.GetLayer(), xy_mm(item.GetStart()),
                                   xy_mm(item.GetEnd()), item.GetWidth())
    return geometry, annuli


def audit(before_path, after_path, screen_path):
    before, after = [pcb.LoadBoard(str(path)) for path in (before_path, after_path)]
    old_tracks, old_annuli = pcie_geometry(before)
    new_tracks, new_annuli = pcie_geometry(after)
    assert old_tracks == new_tracks
    changed = {key for key, mode in new_annuli.items() if old_annuli[key] != mode}
    assert all(new_annuli[key] == pcb.UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END for key in changed)
    assert all((key in changed) == data[0].startswith(PREFIXES)
               for key, data in new_tracks.items() if key in new_annuli)

    zones = {}
    for board in (before, after):
        states = {uid(zone): (zone.GetLayer(), pcb.ToMM(zone.GetLocalClearance()), zone.IsFilled()) for zone in board.Zones()}
        for key, (layer, clearance, filled) in states.items():
            name = board.GetLayerName(layer)
            zones.setdefault(name, []).append({"uuid": key, "local_clearance_mm": clearance, "filled": filled})
    assert set(zones) == {"In1.Cu", "In3.Cu", "In6.Cu"}
    assert all(len(entry) == 2 and entry[0]["uuid"] == entry[1]["uuid"] for entry in zones.values())

    after.BuildConnectivity()
    connectivity = after.GetConnectivity()
    jumper = after.FindFootprintByReference("JP1")
    j15 = after.FindFootprintByReference("J15").FindPadByNumber("214")
    j2 = after.FindFootprintByReference("J2").FindPadByNumber("1")
    jp1_signal = jumper.FindPadByNumber("1")
    jp1_ground = jumper.FindPadByNumber("2")
    signal_items = {uid(item) for item in connectivity.GetConnectedItems(jp1_signal)}
    ground_items = {uid(item) for item in connectivity.GetConnectedItems(jp1_ground)}
    assert uid(j15) in signal_items and uid(j2) in ground_items and not signal_items & ground_items

    layer_count = after.GetCopperLayerCount()
    layers = [pcb.F_Cu, *[getattr(pcb, f"In{i}_Cu") for i in range(1, layer_count - 1)], pcb.B_Cu]
    hole_clearance = pcb.ToMM(after.GetDesignSettings().m_HoleClearance)
    vias = [item for item in after.GetTracks() if isinstance(item, pcb.PCB_VIA) and item.GetNetname() != "/GND"
            and item.GetViaType() == pcb.VIATYPE_THROUGH and (item.TopLayer(), item.BottomLayer()) == (
                layers[0], layers[-1]
            )]
    via_positions = [(via, *xy_mm(via.GetPosition()), pcb.ToMM(via.GetDrillValue()) / 2) for via in vias]
    filled = {layer: [zone for zone in after.Zones() if zone.GetNetname() == "/GND"
                      and zone.IsOnLayer(layer) and zone.IsFilled()] for layer in layers}
    report = json.loads(screen_path.read_text())
    reasons = Counter()
    witnesses = []
    for row in report["uncovered_segments"]:
        net, layer, start, end, _ = new_tracks[row["uuid"]]
        index = layers.index(layer)
        adjacent = layers[max(index - 1, 0):index] + layers[index + 1:index + 2]
        for x, y in row["points_mm"]:
            dist, via_index = min((math.hypot(x - vx, y - vy) - radius, i)
                                  for i, (_, vx, vy, radius) in enumerate(via_positions))
            via, vx, vy, radius = via_positions[via_index]
            if dist < hole_clearance:
                if net != via.GetNetname():
                    reason = "other_net_through_via_hole_clearance"
                elif [vx, vy] in (start, end):
                    reason = "same_net_endpoint_hole_clearance"
                else:
                    reason = "same_net_other_segment_hole_clearance"
            else:
                reason = "outside_board_hole_clearance"
            reasons[reason] += 1
            q = pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))
            copper_distance = min(pcb.ToMM(zone.GetFilledPolysList(near).Distance(q))
                                  for near in adjacent for zone in filled[near])
            witnesses.append({
                "reason": reason, "net": net, "layer": row["layer"], "track_uuid": row["uuid"],
                "sample_mm": [x, y], "nearest_via_uuid": uid(via), "via_net": via.GetNetname(),
                "via_center_mm": [vx, vy], "via_drill_mm": 2 * radius,
                "distance_from_drill_edge_mm": round(dist, 9),
                "distance_from_filled_ground_mm": copper_distance,
            })
    assert sum(reasons.values()) == report["uncovered"]
    return {
        "pcie_tracks_with_unchanged_centerline_geometry": len(old_tracks) - len(old_annuli),
        "pcie_vias_with_unchanged_positions_and_drills": len(old_annuli),
        "pcie_vias_with_removed_unconnected_inner_annuli": len(changed),
        "changed_via_uuids": sorted(changed), "zones_before_after": zones,
        "recovery_pcb": {"jumper_side": after.GetLayerName(jumper.GetLayer()),
                         "jumper_position_mm": xy_mm(jumper.GetPosition()),
                         "signal_net": jp1_signal.GetNetname(), "ground_net": jp1_ground.GetNetname(),
                         "connected_signal_items": sorted(signal_items), "j2_ground_connected": True},
        "board_hole_clearance_mm": hole_clearance,
        "uncovered_by_nearest_through_via": dict(reasons), "uncovered_witnesses": witnesses,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("before_path", "after_path", "screen_path"):
        parser.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2))
