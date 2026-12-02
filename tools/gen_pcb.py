#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""design.py -> kicad/inverter10k.kicad_pcb (KiCad 7/8)."""
import os
import sys
import uuid
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402

ROOT = os.path.dirname(HERE)
KDIR = os.path.join(ROOT, "kicad")
PCB = os.path.join(KDIR, "inverter10k.kicad_pcb")
FPROOT = "/usr/share/kicad/footprints"
OX, OY = 20.0, 20.0           # sayfa ofseti
NS = uuid.UUID("6b1f3c1e-6f0e-4a55-9a51-10c0ffee0001")


def mm(v):
    return pcbnew.FromMM(v)


def V(x, y):
    return pcbnew.VECTOR2I(mm(x + OX), mm(y + OY))


def sym_uuid(ref):
    return str(uuid.uuid5(NS, "sym:" + ref))


def sheet_uuid(sheet):
    return str(uuid.uuid5(NS, "sheet:" + sheet))


def load_fp(fpid):
    lib, name = fpid.split(":")
    path = os.path.join(KDIR, "inverter.pretty") if lib == "inverter" else os.path.join(FPROOT, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError("footprint yok: " + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
nets = {}


def net(name):
    if name not in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
    return nets[name]


# ---------------------------------------------------------------------------
# Kart dış hattı + izolasyon yarıkları
# ---------------------------------------------------------------------------
def edge_rect(x0, y0, x1, y1, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_RECT)
    s.SetStart(V(x0, y0))
    s.SetEnd(V(x1, y1))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(width))
    board.Add(s)


def edge_slot(x, y0, y1, w=2.0):
    """Dikey frezelenmiş yarık (oval uçlu)."""
    r = w / 2
    for (a, b) in [((x - r, y0), (x - r, y1)), ((x + r, y0), (x + r, y1))]:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a))
        s.SetEnd(V(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)
    for (cy, sa) in [(y0, 180), (y1, 0)]:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetCenter(V(x, cy))
        if sa == 180:
            s.SetStart(V(x + r, cy))
            s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(-180, pcbnew.DEGREES_T))
        else:
            s.SetStart(V(x - r, cy))
            s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(-180, pcbnew.DEGREES_T))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)


edge_rect(0, 0, D.BOARD_W, D.BOARD_H)
for (y0, y1) in D.SLOTS:
    edge_slot(D.BARRIER_X, y0, y1, 2.0)

# ---------------------------------------------------------------------------
# Footprint'ler
# ---------------------------------------------------------------------------
occupied = {"F": [], "B": []}   # (x0,y0,x1,y1) mm


def bbox_mm(fp):
    bb = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetX()) - OX, pcbnew.ToMM(bb.GetY()) - OY,
            pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY)


def is_tht(fp):
    return any(p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for p in fp.Pads())


def overlaps(r, lst, m):
    for o in lst:
        if r[0] < o[2] + m and r[2] + m > o[0] and r[1] < o[3] + m and r[3] + m > o[1]:
            return True
    return False


def sides_of(fp, side):
    return ["F", "B"] if is_tht(fp) else [side]


def mark(fp, side):
    r = bbox_mm(fp)
    if any(p.GetNetname() == "PE" for p in fp.Pads()):     # PE çevresinde 3.2 mm temel yalıtım
        r = (r[0] - 3.0, r[1] - 3.0, r[2] + 3.0, r[3] + 3.0)
    for s in sides_of(fp, side):
        occupied[s].append(r)


fps = {}
auto = []
for p in D.PARTS:
    fp = load_fp(p["fp"])
    fp.SetReference(p["ref"])
    fp.SetValue(p["value"])
    fp.SetPath(pcbnew.KIID_PATH(f"/{sheet_uuid(p['sheet'])}/{sym_uuid(p['ref'])}"))
    padnet = {num: n for (num, _nm, n) in p["pins"] if n}
    for pad in fp.Pads():
        num = pad.GetNumber()
        if num in padnet:
            pad.SetNet(net(padnet[num]))
    board.Add(fp)
    if p["side"] == "B":
        fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(p["rot"])
    if p.get("dnp"):
        try:
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM)
        except Exception:
            pass
    fps[p["ref"]] = (fp, p)
    if p["pos"] is not None:
        fp.SetPosition(V(*p["pos"]))
        mark(fp, p["side"])
    else:
        auto.append((fp, p))

missing_regions = set()
for fp, p in auto:
    g = p["group"]
    reg = D.REGIONS.get(g)
    if reg is None:
        missing_regions.add(g)
        reg = (2, 2, D.BOARD_W - 2, D.BOARD_H - 2)
    hv = reg[0] > D.BARRIER_X
    margin = 1.0 if hv else 0.35
    fp.SetPosition(V(0, 0))
    r0 = bbox_mm(fp)
    w, h = r0[2] - r0[0], r0[3] - r0[1]
    placed = False
    grow = 0.0
    while not placed and grow < 80:
        x0, y0, x1, y1 = reg[0] - grow, reg[1] - grow, reg[2] + grow, reg[3] + grow
        x0, y0 = max(x0, 1.0), max(y0, 1.0)
        x1, y1 = min(x1, D.BOARD_W - 1.0), min(y1, D.BOARD_H - 1.0)
        if hv:
            x0 = max(x0, D.BARRIER_X + 4.5)
        else:
            x1 = min(x1, D.BARRIER_X - 4.5)
        y = y0
        while y + h <= y1 and not placed:
            x = x0
            while x + w <= x1:
                cand = (x, y, x + w, y + h)
                if not any(overlaps(cand, occupied[s], margin) for s in sides_of(fp, p["side"])):
                    fp.SetPosition(V(x - r0[0], y - r0[1]))
                    mark(fp, p["side"])
                    placed = True
                    break
                x += 0.5
            y += 0.5
        if not placed:
            grow += 4.0
    if not placed:
        print("YERLEŞTİRİLEMEDİ:", p["ref"], g)
    elif grow > 0:
        print(f"  bölge genişletildi +{grow:.0f}mm: {p['ref']} ({g})")
if missing_regions:
    print("Tanımsız bölgeler:", sorted(missing_regions))

# ---------------------------------------------------------------------------
# Bakır bölgeler (zone)
# ---------------------------------------------------------------------------
LAYERS = {"F": pcbnew.F_Cu, "In1": pcbnew.In1_Cu, "In2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}


def zone(netname, layer, pts, prio=0, clearance=None, minw=0.25, thermal=True):
    z = pcbnew.ZONE(board)
    z.SetLayer(LAYERS[layer])
    z.SetNet(net(netname))
    ol = z.Outline()
    ol.NewOutline()
    for (x, y) in pts:
        ol.Append(mm(x + OX), mm(y + OY))
    z.SetAssignedPriority(prio)
    z.SetMinThickness(mm(minw))
    if clearance is not None:
        z.SetLocalClearance(mm(clearance))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(mm(0.5))
    z.SetThermalReliefSpokeWidth(mm(1.0 if thermal else 0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(f"{netname}@{layer}")
    board.Add(z)
    return z


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


for z in D.ZONES:
    zone(z["net"], z["layer"], rect(*z["rect"]) if "rect" in z else z["pts"], prio=z.get("prio", 0),
         thermal=z.get("thermal", False))

# Bariyer kanalında bakır yasak bölgesi (tüm katmanlar) — izolatör gövdeleri hariç
for (y0, y1) in D.KEEPOUT_BANDS:
    ko = pcbnew.ZONE(board)
    ko.SetIsRuleArea(True)
    ko.SetDoNotAllowCopperPour(True)
    ko.SetDoNotAllowTracks(True)
    ko.SetDoNotAllowVias(True)
    ko.SetDoNotAllowPads(False)
    ko.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for l in LAYERS.values():
        ls.AddLayer(l)
    ko.SetLayerSet(ls)
    ol = ko.Outline()
    ol.NewOutline()
    for (x, y) in rect(D.BARRIER_X - 3.2, y0, D.BARRIER_X + 3.2, y1):
        ol.Append(mm(x + OX), mm(y + OY))
    ko.SetZoneName("ISOLATION_BARRIER")
    board.Add(ko)

# ---------------------------------------------------------------------------
# Serigrafi: alan etiketleri ve uyarılar
# ---------------------------------------------------------------------------
def text(s, x, y, size=2.0, layer=pcbnew.F_SilkS, bold=True):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15))
    t.SetBold(bold)
    board.Add(t)


for (s, x, y, sz) in D.SILK:
    text(s, x, y, sz)

ds = board.GetDesignSettings()
ds.SetBoardThickness(mm(2.0))

pcbnew.SaveBoard(PCB, board)
print("PCB yazıldı:", PCB, "| parça:", len(D.PARTS), "| net:", len(nets))
