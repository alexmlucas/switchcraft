"""Hardware v2: shrink the cauldron + SWITCHCRAFT logo so it sits clear below
the SWD header J1 (one-off; scales the logo footprint's polygons in place).

Run with KiCad's Python:
  "C:/Program Files/KiCad/10.0/bin/python.exe" tools/v2_shrink_logo.py
"""
import os, pcbnew

PCB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "electronics", "switchcraft", "switchcraft.kicad_pcb")
TOP_GAP = 1.0      # mm between J1's extent and the logo
EDGE_GAP = 2.0     # mm between the logo and the board's bottom edge

b = pcbnew.LoadBoard(PCB)
A = b.FindFootprintByReference("A1").GetPosition()
J = b.FindFootprintByReference("J1").GetBoundingBox(False)
edge = b.GetBoardEdgesBoundingBox().GetBottom()
logo = [f for f in b.GetFootprints() if f.GetFPIDAsString() == "LOGO" and len(list(f.GraphicalItems())) > 40]
assert len(logo) == 1, "cauldron logo not found"
f = logo[0]
bb = f.GetBoundingBox(False)
top, bottom = J.GetBottom() + int(TOP_GAP * 1e6), edge - int(EDGE_GAP * 1e6)
s = (bottom - top) / bb.GetHeight()
if s >= 0.999:
    raise SystemExit("logo already fits")
O = f.GetPosition()
def tr(p):          # scale about the footprint anchor
    return pcbnew.VECTOR2I(int(round(O.x + (p.x - O.x) * s)), int(round(O.y + (p.y - O.y) * s)))

for g in f.GraphicalItems():
    ps = g.GetPolyShape()
    for k in range(ps.TotalVertices()):
        ps.SetVertex(k, tr(ps.CVertex(k)))
    g.SetPolyShape(ps)
    g.SetWidth(int(g.GetWidth() * s))

def box():
    bs = [g.GetBoundingBox() for g in f.GraphicalItems()]
    return (min(x.GetLeft() for x in bs), max(x.GetRight() for x in bs), min(x.GetTop() for x in bs), max(x.GetBottom() for x in bs))

l, r, t, _ = box()
f.SetPosition(pcbnew.VECTOR2I(O.x + int(A.x - (l + r) / 2), O.y + int(top - t)))   # moves the shapes with it: centred on the Pico, top under J1
l, r, t, bt = box()
print("scale %.3f; logo now %.1f x %.1f mm, %.2f..%.2f mm below the Pico centre, x %.2f..%.2f" %
      (s, (r - l) / 1e6, (bt - t) / 1e6, (t - A.y) / 1e6, (bt - A.y) / 1e6, (l - A.x) / 1e6, (r - A.x) / 1e6))
b.Save(PCB)
