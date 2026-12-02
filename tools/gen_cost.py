#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""Kart üstü BOM maliyet analizi -> output/MALIYET.csv + output/MALIYET.md

Fiyat kaynakları (Kasım 2026 web araştırması):
  TR  : Türkiye perakende fiyatı (KDV hariç, TL)
  DIST: Türkiye'ye gönderen distribütör (DigiKey/Mouser/TME vb.) 1-10 adet birim fiyatı, USD
  EST : benzer parçaların tipik distribütör fiyatından tahmin, USD
"""
import csv
import os
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402

USD_TRY = 50.24      # 11.11.2026 serbest piyasa
EUR_TRY = 56.12
GBP_USD = 1.32
KDV = 0.20
GUMRUK = 0.02        # ortalama gümrük vergisi (8541/8542 %0, 8532/8504 ~%2-3) — GTİP'e göre müşavir teyit etmeli
MUSAVIR_TL = 4000    # gümrük müşaviri + vekalet + antrepo (Şubat 2026 sonrası basitleştirilmiş beyan yok) — tahmin
SPARE = 0.10         # pasiflerde %10 fire/yedek (min +1)

# (eşleşme anahtarı, birim fiyat, para birimi, kaynak, not)
KNOWN = {
    "IRFP4468PBF": (309.48, "TRY", "TR", "Görsü Elektronik, KDV hariç"),
    "C6D20065D": (8.39, "USD", "DIST", "Mouser"),
    "C3M0025065K": (15.04, "USD", "DIST", "DigiKey"),
    "UCC27211DDA": (1.80, "USD", "DIST", "Avnet 1.03-2.38 aralığı"),
    "UCC21520DW": (4.58, "USD", "DIST", "DigiKey"),
    "AMC1351DWV": (5.05, "USD", "DIST", "DigiKey"),
    "MGJ2D121505SC": (8.71, "USD", "DIST", "Mouser"),
    "ACS772LCB-100B": (15.09, "USD", "DIST", "DigiKey"),
    "LNK306DG": (1.78, "USD", "DIST", "ichome"),
    "LM5164DDA": (2.50, "USD", "DIST", "1.61-3.78 aralığı"),
    "TPS62130RGT": (2.80, "USD", "EST", ""),
    "STM32G474RET6": (8.32, "USD", "DIST", "ABD distribütörleri (Özdisan: fiyat sorulmalı)"),
    "ESP32-S3-WROOM-1U-N8R8": (7.20, "USD", "DIST", "ReelPart"),
    "560u/450V": (14.65 * EUR_TRY / USD_TRY, "USD", "DIST", "Rubycon 450VXT, DigiKey €14.65"),
    "1000u/63V": (1.71, "USD", "DIST", "Nichicon UHW 10+ (direnc.net genel tip 21 TL)"),
    "4.7u/100V": (1.50, "USD", "EST", "MKS4 / B32524"),
    "2.2u/630V": (2.53 * EUR_TRY / USD_TRY, "USD", "DIST", "EPCOS B32674, Bürklin €2.53"),
    "4.7u/310VAC X2": (1.78 * GBP_USD, "USD", "DIST", "KEMET R46, RS £1.78"),
    "2.2n Y1": (0.35, "USD", "EST", ""),
    "S14K275": (0.60, "USD", "EST", ""),
    "L78L05ACU": (0.20, "USD", "EST", ""),
    "AMS1117-3.3": (0.15, "USD", "EST", ""),
    "TCAN1042VDR": (1.30, "USD", "EST", ""),
    "THVD1450DR": (1.60, "USD", "EST", ""),
    "USBLC6-2SC6": (0.30, "USD", "EST", ""),
    "PESD2CAN": (0.30, "USD", "EST", ""),
    "SM712": (0.30, "USD", "EST", ""),
    "BAT54S": (0.05, "USD", "EST", ""),
    "AO3400A": (0.08, "USD", "EST", ""),
    "8MHz": (0.35, "USD", "EST", ""),
    "Buzzer 5V": (1.00, "USD", "EST", ""),
    "SMBJ64A": (0.30, "USD", "EST", ""),
    "US1M": (0.10, "USD", "EST", ""),
}
BY_FP = {   # footprint adı -> (fiyat USD, kaynak)
    "R_0603_1608Metric": 0.01, "R_1206_3216Metric": 0.03, "R_2512_6332Metric": 0.25,
    "R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal": 0.15,
    "C_0603_1608Metric": 0.01, "C_0805_2012Metric": 0.04, "C_1206_3216Metric": 0.10,
    "C_1210_3225Metric": 0.30, "C_1812_4532Metric": 0.80,
    "L_Bourns_SRR1260": 0.90, "L_Bourns_SRN8040TA": 0.50, "L_0603_1608Metric": 0.05,
    "LED_0603_1608Metric": 0.03, "D_SMA": 0.08, "D_SMB": 0.15, "D_SOD-123": 0.03,
    "Fuse_1206_3216Metric": 0.40, "SW_SPST_TL3342": 0.25,
    "RJ45_Amphenol_54602-x08_Horizontal": 1.80, "USB_C_Receptacle_HRO_TYPE-C-31-M-12": 0.50,
    "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical": 0.15, "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical": 0.20,
    "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal": 1.20,
    "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal": 1.60,
    "TerminalBlock_Phoenix_MKDS-1,5-6-5.08_1x06_P5.08mm_Horizontal": 3.00,
    "PinHeader_2x05_P1.27mm_Vertical_SMD": 1.50, "IDC-Header_2x05_P2.54mm_Vertical": 0.60,
    "PinHeader_1x02_P2.54mm_Vertical": 0.10,
}
FREE_FP = ("MountingHole",)   # cıvata pedleri / montaj delikleri: PCB özelliği


def price_of(p):
    fpname = p["fp"].split(":")[1]
    for key, (pr, cur, src, note) in KNOWN.items():
        if key in p["value"] or key in p["mpn"]:
            # 0603 0.1% hassas dirençler
            return pr, cur, src, note
    if fpname.startswith(FREE_FP):
        return 0.0, "USD", "-", "PCB pedi (donanım mekanik kalemde)"
    if fpname in BY_FP:
        pr = BY_FP[fpname]
        if "0.1%" in p["mpn"]:
            pr = 0.15
        if p["value"] in ("499k", "1M") and fpname.startswith("R_1206"):
            pr = 0.06   # yüksek gerilim/hassas 1206
        return pr, "USD", "EST", "tipik distribütör fiyatı"
    return None


rows = OrderedDict()
missing = []
for p in D.PARTS:
    if p["dnp"] or not p["pins"]:
        continue
    pr = price_of(p)
    if pr is None:
        missing.append(p["ref"] + " " + p["value"] + " " + p["fp"])
        continue
    k = (p["value"], p["fp"].split(":")[1], p["mpn"])
    r = rows.setdefault(k, dict(refs=[], price=pr, desc=p["desc"]))
    r["refs"].append(p["ref"])
if missing:
    print("FİYATSIZ:", *missing, sep="\n  ")

out_rows = []
tot = {"TR": 0.0, "DIST": 0.0, "EST": 0.0, "-": 0.0}
dist_usd = 0.0
for (val, fp, mpn), r in rows.items():
    pr, cur, src, note = r["price"]
    qty = len(r["refs"])
    passive = fp.startswith(("R_", "C_0", "C_1", "L_0", "LED_", "D_S"))
    buy = qty + (max(1, round(qty * SPARE)) if passive else 0)
    unit_tl = pr if cur == "TRY" else pr * USD_TRY
    line_tl = unit_tl * buy
    tot[src] += line_tl
    if cur == "USD":
        dist_usd += pr * buy
    out_rows.append([qty, buy, val, r["desc"], mpn, fp, src, f"{pr:.2f} {cur}", f"{unit_tl:.2f}", f"{line_tl:.2f}", note,
                     " ".join(r["refs"])])
out_rows.sort(key=lambda x: -float(x[9]))

ithal = tot["DIST"] + tot["EST"]               # TL, vergisiz
gumruk = ithal * GUMRUK
kdv_ithal = (ithal + gumruk) * KDV
kdv_tr = tot["TR"] * KDV
parca_toplam = ithal + gumruk + kdv_ithal + MUSAVIR_TL + tot["TR"] + kdv_tr

ROOT = os.path.dirname(HERE)
with open(os.path.join(ROOT, "output", "MALIYET.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["Adet (kart)", "Alınacak (yedekli)", "Değer", "Açıklama", "Parça No", "Footprint", "Kaynak",
                "Birim fiyat", "Birim TL (vergisiz)", "Satır TL (vergisiz)", "Not", "Referanslar"])
    w.writerows(out_rows)

summary = dict(USD_TRY=USD_TRY, EUR_TRY=EUR_TRY, tr=tot["TR"], dist=tot["DIST"], est=tot["EST"], ithal=ithal,
               gumruk=gumruk, kdv_ithal=kdv_ithal, kdv_tr=kdv_tr, musavir=MUSAVIR_TL, parca=parca_toplam,
               dist_usd=dist_usd, lines=len(out_rows), top=out_rows[:15])
if __name__ == "__main__":
    for k, v in summary.items():
        if k != "top":
            print(f"{k:10s} {v:,.0f}" if isinstance(v, float) else f"{k:10s} {v}")
    print("\nEn pahalı 15 kalem:")
    for r in out_rows[:15]:
        print(f"  {r[1]:3d} x {r[2]:28s} {r[8]:>9s} TL  = {float(r[9]):>10,.0f} TL  [{r[6]}]")
