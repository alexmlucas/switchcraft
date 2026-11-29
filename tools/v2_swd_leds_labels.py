"""Hardware v2, step 2 (one-off, run once on the board after swap_pico_flexypin.py):

- refresh A1 from switchcraft:RaspberryPi_Pico_FlexyPin (now with the three
  SWD FlexyPins D1-D3) and connect SWCLK / GND / SWDIO
- add J1, a right-angle 1x03 2.54 mm header straight below the debug pins
  (pins point towards the bottom edge), with silk labels
- move new_continuous1/GPIO_BUTTON (B.Cu) between the Pico's debug tabs and J1,
  and discrete_input7 (F.Cu) below J1's pads
- turn D2 and D19 round so their cathodes face the Pico like the other LEDs,
  and reroute their two nets (cathode on F.Cu, anode on B.Cu)
- show the reference of every resistor (R2, R3, R5, R6 were hidden)

Run with KiCad's Python:
  "C:/Program Files/KiCad/10.0/bin/python.exe" tools/v2_swd_leds_labels.py
"""
import os, pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, "..", "electronics", "switchcraft")
PCB = os.path.join(PRJ, "switchcraft.kicad_pcb")
J1_UUID = "c916af68-6a6c-47ce-9120-41c5e467b794"   # J1 in switchcraft.kicad_sch
KISYS = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
tol = 0.02
MM = lambda v: int(round(v * 1e6))

b = pcbnew.LoadBoard(PCB)
if b.FindFootprintByReference("J1"):
    raise SystemExit("J1 already exists: this step has been run")


def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


def track(p0, p1, layer, netname, w=0.25):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(MM(p0[0]), MM(p0[1])))
    t.SetEnd(pcbnew.VECTOR2I(MM(p1[0]), MM(p1[1])))
    t.SetWidth(MM(w))
    t.SetLayer(b.GetLayerID(layer))
    t.SetNet(net(netname))
    b.Add(t)


def poly(pts, layer, netname, w=0.25):
    for p0, p1 in zip(pts, pts[1:]):
        track(p0, p1, layer, netname, w)


def near(p, q):
    return abs(p.x / 1e6 - q[0]) < tol and abs(p.y / 1e6 - q[1]) < tol


def remove(netname, layer, a, c):
    lid = b.GetLayerID(layer)
    hit = [t for t in b.GetTracks()
           if t.GetClass() == "PCB_TRACK" and t.GetNetname() == netname and t.GetLayer() == lid
           and ((near(t.GetStart(), a) and near(t.GetEnd(), c)) or (near(t.GetStart(), c) and near(t.GetEnd(), a)))]
    if not hit:
        raise SystemExit(f"not found: {netname} {layer} {a}-{c}")
    for t in hit:
        b.Remove(t)


# ---- A1: refresh footprint from the library, keep everything else ----
old = b.FindFootprintByReference("A1")
P = old.GetPosition()
px, py = P.x / 1e6, P.y / 1e6
assert abs(old.GetOrientationDegrees()) < 1e-6
new = pcbnew.FootprintLoad(os.path.join(PRJ, "switchcraft.pretty"), "RaspberryPi_Pico_FlexyPin")
new.SetFPID(pcbnew.LIB_ID("switchcraft", "RaspberryPi_Pico_FlexyPin"))
new.SetReference("A1")
new.SetValue(old.GetValue())
new.SetPath(old.GetPath())
new.SetSheetname(old.GetSheetname())
new.SetSheetfile(old.GetSheetfile())
for f in old.GetFields():
    for nf in new.GetFields():
        if nf.GetName() == f.GetName() and f.GetName() in ("Datasheet", "Description"):
            nf.SetText(f.GetText())
keep = {p.GetNumber(): (p.GetNet(), p.GetPinFunction(), p.GetPinType()) for p in old.Pads() if p.GetNumber()}
b.Add(new)
new.SetPosition(P)
new.SetOrientation(old.GetOrientation())
swd = {"D1": ("/SWCLK", "SWCLK", "input"), "D2": ("GND", "GND", "passive"), "D3": ("/SWDIO", "SWDIO", "bidirectional")}
for p in new.Pads():
    n = p.GetNumber()
    if n in keep:
        p.SetNet(keep[n][0]); p.SetPinFunction(keep[n][1]); p.SetPinType(keep[n][2])
    elif n in swd:
        p.SetNet(net(swd[n][0])); p.SetPinFunction(swd[n][1]); p.SetPinType(swd[n][2])
b.Remove(old)

# ---- J1: right-angle SWD header below the debug pins ----
HY = 30.48                      # pad row, from the Pico centre
j = pcbnew.FootprintLoad(os.path.join(KISYS, "Connector_PinHeader_2.54mm.pretty"), "PinHeader_1x03_P2.54mm_Horizontal")
j.SetFPID(pcbnew.LIB_ID("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Horizontal"))
j.SetReference("J1")
j.SetValue("SWD")
j.SetPath(pcbnew.KIID_PATH("/" + J1_UUID))
b.Add(j)
j.SetOrientationDegrees(270)    # pins point towards the board's bottom edge
j.SetPosition(pcbnew.VECTOR2I(MM(px + 2.54), MM(py + HY)))   # pad 1 right, pad 3 left
jn = {"1": "/SWDIO", "2": "GND", "3": "/SWCLK"}
for p in j.Pads():
    p.SetNet(net(jn[p.GetNumber()]))
j.Reference().SetPosition(pcbnew.VECTOR2I(MM(px + 9.0), MM(py + HY)))
j.Reference().SetTextAngleDegrees(0)
j.Value().SetVisible(False)
for fld in j.GetFields():
    if fld.GetName() == "Datasheet":
        fld.SetText("")
    if fld.GetName() == "Description":
        fld.SetText("Right-angle 3-pin Dupont header for SWD (Raspberry Pi Debug Probe). Pin 3 SWCLK, 2 GND, 1 SWDIO: "
                    "pin order follows the Pico's debug pads left to right on the board.")
# silk labels: SWCLK left of pin 3, SWDIO right of pin 1, GND between the Pico's GND tab and pin 2
for name, x, y, just in (("SWCLK", -4.0, HY, pcbnew.GR_TEXT_H_ALIGN_RIGHT),
                         ("SWDIO", 4.0, HY, pcbnew.GR_TEXT_H_ALIGN_LEFT),
                         ("GND", 0, 28.75, pcbnew.GR_TEXT_H_ALIGN_CENTER)):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(name)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
    t.SetTextThickness(MM(0.12))
    t.SetHorizJustify(just)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetPosition(pcbnew.VECTOR2I(MM(px + x), MM(py + y)))
    b.Add(t)
for x, n in ((-2.54, "/SWCLK"), (0, "GND"), (2.54, "/SWDIO")):
    track((px + x, py + 27.17), (px + x, py + HY), "F.Cu", n)

R = lambda x, y: (px + x, py + y)

# ---- discrete_input7 (F.Cu) crossed the gap between the debug tabs and J1: take it below J1's pads ----
remove("/discrete_input7/GPIO", "F.Cu", R(-12.42, 26.17), R(-10.0, 28.59))
remove("/discrete_input7/GPIO", "F.Cu", R(-10.0, 28.59), R(13.74, 28.59))
poly([R(-12.42, 26.17), R(-6.43, 32.16), R(10.17, 32.16), R(13.74, 28.59)], "F.Cu", "/discrete_input7/GPIO")

# ---- GPIO_BUTTON of the second analog input: pass between debug tabs and J1 ----
remove("/new_continuous1/GPIO_BUTTON", "B.Cu", R(-16.06, 44.67), R(7.76, 20.86))
poly([R(-16.06, 44.67), R(-6.0, 34.61), R(-6.0, 30.0), R(-4.75, 28.75), R(5.0, 28.75), R(7.76, 25.99), R(7.76, 20.86)],
     "B.Cu", "/new_continuous1/GPIO_BUTTON")


# ---- D2 and D19: cathode towards the Pico, like the other LEDs ----
def turn(ref, deg, pad1_at):
    f = b.FindFootprintByReference(ref)
    rp = f.Reference().GetPosition()
    f.SetOrientationDegrees(deg)
    f.SetPosition(pcbnew.VECTOR2I(MM(pad1_at[0]), MM(pad1_at[1])))
    f.Reference().SetPosition(rp)
    f.Reference().SetTextAngleDegrees(0)


turn("D2", 180, (122.06, 135.0))
remove("Net-(D2-K)", "B.Cu", (119.52, 138.33), (119.52, 135.00))
remove("Net-(D2-K)", "B.Cu", (117.05, 140.80), (119.52, 138.33))
poly([(117.05, 140.80), (122.06, 135.79), (122.06, 135.0)], "F.Cu", "Net-(D2-K)")
remove("/new_continuous1/GPIO_LED", "B.Cu", (122.06, 135.0), (123.70, 135.0))
remove("/new_continuous1/GPIO_LED", "B.Cu", (123.70, 135.0), (148.90, 109.80))
poly([(119.52, 135.0), (120.79, 133.73), (124.97, 133.73), (148.90, 109.80)], "B.Cu", "/new_continuous1/GPIO_LED")

turn("D19", 0, (158.37, 135.0))
remove("Net-(D19-K)", "B.Cu", (160.91, 135.0), (160.91, 138.32))
remove("Net-(D19-K)", "B.Cu", (160.91, 138.32), (163.39, 140.80))
poly([(163.39, 140.80), (158.37, 135.78), (158.37, 135.0)], "F.Cu", "Net-(D19-K)")
remove("/new_continuous/GPIO_LED", "B.Cu", (158.37, 135.0), (155.96, 132.59))
poly([(160.91, 135.0), (159.64, 133.73), (157.10, 133.73), (155.96, 132.59)], "B.Cu", "/new_continuous/GPIO_LED")

# ---- resistor labels: show every reference, in the body like R7-R16 ----
style = b.FindFootprintByReference("R7").Reference()
for f in b.GetFootprints():
    if f.GetReference().startswith("R"):
        r = f.Reference()
        if not r.IsVisible():
            pads = [p.GetPosition() for p in f.Pads()]
            r.SetVisible(True)
            r.SetLayer(pcbnew.F_SilkS)
            r.SetTextSize(style.GetTextSize())
            r.SetTextThickness(style.GetTextThickness())
            r.SetPosition(pcbnew.VECTOR2I((pads[0].x + pads[1].x) // 2, (pads[0].y + pads[1].y) // 2))
            r.SetTextAngleDegrees(0)
            print("label shown:", f.GetReference())

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print("done")
