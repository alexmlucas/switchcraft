"""Swap the Pico (A1) on the Switchcraft PCB for the FlexyPin footprint.

Keeps position, rotation, reference, schematic link and nets. Tracks that
ended on an old through-hole pin centre (+-8.89 from the module centre) get a
short stub out to the new FlexyPin slot; tracks that ended on the old
castellation pad (+-9.69) already land inside the slot. Zones are refilled.

Run with KiCad's Python:
  "C:/Program Files/KiCad/10.0/bin/python.exe" tools/swap_pico_flexypin.py
"""
import os, pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, "..", "electronics", "switchcraft")
PCB = os.path.join(PRJ, "switchcraft.kicad_pcb")
SLOT_X = 10.57

b = pcbnew.LoadBoard(PCB)
old = b.FindFootprintByReference("A1")
if old.GetFPIDAsString().endswith("RaspberryPi_Pico_FlexyPin"):
    raise SystemExit("A1 is already the FlexyPin footprint")

new = pcbnew.FootprintLoad(os.path.join(PRJ, "switchcraft.pretty"), "RaspberryPi_Pico_FlexyPin")
fpid = pcbnew.LIB_ID("switchcraft", "RaspberryPi_Pico_FlexyPin")
new.SetFPID(fpid)
new.SetReference(old.GetReference())
new.SetValue(old.GetValue())
new.SetPath(old.GetPath())
new.SetSheetname(old.GetSheetname())
new.SetSheetfile(old.GetSheetfile())
for f in old.GetFields():
    if f.GetName() in ("Datasheet", "Description"):
        for nf in new.GetFields():
            if nf.GetName() == f.GetName():
                nf.SetText(f.GetText())

nets = {}
for p in old.Pads():
    if p.GetNumber():
        nets[p.GetNumber()] = (p.GetNet(), p.GetPinFunction(), p.GetPinType())

b.Add(new)
new.SetPosition(old.GetPosition())
new.SetOrientation(old.GetOrientation())
for p in new.Pads():
    if p.GetNumber() in nets:
        net, fn, ty = nets[p.GetNumber()]
        p.SetNet(net); p.SetPinFunction(fn); p.SetPinType(ty)

pos = old.GetPosition()
# pin centres in board coords (orientation 0 assumed, checked below)
assert abs(old.GetOrientationDegrees()) < 1e-6, "rotation not handled"
pin_xy = {}
for n in range(1, 41):
    y = -24.13 + (n - 1) * 2.54 if n <= 20 else 24.13 - (n - 21) * 2.54
    s = -1 if n <= 20 else 1
    pin_xy[n] = (s, y)

b.Remove(old)

added = 0
tol = 0.02
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_TRACK":
        continue
    for e in (t.GetStart(), t.GetEnd()):
        dx = (e.x - pos.x) / 1e6; dy = (e.y - pos.y) / 1e6
        for n, (s, y) in pin_xy.items():
            if abs(dx - s * 8.89) < tol and abs(dy - y) < tol:
                if nets.get(str(n), (None,))[0] is None or t.GetNetCode() != nets[str(n)][0].GetNetCode():
                    continue
                st = pcbnew.PCB_TRACK(b)
                st.SetStart(e)
                st.SetEnd(pcbnew.VECTOR2I(pos.x + int(s * SLOT_X * 1e6), e.y))
                st.SetWidth(t.GetWidth()); st.SetLayer(t.GetLayer()); st.SetNet(t.GetNet())
                b.Add(st); added += 1
                print(f"stub pin {n} {t.GetNetname()} on {pcbnew.LayerName(t.GetLayer())}")


# --- Reroute the tracks that the wider FlexyPin footprint now blocks ---
# Coordinates are relative to the Pico centre (orientation 0). "remove" lists
# segments by their two ends; "add" is a polyline drawn with the removed
# track's width. Outer lanes are at x = +-14.0 (F.Cu) and +-14.2 (B.Cu),
# clear of the solder tabs (outer edge +-12.87).
REROUTE = [
    ("/discrete_input7/GPIO", "F.Cu",
     [((-12.42, 26.17), (-12.42, 1.46)), ((-12.42, 1.46), (-9.69, -1.27))],
     [(-9.69, -1.27), (-13.0, -1.27), (-14.0, -0.27), (-14.0, 24.59), (-12.42, 26.17)]),
    ("/new_continuous1/ADC", "B.Cu",
     [((-16.91, 7.70), (-9.07, -0.14)), ((-9.07, -0.14), (7.76, -0.14))],
     [(-16.91, 7.70), (-14.2, 4.99), (-14.2, 0.8), (-13.26, -0.14), (7.76, -0.14)]),
    ("/discrete_input6/GPIO", "F.Cu",
     [((10.68, 0.13), (13.07, -2.26)), ((13.07, -2.26), (13.07, -5.26)), ((13.07, -5.26), (15.26, -7.45))],
     [(10.68, 0.13), (13.0, 0.13), (14.0, -0.87), (14.0, -6.19), (15.26, -7.45)]),
    ("/discrete_input5/GPIO", "F.Cu",
     [((16.17, -20.60), (10.67, -15.10))],
     [(16.17, -20.60), (14.2, -18.63), (14.2, -16.04), (13.26, -15.10), (10.67, -15.10)]),
    ("/new_continuous/ADC", "B.Cu",
     [((16.66, 3.96), (8.89, -3.81)), ((8.89, -3.81), (10.57, -3.81))],
     [(16.66, 3.96), (14.2, 1.5), (14.2, -2.61), (13.0, -3.81), (12.17, -3.81)]),
    ("/new_continuous/GPIO_BUTTON", "B.Cu",
     [((16.21, 11.13), (8.89, 3.81)), ((8.89, 3.81), (10.57, 3.81))],
     [(16.21, 11.13), (14.2, 9.12), (14.2, 5.01), (13.0, 3.81), (12.17, 3.81)]),
    ("/new_continuous/GPIO_LED", "B.Cu",
     [((15.76, 18.30), (8.89, 11.43)), ((8.89, 11.43), (10.57, 11.43))],
     [(15.76, 18.30), (14.2, 16.74), (14.2, 12.63), (13.0, 11.43), (12.17, 11.43)]),
    ("/new_continuous1/GPIO_LED", "B.Cu",
     [((-16.50, 52.26), (12.12, 23.64)), ((12.12, 23.64), (12.12, 17.20)),
      ((12.12, 17.20), (8.89, 13.97)), ((8.89, 13.97), (10.57, 13.97))],
     [(-16.50, 52.26), (8.7, 27.06), (8.7, 15.17), (9.9, 13.97)]),
    ("/discrete_input8/GPIO", "F.Cu",
     [((23.75, 24.09), (12.22, 12.56)), ((12.22, 12.56), (2.63, 12.56))],
     [(23.75, 24.09), (14.0, 14.34), (14.0, 13.7), (12.86, 12.56), (2.63, 12.56)]),
]

def rel(p):
    return ((p.x - pos.x) / 1e6, (p.y - pos.y) / 1e6)

def near(a, b):
    return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol

def at(p):
    return pcbnew.VECTOR2I(pos.x + int(round(p[0] * 1e6)), pos.y + int(round(p[1] * 1e6)))

for netname, layer, remove, add in REROUTE:
    lid = b.GetLayerID(layer)
    width = None; net = None; ends = []
    for a, c in remove:
        hit = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == netname
               and t.GetLayer() == lid and ((near(rel(t.GetStart()), a) and near(rel(t.GetEnd()), c))
                                            or (near(rel(t.GetStart()), c) and near(rel(t.GetEnd()), a)))]
        if not hit:
            raise SystemExit(f"segment not found: {netname} {a}-{c}")
        for t in hit:
            width = width or t.GetWidth(); net = t.GetNet()
            ends += [t.GetStart(), t.GetEnd()]
            b.Remove(t)
    def snap(p):
        # reuse the exact coordinates of an original track end (the table is rounded)
        for e in ends:
            if near(rel(e), p):
                return pcbnew.VECTOR2I(e.x, e.y)
        return at(p)
    pts = [snap(p) for p in add]
    for p0, p1 in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(p0); t.SetEnd(p1); t.SetWidth(width); t.SetLayer(lid); t.SetNet(net)
        b.Add(t)
    print("rerouted", netname)

# GNDA (pin 33): the old pin had a 0.08 mm jog plus a track running outwards
# through where the new pads are. Drop the jog and both stubs, and start the
# outward track at the slot instead.
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_TRACK" or t.GetNetname() != "GNDA":
        continue
    a, c = rel(t.GetStart()), rel(t.GetEnd())
    if near(a, (8.89, -6.27)) or near(c, (8.89, -6.27)) or        (near(a, (8.89, -6.35)) and near(c, (SLOT_X, -6.35))):
        b.Remove(t)
    elif near(a, (8.89, -6.35)) and near(c, (12.61, -6.35)):
        t.SetStart(pcbnew.VECTOR2I(pos.x + int(SLOT_X * 1e6), t.GetStart().y))
print("tidied GNDA at pin 33")

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print("swapped A1, stubs added:", added)
