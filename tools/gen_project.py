#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""Proje dosyası (.kicad_pro: net sınıfları) + izolasyon DRC kuralları (.kicad_dru)."""
import json, os
K = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kicad")

def nc(name, clr, tw, via=0.8, drill=0.4, dp=0.2):
    return {"name": name, "clearance": clr, "track_width": tw, "via_diameter": via, "via_drill": drill,
            "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": dp, "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12, "line_style": 0,
            "schematic_color": "rgba(0, 0, 0, 0.000)", "pcb_color": "rgba(0, 0, 0, 0.000)"}

classes = [nc("Default", 0.2, 0.25),
           nc("LV_POWER", 0.3, 3.0, 1.2, 0.6),
           nc("PE", 0.5, 2.0, 1.2, 0.6)]
HV = {"HV_BUS": "HVB_*", "HV_GND": "HVG_*", "HV_SW1": "HS1_*", "HV_SW2": "HS2_*", "HV_TA": "HTA_*",
      "HV_TB": "HTB_*", "HV_ACL": "ACO_L*", "HV_ACN": "ACO_N*", "HV_GRIDL": "GRID_L*", "HV_GRIDN": "GRID_N*",
      "HV_AUX": "HAX_*"}
HV_WIDE = {"HV_BUS": (1.6, 2.0), "HV_TA": (1.6, 2.0), "HV_TB": (1.6, 2.0), "HV_ACL": (1.6, 3.0),
           "HV_ACN": (1.6, 3.0), "HV_GRIDL": (1.6, 0.5), "HV_GRIDN": (1.6, 0.5)}
for n in HV:
    clr, tw = HV_WIDE.get(n, (0.25, 0.5))   # HVG/HS*/HAX: ince adımlı IC pinleri -> özel kurallar
    classes.append(nc(n, clr, tw, 1.0, 0.5))
patterns = [{"netclass": n, "pattern": p} for n, p in HV.items()]
patterns += [{"netclass": "LV_POWER", "pattern": p} for p in ["BAT+", "PA_SW*", "PB_SW*"]]
patterns += [{"netclass": "PE", "pattern": "PE"}]

pro = {
  "board": {"design_settings": {"defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2},
            "rules": {"min_clearance": 0.15, "min_track_width": 0.12, "min_via_diameter": 0.5,
                      "min_through_hole_diameter": 0.3, "min_copper_edge_clearance": 0.4,
                      "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25},
            "track_widths": [0.0, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0],
            "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.8, "drill": 0.4},
                               {"diameter": 1.2, "drill": 0.6}]}},
  "meta": {"filename": "inverter10k.kicad_pro", "version": 1},
  "net_settings": {"classes": classes, "meta": {"version": 3}, "netclass_patterns": patterns},
  "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
  "schematic": {"drawing": {"default_line_thickness": 6.0}, "meta": {"version": 1}},
  "sheets": [], "text_variables": {},
  "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
}
json.dump(pro, open(os.path.join(K, "inverter10k.kicad_pro"), "w"), indent=2)
open(os.path.join(K, "fp-lib-table"), "w").write(
    '(fp_lib_table\n  (lib (name "inverter")(type "KiCad")(uri "${KIPRJMOD}/inverter.pretty")(options "")(descr "Proje footprintleri"))\n)\n')

dru = """(version 1)
# --- 10 kW inverter izolasyon kuralları (IEC 62477-1 / IEC 60664-1, OVC II, PD2, CTI>=175) ---
# SELV (akü) <-> 400V/AC domaini: güçlendirilmiş yalıtım. Hava aralığı >= 6.4 mm,
# yüzey kaçak yolu bariyer yarıkları ile >= 8 mm.
(rule "SELV_HV_reinforced"
  (constraint clearance (min 6.4mm))
  (condition "A.NetClass == 'HV_*' && B.NetClass != 'HV_*' && B.NetClass != 'PE' && B.NetName != ''"))
# HV <-> PE: temel yalıtım
(rule "HV_PE_basic"
  (constraint clearance (min 3.2mm))
  (condition "A.NetClass == 'HV_*' && B.NetClass == 'PE'"))
# HV domainleri arası (<= 450 V fark), dış katman, konformal kaplama varsayımı (IPC-2221 B4 x2)
(rule "HV_inter_outer"
  (layer outer)
  (constraint clearance (min 1.6mm))
  (condition "A.NetClass == 'HV_*' && B.NetClass == 'HV_*' && A.NetClass != B.NetClass"))
(rule "HV_inter_inner"
  (layer inner)
  (constraint clearance (min 0.8mm))
  (condition "A.NetClass == 'HV_*' && B.NetClass == 'HV_*' && A.NetClass != B.NetClass"))
# ACS772 primer iletkeni: IP+ / IP- aynı akım yolu (fark < 1 V)
(rule "ACS772_primary"
  (constraint clearance (min 0.5mm))
  (condition "A.NetName == 'ACO_L' && B.NetName == 'ACO_LS'"))
# Yüksek akım LV düğümleri (<= 100 V)
(rule "LV_power"
  (constraint clearance (min 0.3mm))
  (condition "A.NetClass == 'LV_POWER' && B.NetClass == 'LV_POWER' && A.NetName != B.NetName"))
"""
open(os.path.join(K, "inverter10k.kicad_dru"), "w").write(dru)
print("proje + kurallar yazıldı")
