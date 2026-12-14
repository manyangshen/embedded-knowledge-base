"""Insert clearance-checked 45-degree planar length compensation."""
import json
import math
from pathlib import Path
import sys

import pcbnew as pcb
from shapely import affinity
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree

source, audit, target = map(Path, sys.argv[1:])
board = pcb.LoadBoard(str(source))
layers = [board.GetLayerID(name) for name in ("F.Cu", "In2.Cu", "In4.Cu", "In5.Cu", "B.Cu")]


def xy(value):
    return pcb.ToMM(value.x), pcb.ToMM(value.y)


def copper(track):
    if isinstance(track, pcb.PCB_VIA):
        radius = pcb.ToMM(track.GetWidth(pcb.F_Cu)) / 2
        return Point(xy(track.GetPosition())).buffer(radius)
    radius = pcb.ToMM(track.GetWidth()) / 2
    return LineString([xy(track.GetStart()), xy(track.GetEnd())]).buffer(radius)


obstacles = {layer: [] for layer in layers}
owners = {layer: [] for layer in layers}
tracks = list(board.GetTracks())
for item in tracks:
    shape = copper(item)
    for layer in layers:
        if isinstance(item, pcb.PCB_VIA) or item.GetLayer() == layer:
            obstacles[layer].append(shape)
            owners[layer].append(item)
for footprint in board.GetFootprints():
    for pad in footprint.Pads():
        x, y = xy(pad.GetPosition())
        width, height = xy(pad.GetSize())
        shape = box(-width/2, -height/2, width/2, height/2)
        shape = affinity.rotate(shape, -pad.GetOrientation().AsDegrees(), origin=(0, 0))
        shape = affinity.translate(shape, x, y)
        for layer in layers:
            if pad.IsOnLayer(layer) or pad.GetAttribute() == pcb.PAD_ATTRIB_NPTH:
                obstacles[layer].append(shape)
                owners[layer].append(pad)

queries = {layer: STRtree(shapes) for layer, shapes in obstacles.items()}
added = {layer: [] for layer in layers}
edge = board.GetBoardEdgesBoundingBox()
outline = box(*xy(edge.GetOrigin()), *xy(edge.GetEnd())).buffer(-0.45)
results = []
pairs = json.loads(audit.read_text())["after"]["differential_pairs"]
for pair, report in sorted(pairs.items(), key=lambda entry: entry[1]["skew_mm"], reverse=True):
    remaining = report["skew_mm"]
    if remaining <= 0.15:
        continue
    short = "N" if report["negative_planar_mm"] < report["positive_planar_mm"] else "P"
    nets = {f"/PCIE0_{pair}_{short}", f"/C_PCIE0_{pair}_{short}"}
    candidates = sorted(
        (t for t in tracks if type(t) is pcb.PCB_TRACK and t.GetNetname() in nets),
        key=lambda track: track.GetLength(), reverse=True,
    )
    for track in candidates:
        if remaining <= 0.09:
            break
        layer = track.GetLayer()
        start = xy(track.GetStart())
        end = xy(track.GetEnd())
        length = math.dist(start, end)
        if length < 1.8:
            continue
        vx, vy = ((b-a)/length for a,b in zip(start,end))
        width = pcb.ToMM(track.GetWidth())
        safety = width/2 + 0.225
        accepted = None
        desired = remaining / (2 * (math.sqrt(2)-1))
        for height in sorted({min(desired, value/10) for value in range(4, 41)}, reverse=True):
            space = length - 2*height - 1.4
            if space < 0:
                continue
            for scale in (0.50, 0.0, 1.0, 0.25, 0.75):
                begin = 0.45 + scale * space
                for sign in (-1, 1):
                    h = height*sign
                    points = [(start[0]+x*vx-y*vy, start[1]+x*vy+y*vx)
                              for x,y in [(begin,0),(begin+height,h),
                                          (begin+height+0.5,h),(begin+2*height+0.5,0)]]
                    shape = LineString(points).buffer(safety)
                    if not outline.contains(shape):
                        continue
                    if any(shape.intersects(other) for other in added[layer]):
                        continue
                    if any(owners[layer][i].GetNetCode() != track.GetNetCode()
                           for i in queries[layer].query(shape, predicate="intersects")):
                        continue
                    accepted = points, shape, height
                    break
                if accepted:
                    break
            if accepted:
                break
        if not accepted:
            continue
        points, shape, height = accepted
        added[layer].append(shape)
        vertices = [track.GetStart(), *[pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))
                                        for x, y in points], track.GetEnd()]
        for a,b in zip(vertices,vertices[1:]):
            segment = pcb.PCB_TRACK(board)
            segment.SetNet(track.GetNet())
            segment.SetWidth(track.GetWidth())
            segment.SetLayer(layer)
            segment.SetStart(a)
            segment.SetEnd(b)
            board.Add(segment)
        board.Remove(track)
        gain = 2*height*(math.sqrt(2)-1)
        remaining -= gain
        results.append({"pair":pair,"leg":short,"layer":board.GetLayerName(layer),
                        "original_endpoints_mm":[start,end],"detour_mm":points,"gain_mm":gain})
pcb.SaveBoard(str(target), board)
print(json.dumps(results, indent=2))
