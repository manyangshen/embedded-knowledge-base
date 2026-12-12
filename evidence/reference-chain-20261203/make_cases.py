#!/usr/bin/env python3
from pathlib import Path
import pcbnew
root=Path(__file__).resolve().parents[2]
out=Path(__file__).resolve().parent
lab=root/'examples/pcb-reference-lab'
for name, source, split, mode in [('split30','moved-void.kicad_pcb',30,'split'),('split24','moved-void.kicad_pcb',24,'split'),('complete','../../evidence/pcb-engineering-20261203/replay/continuous.kicad_pcb',30,'split'),('gap','moved-void.kicad_pcb',30,'gap'),('branch','moved-void.kicad_pcb',30,'branch')]:
    b=pcbnew.LoadBoard(str(lab/source))
    t=next(t for t in b.GetTracks() if t.GetNetname()=='CLK_DEMO')
    old=t.GetEnd(); end=pcbnew.VECTOR2I(old.x,old.y); mid=pcbnew.VECTOR2I(pcbnew.FromMM(split), t.GetStart().y)
    t.SetEnd(mid)
    t2=pcbnew.PCB_TRACK(b); t2.SetStart(pcbnew.VECTOR2I(mid.x + (pcbnew.FromMM(1) if mode=='gap' else 0),mid.y)); t2.SetEnd(end); t2.SetWidth(t.GetWidth()); t2.SetLayer(t.GetLayer()); t2.SetNetCode(t.GetNetCode()); b.Add(t2)
    if mode=='branch':
        t3=pcbnew.PCB_TRACK(b); t3.SetStart(mid); t3.SetEnd(pcbnew.VECTOR2I(mid.x,mid.y+pcbnew.FromMM(2))); t3.SetWidth(t.GetWidth()); t3.SetLayer(t.GetLayer()); t3.SetNetCode(t.GetNetCode()); b.Add(t3)
    pcbnew.SaveBoard(str(out/(name+'.kicad_pcb')),b)
