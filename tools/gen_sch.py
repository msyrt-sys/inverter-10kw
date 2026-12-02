#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""design.py -> KiCad 7/8 hiyerarşik şema (etiket tabanlı bağlantı).

Her sembolün her pinine kısa bir tel + net etiketi konur. Birden fazla sayfada
geçen netler global etiket, diğerleri yerel etikettir. Böylece şema ve PCB aynı
netlisti paylaşır (kicad-cli ile doğrulanır).
"""
import os
import sys
import uuid
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402
from gen_pcb_ids import NS, sym_uuid, sheet_uuid  # noqa: E402

KDIR = os.path.join(os.path.dirname(HERE), "kicad")
PROJECT = "inverter10k"
ROOT_UUID = str(uuid.uuid5(NS, "root"))
G = 2.54


def u(*k):
    return str(uuid.uuid5(NS, ":".join(map(str, k))))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def f(v):
    return f"{round(v, 3):g}"


FONT = "(effects (font (size 1.27 1.27)))"
FONT_HIDE = "(effects (font (size 1.27 1.27)) hide)"

# --- sembol tanımı: pin listesinden dikdörtgen sembol -----------------------
SYMDEF = {}     # key -> (lib_id, text, pin_positions{num:(x,y,side)}, w, h)


def symbol_key(p):
    return p["value"] + "|" + p["fp"] + "|" + "/".join(f"{n}:{nm}" for n, nm, _ in p["pins"])


def make_symbol(p):
    key = symbol_key(p)
    if key in SYMDEF:
        return SYMDEF[key]
    idx = len(SYMDEF) + 1
    name = f"P{idx:03d}_" + "".join(c if c.isalnum() else "_" for c in p["value"])[:24]
    lib_id = "inv:" + name
    pins = p["pins"]
    # aynı numaralı pinleri tekilleştir
    seen, upins = set(), []
    for n, nm, _ in pins:
        if n not in seen:
            seen.add(n)
            upins.append((n, nm))
    n = len(upins)
    two = n <= 2
    if two:
        left, right = upins[:1], upins[1:]
    else:
        half = (n + 1) // 2
        left, right = upins[:half], upins[half:]
    rows = max(len(left), len(right), 1)
    maxname = max([len(nm) for _, nm in upins] + [2])
    w = 5.08 if two else max(10.16, round((maxname * 1.27 * 2 + 2.54) / G) * G)
    h = rows * G + (0 if two else G)
    x0, x1 = -w / 2, w / 2
    ytop = (rows - 1) * G / 2
    pos = {}
    pin_txt = []
    for i, (num, nm) in enumerate(left):
        y = ytop - i * G
        pos[num] = (x0 - G, y, "L")
        pin_txt.append(f'(pin passive line (at {f(x0 - G)} {f(y)} 0) (length 2.54) '
                       f'(name {q(nm)} {FONT}) (number {q(num)} {FONT}))')
    for i, (num, nm) in enumerate(right):
        y = ytop - i * G
        pos[num] = (x1 + G, y, "R")
        pin_txt.append(f'(pin passive line (at {f(x1 + G)} {f(y)} 180) (length 2.54) '
                       f'(name {q(nm)} {FONT}) (number {q(num)} {FONT}))')
    pnames = "(pin_names (offset 0.508) hide)" if two else "(pin_names (offset 0.508))"
    txt = (f'(symbol {q(lib_id)} {pnames} (in_bom yes) (on_board yes)\n'
           f'  (property "Reference" "{p["ref"].rstrip("0123456789")}" (at 0 {f(ytop + G * 1.5)} 0) {FONT})\n'
           f'  (property "Value" {q(p["value"])} (at 0 {f(-ytop - G * 1.5)} 0) {FONT})\n'
           f'  (property "Footprint" {q(p["fp"])} (at 0 0 0) {FONT_HIDE})\n'
           f'  (property "Datasheet" "" (at 0 0 0) {FONT_HIDE})\n'
           f'  (symbol "{name}_0_1" (rectangle (start {f(x0)} {f(ytop + G / 2 + (0 if two else G / 2))}) '
           f'(end {f(x1)} {f(-ytop - G / 2 - (0 if two else G / 2))}) (stroke (width 0.254) (type default)) '
           f'(fill (type background))))\n'
           f'  (symbol "{name}_1_1" ' + " ".join(pin_txt) + '))')
    SYMDEF[key] = (lib_id, txt, pos, w + 2 * G, h + G)
    return SYMDEF[key]


# --- hangi net hangi sayfada ---------------------------------------------------
net_sheets = defaultdict(set)
for p in D.PARTS:
    for _, _, n in p["pins"]:
        if n:
            net_sheets[n].add(p["sheet"])


def label(net, x, y, side):
    ang = 180 if side == "L" else 0
    just = "right" if side == "L" else "left"
    if True:  # PCB net adlarıyla birebir eşleşme için hepsi global
        return (f'(global_label {q(net)} (shape bidirectional) (at {f(x)} {f(y)} {ang}) (fields_autoplaced) '
                f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid {u("gl", net, x, y)}) '
                f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {f(x)} {f(y)} 0) {FONT_HIDE}))')
    return (f'(label {q(net)} (at {f(x)} {f(y)} {ang}) (fields_autoplaced) '
            f'(effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {u("lb", net, x, y)}))')


def snap(v):
    return round(v / G) * G


def write_sheet(sheet, title, page):
    parts = [p for p in D.PARTS if p["sheet"] == sheet]
    body = []
    used = {}
    # yerleşim: satırlar halinde
    XMAX = 395.0
    x, y, rowh = 40.64, 40.64, 0
    for p in parts:
        lib_id, txt, pos, w, h = make_symbol(p)
        used[lib_id] = txt
        maxlbl = max([len(n or "") for _, _, n in p["pins"]] + [4]) * 1.1 + 6
        cw = w + 2 * maxlbl
        if x + cw > XMAX:
            x = 40.64
            y += rowh + 7.62
            rowh = 0
        cx = snap(x + cw / 2)
        cy = snap(y + h / 2)
        su = sym_uuid(p["ref"])
        pin_lines = "\n".join(f'    (pin {q(n)} (uuid {u("pin", p["ref"], n)}))'
                              for n in dict.fromkeys(n for n, _, _ in p["pins"]))
        body.append(
            f'  (symbol (lib_id {q(lib_id)}) (at {f(cx)} {f(cy)} 0) (unit 1) (in_bom {"no" if p["dnp"] else "yes"}) '
            f'(on_board yes) (dnp {"yes" if p["dnp"] else "no"}) (uuid {su})\n'
            f'    (property "Reference" {q(p["ref"])} (at {f(cx)} {f(cy - h / 2 - 1.27)} 0) {FONT})\n'
            f'    (property "Value" {q(p["value"])} (at {f(cx)} {f(cy + h / 2 + 1.27)} 0) {FONT})\n'
            f'    (property "Footprint" {q(p["fp"])} (at {f(cx)} {f(cy)} 0) {FONT_HIDE})\n'
            f'    (property "Datasheet" "" (at {f(cx)} {f(cy)} 0) {FONT_HIDE})\n'
            f'    (property "MPN" {q(p["mpn"])} (at {f(cx)} {f(cy)} 0) {FONT_HIDE})\n'
            f'    (property "Description" {q(p["desc"])} (at {f(cx)} {f(cy)} 0) {FONT_HIDE})\n'
            f'{pin_lines}\n'
            f'    (instances (project {q(PROJECT)} (path "/{ROOT_UUID}/{sheet_uuid(sheet)}" '
            f'(reference {q(p["ref"])}) (unit 1))))\n  )')
        done = set()
        for (n, _nm, net) in p["pins"]:
            if n in done:
                continue
            done.add(n)
            px, py, side = pos[n]
            ax, ay = cx + px, cy - py
            if not net:
                body.append(f'  (no_connect (at {f(ax)} {f(ay)}) (uuid {u("nc", p["ref"], n)}))')
                continue
            ex = ax - G if side == "L" else ax + G
            body.append(f'  (wire (pts (xy {f(ax)} {f(ay)}) (xy {f(ex)} {f(ay)})) (stroke (width 0) (type default)) '
                        f'(uuid {u("w", p["ref"], n)}))')
            body.append("  " + label(net, ex, ay, side))
        x += cw + 5.08
        rowh = max(rowh, h + 5.08)
    paper = "A3" if y + rowh < 270 else ("A2" if y + rowh < 390 else "A1")
    txt = (f'(kicad_sch (version 20230121) (generator eeschema)\n  (uuid {sheet_uuid(sheet)})\n'
           f'  (paper "{paper}")\n  (title_block (title {q(title)}) (company "10 kW Saf Sinüs Akıllı İnverter") '
           f'(rev "0.1") (comment 1 "design.py ile otomatik üretildi — elle düzenlemeyin, design.py düzenleyin"))\n'
           f'  (lib_symbols\n' + "\n".join(used.values()) + '\n  )\n' + "\n".join(body) + "\n)\n")
    open(os.path.join(KDIR, sheet + ".kicad_sch"), "w").write(txt)


for i, (sheet, title) in enumerate(D.SHEETS):
    write_sheet(sheet, title, i + 2)

# --- kök şema -------------------------------------------------------------------
blocks = []
for i, (sheet, title) in enumerate(D.SHEETS):
    col, row = i % 3, i // 3
    x, y = 30 + col * 120, 50 + row * 60
    blocks.append(
        f'  (sheet (at {x} {y}) (size 90 35) (fields_autoplaced) (stroke (width 0.1524) (type solid)) '
        f'(fill (color 0 0 0 0.0000)) (uuid {sheet_uuid(sheet)})\n'
        f'    (property "Sheetname" {q(title)} (at {x} {y - 0.7} 0) (effects (font (size 1.8 1.8)) (justify left bottom)))\n'
        f'    (property "Sheetfile" {q(sheet + ".kicad_sch")} (at {x} {y + 35.6} 0) '
        f'(effects (font (size 1.27 1.27)) (justify left top)))\n'
        f'    (instances (project {q(PROJECT)} (path "/{ROOT_UUID}" (page "{i + 2}"))))\n  )')
notes = [
    "10 kW SAF SİNÜS AKILLI İNVERTER — Blok yapısı",
    "48V akü -> 2x5kW PSFB DC-DC (HF trafo, kart dışı) -> SiC doğrultucu -> 400V DC bara",
    "400V bara -> SiC tam köprü (unipolar SPWM 20kHz) -> LC filtre -> 230VAC 50Hz",
    "Kontrol: STM32G474 HRTIM | Akıllı: ESP32-S3 WiFi/BLE + OTA | BMS: CAN | Modbus: RS485",
    "UYARI: 400VDC ve 230VAC ölümcül gerilimlerdir. SELV/HV bariyeri güçlendirilmiş yalıtımdır.",
]
ntxt = "\n".join(f'  (text {q(s)} (at 30 {20 + i * 5} 0) (effects (font (size {2.5 if i == 0 else 1.8} '
                 f'{2.5 if i == 0 else 1.8}) {"bold" if i in (0, 4) else ""}) (justify left bottom)) '
                 f'(uuid {u("note", i)}))' for i, s in enumerate(notes))
root = (f'(kicad_sch (version 20230121) (generator eeschema)\n  (uuid {ROOT_UUID})\n  (paper "A3")\n'
        f'  (title_block (title "10 kW Saf Sinüs Akıllı İnverter") (rev "0.1"))\n  (lib_symbols)\n'
        + ntxt + "\n" + "\n".join(blocks) +
        '\n  (sheet_instances (path "/" (page "1")))\n)\n')
open(os.path.join(KDIR, PROJECT + ".kicad_sch"), "w").write(root)
print("şema yazıldı:", len(D.SHEETS), "sayfa,", len(SYMDEF), "sembol tipi")
