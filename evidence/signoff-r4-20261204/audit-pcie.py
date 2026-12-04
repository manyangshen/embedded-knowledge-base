"""Compare route geometry for the differential pairs and their series capacitors."""
import collections
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import check_j2 as check

rectangular_smd_pad_point = check.pad_point


def smd_pad_center(footprint, pad):
    if pad[2:4] == ['smd', 'roundrect']:
        # Rounding changes the contour while the KiCad pad-center fields are identical.
        pad = [*pad[:3], 'rect', *pad[4:]]
    return rectangular_smd_pad_point(footprint, pad)


check.pad_point = smd_pad_center


def nets_from_schematic(filename):
    root = ET.parse(filename)
    nets = {}
    for net in root.findall('./nets/net'):
        name = net.get('name')
        if name.startswith(('/PCIE0_', '/C_PCIE0_', '/PCIE_WAKE')):
            nets[name] = {(node.get('ref'), node.get('pin')) for node in net}
    return nets


def board_inventory(filename, expected):
    board = check.read_board(filename)
    depths = check.copper_midplanes(board)
    assert len(depths) == 8
    expected_pads = collections.defaultdict(set)
    for footprint in check.children(board, 'footprint'):
        for pad in check.children(footprint, 'pad'):
            name = check.pcb_net(pad)
            if name in expected:
                expected_pads[name].add((check.ref(footprint), pad[1]))
    assert expected_pads == expected

    reports = {}
    for name, pads in expected.items():
        check.PAIR[name] = pads
        report = check.leg_report(board, name, check.read_tracks(board, name), depths)
        assert report['expected_pad_mapping']
        reports[name] = {
            'pads': sorted('.'.join(pad) for pad in pads),
            'pad_center_path_is_single_unbranched': report['single_unbranched_path'],
            'track_segments': report['segment_count'],
            'via_count': len(report['vias']),
            'sum_planar_segments_mm': report['all_segment_length_mm'],
            'verified_pad_center_path_planar_mm': report['pad_to_pad_planar_mm'],
        }

    pairs = {}
    for name in ['RX0', 'RX1', 'RX2', 'RX3', 'TX0', 'TX1', 'TX2', 'TX3', 'CLK']:
        legs = {}
        for polarity in 'NP':
            names = [f'/PCIE0_{name}_{polarity}']
            if name.startswith('TX'):
                names.append(f'/C_PCIE0_{name}_{polarity}')
            legs[polarity] = [reports[n]['verified_pad_center_path_planar_mm'] for n in names]
        if any(length is None for leg in legs.values() for length in leg):
            pairs[name] = {'measure_status': 'pad-center graph could not confirm a single path'}
            continue
        length_n, length_p = (sum(legs[polarity]) for polarity in 'NP')
        skew = round(abs(length_n - length_p), 6)
        pairs[name] = {
            'negative_planar_mm': round(length_n, 6),
            'positive_planar_mm': round(length_p, 6),
            'skew_mm': skew,
            'within_0_15_mm': skew <= check.RX0_MAX_SKEW_MM,
        }

    ground_plane_layers = ['In1.Cu', 'In3.Cu', 'In6.Cu']
    plane_signal_count = {
        layer: sum(check.field(item, 'layer') == [layer] and check.pcb_net(item) != '/GND'
                   for kind in ('segment', 'arc') for item in check.children(board, kind))
        for layer in ground_plane_layers
    }
    return {'layers': list(depths), 'plane_signal_count': plane_signal_count,
            'differential_pairs': pairs, 'net_inventory': reports}


baseline_file, candidate_file, baseline_xml, candidate_xml = map(Path, sys.argv[2:])
expected = nets_from_schematic(baseline_xml)
assert expected == nets_from_schematic(candidate_xml)
assert len(expected) == 29
before = board_inventory(baseline_file, expected)
after = board_inventory(candidate_file, expected)
assert not any(after['plane_signal_count'].values())
print(json.dumps({
    'method': 'PCB pad-centered graph; TX sums measured trace segments on both capacitor sides. Skew is planar and omits via and package delay.',
    'endpoint_membership_unchanged': True,
    'before': before,
    'after': after,
}, indent=2))
