"""Hardware v2: silkscreen panel labels 1-10, V1, V2 for the inputs (one-off).

Each label sits under its channel's LED, on the resistor row, using the
panel numbering in docs/pin-map.md (left column 1-5 top to bottom, right
column 6-10, V1/V2 on the sixth row), which is what the editor shows.

Run with KiCad's Python:
  "C:/Program Files/KiCad/10.0/bin/python.exe" tools/v2_panel_labels.py
"""
import os, pcbnew

PCB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "electronics", "switchcraft", "switchcraft.kicad_pcb")
MM = lambda v: int(round(v * 1e6))

# label -> (LED whose x centre it shares, resistor whose row it sits on)
LABELS = {
    "1": ("D4", "R7"), "2": ("D5", "R8"), "3": ("D6", "R9"), "4": ("D7", "R10"), "5": ("D8", "R11"),
    "6": ("D12", "R16"), "7": ("D13", "R12"), "8": ("D9", "R13"), "9": ("D10", "R14"), "10": ("D11", "R15"),
    "V1": ("D2", "R5"), "V2": ("D19", "R6"),
}

b = pcbnew.LoadBoard(PCB)
for t in b.GetDrawings():
    if isinstance(t, pcbnew.PCB_TEXT) and t.GetText() in LABELS and t.GetLayer() == pcbnew.F_SilkS:
        raise SystemExit("panel labels already there")

for text, (led, res) in LABELS.items():
    pads = [p.GetPosition() for p in b.FindFootprintByReference(led).Pads()]
    x = (pads[0].x + pads[1].x) // 2
    y = b.FindFootprintByReference(res).GetPosition().y
    t = pcbnew.PCB_TEXT(b)
    t.SetText(text)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(1.5), MM(1.5)))
    t.SetTextThickness(MM(0.3))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetPosition(pcbnew.VECTOR2I(x, y))
    b.Add(t)
    print(f"{text:>3} at ({x / 1e6:.2f}, {y / 1e6:.2f})")

b.Save(PCB)
