#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""Freerouting .ses -> kicad_pcb (iz + via), bölge doldurma, DRC.

Özel izolasyon kurallarını (kicad_dru) Freerouting bilmez; bu yüzden DRC'de
clearance ihlaline karışan iz/via'lar silinir ve o bağlantılar elle
yönlendirilmek üzere ratsnest olarak bırakılır.
"""
import os
import re
import sys
import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, "kicad", "inverter10k.kicad_pcb")
SES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "tools", "freerouting", "inverter10k.ses")
REP = os.path.join(ROOT, "output", "drc_report.txt")


def tokenize(s):
    return re.findall(r'\(|\)|"[^"]*"|[^\s()]+', s)


def parse(tokens):
    stack = [[]]
    for t in tokens:
        if t == "(":
            stack.append([])
        elif t == ")":
            last = stack.pop()
            stack[-1].append(last)
        else:
            stack[-1].append(t.strip('"'))
    return stack[0][0]


def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            yield c


ses = parse(tokenize(open(SES).read()))
routes = next(find(ses, "routes"))
res = next(find(routes, "resolution"))
scale_nm = {"um": 1000, "mm": 1e6, "mil": 25400}[res[1]] / float(res[2])

padstacks = {}
for lib in find(routes, "library_out"):
    for ps in find(lib, "padstack"):
        m = re.search(r"_(\d+):(\d+)_um", ps[1])
        if m:
            padstacks[ps[1]] = (int(m.group(1)), int(m.group(2)))

b = pcbnew.LoadBoard(PCB)
for t in list(b.GetTracks()):
    b.Remove(t)
LAY = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "B.Cu": pcbnew.B_Cu}


def P(x, y):
    return pcbnew.VECTOR2I(int(float(x) * scale_nm), int(-float(y) * scale_nm))


ntrk = nvia = 0
for netout in find(routes, "network_out"):
    for n in find(netout, "net"):
        ni = b.FindNet(n[1])
        if ni is None:
            continue
        for w in find(n, "wire"):
            for path in find(w, "path"):
                layer, width = path[1], float(path[2]) * scale_nm
                pts = path[3:]
                xy = [(pts[i], pts[i + 1]) for i in range(0, len(pts) - 1, 2)]
                for a, c in zip(xy, xy[1:]):
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(P(*a))
                    t.SetEnd(P(*c))
                    t.SetWidth(int(width))
                    t.SetLayer(LAY[layer])
                    t.SetNet(ni)
                    b.Add(t)
                    ntrk += 1
        for v in find(n, "via"):
            d, dr = padstacks.get(v[1], (800, 400))
            via = pcbnew.PCB_VIA(b)
            via.SetPosition(P(v[2], v[3]))
            via.SetWidth(int(d * 1000))
            via.SetDrill(int(dr * 1000))
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetNet(ni)
            b.Add(via)
            nvia += 1
print(f"içe aktarıldı: {ntrk} iz segmenti, {nvia} via")

# Kural ihlali temizleme döngüsü
for it in range(4):
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.WriteDRCReport(b, REP, pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open(REP).read()
    bad = set()
    for blk in re.split(r"\n(?=\[)", txt):
        if not blk.startswith(("[clearance]", "[shorting_items]", "[tracks_crossing]", "[hole_clearance]",
                               "[copper_edge_clearance]")):
            continue
        for m in re.finditer(r"@\(([\d.]+) mm, ([\d.]+) mm\): (Track|Via)", blk):
            bad.add((round(float(m.group(1)), 3), round(float(m.group(2)), 3), m.group(3)))
    if not bad:
        break
    removed = 0
    for t in list(b.GetTracks()):
        is_via = t.GetClass() == "PCB_VIA"
        cands = [t.GetPosition()] if is_via else [t.GetStart(), t.GetEnd()]
        for (x, y, kind) in bad:
            if (kind == "Via") != is_via:
                continue
            p = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
            if is_via:
                hit = (t.GetPosition() - p).EuclideanNorm() < pcbnew.FromMM(0.01)
            else:
                hit = t.HitTest(p, pcbnew.FromMM(0.01))
            if hit:
                b.Remove(t)
                removed += 1
                break
    print(f"  geçiş {it + 1}: {len(bad)} ihlal noktası, {removed} iz/via silindi")

pcbnew.SaveBoard(PCB, b)
c = b.GetConnectivity()
c.RecalculateRatsnest()
print("kalan bağlantısız:", c.GetUnconnectedCount(True))
