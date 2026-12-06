"""Check the KiCad-exported netlist against design.py and run ERC-style rules.

kicad-cli 7 has no `sch erc`, so this re-implements the checks that matter here,
working from the netlist KiCad itself produced (pin types come from the symbols):
  1. connectivity: every pin of every part sits on the net design.py intended
  2. dangling nets (a single pin, not flagged NC)
  3. pins left floating that are not explicitly NC
  4. power_in pins on a net with no power_out / PWR_FLAG driver
  5. output-to-output and output-to-power_out conflicts
  6. input-only nets (inputs with nothing that can drive them)
  7. near-duplicate net names (case or punctuation slips)
Usage: python3 verify.py ../out/esp32-dongle.net
"""
import collections
import re
import sys

from sexp import parse, find, first
import design
import kilib

DRIVERS = {"output", "bidirectional", "tri_state", "passive", "power_out", "open_collector",
           "open_emitter", "unspecified"}


def load_netlist(path):
    tree = parse(open(path, encoding="utf-8").read())[0]
    comps = {}
    for c in find(first(tree, "components"), "comp"):
        comps[first(c, "ref")[1]] = first(c, "value")[1]
    nets = {}
    for n in find(first(tree, "nets"), "net"):
        name = first(n, "name")[1]
        nodes = []
        for nd in find(n, "node"):
            pt = first(nd, "pintype")
            pf = first(nd, "pinfunction")
            nodes.append((first(nd, "ref")[1], first(nd, "pin")[1],
                          pt[1] if pt else "?", pf[1] if pf else ""))
        nets[name] = nodes
    return comps, nets


def short(name):
    return name.rsplit("/", 1)[-1] if name.startswith("/") else name


def main(path):
    comps, nets = load_netlist(path)
    pin_net = {}
    for name, nodes in nets.items():
        for ref, pin, typ, fn in nodes:
            pin_net[(ref, pin)] = (name, typ)

    errors, warnings = [], []
    parts = [p for s in design.D.sheets for p in s.parts]
    want_refs = {p.ref for p in parts if not p.ref.startswith("#")}
    missing = want_refs - set(comps)
    extra = {r for r in comps if not r.startswith("#")} - want_refs
    for r in sorted(missing):
        errors.append("part %s missing from netlist" % r)
    for r in sorted(extra):
        errors.append("netlist has unexpected part %s" % r)

    # power symbols and flags are not netlist nodes: confirm they are in the sheet files
    import os
    schdir = os.path.dirname(os.path.abspath(path))
    for sh in design.D.sheets:
        f = os.path.join(schdir, sh.filename)
        if not os.path.exists(f):
            f = os.path.join(schdir, "..", sh.filename)
        text = open(f, encoding="utf-8").read()
        for p in sh.parts:
            if p.ref.startswith("#") and '(reference "%s")' % p.ref not in text:
                errors.append("%s (%s) missing from %s" % (p.ref, p.lib_id, sh.filename))

    # 1 + 3: per-pin connectivity
    checked = 0
    for p in parts:
        if p.ref.startswith("#"):
            continue
        sym = p.sym if p.sym is not None else design.D.symbol(p.lib_id)
        spins = kilib.pins(sym, p.unit)
        for pin in spins:
            num = pin["number"]
            want = p.nets.get(num)
            if want is None:  # stacked pin: shares the location of a named sibling
                for sib in spins:
                    if (sib["x"], sib["y"]) == (pin["x"], pin["y"]) and sib["number"] in p.nets:
                        want = p.nets[sib["number"]]
                        break
            got = pin_net.get((p.ref, num))
            checked += 1
            if want is None:
                errors.append("%s pin %s (%s) has no net in design.py" % (p.ref, num, pin["name"]))
                continue
            if got is None:
                errors.append("%s pin %s (%s) not in netlist" % (p.ref, num, pin["name"]))
                continue
            gname = short(got[0])
            if want == "NC":
                if not gname.startswith("unconnected-"):
                    errors.append("%s pin %s should be NC but is on %s" % (p.ref, num, gname))
            elif gname != want:
                errors.append("%s pin %s (%s): want %s, got %s" % (p.ref, num, pin["name"], want, gname))
        for num in p.nets:
            if not any(pp["number"] == num for pp in kilib.pins(sym, p.unit)):
                errors.append("%s: design.py names pin %s, which the symbol does not have" % (p.ref, num))

    # 2, 4, 5, 6: electrical rules per net
    # power symbols are not netlist nodes, so take PWR_FLAG placements from design.py
    flagged = {v for p in parts if p.lib_id == "power:PWR_FLAG" for v in p.nets.values()}
    for name, nodes in sorted(nets.items()):
        real = [n for n in nodes if not n[0].startswith("#")]
        sname = short(name)
        if sname.startswith("unconnected-"):
            continue
        if len(real) == 1:
            errors.append("net %s has a single pin (%s.%s)" % (sname, real[0][0], real[0][1]))
        types = collections.Counter(t for _, _, t, _ in real)
        has_flag = sname in flagged
        if types["power_in"] and not (types["power_out"] or has_flag):
            errors.append("net %s: power input(s) %s not driven (no power_out or PWR_FLAG)" % (
                sname, ", ".join("%s.%s" % (r, p) for r, p, t, _ in real if t == "power_in")))
        outs = [n for n in real if n[2] in ("output", "power_out")]
        if len(outs) > 1:
            errors.append("net %s: %d outputs drive it: %s" % (
                sname, len(outs), ", ".join("%s.%s(%s)" % (r, p, f) for r, p, t, f in outs)))
        if types["input"] and not any(types[t] for t in DRIVERS):
            errors.append("net %s: only inputs, nothing drives it: %s" % (
                sname, ", ".join("%s.%s" % (r, p) for r, p, *_ in real)))

    # 8: every rail that feeds a power_in pin has a capacitor to GND on it
    cap_nets = set()
    for p in parts:
        if p.lib_id.startswith("Device:C") and "GND" in p.nets.values():
            cap_nets |= set(p.nets.values()) - {"GND"}
    for name, nodes in sorted(nets.items()):
        sname = short(name)
        if sname == "GND" or sname.startswith("unconnected-"):
            continue
        if any(t == "power_in" for r, _, t, _ in nodes if not r.startswith("#")) and sname not in cap_nets:
            errors.append("rail %s feeds power pins but has no capacitor to GND" % sname)

    # 7: near-duplicate names
    canon = collections.defaultdict(set)
    for name in nets:
        s = short(name)
        if s.startswith("unconnected-"):
            continue
        canon[re.sub(r"[^a-z0-9]", "", s.lower())].add(s)
    for k, v in canon.items():
        if len(v) > 1:
            warnings.append("near-duplicate net names: %s" % sorted(v))

    real_nets = [n for n in nets if not short(n).startswith("unconnected-")]
    print("netlist: %d parts, %d nets (%d named), %d pins checked" % (
        len([c for c in comps if not c.startswith("#")]), len(nets), len(real_nets), checked))
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print("%d errors, %d warnings" % (len(errors), len(warnings)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "../out/esp32-dongle.net"))
