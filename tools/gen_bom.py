#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""Gruplanmış BOM (output/BOM.csv)."""
import csv, os, sys
from collections import OrderedDict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import design as D
rows = OrderedDict()
for p in D.PARTS:
    if p["dnp"] or not p["pins"]:
        continue
    k = (p["value"], p["fp"], p["mpn"])
    rows.setdefault(k, dict(refs=[], desc=p["desc"]))["refs"].append(p["ref"])
out = os.path.join(os.path.dirname(HERE), "output", "BOM.csv")
with open(out, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["Adet", "Değer", "Açıklama", "Üretici/Parça No", "Footprint", "Referanslar"])
    for (val, fp, mpn), r in sorted(rows.items(), key=lambda kv: (kv[0][1].split(":")[0], kv[0][0])):
        w.writerow([len(r["refs"]), val, r["desc"], mpn, fp.split(":")[1], " ".join(r["refs"])])
print("BOM:", len(rows), "satır,", sum(len(r["refs"]) for r in rows.values()), "parça ->", out)
