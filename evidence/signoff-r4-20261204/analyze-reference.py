"""Reconcile sample misses with the unchanged product reference screen."""
import collections
import json
import math
import sys
from pathlib import Path

import pcbnew as p

pcb, screen, outfile = map(Path, sys.argv[1:])
board = p.LoadBoard(str(pcb))
original = json.loads(screen.read_text())
copper = [p.F_Cu, p.In1_Cu, p.In2_Cu, p.In3_Cu, p.In4_Cu, p.In5_Cu, p.In6_Cu, p.B_Cu]
planes = [p.In1_Cu,p.In3_Cu,p.In6_Cu]
assert board.GetCopperLayerCount() == len(copper)
zones = {layer:[zone for zone in board.Zones() if zone.GetNetname() == '/GND'
                and zone.IsOnLayer(layer) and zone.IsFilled()] for layer in copper}
prefixes = ('/PCIE0_', '/C_PCIE0_')
tracks = [t for t in board.GetTracks() if type(t) is p.PCB_TRACK]
vias = [t for t in board.GetTracks() if isinstance(t,p.PCB_VIA) and t.GetNetname() != '/GND'
        and t.TopLayer() == p.F_Cu and t.BottomLayer() == p.B_Cu]
sample_counts = collections.defaultdict(collections.Counter)
mechanisms = collections.Counter()
witnesses = {}
by_net = collections.defaultdict(collections.Counter)
named = {'6a05ab47-c93c-4e4b-9449-6e6590788736','40006c60-ca43-4549-8f3f-74b2177af14e'}
focus = {}
for track in tracks:
    if not track.GetNetname().startswith(prefixes):
        continue
    layer = track.GetLayer()
    neighbors = [copper[i] for i in (copper.index(layer)-1,copper.index(layer)+1) if 0<=i<len(copper)]
    start, end = track.GetStart(), track.GetEnd()
    via_ends = [via for via in vias if via.GetNetname() == track.GetNetname()
                and via.GetPosition() in (start,end)]
    count = max(1,math.ceil(p.ToMM(track.GetLength())/.1))
    layer_name, net_name = board.GetLayerName(layer),track.GetNetname()
    uid = track.m_Uuid.AsString()
    covered = 0
    for i in range(count):
        ratio = (i+.5)/count
        point = p.VECTOR2I(round(start.x+(end.x-start.x)*ratio),round(start.y+(end.y-start.y)*ratio))
        hit = any(zone.HitTestFilledArea(layer,point) for layer in neighbors for zone in zones[layer])
        sample_counts[layer_name]['samples'] += 1
        sample_counts[layer_name]['covered'] += int(hit)
        covered += int(hit)
        if hit:
            continue
        by_net[net_name]['missing'] += 1
        inside = next((via for via in via_ends if math.hypot(point.x-via.GetPosition().x,point.y-via.GetPosition().y)
                       < via.GetDrillValue()/2), None)
        if inside:
            reason = 'within_same_net_through_via_drill_at_track_end'
        elif not any(zones[near] for near in neighbors):
            reason = 'no_adjacent_filled_ground_zone'
        else:
            reason = 'other_ground_clearance_or_local_gap'
        mechanisms[reason] += 1
        if reason not in witnesses:
            details = {'net':net_name,'track_uuid':uid,'layer':layer_name,
                       'xy_mm':[p.ToMM(point.x),p.ToMM(point.y)],'neighbors':[board.GetLayerName(l) for l in neighbors]}
            if inside:
                details['via_uuid'] = inside.m_Uuid.AsString()
                details['via_mm'] = [p.ToMM(v) for v in (inside.GetPosition().x,inside.GetPosition().y)]
                details['via_drill_mm'] = p.ToMM(inside.GetDrillValue())
            witnesses[reason] = details
    if uid in named:
        focus[uid] = {'net':net_name,'layer':layer_name,'samples':count,'covered':covered}

assert dict(sample_counts) == original['layers']
assert sum(mechanisms.values()) == sum(x['samples']-x['covered'] for x in original['layers'].values())
assert set(focus) == named
out = {'samples':sum(x['samples'] for x in original['layers'].values()),
       'uncovered':sum(mechanisms.values()),
       'candidate_plane_layers':{board.GetLayerName(l): {
          'filled_gnd_zones':len(zones[l]),
          'signal_track_segments':sum(t.GetLayer()==l and t.GetNetname()!='/GND' for t in tracks),
       } for l in planes},
       'physical_copper_layers':len(copper), 'missing_sample_reasons':dict(mechanisms),
       'witnesses':witnesses,'missing_by_net':{net:x['missing'] for net,x in sorted(by_net.items())},
       'specified_segments':focus}
outfile.write_text(json.dumps(out,indent=2)+'\n')
