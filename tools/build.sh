#!/bin/bash
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
# Çıktıları yeniden üretir.
#   tools/build.sh             : mevcut (yönlendirilmiş) PCB'den yalnızca çıktı al
#   tools/build.sh --regen-pcb : PCB'yi design.py'den SIFIRDAN üret (izler silinir!)
set -e
cd "$(dirname "$0")/.."
if [ "$1" = "--regen-pcb" ]; then
  python3 tools/gen_pcb.py | grep -v genişletildi
  python3 tools/gen_project.py
  python3 tools/fill_drc.py
fi
python3 tools/gen_project.py >/dev/null   # SaveBoard proje dosyasını ezer -> yeniden yaz
python3 tools/gen_sch.py
python3 tools/gen_bom.py
python3 tools/gen_cost.py >/dev/null
O=output; P=kicad/inverter10k
kicad-cli sch export pdf -o $O/sema.pdf $P.kicad_sch >/dev/null
kicad-cli sch export netlist --format kicadxml -o $O/netlist.xml $P.kicad_sch >/dev/null
sed -i "s#<source>.*/kicad/#<source>kicad/#" $O/netlist.xml   # mutlak yolu gizle
mkdir -p $O/gerber
kicad-cli pcb export gerbers -l "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" -o $O/gerber/ $P.kicad_pcb >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th -o $O/gerber/ $P.kicad_pcb >/dev/null
kicad-cli pcb export pos --format csv --units mm --side both -o $O/dizgi_pos.csv $P.kicad_pcb >/dev/null
for L in "top:F.Cu,F.Silkscreen,Edge.Cuts" "bottom:B.Cu,B.Silkscreen,Edge.Cuts" "In1:In1.Cu,Edge.Cuts" "In2:In2.Cu,Edge.Cuts"; do
  n=${L%%:*}; kicad-cli pcb export svg -l "${L#*:}" --exclude-drawing-sheet --page-size-mode 2 -o /tmp/pcb_$n.svg $P.kicad_pcb >/dev/null
  rsvg-convert -w 2400 -b white /tmp/pcb_$n.svg -o $O/pcb_$n.png
done
echo "çıktılar hazır: $O/"
