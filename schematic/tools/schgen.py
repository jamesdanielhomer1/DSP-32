"""Generate KiCad 7 schematics from a declarative part/net description.

Every pin gets a short wire stub ending in a net label (local or global),
a GND power symbol, or a no-connect flag. Connectivity is therefore carried
entirely by labels, which keeps placement simple and makes the netlist easy
to verify against the description.
"""
import math
import uuid as _uuid

import kilib
from sexp import Sym, dump

S = Sym
GRID = 2.54
STUB = 2.54
PROJECT = "esp32-dongle"
_ns = _uuid.UUID("6f1d3c52-6b0e-4a8e-9a43-0c1d2e3f4a5b")


def uid(*key):
    return str(_uuid.uuid5(_ns, "/".join(str(k) for k in key)))


def snap(v):
    return round(v / 1.27) * 1.27


def font(size=1.27, hide=False, justify=None):
    e = [S("effects"), [S("font"), [S("size"), size, size]]]
    if justify:
        e.append([S("justify")] + [S(j) for j in justify.split()])
    if hide:
        e.append(S("hide"))
    return e


# ---------------------------------------------------------------- custom symbols
def make_ic(lib_id, pins_left=(), pins_right=(), pins_top=(), pins_bottom=(),
            ref="U", value=None, footprint="", datasheet="", width=None, desc=""):
    """Rectangular IC symbol. Each pin list item: (number, name, type) or None (gap).
    Hidden stacked pins: (number, name, type, 'stack:<number>')."""
    plen = 2.54
    nl, nr = len(pins_left), len(pins_right)
    nt, nb = len(pins_top), len(pins_bottom)
    rows = max(nl, nr, 1)
    cols = max(nt, nb, 1)
    longest = max([len(p[1]) for p in list(pins_left) + list(pins_right) if p] + [4])
    w = width or max(cols * 2.54 + 5.08, longest * 2 * 1.0 + 7.62)
    w = math.ceil(w / 5.08) * 5.08
    h = math.ceil((rows * 2.54 + 5.08) / 5.08) * 5.08
    top_extra = 5.08 if nt else 0
    bot_extra = 5.08 if nb else 0
    x0, x1 = -w / 2, w / 2
    y1 = h / 2 + top_extra
    y0 = -h / 2 - bot_extra
    gfx = [S("rectangle"), [S("start"), x0, y1], [S("end"), x1, y0],
           [S("stroke"), [S("width"), 0.254], [S("type"), S("default")]],
           [S("fill"), [S("type"), S("background")]]]
    pins = []

    def pin(p, x, y, ang):
        num, name, typ = p[0], p[1], p[2]
        node = [S("pin"), S(typ), S("line"), [S("at"), x, y, ang], [S("length"), plen]]
        if len(p) > 3 and p[3] == "hide":
            node.append(S("hide"))
        node += [[S("name"), name, font()], [S("number"), num, font()]]
        pins.append(node)

    ytop = (rows - 1) * 2.54 / 2
    ytop = math.floor(ytop / 2.54) * 2.54 if rows % 2 else ytop
    for i, p in enumerate(pins_left):
        if p:
            pin(p, snap(x0 - plen), snap(ytop - i * 2.54), 0)
    for i, p in enumerate(pins_right):
        if p:
            pin(p, snap(x1 + plen), snap(ytop - i * 2.54), 180)
    xl = -(cols - 1) * 2.54 / 2
    for i, p in enumerate(pins_top):
        if p:
            pin(p, snap(xl + i * 2.54), snap(y1 + plen), 270)
    for i, p in enumerate(pins_bottom):
        if p:
            pin(p, snap(xl + i * 2.54), snap(y0 - plen), 90)
    short = lib_id.split(":")[1]
    sym = [S("symbol"), lib_id, [S("pin_names"), [S("offset"), 1.016]],
           [S("in_bom"), S("yes")], [S("on_board"), S("yes")],
           [S("property"), "Reference", ref, [S("at"), x0, y1 + 1.27, 0], font(justify="left bottom")],
           [S("property"), "Value", value or short, [S("at"), x0, y0 - 1.27, 0], font(justify="left top")],
           [S("property"), "Footprint", footprint, [S("at"), 0, 0, 0], font(hide=True)],
           [S("property"), "Datasheet", datasheet, [S("at"), 0, 0, 0], font(hide=True)],
           [S("property"), "Description", desc, [S("at"), 0, 0, 0], font(hide=True)],
           [S("symbol"), short + "_0_1", gfx],
           [S("symbol"), short + "_1_1"] + pins]
    return sym


# ---------------------------------------------------------------- geometry
def pin_points(sym, unit, at, rot):
    """Return {number: [(x, y, outward_angle_deg)]} in sheet coords."""
    X, Y = at
    res = {}
    r = math.radians(rot)
    for p in kilib.pins(sym, unit):
        x, y = p["x"], p["y"]
        xr = x * math.cos(r) - y * math.sin(r)
        yr = x * math.sin(r) + y * math.cos(r)
        out = (p["angle"] + 180 + rot) % 360
        res.setdefault(p["number"], []).append(
            (snap(X + xr), snap(Y - yr), out, p))
    return res


def dvec(angle):
    a = round(angle) % 360
    return {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}[a]


# ---------------------------------------------------------------- model
class Part:
    def __init__(self, ref, lib_id, value, nets, footprint=None, rot=0, dnp=False,
                 props=None, sym=None, unit=1, label_side=None):
        self.ref, self.lib_id, self.value, self.nets = ref, lib_id, value, dict(nets)
        self.footprint, self.rot, self.dnp = footprint, rot, dnp
        self.props = props or {}
        self.sym = sym
        self.unit = unit
        self.at = None


class Sheet:
    def __init__(self, name, filename, title, paper="A2", cols=None):
        self.name, self.filename, self.title, self.paper = name, filename, title, paper
        self.parts = []
        self.notes = []
        self.groups = []  # list of (title, [parts]) for layout

    def group(self, title):
        g = (title, [])
        self.groups.append(g)
        return g

    def add(self, group, part):
        group[1].append(part)
        self.parts.append(part)
        return part

    def note(self, text):
        self.notes.append(text)


class Design:
    def __init__(self, title, rev, date):
        self.title, self.rev, self.date = title, rev, date
        self.sheets = []
        self.custom = {}

    def sheet(self, *a, **k):
        s = Sheet(*a, **k)
        self.sheets.append(s)
        return s

    def symbol(self, lib_id):
        if lib_id in self.custom:
            return self.custom[lib_id]
        return kilib.load_symbol(lib_id)

    # ------------------------------------------------------------ helpers
    def all_nets(self):
        where = {}
        for s in self.sheets:
            for p in s.parts:
                for n in p.nets.values():
                    if n in ("NC", "GND"):
                        continue
                    where.setdefault(n, set()).add(s.filename)
        return where


PAPER = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}


def layout(design, sheet):
    """Shelf-pack groups, then parts within groups, avoiding label overlap."""
    pw, ph = PAPER[sheet.paper]
    margin = 25.4
    x, y = margin, margin + 10
    shelf_h = 0
    for title, parts in sheet.groups:
        # pack parts of the group into a sub-block
        boxes = []
        for p in parts:
            sym = design.symbol(p.lib_id)
            bx0, by0, bx1, by1 = kilib.bbox(sym, p.unit)
            # rotate bbox
            pts = [(bx0, by0), (bx0, by1), (bx1, by0), (bx1, by1)]
            r = math.radians(p.rot)
            rp = [(a * math.cos(r) - b * math.sin(r), a * math.sin(r) + b * math.cos(r)) for a, b in pts]
            xs = [a for a, _ in rp]; ys = [-b for _, b in rp]
            lab = max([len(n) for n in p.nets.values()] + [3]) * 1.05 + STUB + 4
            # extent: left/right label room, top/bottom label room (vertical labels)
            ext = (min(xs) - lab, min(ys) - lab, max(xs) + lab, max(ys) + lab)
            boxes.append((p, ext))
        # simple row packing inside group, group width limit
        gw_lim = min(pw - 2 * margin, 260 if len(parts) > 4 else 200)
        gx, gy, rowh, gw = 0, 6, 0, 0
        placed = []
        for p, (ex0, ey0, ex1, ey1) in boxes:
            w, h = ex1 - ex0, ey1 - ey0
            if gx > 0 and gx + w > gw_lim:
                gx = 0; gy += rowh; rowh = 0
            placed.append((p, gx - ex0, gy - ey0))
            gx += w; rowh = max(rowh, h); gw = max(gw, gx)
        gh = gy + rowh
        if x > margin and x + gw > pw - margin:
            x = margin; y += shelf_h + 8; shelf_h = 0
        for p, ox, oy in placed:
            p.at = (snap(x + ox), snap(y + oy))
        sheet._frames = getattr(sheet, "_frames", []) + [(title, x, y, gw, gh)]
        x += gw + 10
        shelf_h = max(shelf_h, gh)
    sheet._bottom = y + shelf_h
    if sheet._bottom > ph - 30:
        raise RuntimeError("sheet %s overflows paper %s (%.0f mm)" % (sheet.name, sheet.paper, sheet._bottom))


def emit_sheet(design, sheet, root_uuid, sheet_uuid, page):
    where = design.all_nets()
    items = []
    lib_ids = set()
    path = "/%s/%s" % (root_uuid, sheet_uuid)
    pwr_count = [0]

    def wire(x1, y1, x2, y2, key):
        items.append([S("wire"), [S("pts"), [S("xy"), x1, y1], [S("xy"), x2, y2]],
                      [S("stroke"), [S("width"), 0], [S("type"), S("default")]],
                      [S("uuid"), uid(sheet.filename, "w", key)]])

    def gnd(x, y, out, key):
        lib_ids.add("power:GND")
        pwr_count[0] += 1
        rot = {270: 0, 0: 90, 90: 180, 180: 270}[round(out) % 360]
        ref = "#PWR%s%03d" % (sheet.filename[:2].upper(), pwr_count[0])
        items.append([S("symbol"), [S("lib_id"), "power:GND"], [S("at"), x, y, rot], [S("unit"), 1],
                      [S("in_bom"), S("yes")], [S("on_board"), S("yes")], [S("dnp"), S("no")],
                      [S("uuid"), uid(sheet.filename, "gnd", key)],
                      [S("property"), "Reference", ref, [S("at"), x, y + 6, 0], font(hide=True)],
                      [S("property"), "Value", "GND", [S("at"), x, y + 4, 0], font(hide=True)],
                      [S("property"), "Footprint", "", [S("at"), x, y, 0], font(hide=True)],
                      [S("property"), "Datasheet", "", [S("at"), x, y, 0], font(hide=True)],
                      [S("pin"), "1", [S("uuid"), uid(sheet.filename, "gndpin", key)]],
                      [S("instances"), [S("project"), PROJECT, [S("path"), path, [S("reference"), ref], [S("unit"), 1]]]]])

    def label(name, x, y, out, key, glob):
        a = round(out) % 360
        just = {0: "left", 90: "left", 180: "right", 270: "right"}[a]
        if glob:
            items.append([S("global_label"), name, [S("shape"), S("bidirectional")], [S("at"), x, y, a],
                          [S("fields_autoplaced")], font(justify=just),
                          [S("uuid"), uid(sheet.filename, "gl", key)],
                          [S("property"), "Intersheetrefs", "${INTERSHEET_REFS}", [S("at"), x, y, 0],
                           font(size=1.27, hide=True, justify=just)]])
        else:
            items.append([S("label"), name, [S("at"), x, y, a], [S("fields_autoplaced")],
                          font(justify=just + " bottom"), [S("uuid"), uid(sheet.filename, "l", key)]])

    for p in sheet.parts:
        sym = design.symbol(p.lib_id)
        lib_ids.add(p.lib_id)
        X, Y = p.at
        props = [[S("property"), "Reference", p.ref, [S("at"), X, Y - 1.27, 0], font(justify="left")],
                 [S("property"), "Value", p.value, [S("at"), X, Y + 1.27, 0], font(justify="left")],
                 [S("property"), "Footprint", p.footprint if p.footprint is not None else _fp(sym),
                  [S("at"), X, Y, 0], font(hide=True)],
                 [S("property"), "Datasheet", "", [S("at"), X, Y, 0], font(hide=True)]]
        for k, v in p.props.items():
            props.append([S("property"), k, v, [S("at"), X, Y, 0], font(hide=True)])
        # nicer field placement: put ref/value above the body
        bx0, by0, bx1, by1 = kilib.bbox(sym, p.unit)
        if p.rot in (90, 270):
            top_y = Y - max(abs(bx0), abs(bx1))
        else:
            top_y = Y - by1
            # pins on the top edge carry vertical labels: clear them too
            tops = [pp for pp in kilib.pins(sym, p.unit) if round(pp["angle"]) % 360 == 270
                    and abs(pp["y"] - by1) < 0.01 and not pp["hidden"]]
            if p.rot == 0 and tops:
                longest = max(len(p.nets.get(pp["number"], "")) for pp in tops)
                top_y -= STUB + 1.35 * longest + 4.0
        # KiCad rotates field text with the symbol; counter-rotate so labels read horizontally
        fa = 90 if p.rot in (90, 270) else 0
        props[0][3] = [S("at"), X, snap(top_y - 3.81), fa]
        props[1][3] = [S("at"), X, snap(top_y - 1.27), fa]
        for pr in props[:2]:
            pr[4] = font(justify="left") if False else font()
        pinuuids = []
        pts = pin_points(sym, p.unit, (X, Y), p.rot)
        for num in pts:
            pinuuids.append([S("pin"), num, [S("uuid"), uid(sheet.filename, p.ref, "pin", num)]])
        items.append([S("symbol"), [S("lib_id"), p.lib_id], [S("at"), X, Y, p.rot], [S("unit"), p.unit],
                      [S("in_bom"), S("yes")], [S("on_board"), S("yes")],
                      [S("dnp"), S("yes") if p.dnp else S("no")],
                      [S("uuid"), uid(sheet.filename, p.ref)]] + props + pinuuids +
                     [[S("instances"), [S("project"), PROJECT,
                                        [S("path"), path, [S("reference"), p.ref], [S("unit"), p.unit]]]]])
        # connections
        done_pos = set()
        for num, plist in pts.items():
            for (x, y, out, pin) in plist:
                if (x, y) in done_pos:
                    continue
                if pin["hidden"] and num not in p.nets:
                    continue  # stacked hidden pin rides on the visible one
                net = p.nets.get(num, p.nets.get(pin["name"]))
                if net is None:
                    raise KeyError("%s pin %s (%s) has no net" % (p.ref, num, pin["name"]))
                done_pos.add((x, y))
                key = (p.ref, num, x, y)
                if net == "NC":
                    items.append([S("no_connect"), [S("at"), x, y], [S("uuid"), uid(sheet.filename, "nc", key)]])
                    continue
                dx, dy = dvec(out)
                ex, ey = snap(x + dx * STUB), snap(y + dy * STUB)
                wire(x, y, ex, ey, key)
                if net == "GND":
                    gnd(ex, ey, out, key)
                else:
                    label(net, ex, ey, out, key, len(where.get(net, ())) > 1)
        unknown = set(p.nets) - set(pts) - {pp["name"] for pl in pts.values() for *_, pp in pl}
        if unknown:
            raise KeyError("%s: unknown pins %s" % (p.ref, unknown))

    # group frames and notes
    for title, fx, fy, fw, fh in getattr(sheet, "_frames", []):
        items.append([S("text"), title, [S("at"), snap(fx), snap(fy + 2.54), 0],
                      font(size=2.0, justify="left bottom"), [S("uuid"), uid(sheet.filename, "gt", title)]])
        items.append([S("rectangle"), [S("start"), snap(fx - 2.54), snap(fy - 1.27)],
                      [S("end"), snap(fx + fw), snap(fy + fh + 1.27)],
                      [S("stroke"), [S("width"), 0.15], [S("type"), S("dash")]],
                      [S("fill"), [S("type"), S("none")]],
                      [S("uuid"), uid(sheet.filename, "gr", title)]])
    pw, ph = PAPER[sheet.paper]
    ny = snap(getattr(sheet, "_bottom", 200) + 8)
    for i, t in enumerate(sheet.notes):
        items.append([S("text"), t, [S("at"), 25.4, ny, 0], font(size=1.5, justify="left top"),
                      [S("uuid"), uid(sheet.filename, "note", i)]])
        ny = snap(ny + 4 + 2.2 * t.count("\n"))

    libs = [design.symbol(l) for l in sorted(lib_ids)]
    tree = [S("kicad_sch"), [S("version"), 20230121], [S("generator"), S("eeschema")],
            [S("uuid"), sheet_uuid], [S("paper"), sheet.paper],
            [S("title_block"), [S("title"), sheet.title], [S("date"), design.date],
             [S("rev"), design.rev], [S("company"), design.title],
             [S("comment"), 1, "Generated by tools/design.py - edit the generator, not this file"]],
            [S("lib_symbols")] + libs] + items
    return dump(tree) + "\n"


def _fp(sym):
    for x in sym:
        if isinstance(x, list) and x and x[0] == "property" and x[1] == "Footprint":
            return x[2]
    return ""


def emit_root(design, root_uuid, sheet_uuids):
    items = []
    x, y = 25.4, 40
    for i, (s, su) in enumerate(zip(design.sheets, sheet_uuids)):
        items.append([S("sheet"), [S("at"), x, y], [S("size"), 60, 20], [S("fields_autoplaced")],
                      [S("stroke"), [S("width"), 0.1524], [S("type"), S("solid")]],
                      [S("fill"), [S("color"), 0, 0, 0, 0.0]],
                      [S("uuid"), su],
                      [S("property"), "Sheetname", s.name, [S("at"), x, y - 0.7, 0], font(justify="left bottom")],
                      [S("property"), "Sheetfile", s.filename, [S("at"), x, y + 20.6, 0], font(justify="left top")],
                      [S("instances"), [S("project"), PROJECT, [S("path"), "/" + root_uuid, [S("page"), str(i + 2)]]]]])
        x += 75
        if x > 330:
            x, y = 25.4, y + 40
    items.append([S("text"), "ESP32-S3 dongle DAC/DSP, rev A draft.\nSheets: power and USB, MCU, audio (2 x CS43131 dual-mono + jacks),\nclocks and level shifting. Single-sided: every part on one face.\nGenerated from tools/design.py; see README.md for the checks run on it.",
                  [S("at"), 25.4, 110, 0], font(size=2.0, justify="left top"), [S("uuid"), uid("root", "txt")]])
    tree = [S("kicad_sch"), [S("version"), 20230121], [S("generator"), S("eeschema")],
            [S("uuid"), root_uuid], [S("paper"), "A3"],
            [S("title_block"), [S("title"), design.title], [S("date"), design.date], [S("rev"), design.rev]],
            [S("lib_symbols")]] + items + \
           [[S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]]]
    return dump(tree) + "\n"


def write(design, outdir, name=PROJECT):
    import os, json
    root_uuid = uid("root")
    suids = [uid("sheet", s.filename) for s in design.sheets]
    refs = {}
    for s in design.sheets:
        for p in s.parts:
            if p.ref.startswith("#"):
                continue
            if p.ref in refs:
                raise ValueError("duplicate reference %s (%s and %s)" % (p.ref, refs[p.ref], s.filename))
            refs[p.ref] = s.filename
    for s in design.sheets:
        layout(design, s)
    with open(os.path.join(outdir, name + ".kicad_sch"), "w") as f:
        f.write(emit_root(design, root_uuid, suids))
    for i, (s, su) in enumerate(zip(design.sheets, suids)):
        with open(os.path.join(outdir, s.filename), "w") as f:
            f.write(emit_sheet(design, s, root_uuid, su, i + 2))
    pro = os.path.join(outdir, name + ".kicad_pro")
    # keep anything else in the project file (the PCB generator stores net classes there); refresh the sheet list
    data = {"meta": {"filename": name + ".kicad_pro", "version": 1},
            "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []}}
    if os.path.exists(pro):
        data = json.load(open(pro))
    data["sheets"] = [[root_uuid, "Root"]] + [[su, s.name] for s, su in zip(design.sheets, suids)]
    with open(pro, "w") as f:
        json.dump(data, f, indent=2)
