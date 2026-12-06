"""Fill zones, run KiCad's DRC on the generated board and summarise it (unrouted connections are expected: no tracks yet)."""
import collections
import os
import re
import sys

import pcbnew

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PCB = os.path.join(ROOT, "esp32-dongle.kicad_pcb")
board = pcbnew.LoadBoard(PCB)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)
rpt = os.path.join(ROOT, "out", "drc.txt")
pcbnew.WriteDRCReport(board, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
txt = open(rpt).read()
items = re.findall(r"^\[(\w+)\]: (.*)$", txt, re.M)
cnt = collections.Counter(k for k, _ in items)
print("DRC:", dict(cnt))
show = [k for k in cnt if k not in ("unconnected_items",)]
lines = txt.splitlines()
for i, l in enumerate(lines):
    m = re.match(r"^\[(\w+)\]: (.*)$", l)
    if m and m.group(1) in show and (len(sys.argv) < 2 or m.group(1) in sys.argv[1:]):
        print(l, "|", lines[i + 2].strip()[:90], "|", lines[i + 3].strip()[:90] if i + 3 < len(lines) else "")
