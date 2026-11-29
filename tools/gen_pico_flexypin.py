"""Generate a Raspberry Pi Pico footprint that uses Solder Party FlexyPins.

Pad geometry is taken from Solder Party's FlexyPin library and their
rpi_pico_flexypin adapter (github.com/solderparty/flexypin,
github.com/solderparty/flexypin_adapters_hw): for each castellated pin there
is a plated oval slot that the pin passes through, at the module edge, and a
rectangular solder tab just outside it. Both pads carry the pin number.

Origin and pin positions match KiCad's Module:RaspberryPi_Pico_Common_*
footprints (centre of the module, pin 1 at -8.89, -24.13, USB end at the
top), so the swap keeps the placement.

The three SWD debug pads on the USB-far end (D1 SWCLK, D2 GND, D3 SWDIO, at
x = -2.54, 0, 2.54, as in KiCad's RaspberryPi_Pico_SMD) get FlexyPins too,
turned 90 degrees: slot at the module end, tab beyond it.

Run: python tools/gen_pico_flexypin.py  (writes into electronics/switchcraft/switchcraft.pretty)
"""
import os, uuid

NAME = "RaspberryPi_Pico_FlexyPin"
PITCH = 2.54
ROW = 8.89            # pin row, from centre
SLOT_X = 10.57        # oval slot centre (module edge is at 10.5)
TAB_X = 12.17         # solder tab centre (Solder Party: 12.12, 1.3 long; made 0.1 longer outward
                      # so the ring round the tail hole is 0.15 mm, the hole itself is where theirs is)
W, H = 21.0, 51.0     # module size

def u():
    return str(uuid.uuid4())

def pin_y(n):
    return -24.13 + (n - 1) * PITCH if n <= 20 else 24.13 - (n - 21) * PITCH

def line(x1, y1, x2, y2, layer, w):
    return (f'\t(fp_line (start {x1:g} {y1:g}) (end {x2:g} {y2:g})\n'
            f'\t\t(stroke (width {w:g}) (type solid)) (layer "{layer}") (uuid "{u()}"))\n')

def rect(x1, y1, x2, y2, layer, w):
    return (line(x1, y1, x2, y1, layer, w) + line(x2, y1, x2, y2, layer, w) +
            line(x2, y2, x1, y2, layer, w) + line(x1, y2, x1, y1, layer, w))

out = []
out.append(f'(footprint "{NAME}"\n\t(version 20241229)\n\t(generator "gen_pico_flexypin.py")\n'
           '\t(layer "F.Cu")\n'
           '\t(descr "Raspberry Pi Pico / Pico W / Pico 2, held by 43 Solder Party FlexyPins in the castellations (40 pins + 3 SWD debug pads) (module sits flat on the board, removable). '
           'Pad sizes from Solder Party FlexyPin library and rpi_pico_flexypin adapter. https://www.solder.party/docs/flexypin/")\n'
           '\t(tags "raspberry pi pico rp2040 flexypin castellated removable")\n')
def prop(name, val, x, y, layer, hide=False):
    return (f'\t(property "{name}" "{val}" (at {x:g} {y:g} 0) (layer "{layer}")'
            + (' (hide yes)' if hide else '') + f' (uuid "{u()}")\n'
            '\t\t(effects (font (size 1 1) (thickness 0.15))))\n')
out.append(prop("Reference", "REF**", 0, -27.2, "F.SilkS"))
out.append(prop("Value", NAME, 0, 29.8, "F.Fab"))
out.append(prop("Datasheet", "https://datasheets.raspberrypi.com/pico/pico-datasheet.pdf", 0, 0, "F.Fab", True))
out.append(prop("Description", "Raspberry Pi Pico on FlexyPins", 0, 0, "F.Fab", True))
out.append('\t(attr through_hole)\n\t(duplicate_pad_numbers_are_jumpers yes)\n')

# Fab: module outline, USB connector, pin 1 corner
out.append(rect(-W/2, -H/2, W/2, H/2, "F.Fab", 0.1))
out.append(rect(-4, -H/2 - 1.3, 4, -H/2 + 4.0, "F.Fab", 0.1))
out.append(line(-W/2, -H/2 + 1.5, -W/2 + 1.5, -H/2, "F.Fab", 0.1))
out.append(f'\t(fp_text user "${{REFERENCE}}" (at 0 0 0) (layer "F.Fab") (uuid "{u()}")\n'
           '\t\t(effects (font (size 1 1) (thickness 0.15))))\n')
out.append(f'\t(fp_text user "USB" (at 0 -21.5 0) (layer "F.Fab") (uuid "{u()}")\n'
           '\t\t(effects (font (size 1 1) (thickness 0.15))))\n')

# Silk: module outline between the pin rows (top and bottom edges), pin 1 mark
sx = 13.25
out.append(line(-sx, -H/2 - 0.1, sx, -H/2 - 0.1, "F.SilkS", 0.12))
out.append(line(-sx, H/2 + 0.1, -4.0, H/2 + 0.1, "F.SilkS", 0.12))   # gap for the SWD pins
out.append(line(4.0, H/2 + 0.1, sx, H/2 + 0.1, "F.SilkS", 0.12))
out.append(line(-sx, -H/2 - 0.1, -sx, -25.0, "F.SilkS", 0.12))
out.append(line(sx, -H/2 - 0.1, sx, -25.0, "F.SilkS", 0.12))
out.append(line(-sx, H/2 + 0.1, -sx, 25.0, "F.SilkS", 0.12))
out.append(line(sx, H/2 + 0.1, sx, 25.0, "F.SilkS", 0.12))
out.append(f'\t(fp_circle (center -14.1 -24.13) (end -13.85 -24.13)\n'
           f'\t\t(stroke (width 0.5) (type solid)) (fill no) (layer "F.SilkS") (uuid "{u()}"))\n')

# Courtyard
out.append(rect(-13.6, -H/2 - 1.6, 13.6, H/2 + 0.5, "F.CrtYd", 0.05))  # replaced below
out.pop()
SWD_SLOT_Y = H/2 + (SLOT_X - W/2)   # 25.57: same overhang past the edge as the side pins
SWD_TAB_Y = SWD_SLOT_Y + (TAB_X - SLOT_X)
cy = SWD_TAB_Y + 0.7 + 0.35
out.append(''.join(line(*a, "F.CrtYd", 0.05) for a in (
    (-13.6, -H/2 - 1.6, 13.6, -H/2 - 1.6), (13.6, -H/2 - 1.6, 13.6, H/2 + 0.5),
    (13.6, H/2 + 0.5, 3.6, H/2 + 0.5), (3.6, H/2 + 0.5, 3.6, cy), (3.6, cy, -3.6, cy),
    (-3.6, cy, -3.6, H/2 + 0.5), (-3.6, H/2 + 0.5, -13.6, H/2 + 0.5), (-13.6, H/2 + 0.5, -13.6, -H/2 - 1.6))))

# Pads
for n in range(1, 41):
    y = pin_y(n)
    s = -1 if n <= 20 else 1
    out.append(f'\t(pad "{n}" thru_hole oval (at {s*SLOT_X:g} {y:g}) (size 2 0.95)\n'
               f'\t\t(drill oval 1.7 0.65) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{u()}"))\n')
    out.append(f'\t(pad "{n}" thru_hole rect (at {s*TAB_X:g} {y:g}) (size 1.4 0.9)\n'
               f'\t\t(drill 0.6 (offset {s*0.25:g} 0)) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{u()}"))\n')

# SWD debug pads
for n, x in (("D1", -2.54), ("D2", 0), ("D3", 2.54)):
    out.append(f'\t(pad "{n}" thru_hole oval (at {x:g} {SWD_SLOT_Y:g} 270) (size 2 0.95)\n'
               f'\t\t(drill oval 1.7 0.65) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{u()}"))\n')
    out.append(f'\t(pad "{n}" thru_hole rect (at {x:g} {SWD_TAB_Y:g} 270) (size 1.4 0.9)\n'
               f'\t\t(drill 0.6 (offset 0.25 0)) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{u()}"))\n')

# Clearance holes for the USB connector's legs (same as KiCad's Pico footprints)
for x, y, d in ((-2.725, -24, 2.2), (2.725, -24, 2.2), (-2.425, -20.97, 1.85), (2.425, -20.97, 1.85)):
    out.append(f'\t(pad "" np_thru_hole circle (at {x:g} {y:g}) (size {d:g} {d:g}) (drill {d:g})\n'
               f'\t\t(layers "*.Cu" "*.Mask") (uuid "{u()}"))\n')

out.append('\t(model "${KICAD10_3DMODEL_DIR}/Module.3dshapes/RaspberryPi_Pico.step"\n'
           '\t\t(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
out.append(')\n')

here = os.path.dirname(os.path.abspath(__file__))
dst = os.path.join(here, "..", "electronics", "switchcraft", "switchcraft.pretty")
os.makedirs(dst, exist_ok=True)
with open(os.path.join(dst, NAME + ".kicad_mod"), "w", newline="\n") as f:
    f.write("".join(out))
print("wrote", os.path.normpath(os.path.join(dst, NAME + ".kicad_mod")))
