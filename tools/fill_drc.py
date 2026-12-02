#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
import os, sys, pcbnew, re, collections
K = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kicad")
pcb = os.path.join(K, "inverter10k.kicad_pcb")
b = pcbnew.LoadBoard(pcb)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(pcb, b)
rep = os.path.join(os.path.dirname(K), "output", "drc_report.txt")
pcbnew.WriteDRCReport(b, rep, pcbnew.EDA_UNITS_MILLIMETRES, True)
txt = open(rep).read()
c = collections.Counter(re.findall(r"^\[(\w+)\]", txt, re.M))
print("DRC:", dict(c))
