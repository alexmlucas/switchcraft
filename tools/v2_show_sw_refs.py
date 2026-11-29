"""Hardware v2: show the references of SW2 and SW3 (the V1/V2 buttons) on the
silkscreen, in the middle of the button like SW4-SW13 (one-off).

Run with KiCad's Python:
  "C:/Program Files/KiCad/10.0/bin/python.exe" tools/v2_show_sw_refs.py
"""
import os, pcbnew

PCB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "electronics", "switchcraft", "switchcraft.kicad_pcb")
b = pcbnew.LoadBoard(PCB)
style = b.FindFootprintByReference("SW4").Reference()
for ref in ("SW2", "SW3"):
    f = b.FindFootprintByReference(ref)
    r = f.Reference()
    pads = [p.GetPosition() for p in f.Pads()]
    cx = sum(p.x for p in pads) // len(pads)
    cy = sum(p.y for p in pads) // len(pads)
    r.SetVisible(True)
    r.SetLayer(pcbnew.F_SilkS)
    r.SetTextSize(style.GetTextSize())
    r.SetTextThickness(style.GetTextThickness())
    r.SetTextAngleDegrees(0)
    r.SetPosition(pcbnew.VECTOR2I(cx, cy))
    print(ref, "at (%.2f, %.2f)" % (cx / 1e6, cy / 1e6))
b.Save(PCB)
