#!/tmp/AppDir/bin/python3.11
"""Screen adjacent filled GND at track centerlines; not SI or plane signoff."""
import collections, json, math, sys
import pcbnew as p
b=p.LoadBoard(sys.argv[1]); layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.In5_Cu,p.In6_Cu,p.B_Cu]
zones={l:[z for z in b.Zones() if z.GetNetname()=='/GND' and z.IsOnLayer(l) and z.IsFilled()] for l in layers}
counts=collections.defaultdict(lambda:{'samples':0,'covered':0})
tracks=0; arcs=0
for t in b.GetTracks():
 if isinstance(t,p.PCB_VIA) or not t.GetNetname().startswith(('/PCIE0_', '/C_PCIE0_')): continue
 if isinstance(t,p.PCB_ARC): arcs+=1; continue
 tracks+=1; idx=layers.index(t.GetLayer()); neighbors=[layers[i] for i in (idx-1,idx+1) if 0<=i<len(layers)]
 n=max(1,math.ceil(p.ToMM(t.GetLength())/.1)); a=t.GetStart(); c=t.GetEnd()
 for k in range(n):
  u=(k+.5)/n; q=p.VECTOR2I(round(a.x+(c.x-a.x)*u),round(a.y+(c.y-a.y)*u))
  key=b.GetLayerName(t.GetLayer()); counts[key]['samples']+=1
  counts[key]['covered']+=int(any(z.HitTestFilledArea(l,q) for l in neighbors for z in zones[l]))
out={'result':'FAIL' if arcs or any(x['covered']<x['samples'] for x in counts.values()) or not tracks else 'SCREEN_ONLY', 'track_segments':tracks,'arcs_skipped':arcs,'layers':dict(counts),'method':'<=0.1 mm centerline midpoint samples; at least one adjacent filled /GND zone. Does not check ground connectivity, width, pads, vias, coupling, impedance, or SI. A pass is not signoff.'}
print(json.dumps(out,indent=2));sys.exit(1 if out['result']=='FAIL' else 0)
