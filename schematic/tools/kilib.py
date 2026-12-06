"""Load KiCad library symbols, flatten `extends`, and list pins."""
import copy
import math
import os
import re

from sexp import parse, find, first, Sym

LIBDIR = "/usr/share/kicad/symbols"
_cache = {}


def _load_lib(lib):
    if lib not in _cache:
        with open(os.path.join(LIBDIR, lib + ".kicad_sym"), encoding="utf-8") as f:
            tree = parse(f.read())[0]
        _cache[lib] = {s[1]: s for s in find(tree, "symbol")}
    return _cache[lib]


def load_symbol(lib_id):
    """Return a flattened symbol definition renamed to lib_id (e.g. 'Device:R')."""
    lib, name = lib_id.split(":", 1)
    syms = _load_lib(lib)
    sym = copy.deepcopy(syms[name])
    ext = first(sym, "extends")
    if ext is not None:
        parent = copy.deepcopy(syms[ext[1]])
        # child keeps its own properties; geometry/pins come from the parent units
        props = {p[1]: p for p in find(sym, "property")}
        out = [Sym("symbol"), name]
        for item in parent[2:]:
            if isinstance(item, list) and item and item[0] == "property" and item[1] in props:
                out.append(props.pop(item[1]))
            elif isinstance(item, list) and item and item[0] == "symbol":
                item[1] = item[1].replace(ext[1], name, 1)
                out.append(item)
            else:
                out.append(item)
        for p in props.values():
            out.append(p)
        sym = out
    return rename(sym, lib_id)


def rename(sym, lib_id):
    sym = copy.deepcopy(sym)
    old = sym[1]
    short = lib_id.split(":", 1)[1]
    sym[1] = lib_id
    for sub in find(sym, "symbol"):
        if sub[1].startswith(old):
            sub[1] = short + sub[1][len(old):]
    return sym


def pins(sym, unit=1, body_style=1):
    """Yield dicts for pins of a unit (unit 0 = common to all units)."""
    res = []
    for sub in find(sym, "symbol"):
        m = re.search(r"_(\d+)_(\d+)$", sub[1])
        u, s = int(m.group(1)), int(m.group(2))
        if u not in (0, unit) or s not in (0, body_style):
            continue
        for p in find(sub, "pin"):
            at = first(p, "at")
            length = first(p, "length")[1]
            name = first(p, "name")[1]
            number = first(p, "number")[1]
            hidden = any(x == "hide" for x in p if not isinstance(x, list))
            res.append(dict(type=str(p[1]), x=float(at[1]), y=float(at[2]),
                            angle=float(at[3]) if len(at) > 3 else 0.0,
                            length=float(length), name=name, number=number,
                            hidden=hidden))
    return res


def units(sym):
    us = set()
    for sub in find(sym, "symbol"):
        m = re.search(r"_(\d+)_(\d+)$", sub[1])
        if int(m.group(1)) > 0:
            us.add(int(m.group(1)))
    return sorted(us) or [1]


def bbox(sym, unit=1):
    """Rough bounding box in symbol coords (y up) from pins and graphics."""
    xs, ys = [], []
    for p in pins(sym, unit):
        xs.append(p["x"]); ys.append(p["y"])
    for sub in find(sym, "symbol"):
        for g in sub:
            if isinstance(g, list) and g and g[0] in ("rectangle",):
                s, e = first(g, "start"), first(g, "end")
                xs += [float(s[1]), float(e[1])]; ys += [float(s[2]), float(e[2])]
            elif isinstance(g, list) and g and g[0] == "polyline":
                for xy in find(first(g, "pts"), "xy"):
                    xs.append(float(xy[1])); ys.append(float(xy[2]))
            elif isinstance(g, list) and g and g[0] == "circle":
                c, r = first(g, "center"), first(g, "radius")
                xs += [float(c[1]) - float(r[1]), float(c[1]) + float(r[1])]
                ys += [float(c[2]) - float(r[1]), float(c[2]) + float(r[1])]
    if not xs:
        return (-2.54, -2.54, 2.54, 2.54)
    return (min(xs), min(ys), max(xs), max(ys))


if __name__ == "__main__":
    import sys
    for lid in sys.argv[1:]:
        s = load_symbol(lid)
        print("==", lid, "units", units(s))
        for u in units(s):
            for p in sorted(pins(s, u), key=lambda p: (len(p["number"]), p["number"])):
                print("  u%d %4s %-22s %-14s (%.2f,%.2f) a%d%s" % (
                    u, p["number"], p["name"], p["type"], p["x"], p["y"], p["angle"],
                    " hidden" if p["hidden"] else ""))
