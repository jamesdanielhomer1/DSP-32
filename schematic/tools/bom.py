"""Group design.py parts into BOM lines and count placements (pads, net ties, flags, DNP excluded).
Usage: python3 bom.py [design_module_path]"""
import collections
import importlib.util
import sys


def load(path):
    spec = importlib.util.spec_from_file_location("d", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.D


def lines(D):
    bom = collections.OrderedDict()
    for s in D.sheets:
        for p in s.parts:
            if p.ref.startswith("#") or p.ref.startswith(("TP", "NT", "H", "FID")) or p.dnp:
                continue
            key = (p.lib_id.split(":")[1], p.value, (p.footprint or "").split(":")[-1])
            bom.setdefault(key, []).append(p.ref)
    return bom


if __name__ == "__main__":
    D = load(sys.argv[1] if len(sys.argv) > 1 else "design.py")
    bom = lines(D)
    n = sum(len(v) for v in bom.values())
    for (sym, val, fp), refs in bom.items():
        print("%3d  %-20s %-30s %-26s %s" % (len(refs), sym[:20], val[:30], fp[:26], " ".join(refs[:12]) + (" ..." if len(refs) > 12 else "")))
    print("TOTAL placements %d, BOM lines %d" % (n, len(bom)))
