"""Generate the rev A PCB floorplan: 4-layer stackup, outline, M3 holes, fiducials, placed footprints with nets,
ground planes, keep-outs, net classes and layout DRC rules.  Tracks are not routed here.

Run:  python3 pcbgen.py   (reads ../out/esp32-dongle.net, writes ../esp32-dongle.kicad_pcb, .kicad_pro, .kicad_dru)
"""
import json
import math
import os
import re
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, first  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FPLIB = "/usr/share/kicad/footprints"
MM = pcbnew.FromMM

# ------------------------------------------------------------------ board size and stackup
W = 30.5          # width across the board (x)
L = 68.5          # length from the plug edge (y = 0) to the jack edge (zone D resets it)
THICK = 0.8       # set by the straddle-mount USB-C plug; confirm against the chosen plug's drawing
CORNER = 2.0

# ------------------------------------------------------------------ netlist
net_tree = parse(open(os.path.join(ROOT, "out", "esp32-dongle.net"), encoding="utf-8").read())[0]
comps = {}
for c in find(first(net_tree, "components"), "comp"):
    f = first(c, "footprint")
    comps[first(c, "ref")[1]] = {"value": first(c, "value")[1], "fp": f[1] if f else ""}
pin_net = {}
for n in find(first(net_tree, "nets"), "net"):
    name = first(n, "name")[1]
    name = name.rsplit("/", 1)[-1] if name.startswith("/") else name
    for nd in find(n, "node"):
        pin_net[(first(nd, "ref")[1], first(nd, "pin")[1])] = name

board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
ds = board.GetDesignSettings()
ds.SetBoardThickness(MM(THICK))

nets = {}


def net(name):
    if name not in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
    return nets[name]


for nm in sorted(set(pin_net.values())):
    if not nm.startswith("unconnected-"):
        net(nm)


# ------------------------------------------------------------------ placeholder footprints (jacks)
def placeholder_jack(name, w, d, front, pads, pegs, note):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("dongle", name))
    for pname, x, y in pads:
        p = pcbnew.PAD(fp)
        p.SetNumber(pname)
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        p.SetLayerSet(pcbnew.PAD.SMDMask())
        p.SetSize(pcbnew.VECTOR2I(MM(2.0), MM(2.0)))
        p.SetPos0(pcbnew.VECTOR2I(MM(x), MM(y)))
        p.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        fp.Add(p)
    for x, y, dia in pegs:
        p = pcbnew.PAD(fp)
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
        p.SetSize(pcbnew.VECTOR2I(MM(dia), MM(dia)))
        p.SetDrillSize(pcbnew.VECTOR2I(MM(dia), MM(dia)))
        p.SetPos0(pcbnew.VECTOR2I(MM(x), MM(y)))
        p.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        fp.Add(p)
    for layer, e, wd in ((pcbnew.F_CrtYd, 0.25, 0.05), (pcbnew.F_Fab, 0.0, 0.1), (pcbnew.F_SilkS, 0.12, 0.12)):
        r = pcbnew.FP_SHAPE(fp)
        r.SetShape(pcbnew.SHAPE_T_RECT)
        r.SetStart0(pcbnew.VECTOR2I(MM(-w / 2 - e), MM(front - e)))
        r.SetEnd0(pcbnew.VECTOR2I(MM(w / 2 + e), MM(front + d + e)))
        r.SetLayer(layer)
        r.SetWidth(MM(wd))
        fp.Add(r)
    t = pcbnew.FP_TEXT(fp)
    t.SetText(note)
    t.SetLayer(pcbnew.F_Fab)
    t.SetTextSize(pcbnew.VECTOR2I(MM(0.6), MM(0.6)))
    t.SetPos0(pcbnew.VECTOR2I(0, MM(front + d / 2)))
    fp.Add(t)
    return fp


def load_fp(ref):
    if ref == "J21":   # 3.5 mm TRS + isolated detect: envelope of the CUI SJ2-3593D-SMT, pads renamed
        return placeholder_jack("Jack_3.5mm_TRS_Det_PLACEHOLDER", 11.2, 20.6, -9.0,
                                [("T", -3.7, 5.8), ("R", 3.7, -1.7), ("S", -3.7, -3.6), ("D1", 3.7, -4.5),
                                 ("D2", 0.75, 9.8)], [(0, -2.5, 1.2), (0, 4.5, 1.6)],
                                "PLACEHOLDER 3.5mm TRS+detect")
    if ref == "J20":   # 4.4 mm Pentaconn: no verified drawing yet, 12 x 22 mm envelope
        return placeholder_jack("Jack_4.4mm_Pentaconn_PLACEHOLDER", 12.0, 22.0, -11.0,
                                [("T", -4.0, 7.0), ("R1", 4.0, -2.0), ("R2", -4.0, -4.0), ("R3", 4.0, 3.0),
                                 ("S", -4.0, 1.5), ("D1", 4.0, 8.0), ("D2", -4.0, 9.8)],
                                [(0, -3.0, 1.3), (0, 5.0, 1.6)], "PLACEHOLDER 4.4mm Pentaconn")
    if ref == "J1":
        lib, name = "Connector_USB", "USB_C_Plug_Molex_105444"
    else:
        lib, name = comps[ref]["fp"].split(":")
    fp = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
    if fp is None:
        raise RuntimeError("footprint %s:%s not found for %s" % (lib, name, ref))
    return fp


# USB-C plug pads that the 2.0 symbol does not list (both orientations of VBUS/GND are the same nets)
EXTRA = {("J1", "A9"): "VBUS_IN", ("J1", "B4"): "VBUS_IN", ("J1", "B9"): "VBUS_IN",
         ("J1", "A12"): "GND", ("J1", "B1"): "GND", ("J1", "B12"): "GND"}

fps = {}
for ref in comps:
    fp = load_fp(ref)
    fp.SetReference(ref)
    fp.SetValue(comps[ref]["value"])
    for pad in fp.Pads():
        n = pin_net.get((ref, pad.GetNumber())) or EXTRA.get((ref, pad.GetNumber()))
        if n and not n.startswith("unconnected-"):
            pad.SetNet(net(n))
    board.Add(fp)
    fps[ref] = fp


# ------------------------------------------------------------------ placement helpers
def place(ref, x, y, rot=0, bottom=False):
    fp = fps[ref]
    if bottom and not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))


def pad_xy(ref, num):
    for p in fps[ref].Pads():
        if p.GetNumber() == num:
            v = p.GetPosition()
            return v.x / 1e6, v.y / 1e6
    raise KeyError((ref, num))


def near(ref, ic, pin, dist=1.6, along=0.0):
    """Place a two-terminal part just outside IC pin `pin`, its long axis pointing away from the IC."""
    cx, cy = (v / 1e6 for v in (fps[ic].GetPosition().x, fps[ic].GetPosition().y))
    px, py = pad_xy(ic, pin)
    dx, dy = px - cx, py - cy
    if abs(dx) > abs(dy):      # left/right side
        s = 1 if dx > 0 else -1
        place(ref, px + s * dist, py + along, 0)
    else:                      # top/bottom side
        s = 1 if dy > 0 else -1
        place(ref, px + along, py + s * dist, 90)


# ================================================================== zone A (y 0-20.5): plug, protection, MCU, RF, power entry
place("J1", W / 2, 0.96, 0)                 # Dwgs "PCB Edge" line at local y = -0.96 lands on the board edge
place("H1", 3.6, 4.2)
place("H2", W - 3.6, 4.2)
place("U1", W / 2, 5.3, 90)                 # USBLC6 straight behind the plug's D+/D- pins
place("R1", 11.4, 3.7, 90)
place("D25", 10.3, 3.7, 90)
place("C1", 18.6, 3.7, 90)
place("R9", 19.7, 3.7, 90)
place("C16", 21.6, 4.0, 90)
# load switch + buck on the right: tight switching loop, far from the analog end
place("U2", 25.0, 9.6, 0)
place("R3", 20.9, 9.6, 90)
place("R4", 22.0, 9.6, 90)
place("C2", 28.6, 9.6, 90)
place("C3", 25.0, 12.6, 0)
place("C4", 21.4, 13.0, 90)
place("U3", 25.0, 15.2, 0)
place("L1", 27.9, 15.4, 90)
place("R2", 23.0, 16.9, 0)
place("C5", 27.4, 18.3, 0)
place("C6", 24.0, 18.7, 0)
# ESP32-S3 rotated 90: RF pin 1 bottom-left (to the antenna), XTAL on the left, USB on the right, I2S/I2C at the bottom
place("U10", 11.0, 12.8, 90)
near("C34", "U10", "46", 1.6)
near("C35", "U10", "55", 1.6)
near("C32", "U10", "2", 1.6)
near("C33", "U10", "20", 1.6)
near("C36", "U10", "29", 1.6)
place("C30", 8.6, 7.8, 0)
place("C31", 11.4, 7.8, 0)
place("Y1", 4.6, 14.3, 0)
place("C38", 4.6, 12.3, 0)
place("C39", 4.6, 16.3, 0)
place("R30", 4.8, 8.8, 0)
place("C37", 4.8, 9.9, 0)
place("R53", 11.8, 18.4, 90)
place("R36", 10.0, 18.4, 90)
place("R35", 13.0, 18.4, 90)
# antenna on the left edge below the S3, feed short to pin 1; ground cleared under it (rule area below)
place("AE1", 1.6, 21.4, 90)
place("C41", 4.4, 19.4, 0)
place("L10", 4.4, 20.5, 0)
place("C42", 4.4, 21.6, 0)
# status LED next to the S3's LED pins
place("D1", 18.6, 19.0, 0)
place("R31", 16.9, 15.8, 90)
place("R32", 18.0, 15.8, 90)
place("R33", 19.1, 15.8, 90)

# ================================================================== zone B (y 20.5-30): translators, LDOs, clocks, button
place("U31", 8.2, 25.6, 0)                 # SN74AXC4T245: A (3.3 V) pins left, B (1.8 V) pins right
place("C73", 5.4, 22.2, 0)
place("C74", 11.0, 22.2, 0)
place("R51", 3.0, 26.4, 90)
place("R52", 3.0, 28.4, 90)
place("R50", 12.9, 27.8, 90)
place("R42", 12.9, 25.4, 90)
# oscillators on the centre line, straight above the boundary between the two channel cells
place("X1", 15.0, 27.4, 0)
place("X2", 18.6, 27.4, 0)
place("C70", 15.0, 24.6, 0)
place("C71", 18.6, 24.6, 0)
place("C72", 16.8, 24.9, 90)
place("U30", 16.8, 22.45, 0)
place("R40", 15.0, 29.9, 0)
place("R41", 18.6, 29.9, 0)
# clock LDO (U9) and logic LDO (U6) with their filters
place("U9", 13.4, 22.0, 0)
place("C23", 13.4, 23.4, 0)
place("C22", 13.0, 20.9, 0)
place("R12", 11.2, 20.9, 0)
place("FB11", 9.2, 20.9, 0)
place("U6", 4.8, 29.4, 0)
place("C14", 6.4, 29.4, 90)
place("C13", 3.0, 30.0, 90)
place("FB6", 1.4, 30.0, 90)
# DAC I2C translator and pulls
place("U32", 21.9, 22.2, 0)
for i, ref in enumerate(("R44", "R45", "R46", "R47")):
    place(ref, 20.7 + 1.1 * i, 24.6, 90)
place("R43", 21.2, 26.9, 90)
place("C75", 22.3, 26.9, 90)
# VP: shared reverse-blocking pre-filter, one 3.6 V LDO per channel (outputs run to each DAC's VP pin on L3)
place("D26", 22.6, 29.0, 0)
place("FB7", 20.6, 29.0, 90)
place("R7", 23.4, 26.9, 90)
# button on the right long edge, actuator facing out
place("SW1", 27.9, 25.0, 90)
# jack-detect pulls and series resistors, beside the jacks' detect pins
place("R37", 26.8, 45.6, 0)
place("R54", 24.6, 45.6, 0)
place("R38", 3.4, 45.6, 0)
place("R55", 5.6, 45.6, 0)

# ================================================================== zone C: two identical channel cells, 15 mm apart
DY = 39.8          # DAC centre y


def channel(x0, dac, c0, va_ldo, va_fb, va_r, va_cin, va_cout, cp_ldo, cp_fb, cp_r, cp_cin, cp_cout,
            vp_ldo, vp_cin, bclk_r=None, ws_r=None):
    """One channel cell, 15 mm wide, DAC in the middle; the R cell is the L cell moved 15 mm (no mirroring)."""
    cx = x0 + 7.5
    P = lambda ref, dx, dy, rot=0: place(ref, cx + dx, DY + dy, rot)  # noqa: E731
    c = ["C%d" % (c0 + i) for i in range(15)]
    P(dac, 0, 0)
    # left: VD, VA, FILT+/-, -VA (analog reference side), smallest caps nearest the pins
    P(c[1], -4.1, -1.7)        # VD 100n
    P(c[14], -4.1, -0.56)      # VA 100n
    P(c[2], -4.1, 0.56)        # VA 2.2u
    P(c[4], -4.1, 1.7)         # -VA 2.2u
    P(c[3], -6.4, -1.75, 90)   # FILT+ 15u 0603 (to VA)
    P(c[5], -6.4, 1.75, 90)    # FILT- 15u 0603 (to -VA)
    P(c[6], -3.4, 3.9)         # VA flying cap (pins 10/11)
    # right: charge pump and VP
    P(c[12], 4.1, -1.7)        # VP 100n
    P(c[7], 4.1, -0.56)        # VCP 2.2u
    P(c[10], 4.1, 0.56)        # FLYP-FLYC
    P(c[8], 4.1, 1.7)          # VCP_FILT+
    P(c[13], 6.4, -1.9, 90)    # VP 4.7u 0805
    P(c[11], 6.5, 1.75, 90)    # FLYC-FLYN
    P(c[9], 3.4, 3.9)          # VCP_FILT-
    # top: VL, and (master only) the SCLK/LRCK source resistors on their pins
    P(c[0], 3.4, -3.9)         # VL 100n
    if bclk_r:
        P(bclk_r, 0.6, -4.2, 90)
        P(ws_r, -1.0, -4.2, 90)
    # supply row above: VA LDO cell top-left, VCP LDO cell top-right, VP LDO at the right edge
    P(va_ldo, -4.6, -6.4)
    P(va_cout, -4.6, -5.0)
    P(va_cin, -6.6, -7.2, 90)
    P(va_r, -4.6, -7.8)
    P(va_fb, -4.6, -8.9)
    P(cp_ldo, 3.2, -6.4)
    P(cp_cout, 3.2, -5.0)
    P(cp_cin, 1.4, -7.2, 90)
    P(cp_r, 3.2, -7.8)
    P(cp_fb, 3.2, -8.9)
    P(vp_ldo, 5.6, -5.0)
    P(vp_cin, 6.4, -7.6, 90)


channel(0.25, "U20", 200, "U4", "FB4", "R5", "C9", "C10", "U7", "FB9", "R10", "C18", "C19", "U22", "C15", "R48", "R49")
channel(15.25, "U21", 230, "U5", "FB5", "R6", "C11", "C12", "U8", "FB10", "R11", "C20", "C21", "U23", "C17")

# ================================================================== zone D: ESD, Kelvin ties, jacks
L = 68.5
JY = L - 22.25
place("J21", 5.75, L - 9.0, 180)
place("J20", 24.25, L - 11.0, 180)
place("H3", 14.85, L - 9.5)
for i, ref in enumerate(("D20", "D21", "D22", "D23")):
    place(ref, 9.6 + 3.6 * i, 45.4, 90)
# Kelvin ties sit in the gap beside the 3.5 mm jack's sleeve pad: HPREF_LA/LB/RA/RB each meet JACK_GND only here
for i, ref in enumerate(("NT1", "NT2", "NT3", "NT4", "NT5")):
    place(ref, 12.8, 63.9 + 0.9 * i, 0)

# fiducials: three, asymmetric, clear of parts
place("FID1", 1.7, 9.4)
place("FID2", 19.6, 9.0)
place("FID3", 14.85, 50.6)

# test pads on the bottom face (bare copper, no assembly), 2.8 mm pitch for a pogo-pin fixture
tps = sorted([r for r in comps if r.startswith("TP")], key=lambda r: int(r[2:]))
for i, ref in enumerate(tps):
    col, row = i % 8, i // 8
    place(ref, 5.2 + 2.8 * col, 24.0 + 3.0 * row, 0, bottom=True)


# ------------------------------------------------------------------ legalise: nudge small parts off courtyard overlaps
def bbox_mm(fp):
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False, False)
    return [bb.GetLeft() / 1e6, bb.GetTop() / 1e6, bb.GetRight() / 1e6, bb.GetBottom() / 1e6]


def overlap(a, b, gap=0.15):
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


KEEP = [[0, 18.4, 3.2, 24.4]]  # antenna


def legalise(max_r=3.0, step=0.1):
    top = [r for r, f in fps.items() if not f.IsFlipped()]
    movable = [r for r in top if len(fps[r].Pads()) <= 3 and not r.startswith(("H", "FID", "J", "SW", "AE", "X", "Y"))]
    fixed_boxes = {r: bbox_mm(fps[r]) for r in top}
    moved, stuck = 0, []
    for r in movable:
        box = fixed_boxes[r]
        others = [b for k, b in fixed_boxes.items() if k != r] + KEEP
        inside = lambda bx: bx[0] >= 0.3 and bx[1] >= 0.3 and bx[2] <= W - 0.3 and bx[3] <= L - 0.3  # noqa: E731
        if inside(box) and not any(overlap(box, o) for o in others):
            continue
        pos = fps[r].GetPosition()
        x0, y0 = pos.x / 1e6, pos.y / 1e6
        best = None
        k = 1
        while best is None and k * step <= max_r:
            d = k * step
            for i in range(int(8 * k)):
                a = 2 * math.pi * i / (8 * k)
                dx, dy = d * math.cos(a), d * math.sin(a)
                cand = [box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy]
                if inside(cand) and not any(overlap(cand, o) for o in others):
                    best = (dx, dy)
                    break
            k += 1
        if best:
            fps[r].SetPosition(pcbnew.VECTOR2I(MM(x0 + best[0]), MM(y0 + best[1])))
            fixed_boxes[r] = bbox_mm(fps[r])
            moved += 1
        else:
            stuck.append(r)
    return moved, stuck


for it in range(3):
    moved, stuck = legalise()
print("legaliser moved %d parts; could not place: %s" % (moved, " ".join(stuck) or "none"))

# ------------------------------------------------------------------ outline
def seg(a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1])))
    s.SetEnd(pcbnew.VECTOR2I(MM(b[0]), MM(b[1])))
    s.SetLayer(layer)
    s.SetWidth(MM(w))
    board.Add(s)


def arc(c, start, angle):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(pcbnew.VECTOR2I(MM(c[0]), MM(c[1])))
    s.SetStart(pcbnew.VECTOR2I(MM(start[0]), MM(start[1])))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T), True)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.1))
    board.Add(s)


r = CORNER
seg((r, 0), (W - r, 0)); arc((W - r, r), (W - r, 0), 90)
seg((W, r), (W, L - r)); arc((W - r, L - r), (W, L - r), 90)
seg((W - r, L), (r, L)); arc((r, L - r), (r, L), 90)
seg((0, L - r), (0, r)); arc((r, r), (0, r), 90)


# ------------------------------------------------------------------ zones
def zone(layer, netname, pts, prio=0, name=None, clearance=0.25, rule=False, **forbid):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if rule:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowCopperPour(forbid.get("pour", True))
        z.SetDoNotAllowTracks(forbid.get("tracks", True))
        z.SetDoNotAllowVias(forbid.get("vias", True))
        z.SetDoNotAllowPads(forbid.get("pads", False))
        z.SetDoNotAllowFootprints(forbid.get("footprints", False))
        if forbid.get("layers"):
            ls = pcbnew.LSET()
            for ly in forbid["layers"]:
                ls.AddLayer(ly)
            z.SetLayerSet(ls)
    else:
        z.SetNetCode(net(netname).GetNetCode())
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(MM(clearance))
        z.SetMinThickness(MM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)   # thermal spokes: even 0402 reflow, no tombstones
        z.SetThermalReliefGap(MM(0.25))
        z.SetThermalReliefSpokeWidth(MM(0.3))
    if name:
        z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(MM(x), MM(y))
    board.Add(z)
    return z


full = [(0, 0), (W, 0), (W, L), (0, L)]
zone(pcbnew.In1_Cu, "GND", full, name="L2 solid ground: never cut")
zone(pcbnew.In2_Cu, "GND", full, prio=0, name="L3 ground fill around power runs")
zone(pcbnew.B_Cu, "GND", full, name="L4 ground fill")
zone(pcbnew.F_Cu, "GND", full, name="L1 ground fill")

# antenna: no copper of any kind under/around it on any layer (Johanson 2450AT18 keep-out, verify against its app note)
ak = [(0, 18.4), (3.2, 18.4), (3.2, 24.4), (0, 24.4)]
for ly in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
    zone(ly, None, ak, rule=True, name="antenna keep-out", pour=True, tracks=True, vias=True)

# screw heads: no copper on the outer layers under an M3 cheese head (5.5 mm) plus 0.5 mm
for h in ("H1", "H2", "H3"):
    hx, hy = (v / 1e6 for v in (fps[h].GetPosition().x, fps[h].GetPosition().y))
    pts = [(hx + 3.25 * math.cos(a * math.pi / 8), hy + 3.25 * math.sin(a * math.pi / 8)) for a in range(16)]
    for ly in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone(ly, None, pts, rule=True, name="screw head keep-out", pour=True, tracks=True, vias=True)


# net ties: keep ground fill off the tie copper so each HPREF trace lands on the sleeve pad itself
nt = [fps["NT%d" % i].GetPosition() for i in range(1, 6)]
xs = [v.x / 1e6 for v in nt]
ys = [v.y / 1e6 for v in nt]
zone(pcbnew.F_Cu, None, [(min(xs) - 1.2, min(ys) - 0.6), (max(xs) + 1.2, min(ys) - 0.6), (max(xs) + 1.2, max(ys) + 0.6),
                         (min(xs) - 1.2, max(ys) + 0.6)], rule=True, name="net-tie area: no fill", pour=True,
     tracks=False, vias=False)

# reference designators to the fab layer: a 30 mm board has no room for legible silk, and the assembler works from
# the placement file; pin-1 and polarity marks stay on silk
for fp in fps.values():
    fp.Reference().SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.5), MM(0.5)))
    fp.Reference().SetTextThickness(MM(0.08))

# ------------------------------------------------------------------ zone annotations (User.Drawings)
def note(text, x, y, size=0.8, layer=pcbnew.Dwgs_User):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size * 0.12))
    t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    board.Add(t)


for yb in (20.5, 30.4, 44.7):
    seg((0.4, yb), (W - 0.4, yb), pcbnew.Dwgs_User, 0.08)
note("A  DIGITAL / RF / POWER ENTRY", W / 2, 20.0, 0.5)
note("B  INTERFACE, LDOs, CLOCKS", W / 2, 30.0, 0.5)
note("C  ANALOG: L CELL | R CELL (identical copies)", W / 2, 30.9, 0.5)
note("D  ESD, HPREF KELVIN TIES, JACKS", W / 2, 44.3, 0.5)

pcbnew.SaveBoard(os.path.join(ROOT, "esp32-dongle.kicad_pcb"), board)

# ------------------------------------------------------------------ stackup (inserted as text; not exposed to Python in KiCad 7)
PCB = os.path.join(ROOT, "esp32-dongle.kicad_pcb")
txt = open(PCB, encoding="utf-8").read()
pp = 0.0994      # 3313 prepreg under the outer layers: L1 and L4 sit 0.1 mm from their ground planes
core = THICK - 2 * 0.035 - 2 * 0.0152 - 2 * pp - 2 * 0.0152 - 0.02
stack = """    (stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 1" (type "prepreg") (thickness %.4f) (material "FR4 3313") (epsilon_r 4.1) (loss_tangent 0.02))
      (layer "In1.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 2" (type "core") (thickness %.4f) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
      (layer "In2.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 3" (type "prepreg") (thickness %.4f) (material "FR4 3313") (epsilon_r 4.1) (loss_tangent 0.02))
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen"))
      (copper_finish "ENIG")
      (dielectric_constraints no)
    )
""" % (pp, core, pp)
txt = txt.replace("  (setup\n", "  (setup\n" + stack, 1)
open(PCB, "w", encoding="utf-8").write(txt)

# ------------------------------------------------------------------ net classes and rules (project file + .kicad_dru)
PRO = os.path.join(ROOT, "esp32-dongle.kicad_pro")
pro = json.load(open(PRO))
cls = lambda name, tw, cl, vd=0.45, vdr=0.25: {  # noqa: E731
    "name": name, "clearance": cl, "track_width": tw, "via_diameter": vd, "via_drill": vdr,
    "uvia_diameter": 0.3, "uvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.2,
    "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
    "wire_width": 6}
pro["net_settings"] = {
    "classes": [cls("Default", 0.15, 0.15), cls("Power", 0.4, 0.2, 0.6, 0.3), cls("Analog_supply", 0.3, 0.2, 0.6, 0.3),
                cls("HP_OUT", 0.5, 0.3, 0.6, 0.3), cls("HP_REF", 0.25, 0.3), cls("Clock", 0.15, 0.2),
                cls("USB", 0.25, 0.15), cls("RF", 0.3, 0.2)],
    "meta": {"version": 3},
    "net_colors": None,
    "netclass_assignments": None,
    "netclass_patterns": (
        [{"netclass": "Power", "pattern": p} for p in ("VBUS*", "+3V3*", "BUCK_SW", "GND", "VP_*")]
        + [{"netclass": "Analog_supply", "pattern": p} for p in ("+1V8_A*", "+1V8_CP*", "+1V8_CK", "FILT*", "NVA_*",
                                                                   "FLY*", "VCPF_*")]
        + [{"netclass": "HP_OUT", "pattern": "OUT_*"}, {"netclass": "HP_REF", "pattern": "HPREF_*"},
           {"netclass": "HP_REF", "pattern": "JACK_GND"}]
        + [{"netclass": "Clock", "pattern": p} for p in ("MCLK*", "I2S_*", "XTAL_*")]
        + [{"netclass": "USB", "pattern": "USB_D*"}, {"netclass": "RF", "pattern": "RF_*"}]),
}
pro.setdefault("board", {})["design_settings"] = {
    "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2},
    "rules": {"min_clearance": 0.1, "min_track_width": 0.1, "min_via_diameter": 0.45, "min_through_hole_diameter": 0.2,
              "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25,
              "solder_mask_to_copper_clearance": 0.0, "min_silk_clearance": 0.0, "use_height_for_length_calcs": True},
}
json.dump(pro, open(PRO, "w"), indent=2)

DRU = os.path.join(ROOT, "esp32-dongle.kicad_dru")
open(DRU, "w").write("""(version 1)
# Layout rules for audio performance and assembly (KiCad custom DRC).  Values are rev A starting points.

(rule "Assembler minimums (JLC 4-layer standard)"
  (constraint track_width (min 0.1mm)) (constraint clearance (min 0.1mm))
  (constraint hole_size (min 0.2mm)) (constraint annular_width (min 0.125mm)))

(rule "Headphone legs: wide, short, low resistance"
  (condition "A.NetClass == 'HP_OUT'")
  (constraint track_width (min 0.4mm) (opt 0.5mm)))

(rule "Keep clocks and I2S away from the headphone legs and HPREF"
  (condition "A.NetClass == 'Clock' && (B.NetClass == 'HP_OUT' || B.NetClass == 'HP_REF')")
  (constraint clearance (min 1.0mm)))

(rule "Keep clocks and I2S away from the FILT+/FILT- and VA networks (DS1155F2 Sec. 8.2)"
  (condition "A.NetClass == 'Clock' && B.NetClass == 'Analog_supply'")
  (constraint clearance (min 0.5mm)))

(rule "Buck switch node isolated from other copper"
  (condition "A.NetName == 'BUCK_SW' && B.NetName != 'GND' && (B.Type == 'Track' || B.Type == 'Via' || B.Type == 'Zone')")
  (constraint clearance (min 0.5mm)))

(rule "Headphone legs never on the outer layer next to the RF feed"
  (condition "A.NetClass == 'HP_OUT' && B.NetClass == 'RF'")
  (constraint clearance (min 5mm)))

(rule "Courtyard spacing for pick-and-place and rework"
  (condition "A.Type == 'Footprint' && B.Type == 'Footprint'")
  (constraint courtyard_clearance (min 0.15mm)))

(rule "No parts close to the board edge (depanelling stress on MLCCs)"
  (condition "A.Type == 'Pad' && A.Fabrication_Property != 'Fiducial pad'")
  (constraint edge_clearance (min 0.5mm)))
""")
print("board %.1f x %.1f mm, %d footprints, %d nets" % (W, L, len(fps), len(nets)))
