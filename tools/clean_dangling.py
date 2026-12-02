#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""Sarkık iz/via temizliği (tek geçiş; build sırasında birkaç kez çağrılır)."""
import pcbnew, re, collections, sys
pcb = 'kicad/inverter10k.kicad_pcb'; rep = 'output/drc_report.txt'
b = pcbnew.LoadBoard(pcb)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.WriteDRCReport(b, rep, pcbnew.EDA_UNITS_MILLIMETRES, True)
t = open(rep).read()
pts = set()
for blk in re.split(r"\n(?=\[)", t):
    if blk.startswith(("[track_dangling]", "[via_dangling]")):
        for m in re.finditer(r"@\(([\d.]+) mm, ([\d.]+) mm\): (Track|Via)", blk):
            pts.add((float(m.group(1)), float(m.group(2)), m.group(3)))
rm = []
for tr in b.GetTracks():
    isv = tr.GetClass() == "PCB_VIA"
    for x, y, k in pts:
        if (k == "Via") != isv:
            continue
        p = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
        if (isv and (tr.GetPosition() - p).EuclideanNorm() < pcbnew.FromMM(0.01)) or \
           (not isv and tr.HitTest(p, pcbnew.FromMM(0.01))):
            rm.append(tr)
            break
for tr in rm:
    b.Remove(tr)
if rm:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(pcb, b)
print("silinen:", len(rm), dict(collections.Counter(re.findall(r'^\[(\w+)\]', t, re.M))))
sys.exit(0 if rm else 3)
