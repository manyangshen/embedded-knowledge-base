"""Add board-wide ground pours on layers with routable copper available."""
import sys
import uuid
import pcbnew as pcb

source, target, *layers = sys.argv[1:]
board = pcb.LoadBoard(source)
template = next(zone for zone in board.Zones() if zone.GetNetname() == "/GND")
for name in layers:
    layer = board.GetLayerID(name)
    assert all(zone.GetLayer() != layer for zone in board.Zones())
    zone = pcb.ZONE(template)
    zone.SetLayer(layer)
    zone.SetUuid(pcb.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, f"r4-frozen:ground-pour:{name}"))))
    zone.SetIsFilled(False)
    board.Add(zone)
pcb.SaveBoard(target, board)
