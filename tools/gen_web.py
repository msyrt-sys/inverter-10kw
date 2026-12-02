#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""WordPress yayın paketi: web/wordpress/ (TR + EN Gutenberg yazıları, medya, indirmeler)."""
import os
import shutil
import subprocess
import sys
import zipfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gen_cost as COST  # noqa: E402

OUT = os.path.join(ROOT, "web", "wordpress")
MEDIA = os.path.join(OUT, "media")
BASE = "/wp-content/uploads/inverter10k/"      # medya klasörünün sitedeki yolu
REPO = "https://github.com/msyrt-sys/inverter-10kw"
SLUG = {"tr": "10-kw-saf-sinus-akilli-inverter", "en": "10-kw-pure-sine-smart-inverter"}

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(MEDIA)
for f in os.listdir(os.path.join(HERE, "web_static")):        # KURULUM.md, medya_yolu_degistir.sh
    shutil.copy2(os.path.join(HERE, "web_static", f), OUT)

# -----------------------------------------------------------------------------
# 1) Blok şeması (SVG -> PNG), iki dil
# -----------------------------------------------------------------------------
L = {
    "tr": dict(selv="SELV — akü tarafı (48 V)", hv="Yüksek gerilim tarafı (400 V DC / 230 V AC)",
               barrier="güçlendirilmiş\nizolasyon", bat="48 V akü\nLiFePO4 16S", lvbus="LV DC bara\n16 × 1000 µF",
               dcA="PSFB DC-DC A\n5 kW · 8× IRFP4468", dcB="PSFB DC-DC B\n5 kW · 8× IRFP4468",
               xf="HF trafo 1:11\n(kart dışı)", rect="SiC doğrultucu\n+ çıkış şoku",
               bus="400 V DC bara\n8 × 560 µF", inv="SiC tam köprü\n4× C3M0025065K · 20 kHz",
               filt="LC filtre\n2×400 µH · 9.4 µF", out="230 V AC\n50 Hz · 10 kW",
               mcu="STM32G474\nHRTIM kontrol", esp="ESP32-S3\nWiFi · BLE · OTA", io="CAN (BMS) · RS485\nUSB-C · HMI",
               drv="UCC21520\nizoleli sürücü", sense="AMC1351 ×4\nizoleli ölçüm", pwm="PWM", meas="V / I"),
    "en": dict(selv="SELV — battery side (48 V)", hv="High-voltage side (400 V DC / 230 V AC)",
               barrier="reinforced\nisolation", bat="48 V battery\nLiFePO4 16S", lvbus="LV DC bus\n16 × 1000 µF",
               dcA="PSFB DC-DC A\n5 kW · 8× IRFP4468", dcB="PSFB DC-DC B\n5 kW · 8× IRFP4468",
               xf="HF transformer 1:11\n(off-board)", rect="SiC rectifier\n+ output choke",
               bus="400 V DC bus\n8 × 560 µF", inv="SiC full bridge\n4× C3M0025065K · 20 kHz",
               filt="LC filter\n2×400 µH · 9.4 µF", out="230 V AC\n50 Hz · 10 kW",
               mcu="STM32G474\nHRTIM control", esp="ESP32-S3\nWiFi · BLE · OTA", io="CAN (BMS) · RS485\nUSB-C · HMI",
               drv="UCC21520\nisolated driver", sense="AMC1351 ×4\nisolated sensing", pwm="PWM", meas="V / I"),
}


def box(x, y, w, h, text, fill, stroke="#33475b", bold=False):
    lines = text.split("\n")
    ty = y + h / 2 - (len(lines) - 1) * 9
    t = "".join(f'<tspan x="{x + w / 2}" y="{ty + i * 18:.0f}">{s}</tspan>' for i, s in enumerate(lines))
    fw = "700" if bold else "500"
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>'
            f'<text text-anchor="middle" dominant-baseline="middle" font-size="14" font-weight="{fw}" fill="#1b2733">{t}</text>')


def arrow(x1, y1, x2, y2, label="", color="#33475b", dash=False):
    d = ' stroke-dasharray="6 4"' if dash else ""
    s = (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2.4"{d} '
         f'marker-end="url(#ah)"/>')
    if label:
        s += (f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 - 7}" text-anchor="middle" font-size="12" '
              f'fill="{color}" font-weight="600" paint-order="stroke" stroke="#ffffff" stroke-width="5">{label}</text>')
    return s


def diagram(lang):
    t = L[lang]
    W, H = 1500, 640
    bx = 640                                    # bariyer x
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Inter, Segoe UI, Arial, sans-serif">',
         '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
         'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#33475b"/></marker></defs>',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<rect x="10" y="10" width="{bx - 30}" height="{H - 20}" rx="14" fill="#eaf5ee"/>',
         f'<rect x="{bx + 20}" y="10" width="{W - bx - 30}" height="{H - 20}" rx="14" fill="#fdecea"/>',
         f'<text x="28" y="40" font-size="16" font-weight="700" fill="#1e6b3a">{t["selv"]}</text>',
         f'<text x="{bx + 38}" y="40" font-size="16" font-weight="700" fill="#a3281c">{t["hv"]}</text>',
         f'<line x1="{bx}" y1="20" x2="{bx}" y2="{H - 20}" stroke="#c0392b" stroke-width="3" stroke-dasharray="10 7"/>']
    bl = t["barrier"].split("\n")
    s.append(f'<rect x="{bx - 62}" y="{H - 70}" width="124" height="38" rx="6" fill="#ffffff" stroke="#c0392b"/>'
             f'<text x="{bx}" y="{H - 55}" text-anchor="middle" font-size="12" font-weight="700" fill="#c0392b">'
             f'<tspan x="{bx}" dy="0">{bl[0]}</tspan><tspan x="{bx}" dy="15">{bl[1]}</tspan></text>')
    # güç yolu
    s.append('<rect x="381" y="62" width="176" height="226" rx="10" fill="none" stroke="#33475b" '
             'stroke-width="1.2" stroke-dasharray="5 4"/>')
    s.append(box(30, 140, 140, 70, t["bat"], "#d6eadc", bold=True))
    s.append(box(200, 140, 145, 70, t["lvbus"], "#ffffff"))
    s.append(box(390, 75, 158, 64, t["dcA"], "#ffffff"))
    s.append(box(390, 210, 158, 64, t["dcB"], "#ffffff"))
    s.append(box(bx - 80, 140, 160, 70, t["xf"], "#fff6d6", stroke="#b7950b", bold=True))
    s.append(box(760, 140, 150, 70, t["rect"], "#ffffff"))
    s.append(box(945, 140, 150, 70, t["bus"], "#ffffff"))
    s.append(box(1130, 140, 180, 70, t["inv"], "#ffffff"))
    s.append(box(1130, 260, 180, 64, t["filt"], "#ffffff"))
    s.append(box(1340, 260, 140, 64, t["out"], "#f6d5d1", bold=True))
    s += [arrow(170, 175, 200, 175), arrow(345, 165, 390, 112), arrow(345, 185, 390, 238),
          arrow(548, 107, bx - 80, 160), arrow(548, 242, bx - 80, 192),
          arrow(bx + 80, 175, 760, 175), arrow(910, 175, 945, 175), arrow(1095, 175, 1130, 175),
          arrow(1220, 210, 1220, 260), arrow(1310, 292, 1340, 292)]
    # kontrol
    s.append(box(200, 420, 170, 70, t["mcu"], "#dbe7f7", bold=True))
    s.append(box(30, 420, 125, 70, t["esp"], "#dbe7f7"))
    s.append(box(30, 530, 140, 64, t["io"], "#ffffff"))
    s.append(box(bx - 85, 400, 170, 60, t["drv"], "#fff6d6", stroke="#b7950b"))
    s.append(box(bx - 85, 500, 170, 60, t["sense"], "#fff6d6", stroke="#b7950b"))
    s += [arrow(155, 455, 200, 455), arrow(92, 490, 92, 530),
          arrow(370, 432, bx - 85, 430, t["pwm"]),
          arrow(bx + 85, 425, 1160, 212, t["pwm"] + " (SiC)", dash=True),
          arrow(1010, 530, bx + 85, 530, t["meas"]), arrow(bx - 85, 530, 370, 470),
          arrow(330, 420, 469, 290, t["pwm"] + " ×8")]
    s.append('<text x="177" y="446" text-anchor="middle" font-size="11" font-weight="600" fill="#33475b">UART</text>')
    s.append('<polyline points="1020,210 1020,530 1010,530" fill="none" stroke="#33475b" stroke-width="1.6" '
             'stroke-dasharray="4 4"/><polyline points="1260,324 1260,530 1020,530" fill="none" stroke="#33475b" '
             'stroke-width="1.6" stroke-dasharray="4 4"/>')
    s.append("</svg>")
    p = os.path.join(MEDIA, f"blok-semasi-{lang}.svg")
    open(p, "w").write("\n".join(s))
    subprocess.run(["rsvg-convert", "-w", "1800", p, "-o", p.replace(".svg", ".png")], check=True)
    os.remove(p)        # WordPress varsayılan olarak SVG yüklemesine izin vermez


for lg in ("tr", "en"):
    diagram(lg)

# -----------------------------------------------------------------------------
# 2) PCB ve şema görselleri (sıkıştırılmış JPG)
# -----------------------------------------------------------------------------
def jpg(src, dst, width=1800, crop=None):
    im = Image.open(src).convert("RGB")
    if crop:
        w, h = im.size
        im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    im.save(os.path.join(MEDIA, dst), "JPEG", quality=86, optimize=True, progressive=True)


O = os.path.join(ROOT, "output")
jpg(f"{O}/pcb_top.png", "pcb-ust-katman.jpg")
jpg(f"{O}/pcb_bottom.png", "pcb-alt-katman.jpg")
jpg(f"{O}/pcb_In1.png", "pcb-ic-katman-1.jpg", 1200)
jpg(f"{O}/pcb_In2.png", "pcb-ic-katman-2.jpg", 1200)
jpg(f"{O}/pcb_top.png", "pcb-detay-izolasyon.jpg", 1400, crop=(0.36, 0.25, 0.64, 0.80))
jpg(f"{O}/pcb_top.png", "pcb-detay-kontrol.jpg", 1400, crop=(0.0, 0.28, 0.48, 0.72))
tmp = "/tmp/claude-1000/sch"
os.makedirs(tmp, exist_ok=True)
for page, name in [(3, "sema-dcdc-a"), (6, "sema-sic-inverter"), (9, "sema-stm32"), (1, "sema-kok")]:
    subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "110", "-png", "-singlefile",
                    f"{O}/sema.pdf", f"{tmp}/{name}"], check=True)
    jpg(f"{tmp}/{name}.png", f"{name}.jpg", 1800)

# -----------------------------------------------------------------------------
# 3) İndirilebilir dosyalar
# -----------------------------------------------------------------------------
def zipdir(zpath, items, arc_root):
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for it in items:
            full = os.path.join(ROOT, it)
            if os.path.isdir(full):
                for dp, _, fs in os.walk(full):
                    for f in fs:
                        if f.endswith((".jar", ".lck")) or "-backups" in dp or f.startswith("_autosave"):
                            continue
                        fp = os.path.join(dp, f)
                        z.write(fp, os.path.join(arc_root, os.path.relpath(fp, ROOT)))
            else:
                z.write(full, os.path.join(arc_root, it))


zipdir(os.path.join(MEDIA, "inverter10k-kicad-proje.zip"),
       ["README.md", "LICENSES", "docs", "kicad", "tools/design.py", "tools/gen_pcb.py", "tools/gen_pcb_ids.py",
        "tools/gen_sch.py", "tools/gen_project.py", "tools/gen_bom.py", "tools/gen_cost.py", "tools/fill_drc.py",
        "tools/import_ses.py", "tools/clean_dangling.py", "tools/build.sh"], "inverter10k")
zipdir(os.path.join(MEDIA, "inverter10k-gerber.zip"), ["output/gerber"], "inverter10k-gerber")
for f, n in [("sema.pdf", "inverter10k-sema.pdf"), ("BOM.csv", "inverter10k-BOM.csv"),
             ("MALIYET.csv", "inverter10k-maliyet.csv")]:
    shutil.copy(f"{O}/{f}", os.path.join(MEDIA, n))


def size(n):
    b = os.path.getsize(os.path.join(MEDIA, n))
    return f"{b / 1e6:.1f} MB" if b > 1e6 else f"{b / 1e3:.0f} kB"


# -----------------------------------------------------------------------------
# 4) Gutenberg blokları
# -----------------------------------------------------------------------------
def H(txt, lvl=2):
    return f'<!-- wp:heading {{"level":{lvl}}} -->\n<h{lvl} class="wp-block-heading">{txt}</h{lvl}>\n<!-- /wp:heading -->'


def Pp(txt):
    return f"<!-- wp:paragraph -->\n<p>{txt}</p>\n<!-- /wp:paragraph -->"


def IMG(src, alt, cap):
    return ('<!-- wp:image {"sizeSlug":"full","linkDestination":"media"} -->\n'
            f'<figure class="wp-block-image size-full"><a href="{BASE}{src}"><img src="{BASE}{src}" alt="{alt}"/></a>'
            f'<figcaption class="wp-element-caption">{cap}</figcaption></figure>\n<!-- /wp:image -->')


def GALLERY(items):
    inner = "\n".join(
        '<!-- wp:image {"sizeSlug":"large","linkDestination":"media"} -->\n'
        f'<figure class="wp-block-image size-large"><a href="{BASE}{s}"><img src="{BASE}{s}" alt="{a}"/></a>'
        f'<figcaption class="wp-element-caption">{a}</figcaption></figure>\n<!-- /wp:image -->' for s, a in items)
    return ('<!-- wp:gallery {"columns":2,"imageCrop":false,"linkTo":"media"} -->\n'
            f'<figure class="wp-block-gallery has-nested-images columns-2">{inner}</figure>\n'
            '<!-- /wp:gallery -->')


def UL(items):
    li = "\n".join(f"<!-- wp:list-item -->\n<li>{i}</li>\n<!-- /wp:list-item -->" for i in items)
    return f'<!-- wp:list -->\n<ul class="wp-block-list">{li}</ul>\n<!-- /wp:list -->'


def TABLE(head, rows, cap=""):
    th = "".join(f"<th>{h}</th>" for h in head)
    thead = f"<thead><tr>{th}</tr></thead>" if any(head) else ""
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    fc = f'<figcaption class="wp-element-caption">{cap}</figcaption>' if cap else ""
    return ('<!-- wp:table {"className":"is-style-stripes"} -->\n'
            f'<figure class="wp-block-table is-style-stripes"><table>{thead}<tbody>{tr}</tbody>'
            f'</table>{fc}</figure>\n<!-- /wp:table -->')


def NOTE(txt, color="#fdecea"):
    return (f'<!-- wp:paragraph {{"style":{{"color":{{"background":"{color}"}}}}}} -->\n'
            f'<p class="has-background" style="background-color:{color}">{txt}</p>\n<!-- /wp:paragraph -->')


def FILES(items, btn):
    out = []
    for f, label in items:
        out.append(f'<!-- wp:file {{"href":"{BASE}{f}"}} -->\n<div class="wp-block-file"><a href="{BASE}{f}">'
                   f'{label} ({size(f)})</a><a href="{BASE}{f}" class="wp-block-file__button wp-element-button" '
                   f'download>{btn}</a></div>\n<!-- /wp:file -->')
    return "\n\n".join(out)


def DETAILS(summary, inner):
    return (f'<!-- wp:details -->\n<details class="wp-block-details"><summary>{summary}</summary>'
            f'{inner}</details>\n<!-- /wp:details -->')


def SEP():
    return '<!-- wp:separator -->\n<hr class="wp-block-separator has-alpha-channel-opacity"/>\n<!-- /wp:separator -->'


def tl(v):
    return f"{v:,.0f}".replace(",", ".")


S = COST.summary
top = [(r[1], r[2], tl(float(r[9]))) for r in COST.out_rows[:8]]

T = {
"tr": dict(
    title="10 kW Saf Sinüs Akıllı İnverter — Açık Donanım PCB Tasarımı",
    other=("English version", SLUG["en"]),
    intro=("48 V aküden 230 V / 50 Hz saf sinüs üreten, WiFi ile izlenebilen 10 kW'lık bir inverterin güç ve kontrol "
           "kartını sıfırdan tasarladım. Şema, 4 katmanlı PCB, izolasyon kuralları, Gerber dosyaları ve Türkiye "
           "fiyatlarıyla maliyet analizi aşağıda; tüm KiCad dosyaları indirilebilir."),
    warn=("<strong>⚠️ Güvenlik uyarısı:</strong> Bu kartta 400 V DC ve 230 V AC bulunur; ikisi de öldürücüdür. 48 V "
          "tarafında ise yüzlerce amperlik kısa devre akımı vardır. Bu bir <strong>mühendislik taslağıdır (rev 0.1)</strong>, "
          "üretime hazır değildir. Yüksek gerilim deneyiminiz yoksa üretmeyin."),
    h_spec="Özellikler",
    spec=[("Sürekli çıkış gücü", "10 kW"), ("Çıkış", "230 V AC ±%2, 50 Hz, THD &lt; %3"),
          ("DC giriş", "48 V LiFePO4 (16S), 42–58,4 V"), ("Maks. giriş akımı", "≈ 256 A"),
          ("Hedef verim", "%93"), ("İzolasyon", "Akü ↔ 400 V tarafı güçlendirilmiş yalıtım"),
          ("Kontrol", "STM32G474 (HRTIM, 184 ps PWM çözünürlüğü)"),
          ("Akıllı arayüz", "ESP32-S3: WiFi, BLE, kablosuz güncelleme (OTA)"),
          ("Haberleşme", "CAN (BMS), RS485 Modbus, USB-C, LCD + buton paneli")],
    h_arch="Mimari",
    arch=("Akü gerilimi önce iki adet 5 kW'lık faz kaydırmalı tam köprü (PSFB) DC-DC ile yüksek frekanslı trafolar "
          "üzerinden 400 V DC baraya çıkarılır. Bu baradan SiC MOSFET'li tam köprü, 20 kHz unipolar SPWM ile "
          "sinüs üretir; LC filtre çıkışı temizler. Akü tarafı (SELV) ile yüksek gerilim tarafını yalnızca trafolar, "
          "izoleli kapı sürücüleri (UCC21520) ve izoleli ölçüm yükselteçleri (AMC1351) geçer."),
    cap_blk="Blok şeması: yeşil bölge dokunulabilir 48 V tarafı, kırmızı bölge 400 V / 230 V tarafı.",
    h_pcb="PCB",
    pcb=["420 × 250 mm, 4 katman (dış 3 oz, iç 2 oz önerilir), 463 parça",
         "Sol yarı akü tarafı: 16× IRFP4468 MOSFET, 16× 1000 µF, STM32 + ESP32 kontrol bölgesi",
         "Sağ yarı yüksek gerilim: 8× 560 µF / 450 V bara, SiC doğrultucular ve SiC inverter köprüsü",
         "Ortada frezelenmiş yarıklı izolasyon bariyeri: en az 6,4 mm hava aralığı, ≥ 8 mm yüzey kaçak yolu",
         "Güç akımları bakır bölgeler (zone) ile taşınır; sinyaller Freerouting ile otomatik yönlendirildi"],
    cap_top="Üst katman (F.Cu): soldaki geniş bakır bölgeler akü ve anahtarlama düğümleri, sağda 400 V bara.",
    gal=[("pcb-alt-katman.jpg", "Alt katman (B.Cu)"), ("pcb-ic-katman-1.jpg", "İç katman 1: GND / HVG_GND düzlemleri"),
         ("pcb-ic-katman-2.jpg", "İç katman 2: BAT+ / +3V3 / 400 V bara"),
         ("pcb-detay-izolasyon.jpg", "İzolasyon bariyeri: UCC21520 ve AMC1351 yarığın üzerinde"),
         ("pcb-detay-kontrol.jpg", "Kontrol bölgesi ve konnektörler")],
    h_sch="Şema",
    sch="Şema 9 hiyerarşik sayfadan oluşur. Şema ile PCB'nin netlistleri birebir aynıdır (otomatik doğrulandı).",
    schg=[("sema-kok.jpg", "Kök sayfa"), ("sema-dcdc-a.jpg", "DC-DC A (PSFB)"),
          ("sema-sic-inverter.jpg", "SiC inverter köprüsü"), ("sema-stm32.jpg", "STM32G474 kontrol")],
    h_how="Nasıl tasarlandı",
    how=("Tasarım, tek bir Python dosyasında (<code>design.py</code>) netlist ve yerleşim olarak tanımlandı; şema, "
         "PCB, BOM ve maliyet tablosu bu dosyadan otomatik üretiliyor. İzolasyon için özel KiCad DRC kuralları "
         "yazıldı. Sinyal yönlendirmesini Freerouting yaptı; kurallarımızı ihlal eden izler otomatik söküldü."),
    h_status="Durum ve doğrulama",
    status=["✅ İzolasyon ve aralık DRC'si: <strong>0 ihlal</strong>",
            "✅ Şema ↔ PCB netlistleri birebir aynı",
            "🟡 Bağlantıların ≈ %83'ü yönlendirildi; 120 bağlantı elle çizilmeyi bekliyor",
            "🟡 Entegre bacak dizilimleri bellekten girildi, datasheet'lerle doğrulanmalı",
            "❌ Trafo/şok tasarımı, ısıl test, yazılım ve güvenlik testleri henüz yapılmadı"],
    h_cost="Maliyet (Türkiye, Kasım 2026)",
    cost_head=["Kalem", "TL"],
    cost=[("Kart üstü parçalar (vergi, gümrük, müşavir dahil)", f"≈ {tl(S['parca'])}"),
          ("PCB üretimi (4 katman, 5 adet)", "≈ 18.000 – 30.000"),
          ("Kart dışı: trafolar, şoklar, soğutucu, kontaktörler, kutu", "≈ 30.000 – 45.000"),
          ("<strong>İlk prototip</strong>", "<strong>≈ 90.000 – 115.000</strong>")],
    cost_cap="1 USD = 50,24 TL. Kart dışı kalemler ve PCB tahmindir.",
    cost_note=("Dürüst bir not: Piyasada hazır 10 kW inverterler yaklaşık 35.000–48.000 TL'ye satılıyor. Tek prototip "
               "bunun 2–3 katına mal oluyor. Bu proje para kazandırmak için değil, öğrenmek ve açık bir referans "
               "tasarım bırakmak için."),
    h_top="En pahalı parçalar", top_head=["Adet", "Parça", "TL (vergisiz)"],
    h_dl="İndirmeler",
    dl=[("inverter10k-kicad-proje.zip", "KiCad projesi + üretici betikler + dokümanlar"),
        ("inverter10k-gerber.zip", "Gerber ve delik dosyaları"), ("inverter10k-sema.pdf", "Şema (PDF)"),
        ("inverter10k-BOM.csv", "Malzeme listesi (BOM)"), ("inverter10k-maliyet.csv", "Satır satır maliyet")],
    h_next="Sırada ne var",
    next=["Kalan 120 bağlantının elle yönlendirilmesi ve serigrafi düzeni",
          "Pin dizilimlerinin datasheet doğrulaması",
          "HF trafo ve çıkış şoklarının tasarımı ve ölçümü",
          "STM32 kontrol yazılımı (PR akım döngüsü, SOGI-PLL) ve ESP32 web paneli",
          "LCSC/Çin muadilleriyle düşük maliyetli rev 0.2"],
    details="Teknik ayrıntılar: güç katı hesapları",
    calc=[("DC-DC MOSFET başına RMS akım", "≈ 45 A → ≈ 9 W iletim kaybı"),
          ("Trafo oranı", "400 / (42 × 0,86) ≈ 11 → 2:22 sarım, PQ65/50 N97"),
          ("Bara dalgalanması (100 Hz)", "ΔV ≈ 17,8 V (%4,4)"),
          ("İnverter çıkış akımı", "43,5 A RMS, 61,5 A tepe"),
          ("LC filtre", "f<sub>c</sub> ≈ 1,84 kHz, akım dalgalanması ≈ 3,1 A<sub>pp</sub>"),
          ("SiC iletim kaybı", "≈ 33 W / anahtar (15 mΩ sürüm önerilir)")],
    calc_head=["Büyüklük", "Değer"],
    repo=f'Tüm kaynak dosyalar GitHub\'da: <a href="{REPO}">{REPO.replace("https://", "")}</a>. Hata bildirimi ve katkılara açık.',
    h_lic="Lisans",
    lic=('Açık donanım: donanım tasarımı <a href="https://ohwr.org/cern_ohl_s_v2.txt">CERN-OHL-S-2.0</a>, '
         'betikler <a href="https://opensource.org/license/mit">MIT</a>, dokümanlar ve görseller '
         '<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.tr">CC BY-SA 4.0</a>. Tasarımı değiştirip '
         'dağıtan herkes, değiştirilmiş kaynak dosyalarını da aynı lisansla paylaşmalıdır. Tasarım hiçbir garanti '
         'olmaksızın sunulur.'),
),
"en": dict(
    title="10 kW Pure Sine Smart Inverter — Open Hardware PCB Design",
    other=("Türkçe sürüm", SLUG["tr"]),
    intro=("I designed the power and control board of a 10 kW inverter from scratch: it turns a 48 V battery into "
           "230 V / 50 Hz pure sine output and can be monitored over WiFi. Below are the schematic, the 4-layer PCB, "
           "the isolation rules, Gerber files and a cost breakdown with Turkish prices; all KiCad files are "
           "downloadable."),
    warn=("<strong>⚠️ Safety warning:</strong> This board carries 400 V DC and 230 V AC, both lethal. The 48 V side "
          "can deliver hundreds of amps into a short. This is an <strong>engineering draft (rev 0.1)</strong>, not "
          "ready for production. Do not build it without high-voltage experience."),
    h_spec="Specifications",
    spec=[("Continuous output power", "10 kW"), ("Output", "230 V AC ±2 %, 50 Hz, THD &lt; 3 %"),
          ("DC input", "48 V LiFePO4 (16S), 42–58.4 V"), ("Max. input current", "≈ 256 A"),
          ("Target efficiency", "93 %"), ("Isolation", "Reinforced insulation between battery and 400 V side"),
          ("Control", "STM32G474 (HRTIM, 184 ps PWM resolution)"),
          ("Smart interface", "ESP32-S3: WiFi, BLE, over-the-air updates"),
          ("Communication", "CAN (BMS), RS485 Modbus, USB-C, LCD + button panel")],
    h_arch="Architecture",
    arch=("Two 5 kW phase-shifted full-bridge (PSFB) DC-DC converters step the battery voltage up to a 400 V DC bus "
          "through high-frequency transformers. A SiC MOSFET full bridge then synthesises the sine wave with 20 kHz "
          "unipolar SPWM, cleaned up by an LC filter. Only the transformers, the isolated gate drivers (UCC21520) and "
          "the isolated sensing amplifiers (AMC1351) cross between the battery side (SELV) and the high-voltage side."),
    cap_blk="Block diagram: green is the touch-safe 48 V side, red is the 400 V / 230 V side.",
    h_pcb="PCB",
    pcb=["420 × 250 mm, 4 layers (3 oz outer, 2 oz inner recommended), 463 parts",
         "Left half, battery side: 16× IRFP4468 MOSFETs, 16× 1000 µF, STM32 + ESP32 control area",
         "Right half, high voltage: 8× 560 µF / 450 V bus, SiC rectifiers and SiC inverter bridge",
         "Milled isolation barrier in the middle: ≥ 6.4 mm clearance, ≥ 8 mm creepage",
         "Power currents flow through copper zones; signals were auto-routed with Freerouting"],
    cap_top="Top layer (F.Cu): wide copper zones on the left carry battery current and switch nodes; 400 V bus on the right.",
    gal=[("pcb-alt-katman.jpg", "Bottom layer (B.Cu)"), ("pcb-ic-katman-1.jpg", "Inner layer 1: GND / HVG_GND planes"),
         ("pcb-ic-katman-2.jpg", "Inner layer 2: BAT+ / +3V3 / 400 V bus"),
         ("pcb-detay-izolasyon.jpg", "Isolation barrier: UCC21520 and AMC1351 straddle the slot"),
         ("pcb-detay-kontrol.jpg", "Control area and connectors")],
    h_sch="Schematic",
    sch="The schematic has 9 hierarchical sheets. Its netlist is identical to the PCB's (checked automatically).",
    schg=[("sema-kok.jpg", "Root sheet"), ("sema-dcdc-a.jpg", "DC-DC A (PSFB)"),
          ("sema-sic-inverter.jpg", "SiC inverter bridge"), ("sema-stm32.jpg", "STM32G474 control")],
    h_how="How it was designed",
    how=("The whole design lives in one Python file (<code>design.py</code>) as netlist plus placement; the schematic, "
         "PCB, BOM and cost table are generated from it. Custom KiCad DRC rules enforce the isolation. Freerouting "
         "routed the signals, and any trace that broke our rules was removed automatically."),
    h_status="Status and verification",
    status=["✅ Isolation and clearance DRC: <strong>0 violations</strong>",
            "✅ Schematic and PCB netlists match exactly",
            "🟡 ≈ 83 % of connections routed; 120 still need manual routing",
            "🟡 IC pinouts were entered from memory and must be checked against datasheets",
            "❌ Magnetics design, thermal tests, firmware and safety tests not done yet"],
    h_cost="Cost (Turkey, November 2026)",
    cost_head=["Item", "TRY"],
    cost=[("On-board parts (incl. VAT, duty, customs broker)", f"≈ {tl(S['parca'])}"),
          ("PCB fabrication (4 layers, 5 pcs)", "≈ 18,000 – 30,000"),
          ("Off-board: transformers, chokes, heatsinks, contactors, enclosure", "≈ 30,000 – 45,000"),
          ("<strong>First prototype</strong>", "<strong>≈ 90,000 – 115,000</strong>")],
    cost_cap="1 USD = 50.24 TRY. Off-board items and PCB are estimates.",
    cost_note=("An honest note: ready-made 10 kW inverters sell for about 35,000–48,000 TRY in Turkey. A single "
               "prototype costs 2–3 times that. This project is about learning and leaving an open reference "
               "design, not about saving money."),
    h_top="Most expensive parts", top_head=["Qty", "Part", "TRY (excl. VAT)"],
    h_dl="Downloads",
    dl=[("inverter10k-kicad-proje.zip", "KiCad project + generator scripts + docs (Turkish)"),
        ("inverter10k-gerber.zip", "Gerber and drill files"), ("inverter10k-sema.pdf", "Schematic (PDF)"),
        ("inverter10k-BOM.csv", "Bill of materials"), ("inverter10k-maliyet.csv", "Line-by-line cost (Turkish)")],
    h_next="What's next",
    next=["Manual routing of the remaining 120 connections and silkscreen cleanup",
          "Verify every pinout against its datasheet",
          "Design and measure the HF transformers and output chokes",
          "STM32 control firmware (PR current loop, SOGI-PLL) and ESP32 web dashboard",
          "Low-cost rev 0.2 with LCSC / Chinese second-source parts"],
    details="Technical details: power stage numbers",
    calc=[("RMS current per DC-DC MOSFET", "≈ 45 A → ≈ 9 W conduction loss"),
          ("Transformer ratio", "400 / (42 × 0.86) ≈ 11 → 2:22 turns, PQ65/50 N97"),
          ("Bus ripple (100 Hz)", "ΔV ≈ 17.8 V (4.4 %)"),
          ("Inverter output current", "43.5 A RMS, 61.5 A peak"),
          ("LC filter", "f<sub>c</sub> ≈ 1.84 kHz, ripple ≈ 3.1 A<sub>pp</sub>"),
          ("SiC conduction loss", "≈ 33 W per switch (15 mΩ part recommended)")],
    calc_head=["Quantity", "Value"],
    repo=f'All source files are on GitHub: <a href="{REPO}">{REPO.replace("https://", "")}</a>. Issues and contributions welcome.',
    h_lic="License",
    lic=('Open hardware: the hardware design is <a href="https://ohwr.org/cern_ohl_s_v2.txt">CERN-OHL-S-2.0</a>, '
         'scripts are <a href="https://opensource.org/license/mit">MIT</a>, documentation and images are '
         '<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. Anyone who modifies and '
         'distributes the design must share the modified sources under the same license. Provided without any '
         'warranty.'),
),
}

PREVIEW = """<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@wordpress/block-library@9/build-style/style.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@wordpress/block-library@9/build-style/theme.css">
<style>body{{font-family:system-ui,Segoe UI,Arial,sans-serif;line-height:1.65;color:#1b2733;background:#fff;margin:0}}
main{{max-width:860px;margin:0 auto;padding:24px 16px 80px}}h1{{font-size:2rem;line-height:1.25}}img{{max-width:100%;height:auto}}
.wp-block-table table{{width:100%;border-collapse:collapse}}.wp-block-table td,.wp-block-table th{{border:1px solid #ddd;padding:.45em .7em}}
p.has-background{{padding:1em 1.25em;border-radius:4px}}figure{{margin:1.5em 0}}
.onizleme{{background:#fff7d6;border:1px dashed #b7950b;padding:.6em 1em;font-size:.85rem}}</style></head>
<body><main><p class="onizleme">Yerel önizleme — WordPress'te temanızın stiliyle görünür. / Local preview — on WordPress it uses your theme.</p>
<h1>{title}</h1>
{body}
</main></body></html>
"""

for lg, t in T.items():
    blocks = [
        Pp(f'<a href="/{t["other"][1]}/">{"🇬🇧" if lg == "tr" else "🇹🇷"} {t["other"][0]} →</a>'),
        Pp(t["intro"]),
        NOTE(t["warn"]),
        IMG(f"blok-semasi-{lg}.png", t["cap_blk"], t["cap_blk"]),
        H(t["h_spec"]), TABLE(["", ""], t["spec"]),
        H(t["h_arch"]), Pp(t["arch"]),
        H(t["h_pcb"]), UL(t["pcb"]),
        IMG("pcb-ust-katman.jpg", t["cap_top"], t["cap_top"]),
        GALLERY(t["gal"]),
        H(t["h_sch"]), Pp(t["sch"]), GALLERY(t["schg"]),
        H(t["h_how"]), Pp(t["how"]),
        DETAILS(t["details"], TABLE(t["calc_head"], t["calc"])),
        H(t["h_status"]), UL(t["status"]),
        H(t["h_cost"]), TABLE(t["cost_head"], t["cost"], t["cost_cap"]),
        NOTE(t["cost_note"], "#eef4fb"),
        DETAILS(t["h_top"], TABLE(t["top_head"], top)),
        H(t["h_dl"]), Pp(t["repo"]), FILES(t["dl"], "İndir" if lg == "tr" else "Download"),
        SEP(),
        H(t["h_next"]), UL(t["next"]),
        H(t["h_lic"]), Pp(t["lic"]),
    ]
    html = "\n\n".join(blocks) + "\n"
    fn = os.path.join(OUT, f"yazi-{lg}.html")
    open(fn, "w").write(html)
    open(os.path.join(OUT, f"baslik-{lg}.txt"), "w").write(t["title"] + "\n" + SLUG[lg] + "\n")
    prev = html.replace(BASE, "media/").replace(f'href="/{t["other"][1]}/"', f'href="onizleme-{"en" if lg == "tr" else "tr"}.html"')
    open(os.path.join(OUT, f"onizleme-{lg}.html"), "w").write(PREVIEW.format(lang=lg, title=t["title"], body=prev))
shutil.make_archive(os.path.join(ROOT, "web", "inverter10k-wordpress"), "zip", os.path.join(ROOT, "web"), "wordpress")
print("WordPress paketi:", OUT)
for f in sorted(os.listdir(MEDIA)):
    print(f"  media/{f:40s} {size(f)}")
