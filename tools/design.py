# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""
10 kW saf sinüs akıllı inverter — tek kaynak (single source of truth) netlist + yerleşim.

Topoloji:
  48 V akü --> 2 x 5 kW faz-kaydırmalı tam köprü (PSFB) DC-DC, HF trafo (kart dışı)
          --> SiC Schottky tam köprü doğrultucu --> 400 V DC bara
          --> SiC tam köprü (unipolar SPWM, 20 kHz) --> LC filtre --> 230 VAC 50 Hz
  Kontrol: STM32G474 (HRTIM), Akıllı: ESP32-S3 (WiFi/BLE, OTA), CAN (BMS), RS485 (Modbus)

Net adlandırma kuralı (net sınıflarını ve izolasyon DRC kurallarını belirler):
  SELV (akü tarafı, dokunulabilir):  GND, +3V3, BAT+, PA_*, PB_*, ...
  HVG_*  : 400 V bara eksi (HVG_GND) referanslı düşük gerilim netleri
  HVB_*  : 400 V bara artı
  HS1_*, HS2_* : inverter köprü kolu 1/2 orta nokta + yüksek taraf sürücü domaini
  HTA_*, HTB_* : trafo sekonderleri (A/B)
  ACO_L*, ACO_N* : AC çıkış faz/nötr
  GRID_L*, GRID_N* : şebeke (bypass) algılama
  HAX_*  : HV yardımcı besleme (LNK306) anahtarlama domaini
  PE     : koruma topraklaması
"""

PARTS = []          # her parça: dict
_refcount = {}


def _ref(prefix):
    _refcount[prefix] = _refcount.get(prefix, 0) + 1
    return f"{prefix}{_refcount[prefix]}"


SHEETS = [
    ("lv_input",  "01 Akü Girişi & LV DC Bara"),
    ("dcdc_a",    "02 DC-DC A (PSFB 5 kW)"),
    ("dcdc_b",    "03 DC-DC B (PSFB 5 kW)"),
    ("hv_bus",    "04 400V DC Bara & HV Yardımcı Besleme"),
    ("inverter",  "05 SiC Tam Köprü İnverter"),
    ("ac_out",    "06 AC Çıkış, Filtre & Algılama"),
    ("aux_psu",   "07 Yardımcı Besleme (SELV)"),
    ("mcu",       "08 STM32G474 Kontrol"),
    ("comms",     "09 ESP32-S3 / CAN / RS485 / HMI"),
]

# --- Footprint kısaltmaları -------------------------------------------------
R0603 = "Resistor_SMD:R_0603_1608Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
RAX = "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
C1812 = "Capacitor_SMD:C_1812_4532Metric"
CP18 = "Capacitor_THT:CP_Radial_D18.0mm_P7.50mm"
CP35 = "Capacitor_THT:CP_Radial_D35.0mm_P10.00mm_SnapIn"
CFILM_LV = "Capacitor_THT:C_Rect_L26.5mm_W10.5mm_P22.50mm_MKS4"
CFILM_HV = "Capacitor_THT:C_Rect_L31.5mm_W15.0mm_P27.50mm_MKS4"
CY = "Capacitor_THT:C_Disc_D10.5mm_W5.0mm_P10.00mm"
TO247_3 = "Package_TO_SOT_THT:TO-247-3_Vertical"
TO247_4 = "Package_TO_SOT_THT:TO-247-4_Vertical"
TO247_2 = "Package_TO_SOT_THT:TO-247-2_Vertical"
BOLT_M8 = "MountingHole:MountingHole_8.4mm_M8_Pad"
BOLT_M6 = "MountingHole:MountingHole_6.4mm_M6_Pad"
BOLT_M5 = "MountingHole:MountingHole_5.3mm_M5_Pad"
MH_M3 = "MountingHole:MountingHole_3.2mm_M3"
MH_M3_PAD = "MountingHole:MountingHole_3.2mm_M3_Pad"
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
SOIC8EP = "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm"
SOIC16W = "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm"
DWV8 = "inverter:SOIC-8W_DWV_5.85x7.5mm_P1.27mm"
SO8C = "inverter:SO-8C_PowerIntegrations"
QFN16 = "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.75x1.75mm"
LQFP64 = "Package_QFP:LQFP-64_10x10mm_P0.5mm"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"
SOT23_6 = "Package_TO_SOT_SMD:SOT-23-6"
SOT89 = "Package_TO_SOT_SMD:SOT-89-3"
SOT223 = "Package_TO_SOT_SMD:SOT-223-3_TabPin2"
SMA = "Diode_SMD:D_SMA"
SMB = "Diode_SMD:D_SMB"
SOD123 = "Diode_SMD:D_SOD-123"
LED0603 = "LED_SMD:LED_0603_1608Metric"
L_SRR1260 = "Inductor_SMD:L_Bourns_SRR1260"
L_SRN8040 = "Inductor_SMD:L_Bourns_SRN8040TA"
L0603 = "Inductor_SMD:L_0603_1608Metric"
FUSE1206 = "Fuse:Fuse_1206_3216Metric"
XTAL = "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"
MGJ2 = "Converter_DCDC:Converter_DCDC_Murata_MGJ2DxxxxxxSC_THT"
ACS_CB = "Sensor_Current:Allegro_CB_PFF"
ESP32 = "RF_Module:ESP32-S3-WROOM-1U"
USBC = "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"
RJ45 = "Connector_RJ:RJ45_Amphenol_54602-x08_Horizontal"
XH2 = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"
XH4 = "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical"
TB2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
TB3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"
TB6 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-6-5.08_1x06_P5.08mm_Horizontal"
SWD = "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD"
IDC10 = "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical"
JMP2 = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"
BUZ = "Buzzer_Beeper:Buzzer_12x9.5RM7.6"
BTN = "Button_Switch_SMD:SW_SPST_TL3342"
UFL = "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical"
MOV = "Varistor:RV_Disc_D12mm_W4.2mm_P7.5mm"


def part(prefix, value, fp, sheet, pins, group=None, mpn="", desc="",
         pos=None, rot=0, side="F", dnp=False):
    """pins: list of (pad_number, pin_name, net)."""
    ref = _ref(prefix)
    PARTS.append(dict(ref=ref, value=value, fp=fp, sheet=sheet, pins=pins,
                      group=group or sheet, mpn=mpn, desc=desc, pos=pos,
                      rot=rot, side=side, dnp=dnp))
    return ref


# --- Pasif yardımcılar --------------------------------------------------------
def R(val, a, b, sheet, fp=R0603, group=None, mpn="", **kw):
    return part("R", val, fp, sheet, [("1", "~", a), ("2", "~", b)], group, mpn, "Direnç", **kw)


def C(val, a, b, sheet, fp=C0603, group=None, mpn="", **kw):
    return part("C", val, fp, sheet, [("1", "~", a), ("2", "~", b)], group, mpn, "Kondansatör", **kw)


def CP(val, pos_net, neg_net, sheet, fp, group=None, mpn="", **kw):
    return part("C", val, fp, sheet, [("1", "+", pos_net), ("2", "-", neg_net)], group, mpn,
                "Elektrolitik kondansatör", **kw)


def D(val, k, a, sheet, fp=SMA, group=None, mpn="", **kw):
    return part("D", val, fp, sheet, [("1", "K", k), ("2", "A", a)], group, mpn, "Diyot", **kw)


def L(val, a, b, sheet, fp, group=None, mpn="", **kw):
    return part("L", val, fp, sheet, [("1", "~", a), ("2", "~", b)], group, mpn, "Bobin", **kw)


def BOLT(net, sheet, fp, desc, group=None, **kw):
    return part("J", net, fp, sheet, [("1", "1", net)], group, "", desc, **kw)


def NMOS_SOT23(gate, src, drain, sheet, group=None, **kw):
    return part("Q", "AO3400A", SOT23, sheet,
                [("1", "G", gate), ("2", "S", src), ("3", "D", drain)], group, "AO3400A",
                "N-MOSFET 30V 5.7A", **kw)


# =============================================================================
# 01  AKÜ GİRİŞİ & LV DC BARA
# =============================================================================
S = "lv_input"
BOLT("BAT+", S, BOLT_M8, "Akü + (B köprüsü) M8 bara bağlantısı", pos=(13, 40))
BOLT("GND", S, BOLT_M8, "Akü - (B köprüsü) M8 bara bağlantısı", pos=(13, 68))
BOLT("GND", S, BOLT_M8, "Akü - (A köprüsü) M8 bara bağlantısı", pos=(13, 182))
BOLT("BAT+", S, BOLT_M8, "Akü + (A köprüsü) M8 bara bağlantısı", pos=(13, 210))
# 16 x 1000uF 63V düşük ESR (toplam 16 mF) — 2 grup, her köprüye 8
for i in range(16):
    col, row = i % 4, i // 4
    y = [62, 84, 166, 188][row]
    CP("1000u/63V", "BAT+", "GND", S, CP18, mpn="Nichicon UHW1J102MHD (low-ESR, 2.9A rpl)",
       pos=(40 + col * 21, y), rot=0)
# Akü gerilim ölçümü
R("200k", "BAT+", "V_BAT", S, fp=R1206, group="aux")
R("10k", "V_BAT", "GND", S, group="aux")
C("100n", "V_BAT", "GND", S, group="aux")
# Harici akü akım sensörü (LEM HTFS 400-P vb.) girişi
part("J", "IBAT_HALL", XH4, S, [("1", "+5V", "+5V"), ("2", "GND", "GND"),
                                ("3", "OUT", "IBAT_RAW"), ("4", "REF", "IBAT_REF")],
     group="conn", desc="Harici Hall akım sensörü (LEM HTFS 400-P)")
R("10k", "IBAT_RAW", "I_BAT", S, group="conn")
R("20k", "I_BAT", "GND", S, group="conn")
C("1n", "I_BAT", "GND", S, group="conn")
R("10k", "IBAT_REF", "GND", S, group="conn", dnp=True)


# =============================================================================
# 02/03  DC-DC (PSFB) — fonksiyon, A ve B için
# =============================================================================
def dcdc(tag, sheet, row_y, inward, x0, prim_pads, sec_cfg, pwm):
    """tag: 'A' / 'B'; row_y: MOSFET pad sırası y; inward: +1 aşağı / -1 yukarı."""
    p = f"P{tag}_"                       # PA_ / PB_
    sw = [p + "SW1", p + "SW2"]
    ho = [p + "HO1", p + "HO2"]
    lo = [p + "LO1", p + "LO2"]
    hb = [p + "HB1", p + "HB2"]
    rot = 0 if inward > 0 else 180
    # MOSFET sırası (x): leg1 hi x2, leg1 lo x2, leg2 hi x2, leg2 lo x2
    roles = [(0, "hi"), (0, "hi"), (0, "lo"), (0, "lo"), (1, "hi"), (1, "hi"), (1, "lo"), (1, "lo")]
    for i, (leg, role) in enumerate(roles):
        x = x0 + i * 20
        gnet = f"{p}G{i+1}"
        if role == "hi":
            d_net, s_net, drv = "BAT+", sw[leg], ho[leg]
        else:
            d_net, s_net, drv = sw[leg], "GND", lo[leg]
        # yukarı bakan (rot 180) sırada pad sırası ters döner -> x ofseti
        px = x if rot == 0 else x + 10.9
        part("Q", "IRFP4468PBF", TO247_3, sheet,
             [("1", "G", gnet), ("2", "D", d_net), ("3", "S", s_net)],
             mpn="Infineon IRFP4468PBF (100V 2.6mOhm 195A)", desc="N-MOSFET 100V TO-247",
             pos=(px, row_y), rot=rot, group=f"pwr{tag}")
        gx = x + (0 if rot == 0 else 10.9)
        R("3R3", drv, gnet, sheet, fp=R1206, mpn="1206 1%",
          pos=(px - 0.0, row_y + inward * 9.5), rot=90, side="B", group=f"pwr{tag}")
        R("10k", gnet, s_net, sheet, fp=R0603,
          pos=(px + (2.8 if rot == 0 else -2.8), row_y + inward * 9.5), rot=90, side="B",
          group=f"pwr{tag}")
    # Film dekuplaj 4 x 4.7uF 100V (güç döngüsü), MOSFET sırasının hemen içinde
    for k in range(4):
        part("C", "4.7u/100V", CFILM_LV, sheet, [("1", "~", "BAT+"), ("2", "~", "GND")],
             mpn="EPCOS B32524Q1475 / WIMA MKS4", desc="Film kondansatör",
             pos=(x0 + 2 + k * 40, row_y + inward * 17), rot=0, group=f"pwr{tag}")
    # Kapı sürücüler UCC27211 (her kol için 1)
    for leg in range(2):
        drv_x = x0 + 50 + leg * 80
        part("U", "UCC27211DDA", SOIC8EP, sheet,
             [("1", "VDD", "+12V"), ("2", "HB", hb[leg]), ("3", "HO", ho[leg]), ("4", "HS", sw[leg]),
              ("5", "HI", pwm[leg][0]), ("6", "LI", pwm[leg][1]), ("7", "VSS", "GND"),
              ("8", "LO", lo[leg]), ("9", "EP", "GND")],
             mpn="TI UCC27211DDAR", desc="120V 4A yarım köprü sürücü",
             pos=(drv_x, row_y + inward * 36), rot=0, group=f"drv{tag}{leg}")
        C("1u/25V", "+12V", "GND", sheet, fp=C0805, group=f"drv{tag}{leg}")
        C("100n", "+12V", "GND", sheet, group=f"drv{tag}{leg}")
        C("1u/100V", hb[leg], sw[leg], sheet, fp=C1206, group=f"drv{tag}{leg}",
          mpn="X7R 100V (bootstrap)")
        R("10k", pwm[leg][0], "GND", sheet, group=f"drv{tag}{leg}")
        R("10k", pwm[leg][1], "GND", sheet, group=f"drv{tag}{leg}")
        # Kol RC snubber (anahtarlama düğümü - GND)
        R("4R7/2W", sw[leg], f"{p}SN{leg+1}", sheet, fp=R2512, group=f"drv{tag}{leg}")
        C("4.7n/200V", f"{p}SN{leg+1}", "GND", sheet, fp=C1206, group=f"drv{tag}{leg}")
    # Trafo primer bağlantıları (M6) — trafo kart dışında (PQ65/50 N97, 2:22 sarım, 1:11)
    BOLT(sw[0], sheet, BOLT_M6, f"Trafo {tag} primer uç 1 (M6)", pos=prim_pads[0], group=f"pwr{tag}")
    BOLT(sw[1], sheet, BOLT_M6, f"Trafo {tag} primer uç 2 (M6)", pos=prim_pads[1], group=f"pwr{tag}")
    # Primer akım trafosu (CT 1:100, kart dışı, trafo kablosuna geçirilir)
    ct = [f"{p}CT1", f"{p}CT2"]
    part("J", f"CT_{tag}", XH2, sheet, [("1", "1", ct[0]), ("2", "2", ct[1])],
         desc=f"Primer akım trafosu {tag} (1:100)", group=f"ct{tag}")
    for c_ in ct:
        part("D", "BAT54S", SOT23, sheet, [("1", "A", "GND"), ("2", "K", f"{p}CT_RECT"), ("3", "KA", c_)],
             mpn="BAT54S", desc="Çift Schottky", group=f"ct{tag}")
    R("10R", f"{p}CT_RECT", "GND", sheet, fp=R0603, group=f"ct{tag}", mpn="burden 1%")
    R("100R", f"{p}CT_RECT", f"I_PRI_{tag}", sheet, group=f"ct{tag}")
    C("1n", f"I_PRI_{tag}", "GND", sheet, group=f"ct{tag}")

    # ---- Sekonder (HV) : SiC Schottky tam köprü doğrultucu -----------------
    h = f"HT{tag}_"
    s1, s2 = h + "1", h + "2"
    rect = f"HVB_R{tag}"
    sx0, sy, sin, spads = sec_cfg
    srot = 0 if sin > 0 else 180
    diodes = [(rect, s1), (rect, s2), (s1, "HVG_GND"), (s2, "HVG_GND")]
    for i, (k, a) in enumerate(diodes):
        x = sx0 + i * 20
        px = x if srot == 0 else x + 10.9
        part("D", "C6D20065D", TO247_2, sheet, [("1", "K", k), ("2", "A", a)],
             mpn="Wolfspeed C6D20065D (650V 20A SiC Schottky)", desc="SiC Schottky diyot",
             pos=(px, sy), rot=srot, group=f"sec{tag}")
    BOLT(s1, sheet, BOLT_M5, f"Trafo {tag} sekonder uç 1 (M5)", pos=spads[0], group=f"sec{tag}")
    BOLT(s2, sheet, BOLT_M5, f"Trafo {tag} sekonder uç 2 (M5)", pos=spads[1], group=f"sec{tag}")
    BOLT(rect, sheet, BOLT_M5, f"Çıkış şoku {tag} giriş (M5) — 150uH/15A kart dışı", pos=spads[2],
         group=f"sec{tag}")
    BOLT("HVB_BUS", sheet, BOLT_M5, f"Çıkış şoku {tag} çıkış -> 400V bara (M5)", pos=spads[3],
         group=f"sec{tag}")
    # Sekonder RC snubber'lar
    R("47R/2W", s1, h + "SN1", sheet, fp=R2512, group=f"secs{tag}")
    C("1n/1kV", h + "SN1", s2, sheet, fp=C1812, group=f"secs{tag}", mpn="C0G 1kV 1812")
    R("47R/2W", rect, f"HVB_R{tag}SN", sheet, fp=R2512, group=f"secs{tag}")
    C("2.2n/1kV", f"HVB_R{tag}SN", "HVG_GND", sheet, fp=C1812, group=f"secs{tag}")
    C("100n/630V", rect, "HVG_GND", sheet, fp=C1812, group=f"secs{tag}")


# HRTIM çıkışları: A köprüsü -> TA/TB, B köprüsü -> TC/TD
dcdc("A", "dcdc_a", row_y=240, inward=-1, x0=30,
     prim_pads=[(63.5, 214), (143.5, 214)],
     sec_cfg=(310, 240, -1, [(314, 206), (334, 206), (354, 206), (374, 206)]),
     pwm=[("PWM_A1H", "PWM_A1L"), ("PWM_A2H", "PWM_A2L")])
dcdc("B", "dcdc_b", row_y=10, inward=+1, x0=30,
     prim_pads=[(63.5, 36), (143.5, 36)],
     sec_cfg=(225, 10, +1, [(229, 36), (249, 36), (269, 36), (289, 36)]),
     pwm=[("PWM_B1H", "PWM_B1L"), ("PWM_B2H", "PWM_B2L")])


# =============================================================================
# 04  400 V DC BARA & HV YARDIMCI BESLEME
# =============================================================================
S = "hv_bus"
for i in range(8):
    col, row = i % 4, i // 4
    CP("560u/450V", "HVB_BUS", "HVG_GND", S, CP35,
       mpn="Nichicon LGU2W561MELB (560uF 450V snap-in)",
       pos=(240 + col * 38, 70 + row * 38))
# Boşaltma (bleeder) dirençleri: 2 dizi x 2 x 150k (τ ≈ 670 s; aktif boşaltma önerilir)
R("150k/1W", "HVB_BUS", "HVB_BLD1", S, fp=RAX, group="hvbleed")
R("150k/1W", "HVB_BLD1", "HVG_GND", S, fp=RAX, group="hvbleed")
R("150k/1W", "HVB_BUS", "HVB_BLD2", S, fp=RAX, group="hvbleed")
R("150k/1W", "HVB_BLD2", "HVG_GND", S, fp=RAX, group="hvbleed")
# Bara gerilim ölçümü: 4 x 499k (1206, 200V/adet) + 20k -> 400V = 4.0V
R("499k", "HVB_BUS", "HVB_VD1", S, fp=R1206, group="hvsense")
R("499k", "HVB_VD1", "HVB_VD2", S, fp=R1206, group="hvsense")
R("499k", "HVB_VD2", "HVB_VD3", S, fp=R1206, group="hvsense")
R("499k", "HVB_VD3", "HVG_VBUS_DIV", S, fp=R1206, group="hvsense")
R("20k", "HVG_VBUS_DIV", "HVG_GND", S, group="hvsense", mpn="0.1% 25ppm")
C("1n", "HVG_VBUS_DIV", "HVG_GND", S, group="hvsense")


def amc1351(sheet, inp, inn, out, pos, group):
    u = part("U", "AMC1351DWV", DWV8, sheet,
             [("1", "VDD1", "HVG_5V"), ("2", "INP", inp), ("3", "INN", inn), ("4", "GND1", "HVG_GND"),
              ("5", "GND2", "GND"), ("6", "REFIN", "GND"), ("7", "OUT", out + "_RAW"),
              ("8", "VDD2", "+3V3")],
             mpn="TI AMC1351DWV (±5V giriş, güçlendirilmiş izolasyon)",
             desc="İzoleli gerilim yükselteci", pos=pos, rot=180, group=group)
    C("100n", "HVG_5V", "HVG_GND", sheet, group=group + "_hv")
    C("1u", "HVG_5V", "HVG_GND", sheet, group=group + "_hv")
    C("100n", "+3V3", "GND", sheet, group=group + "_lv")
    R("100R", out + "_RAW", out, sheet, group=group + "_lv")
    C("1n", out, "GND", sheet, group=group + "_lv")
    return u


amc1351(S, "HVG_VBUS_DIV", "HVG_GND", "V_BUS", pos=(204, 96), group="amc1")

# HV yardımcı besleme: LNK306 yüksek taraf buck, 400V -> 12V / 150 mA (HVG domaini)
R("10R/fusible", "HVB_BUS", "HVB_AUXIN", S, fp=RAX, group="hvaux", mpn="Fusible flameproof 1W")
C("100n/630V", "HVB_AUXIN", "HVG_GND", S, fp=C1812, group="hvaux")
part("U", "LNK306DG", SO8C, S,
     [("1", "BP", "HAX_BP"), ("2", "FB", "HAX_FB"), ("4", "D", "HVB_AUXIN"),
      ("5", "S", "HAX_SW"), ("6", "S", "HAX_SW"), ("7", "S", "HAX_SW"), ("8", "S", "HAX_SW")],
     group="hvaux", mpn="Power Integrations LNK306DG-TL", desc="LinkSwitch-TN 700V")
C("100n", "HAX_BP", "HAX_SW", S, group="hvaux")
D("US1M", "HAX_SW", "HVG_GND", S, fp=SMB, group="hvaux", mpn="US1M 1000V 1A ultrafast")
L("1mH", "HAX_SW", "HVG_12V", S, fp=L_SRR1260, group="hvaux", mpn="Bourns SRR1260-102M")
D("1N4148W", "HAX_FBC", "HVG_12V", S, fp=SOD123, group="hvaux")
C("10u/25V", "HAX_FBC", "HAX_SW", S, fp=C0805, group="hvaux")
R("13k", "HAX_FBC", "HAX_FB", S, group="hvaux")
R("2k05", "HAX_FB", "HAX_SW", S, group="hvaux")
C("22u/25V", "HVG_12V", "HVG_GND", S, fp=C1210, group="hvaux")
C("22u/25V", "HVG_12V", "HVG_GND", S, fp=C1210, group="hvaux")
R("2k2", "HVG_12V", "HVG_GND", S, group="hvaux")
part("U", "L78L05ACU", SOT89, S, [("1", "OUT", "HVG_5V"), ("2", "GND", "HVG_GND"), ("3", "IN", "HVG_12V")],
     group="hvaux", mpn="ST L78L05ACUTR", desc="5V 100mA LDO")
C("1u", "HVG_12V", "HVG_GND", S, group="hvaux")
C("1u", "HVG_5V", "HVG_GND", S, group="hvaux")


# =============================================================================
# 05  SiC TAM KÖPRÜ İNVERTER
# =============================================================================
S = "inverter"
legs = [
    # (dom, high Q x, low Q x, drv pos, PWM hi, PWM lo)
    ("HS1", 225, 245, (204, 226), "PWM_E1", "PWM_E2"),
    ("HS2", 265, 285, (204, 196), "PWM_F1", "PWM_F2"),
]
for li, (dom, xh, xl, dpos, pwh, pwl) in enumerate(legs):
    lo = f"HVG_L{li+1}"
    sw = f"{dom}_SW"
    # yüksek taraf (TO-247-4: 1 D, 2 S, 3 KS, 4 G)
    for (x, d, s, ks, g) in [(xh, "HVB_BUS", sw, f"{dom}_KS", f"{dom}_G"),
                             (xl, sw, "HVG_GND", f"{lo}_KS", f"{lo}_G")]:
        part("Q", "C3M0025065K", TO247_4, S,
             [("1", "D", d), ("2", "S", s), ("3", "KS", ks), ("4", "G", g)],
             mpn="Wolfspeed C3M0025065K (650V 25mOhm SiC, Kelvin)", desc="SiC MOSFET TO-247-4",
             pos=(x + 10.16, 240), rot=180, group="inv_pwr")
    # Kapı dirençleri ve G-KS direnci (alt yüzey, transistöre yakın)
    for (x, dd, gn, ks) in [(xh, f"{dom}_OUT", f"{dom}_G", f"{dom}_KS"),
                            (xl, f"{lo}_OUT", f"{lo}_G", f"{lo}_KS")]:
        R("4R7", dd, gn, S, fp=R1206, pos=(x + 2.54, 230.5), rot=90, side="B", group="inv_pwr")
        R("10k", gn, ks, S, fp=R0603, pos=(x + 6.0, 230.5), rot=90, side="B", group="inv_pwr")
    # İzoleli kapı sürücü UCC21520 (SELV <-> HV güçlendirilmiş izolasyon bariyeri üzerinde)
    part("U", "UCC21520DW", SOIC16W, S,
         [("1", "INA", pwh), ("2", "INB", pwl), ("3", "VCCI", "+3V3"), ("4", "GND", "GND"),
          ("5", "DIS", "INV_DIS"), ("6", "DT", f"INV_DT{li+1}"), ("7", "NC", None),
          ("8", "VCCI", "+3V3"),
          ("9", "VSSB", f"{lo}_N5"), ("10", "OUTB", f"{lo}_OUT"), ("11", "VDDB", f"{lo}_P15"),
          ("12", "NC", None), ("13", "NC", None),
          ("14", "VSSA", f"{dom}_N5"), ("15", "OUTA", f"{dom}_OUT"), ("16", "VDDA", f"{dom}_P15")],
         mpn="TI UCC21520DWR (5.7kVrms güçlendirilmiş)", desc="İzoleli çift kanal kapı sürücü",
         pos=dpos, rot=0, group=f"isodrv{li+1}")
    R("20k", f"INV_DT{li+1}", "GND", S, group=f"isodrv{li+1}_lv")
    C("100n", "+3V3", "GND", S, group=f"isodrv{li+1}_lv")
    C("1u", "+3V3", "GND", S, group=f"isodrv{li+1}_lv")
    R("10k", pwh, "GND", S, group=f"isodrv{li+1}_lv")
    R("10k", pwl, "GND", S, group=f"isodrv{li+1}_lv")
    # Kapı beslemeleri: MGJ2D121505SC (+15V / -5V), HVG_12V'den
    for (dn, grp) in [(dom, f"gs_{dom}"), (lo, f"gs_{lo}")]:
        part("PS", "MGJ2D121505SC", MGJ2, S,
             [("1", "+VIN", "HVG_12V"), ("2", "-VIN", "HVG_GND"),
              ("5", "+15V", f"{dn}_P15"), ("6", "0V", f"{dn}_KS"), ("7", "-5V", f"{dn}_N5")],
             mpn="Murata MGJ2D121505SC", desc="2W izoleli DC-DC +15/-5V (SiC)", group=grp)
        C("10u/25V", f"{dn}_P15", f"{dn}_KS", S, fp=C1206, group=grp)
        C("10u/25V", f"{dn}_KS", f"{dn}_N5", S, fp=C1206, group=grp)
        C("1u/50V", f"{dn}_P15", f"{dn}_N5", S, fp=C0805, group=grp)
        C("100n", f"{dn}_P15", f"{dn}_N5", S, group=grp)
    C("1u/25V", "HVG_12V", "HVG_GND", S, fp=C0805, group=f"gs_{lo}")
R("10k", "INV_DIS", "+3V3", S, group="isodrv1_lv")   # varsayılan: sürücü KAPALI
# Bara film kondansatörleri (SiC güç döngüsü)
for x in [218, 254, 290]:
    part("C", "2.2u/630V", CFILM_HV, S, [("1", "~", "HVB_BUS"), ("2", "~", "HVG_GND")],
         mpn="KEMET C4AQ / WIMA MKP4 2.2uF 630V", desc="Film DC-link", pos=(x, 222), group="inv_pwr")
C("100n/1kV", "HVB_BUS", "HVG_GND", S, fp=C1812, group="inv_pwr_hf")
C("100n/1kV", "HVB_BUS", "HVG_GND", S, fp=C1812, group="inv_pwr_hf")


# =============================================================================
# 06  AC ÇIKIŞ, FİLTRE & ALGILAMA
# =============================================================================
S = "ac_out"
# Çıkış şokları kart dışı (2 x 400uH / 60A toroid, Kool-Mu) — M5 bağlantılar
BOLT("HS1_SW", S, BOLT_M5, "Çıkış şoku L1 giriş (köprü kolu 1)", pos=(238, 203))
BOLT("ACO_L", S, BOLT_M5, "Çıkış şoku L1 çıkış (faz)", pos=(322, 186))
BOLT("HS2_SW", S, BOLT_M5, "Çıkış şoku L2 giriş (köprü kolu 2)", pos=(264, 203))
BOLT("ACO_N", S, BOLT_M5, "Çıkış şoku L2 çıkış (nötr)", pos=(366, 186))
# X2 filtre kondansatörleri 2 x 4.7uF 310VAC
part("C", "4.7u/310VAC X2", CFILM_HV, S, [("1", "~", "ACO_L"), ("2", "~", "ACO_N")],
     mpn="KEMET R46KR447050M1M (X2)", desc="X2 film", pos=(368, 140), rot=0)
part("C", "4.7u/310VAC X2", CFILM_HV, S, [("1", "~", "ACO_L"), ("2", "~", "ACO_N")],
     mpn="KEMET R46KR447050M1M (X2)", desc="X2 film", pos=(368, 162), rot=0)
# Çıkış akım sensörü ACS772-100B (HVG domaininde, faz hattında)
part("U", "ACS772LCB-100B", ACS_CB, S,
     [("1", "VCC", "HVG_5V"), ("2", "GND", "HVG_GND"), ("3", "VIOUT", "HVG_IOUT"),
      ("4", "IP+", "ACO_L"), ("5", "IP-", "ACO_LS")],
     mpn="Allegro ACS772LCB-100B-PFF-T", desc="±100A Hall akım sensörü", pos=(330, 162), rot=0)
C("100n", "HVG_5V", "HVG_GND", S, group="acs")
C("1n", "HVG_IOUT", "HVG_GND", S, group="acs")
R("10k", "HVG_5V", "HVG_IREF", S, group="acs", mpn="0.1%")
R("10k", "HVG_IREF", "HVG_GND", S, group="acs", mpn="0.1%")
C("100n", "HVG_IREF", "HVG_GND", S, group="acs")
R("1k", "HVG_IOUT", "HVG_IO_P", S, group="acs")
R("1k", "HVG_IREF", "HVG_IO_N", S, group="acs")
amc1351(S, "HVG_IO_P", "HVG_IO_N", "I_OUT", pos=(204, 160), group="amc4")
# MOV + Y kondansatörleri
part("RV", "S14K275", MOV, S, [("1", "~", "ACO_LS"), ("2", "~", "ACO_N")],
     mpn="EPCOS S14K275", desc="Varistör 275VAC", pos=(392, 100), rot=90)
part("C", "2.2n Y1", CY, S, [("1", "~", "ACO_LS"), ("2", "~", "PE")], mpn="Y1 300VAC", desc="Y1", pos=(390, 195), rot=90)
part("C", "2.2n Y1", CY, S, [("1", "~", "ACO_N"), ("2", "~", "PE")], mpn="Y1 300VAC", desc="Y1", pos=(402, 195), rot=90)
# AC çıkış terminalleri (M6) + PE
BOLT("ACO_LS", S, BOLT_M6, "AC çıkış L (230V) — harici çıkış kontaktörüne", pos=(410, 128))
BOLT("ACO_N", S, BOLT_M6, "AC çıkış N", pos=(410, 152))
BOLT("PE", S, BOLT_M6, "PE koruma toprağı (şasi)", pos=(410, 176))
# Çıkış gerilim ölçümü: L ve N için ayrı 1/100 bölücüler (HVG_GND referanslı)
for nm, src in [("P", "ACO_LS"), ("N", "ACO_N")]:
    base = "ACO_L" if src == "ACO_LS" else "ACO_N"
    R("499k", src, f"{base}D1", S, fp=R1206, group="vosense")
    R("499k", f"{base}D1", f"{base}D2", S, fp=R1206, group="vosense")
    R("499k", f"{base}D2", f"{base}D3", S, fp=R1206, group="vosense")
    R("499k", f"{base}D3", f"HVG_VO_{nm}", S, fp=R1206, group="vosense")
    R("20k", f"HVG_VO_{nm}", "HVG_GND", S, group="vosense", mpn="0.1%")
    C("1n", f"HVG_VO_{nm}", "HVG_GND", S, group="vosense")
amc1351(S, "HVG_VO_P", "HVG_VO_N", "V_OUT", pos=(204, 116), group="amc2")
# Şebeke (bypass) gerilim algılama: 1/200 bölücü
part("J", "GRID_SENSE", TB2, S, [("1", "L", "GRID_L"), ("2", "N", "GRID_N")],
     desc="Şebeke/jeneratör algılama girişi (L, N)", pos=(398, 18), rot=180)
for nm, src in [("P", "GRID_L"), ("N", "GRID_N")]:
    R("1M", src, f"{src}D1", S, fp=R1206, group="gridsense")
    R("1M", f"{src}D1", f"{src}D2", S, fp=R1206, group="gridsense")
    R("1M", f"{src}D2", f"{src}D3", S, fp=R1206, group="gridsense")
    R("1M", f"{src}D3", f"HVG_VG_{nm}", S, fp=R1206, group="gridsense")
    R("20k", f"HVG_VG_{nm}", "HVG_GND", S, group="gridsense", mpn="0.1%")
    C("1n", f"HVG_VG_{nm}", "HVG_GND", S, group="gridsense")
amc1351(S, "HVG_VG_P", "HVG_VG_N", "V_GRID", pos=(204, 136), group="amc3")


# =============================================================================
# 07  YARDIMCI BESLEME (SELV)
# =============================================================================
S = "aux_psu"
part("F", "1A", FUSE1206, S, [("1", "~", "BAT+"), ("2", "~", "BAT_AUX")], mpn="Littelfuse 0466001 (63V)",
     desc="SMD sigorta", group="aux")
D("SMBJ64A", "BAT_AUX", "GND", S, fp=SMB, group="aux", mpn="SMBJ64A TVS")
part("J", "ON/OFF", XH2, S, [("1", "1", "BAT_AUX"), ("2", "2", "AUX_VIN")],
     desc="Uzak açma/kapama anahtarı", group="conn")
C("2.2u/100V", "AUX_VIN", "GND", S, fp=C1210, group="aux")
C("2.2u/100V", "AUX_VIN", "GND", S, fp=C1210, group="aux")


def lm5164(out, vfb_top, group):
    en = f"{out.strip('+')}_EN"
    ron = f"{out.strip('+')}_RON"
    fb = f"{out.strip('+')}_FB"
    bst = f"{out.strip('+')}_BST"
    swn = f"{out.strip('+')}_SW"
    part("U", "LM5164DDA", SOIC8EP, S,
         [("1", "GND", "GND"), ("2", "VIN", "AUX_VIN"), ("3", "EN/UVLO", en), ("4", "RON", ron),
          ("5", "FB", fb), ("6", "PGOOD", f"{out.strip('+')}_PG"), ("7", "BST", bst), ("8", "SW", swn),
          ("9", "EP", "GND")],
         mpn="TI LM5164DDAR", desc="100V 1A senkron buck", group=group)
    R("100k", "AUX_VIN", en, S, group=group)
    R("10k", en, "GND", S, group=group)        # UVLO ≈ 36 V
    R("100k", "AUX_VIN", ron, S, group=group)  # ~ 400 kHz
    C("2.2n", bst, swn, S, group=group)
    C("10n", bst, swn, S, group=group)
    L("47u", swn, out, S, fp=L_SRR1260, group=group, mpn="Bourns SRR1260-470M")
    R(vfb_top, out, fb, S, group=group)
    R("10k", fb, "GND", S, group=group)
    C("22u/25V", out, "GND", S, fp=C1210, group=group)
    C("22u/25V", out, "GND", S, fp=C1210, group=group)
    C("1u/100V", "AUX_VIN", "GND", S, fp=C1206, group=group)


lm5164("+12V", "86k6", "psu12")        # kapı sürücüleri / mantık
lm5164("+12V_AUX", "86k6", "psu12aux")  # fanlar / kontaktör bobinleri
# +5V : TPS62130 (3A)
part("U", "TPS62130RGT", QFN16, S,
     [("1", "SW", "5V_SW"), ("2", "SW", "5V_SW"), ("3", "SW", "5V_SW"), ("4", "PG", "5V_PG"),
      ("5", "FB", "5V_FB"), ("6", "AGND", "GND"), ("7", "FSW", "GND"), ("8", "DEF", "GND"),
      ("9", "SS/TR", "5V_SS"), ("10", "AVIN", "+12V"), ("11", "PVIN", "+12V"), ("12", "PVIN", "+12V"),
      ("13", "EN", "+12V"), ("14", "VOS", "+5V"), ("15", "PGND", "GND"), ("16", "PGND", "GND"),
      ("17", "EP", "GND")],
     mpn="TI TPS62130RGTR", desc="3A senkron buck", group="psu5")
L("2.2u", "5V_SW", "+5V", S, fp=L_SRN8040, group="psu5", mpn="Bourns SRN8040TA-2R2")
R("536k", "+5V", "5V_FB", S, group="psu5")
R("100k", "5V_FB", "GND", S, group="psu5")
C("3.3n", "5V_SS", "GND", S, group="psu5")
C("10u/25V", "+12V", "GND", S, fp=C1206, group="psu5")
C("22u", "+5V", "GND", S, fp=C1206, group="psu5")
C("22u", "+5V", "GND", S, fp=C1206, group="psu5")
R("100k", "5V_PG", "+5V", S, group="psu5")
# +3V3 : AMS1117-3.3 (1A)
part("U", "AMS1117-3.3", SOT223, S, [("1", "GND", "GND"), ("2", "OUT", "+3V3"), ("3", "IN", "+5V")],
     mpn="AMS1117-3.3", desc="3.3V 1A LDO", group="psu33")
C("10u", "+5V", "GND", S, fp=C0805, group="psu33")
C("22u", "+3V3", "GND", S, fp=C1206, group="psu33")
C("100n", "+3V3", "GND", S, group="psu33")
# Analog besleme filtresi
L("600R@100M", "+3V3", "+3V3A", S, fp=L0603, group="psu33", mpn="BLM18PG601")
C("1u", "+3V3A", "GND", S, group="psu33")
C("100n", "+3V3A", "GND", S, group="psu33")
part("D", "PWR", LED0603, S, [("1", "K", "LED_PWR_K"), ("2", "A", "+3V3")], desc="LED yeşil", group="psu33")
R("2k2", "LED_PWR_K", "GND", S, group="psu33")


# =============================================================================
# 08  STM32G474 KONTROL
# =============================================================================
S = "mcu"
mcu_pins = {
    1: ("VBAT", "+3V3"), 2: ("PC13", "BTN_RUN"), 3: ("PC14", "LED_FLT"), 4: ("PC15", "LED_GRID"),
    5: ("PF0-OSC_IN", "OSC_IN"), 6: ("PF1-OSC_OUT", "OSC_OUT"), 7: ("PG10-NRST", "NRST"),
    8: ("PC0", "V_BUS"), 9: ("PC1", "V_OUT"), 10: ("PC2", "V_GRID"), 11: ("PC3", "I_OUT"),
    12: ("PA0", "V_BAT"), 13: ("PA1", "I_BAT"), 14: ("PA2", "MCU_PA2"), 15: ("VSS", "GND"),
    16: ("VDD", "+3V3"), 17: ("PA3", "FAN1_TACH"), 18: ("PA4", "FAN2_PWM"), 19: ("PA5", "NTC1"),
    20: ("PA6", "NTC2"), 21: ("PA7", "I_PRI_A"), 22: ("PC4", "NTC3"), 23: ("PC5", "NTC4"),
    24: ("PB0", "FAN1_PWM"), 25: ("PB1", "I_PRI_B"), 26: ("PB2", "LED_RUN"), 27: ("VSSA", "GND"),
    28: ("VREF+", "+3V3A"), 29: ("VDDA", "+3V3A"), 30: ("PB10", "FAN2_TACH"), 31: ("VSS", "GND"),
    32: ("VDD", "+3V3"), 33: ("PB11", "K_PRE"), 34: ("PB12", "PWM_B1H"), 35: ("PB13", "PWM_B1L"),
    36: ("PB14", "PWM_B2H"), 37: ("PB15", "PWM_B2L"), 38: ("PC6", "PWM_F1"), 39: ("PC7", "PWM_F2"),
    40: ("PC8", "PWM_E1"), 41: ("PC9", "PWM_E2"), 42: ("PA8", "PWM_A1H"), 43: ("PA9", "PWM_A1L"),
    44: ("PA10", "PWM_A2H"), 45: ("PA11", "PWM_A2L"), 46: ("PA12", "INV_DIS_MCU"), 47: ("VSS", "GND"),
    48: ("VDD", "+3V3"), 49: ("PA13", "SWDIO"), 50: ("PA14", "SWCLK"), 51: ("PA15", "HRTIM_FLT"),
    52: ("PC10", "RS485_TX"), 53: ("PC11", "RS485_RX"), 54: ("PC12", "RS485_DE"), 55: ("PD2", "K_BYP"),
    56: ("PB3", "CAN_RX"), 57: ("PB4", "CAN_TX"), 58: ("PB5", "K_OUT"), 59: ("PB6", "UART_S2E"),
    60: ("PB7", "UART_E2S"), 61: ("PB8-BOOT0", "BOOT0"), 62: ("PB9", "MCU_PB9"), 63: ("VSS", "GND"),
    64: ("VDD", "+3V3"),
}
part("U", "STM32G474RET6", LQFP64, S,
     [(str(k), v[0], v[1]) for k, v in sorted(mcu_pins.items())],
     mpn="ST STM32G474RET6", desc="Cortex-M4F 170MHz, HRTIM 184ps", pos=(160, 125), rot=0, group="mcu")
for _ in range(4):
    C("100n", "+3V3", "GND", S, group="mcu")
C("4.7u", "+3V3", "GND", S, fp=C0805, group="mcu")
C("100n", "+3V3", "GND", S, group="mcu")      # VBAT
C("1u", "+3V3A", "GND", S, group="mcu")
C("100n", "+3V3A", "GND", S, group="mcu")
part("Y", "8MHz", XTAL, S, [("1", "1", "OSC_IN"), ("2", "GND", "GND"), ("3", "3", "OSC_OUT"), ("4", "GND", "GND")],
     mpn="ABM8-8.000MHZ-B2-T", desc="Kristal 8MHz", group="mcu")
C("10p", "OSC_IN", "GND", S, group="mcu")
C("10p", "OSC_OUT", "GND", S, group="mcu")
C("100n", "NRST", "GND", S, group="mcu")
R("10k", "BOOT0", "GND", S, group="mcu")
# İnverter sürücü devre dışı: MCU + donanım hata (HRTIM_FLT) VEYA -> INV_DIS
R("0R", "INV_DIS_MCU", "INV_DIS", S, group="mcu")
# SWD
part("J", "SWD", SWD, S,
     [("1", "VTref", "+3V3"), ("2", "SWDIO", "SWDIO"), ("3", "GND", "GND"), ("4", "SWCLK", "SWCLK"),
      ("5", "GND", "GND"), ("6", "SWO", "SWO_NC"), ("7", "KEY", "SWD_KEY"), ("8", "NC", "SWD_NC8"),
      ("9", "GND", "GND"), ("10", "nRST", "NRST")],
     desc="Cortex Debug 10-pin", group="mcu")
# LED'ler
for net, col in [("LED_RUN", "yeşil"), ("LED_FLT", "kırmızı"), ("LED_GRID", "sarı")]:
    part("D", net, LED0603, S, [("1", "K", net + "_K"), ("2", "A", "+3V3")], desc=f"LED {col}", group="mcu_io")
    R("1k", net, net + "_K", S, group="mcu_io")
part("SW", "RUN", BTN, S, [("1", "1", "BTN_RUN"), ("2", "2", "GND")], desc="Buton", group="mcu_io")
R("10k", "BTN_RUN", "+3V3", S, group="mcu_io")
# Donanım hata girişi (HRTIM FLT): CT tepe akım karşılaştırıcısı harici — burada pull-up
R("10k", "HRTIM_FLT", "+3V3", S, group="mcu_io")
# NTC girişleri (10k B3950)
for i in range(1, 5):
    part("J", f"NTC{i}", XH2, S, [("1", "1", f"NTC{i}"), ("2", "2", "GND")],
         desc=["NTC DC-DC soğutucu", "NTC inverter soğutucu", "NTC trafo", "NTC ortam"][i - 1], group="conn")
    R("10k", "+3V3A", f"NTC{i}", S, group="mcu_io", mpn="0.1%")
    C("100n", f"NTC{i}", "GND", S, group="mcu_io")
# Fanlar (4 pin PWM)
for i in (1, 2):
    part("J", f"FAN{i}", XH4, S, [("1", "GND", "GND"), ("2", "+12V", "+12V_AUX"),
                                 ("3", "TACH", f"FAN{i}_TACH_RAW"), ("4", "PWM", f"FAN{i}_PWM_OD")],
         desc="4-pin PWM fan", group="conn")
    NMOS_SOT23(f"FAN{i}_PWM", "GND", f"FAN{i}_PWM_OD", S, group="mcu_io")
    R("10k", f"FAN{i}_TACH_RAW", "+3V3", S, group="mcu_io")
    R("1k", f"FAN{i}_TACH_RAW", f"FAN{i}_TACH", S, group="mcu_io")
    R("100k", f"FAN{i}_PWM", "GND", S, group="mcu_io")
# Kontaktör / röle bobin sürücüleri (12V): çıkış, bypass, ön şarj
kpins = []
for nm in ["K_OUT", "K_BYP", "K_PRE"]:
    NMOS_SOT23(nm, "GND", nm + "_COIL", S, group="kdrv")
    D("SS16", "+12V_AUX", nm + "_COIL", S, fp=SMA, group="kdrv")
    R("100k", nm, "GND", S, group="kdrv")
    kpins += [("+12V_AUX", nm + "_COIL")]
part("J", "CONTACTORS", TB6, S,
     [("1", "K1+", "+12V_AUX"), ("2", "K1-", "K_OUT_COIL"), ("3", "K2+", "+12V_AUX"),
      ("4", "K2-", "K_BYP_COIL"), ("5", "K3+", "+12V_AUX"), ("6", "K3-", "K_PRE_COIL")],
     desc="Çıkış / bypass / ön-şarj kontaktör bobinleri (12V)", group="conn")


# =============================================================================
# 09  ESP32-S3 / CAN / RS485 / HMI
# =============================================================================
S = "comms"
esp = {1: ("GND", "GND"), 2: ("3V3", "+3V3"), 3: ("EN", "ESP_EN"), 4: ("IO4", "STM_NRST_CTL"),
       5: ("IO5", "STM_BOOT0_CTL"), 6: ("IO6", "ESP_IO6"), 7: ("IO7", "ESP_IO7"), 8: ("IO15", "ESP_IO15"),
       9: ("IO16", "ESP_IO16"), 10: ("IO17", "UART_E2S"), 11: ("IO18", "UART_S2E"), 12: ("IO8", "I2C_SDA"),
       13: ("IO19", "USB_DN"), 14: ("IO20", "USB_DP"), 15: ("IO3", "ESP_IO3"), 16: ("IO46", "ESP_IO46"),
       17: ("IO9", "I2C_SCL"), 18: ("IO10", "HMI_BTN1"), 19: ("IO11", "HMI_BTN2"), 20: ("IO12", "HMI_BTN3"),
       21: ("IO13", "BUZZER"), 22: ("IO14", "HMI_INT"), 23: ("IO21", "ESP_IO21"), 24: ("IO47", "ESP_IO47"),
       25: ("IO48", "ESP_LED"), 26: ("IO45", "ESP_IO45"), 27: ("IO0", "ESP_BOOT"), 28: ("IO35", "ESP_IO35"),
       29: ("IO36", "ESP_IO36"), 30: ("IO37", "ESP_IO37"), 31: ("IO38", "ESP_IO38"), 32: ("IO39", "ESP_IO39"),
       33: ("IO40", "ESP_IO40"), 34: ("IO41", "ESP_IO41"), 35: ("IO42", "ESP_IO42"), 36: ("RXD0", "ESP_RXD0"),
       37: ("TXD0", "ESP_TXD0"), 38: ("IO2", "ESP_IO2"), 39: ("IO1", "ESP_IO1"), 40: ("GND", "GND"),
       41: ("GND", "GND")}
part("U", "ESP32-S3-WROOM-1U-N8R8", ESP32, S, [(str(k), v[0], v[1]) for k, v in sorted(esp.items())],
     mpn="Espressif ESP32-S3-WROOM-1U-N8R8 (harici anten)", desc="WiFi/BLE modül",
     pos=(160, 80), rot=0, group="esp")
C("22u", "+3V3", "GND", S, fp=C1206, group="esp")
C("100n", "+3V3", "GND", S, group="esp")
R("10k", "+3V3", "ESP_EN", S, group="esp")
C("1u", "ESP_EN", "GND", S, group="esp")
R("10k", "+3V3", "ESP_BOOT", S, group="esp")
part("SW", "ESP_RST", BTN, S, [("1", "1", "ESP_EN"), ("2", "2", "GND")], desc="Buton", group="esp")
part("SW", "ESP_BOOT", BTN, S, [("1", "1", "ESP_BOOT"), ("2", "2", "GND")], desc="Buton", group="esp")
# ESP32 -> STM32 OTA programlama kontrolü (açık-drain NRST, BOOT0 seri direnç)
R("1k", "STM_NRST_CTL", "NRST", S, group="esp")
R("1k", "STM_BOOT0_CTL", "BOOT0", S, group="esp")
part("D", "WIFI", LED0603, S, [("1", "K", "ESP_LED_K"), ("2", "A", "+3V3")], desc="LED mavi", group="esp")
R("1k", "ESP_LED", "ESP_LED_K", S, group="esp")
# USB-C (ESP32-S3 yerel USB: programlama / servis)
part("J", "USB-C", USBC, S,
     [("A1", "GND", "GND"), ("A4", "VBUS", "USB_VBUS"), ("A5", "CC1", "USB_CC1"), ("A6", "D+", "USB_DP"),
      ("A7", "D-", "USB_DN"), ("A8", "SBU1", "USB_SBU1"), ("A9", "VBUS", "USB_VBUS"), ("A12", "GND", "GND"),
      ("B1", "GND", "GND"), ("B4", "VBUS", "USB_VBUS"), ("B5", "CC2", "USB_CC2"), ("B6", "D+", "USB_DP"),
      ("B7", "D-", "USB_DN"), ("B8", "SBU2", "USB_SBU2"), ("B9", "VBUS", "USB_VBUS"), ("B12", "GND", "GND"),
      ("S1", "SHIELD", "GND")],
     desc="USB Type-C 2.0", group="conn")
R("5k1", "USB_CC1", "GND", S, group="usb")
R("5k1", "USB_CC2", "GND", S, group="usb")
part("U", "USBLC6-2SC6", SOT23_6, S,
     [("1", "IO1", "USB_DP"), ("2", "GND", "GND"), ("3", "IO2", "USB_DN"), ("4", "IO2", "USB_DN"),
      ("5", "VBUS", "USB_VBUS"), ("6", "IO1", "USB_DP")], mpn="ST USBLC6-2SC6", desc="USB ESD", group="usb")
D("SS14", "+5V", "USB_VBUS", S, fp=SMA, group="usb")
# CAN (BMS) — TCAN1042V
part("U", "TCAN1042VDR", SOIC8, S,
     [("1", "TXD", "CAN_TX"), ("2", "GND", "GND"), ("3", "VCC", "+5V"), ("4", "RXD", "CAN_RX"),
      ("5", "VIO", "+3V3"), ("6", "CANL", "CANL"), ("7", "CANH", "CANH"), ("8", "STB", "CAN_STB")],
     mpn="TI TCAN1042VDRQ1", desc="CAN FD alıcı-verici", group="can")
R("10k", "CAN_STB", "GND", S, group="can")
C("100n", "+5V", "GND", S, group="can")
C("100n", "+3V3", "GND", S, group="can")
part("D", "PESD2CAN", SOT23, S, [("1", "L", "CANL"), ("2", "H", "CANH"), ("3", "GND", "GND")],
     mpn="Nexperia PESD2CAN", desc="CAN ESD", group="can")
R("120R", "CANH", "CAN_TERM", S, fp=R1206, group="can")
part("J", "CAN_TERM", JMP2, S, [("1", "1", "CAN_TERM"), ("2", "2", "CANL")], desc="Sonlandırma jumper", group="can")
part("J", "BMS", RJ45, S,
     [("1", "1", "BMS_P1"), ("2", "GND", "GND"), ("3", "3", "BMS_P3"), ("4", "CANH", "CANH"),
      ("5", "CANL", "CANL"), ("6", "6", "BMS_P6"), ("7", "RS485_B", "RS485_B"), ("8", "RS485_A", "RS485_A")],
     desc="BMS portu (CAN 4/5, RS485 7/8) — Pylontech uyumlu", group="conn")
# RS485 (Modbus / sayaç) — THVD1450
part("U", "THVD1450DR", SOIC8, S,
     [("1", "R", "RS485_RX"), ("2", "~RE", "RS485_DE"), ("3", "DE", "RS485_DE"), ("4", "D", "RS485_TX"),
      ("5", "GND", "GND"), ("6", "A", "RS485_A"), ("7", "B", "RS485_B"), ("8", "VCC", "+3V3")],
     mpn="TI THVD1450DR", desc="RS485 alıcı-verici", group="rs485")
C("100n", "+3V3", "GND", S, group="rs485")
part("D", "SM712", SOT23, S, [("1", "1", "RS485_A"), ("2", "2", "RS485_B"), ("3", "3", "GND")],
     mpn="Semtech SM712", desc="RS485 TVS", group="rs485")
R("680R", "+3V3", "RS485_A", S, group="rs485")
R("680R", "RS485_B", "GND", S, group="rs485")
R("120R", "RS485_A", "RS485_TERM", S, fp=R1206, group="rs485")
part("J", "485_TERM", JMP2, S, [("1", "1", "RS485_TERM"), ("2", "2", "RS485_B")], desc="Sonlandırma jumper", group="rs485")
part("J", "RS485", TB3, S, [("1", "A", "RS485_A"), ("2", "B", "RS485_B"), ("3", "GND", "GND")],
     desc="RS485 Modbus (sayaç / SCADA)", group="conn")
# HMI (LCD + butonlar) konnektörü
part("J", "HMI", IDC10, S,
     [("1", "+5V", "+5V"), ("2", "+3V3", "+3V3"), ("3", "GND", "GND"), ("4", "GND", "GND"),
      ("5", "SDA", "I2C_SDA"), ("6", "SCL", "I2C_SCL"), ("7", "BTN1", "HMI_BTN1"), ("8", "BTN2", "HMI_BTN2"),
      ("9", "BTN3", "HMI_BTN3"), ("10", "INT", "HMI_INT")], desc="HMI paneli (I2C LCD + 3 buton)", group="conn")
R("4k7", "I2C_SDA", "+3V3", S, group="hmi")
R("4k7", "I2C_SCL", "+3V3", S, group="hmi")
# Buzzer
part("BZ", "Buzzer 5V", BUZ, S, [("1", "+", "+5V"), ("2", "-", "BUZ_OD")], desc="Manyetik buzzer", group="hmi")
NMOS_SOT23("BUZZER", "GND", "BUZ_OD", S, group="hmi")
D("1N4148W", "+5V", "BUZ_OD", S, fp=SOD123, group="hmi")
R("100k", "BUZZER", "GND", S, group="hmi")


# =============================================================================
# MEKANİK
# =============================================================================
for (x, y, fp, net) in [(5, 5, MH_M3, None), (5, 245, MH_M3, None), (100, 125, MH_M3, None),
                        (415, 5, MH_M3_PAD, "PE"), (415, 245, MH_M3_PAD, "PE"), (300, 135, MH_M3_PAD, "PE")]:
    if net:
        part("H", "M3 PE", fp, "lv_input", [("1", "1", net)], desc="Montaj deliği (PE)", pos=(x, y))
    else:
        part("H", "M3", fp, "lv_input", [], desc="Montaj deliği (izole)", pos=(x, y))

BOARD_W, BOARD_H = 420.0, 250.0
BARRIER_X = 204.0      # SELV | HV güçlendirilmiş izolasyon bariyeri (kanal ortası)

# Otomatik yerleştirme bölgeleri (x0, y0, x1, y1) — mm
REGIONS = {
    # SELV
    "pwrA": (22, 196, 196, 248), "pwrB": (22, 2, 196, 54),
    "drvA0": (40, 182, 100, 200), "drvA1": (115, 182, 175, 200),
    "drvB0": (40, 50, 100, 68), "drvB1": (115, 50, 175, 68),
    "ctA": (125, 162, 175, 182), "ctB": (125, 68, 175, 76),
    "aux": (26, 98, 70, 152), "psu12": (70, 98, 100, 125), "psu12aux": (70, 125, 100, 152),
    "psu5": (100, 98, 125, 125), "psu33": (100, 125, 125, 152),
    "mcu": (140, 110, 186, 150), "mcu_io": (126, 150, 192, 162),
    "kdrv": (126, 96, 140, 125),
    "esp": (126, 68, 192, 98), "usb": (2, 90, 26, 100), "can": (2, 100, 26, 120),
    "rs485": (2, 135, 26, 160), "hmi": (126, 125, 140, 150),
    "conn": (2, 80, 30, 170),
    "isodrv1_lv": (180, 214, 197, 238), "isodrv2_lv": (180, 184, 197, 210),
    "amc1_lv": (186, 88, 197, 104), "amc2_lv": (186, 108, 197, 124),
    "amc3_lv": (186, 128, 197, 144), "amc4_lv": (186, 152, 197, 168),
    # HV
    "secA": (300, 196, 418, 248), "secB": (214, 2, 300, 50),
    "secsA": (300, 160, 400, 186), "secsB": (300, 24, 380, 52),
    "inv_pwr": (212, 214, 300, 248), "inv_pwr_hf": (212, 206, 300, 214),
    "isodrv1": (212, 214, 230, 238), "isodrv2": (212, 184, 230, 208),
    "gs_HS1": (232, 178, 262, 196), "gs_HVG_L1": (262, 178, 292, 196),
    "gs_HS2": (232, 160, 262, 178), "gs_HVG_L2": (262, 160, 292, 178),
    "amc1_hv": (212, 88, 222, 104), "amc2_hv": (212, 108, 222, 124),
    "amc3_hv": (212, 128, 222, 144), "amc4_hv": (212, 152, 222, 168),
    "amc1": (212, 88, 222, 104), "amc2": (212, 108, 222, 124),
    "amc3": (212, 128, 222, 144), "amc4": (212, 152, 222, 168),
    "hvsense": (222, 112, 260, 124), "vosense": (222, 124, 260, 140),
    "gridsense": (222, 140, 262, 160), "acs": (296, 140, 326, 180),
    "hvaux": (305, 2, 390, 50), "hvbleed": (380, 52, 418, 118),
    "acout": (340, 170, 400, 182),
}

# Bariyer yarıkları (y0, y1) — aralarda mekanik köprüler bırakılır
SLOTS = [(4, 58), (66, 182), (190, 246)]
KEEPOUT_BANDS = [(0, 250)]
SELV_X1 = BARRIER_X - 6.5     # SELV bakırın sağ sınırı
HV_X0 = BARRIER_X + 6.5       # HV bakırın sol sınırı


def _poly_sw(x0, x1, ya, yb, cx0, cx1, cy):
    """Transistör sırası dikdörtgeni + trafo/şok cıvatasına kanal."""
    if cy < ya:   # kanal yukarı
        return [(x0, ya), (cx0, ya), (cx0, cy), (cx1, cy), (cx1, ya), (x1, ya), (x1, yb), (x0, yb)]
    return [(x0, yb), (cx0, yb), (cx0, cy), (cx1, cy), (cx1, yb), (x1, yb), (x1, ya), (x0, ya)]


ZONES = [
    # ---- SELV ----
    dict(net="GND", layer="In1", rect=(1.5, 1.5, SELV_X1, 248.5)),
    dict(net="BAT+", layer="In2", rect=(1.5, 1.5, SELV_X1, 248.5)),
    dict(net="+3V3", layer="In2", rect=(122, 66, SELV_X1, 184), prio=1, thermal=True),
    dict(net="BAT+", layer="B", rect=(1.5, 1.5, SELV_X1, 248.5)),
    dict(net="GND", layer="B", rect=(1.5, 76, SELV_X1, 174), prio=1, thermal=True),
    dict(net="GND", layer="F", rect=(1.5, 76, SELV_X1, 174), prio=0, thermal=True),
    # DC-DC A anahtarlama düğümleri (F.Cu) — alt sıra
    dict(net="PA_SW1", layer="F", pts=_poly_sw(26, 101, 230, 248.5, 57, 70, 206), prio=3),
    dict(net="PA_SW2", layer="F", pts=_poly_sw(106, 181, 230, 248.5, 137, 150, 206), prio=3),
    dict(net="BAT+", layer="F", rect=(1.5, 176, SELV_X1, 248.5), prio=1),
    # DC-DC B — üst sıra
    dict(net="PB_SW1", layer="F", pts=_poly_sw(26, 101, 1.5, 20, 57, 70, 44), prio=3),
    dict(net="PB_SW2", layer="F", pts=_poly_sw(106, 181, 1.5, 20, 137, 150, 44), prio=3),
    dict(net="BAT+", layer="F", rect=(1.5, 1.5, SELV_X1, 74), prio=1),
    # ---- HV ----
    dict(net="HVG_GND", layer="In1", rect=(HV_X0, 1.5, 418.5, 248.5)),
    dict(net="HVB_BUS", layer="In2", rect=(HV_X0, 1.5, 300, 248.5)),
    dict(net="HVB_BUS", layer="B", rect=(226, 50, 378, 128)),
    dict(net="HVG_GND", layer="F", rect=(226, 50, 378, 128)),
    # İnverter kolları: F.Cu sıra + B.Cu kanal (film kondansatör pedleri arasından)
    dict(net="HS1_SW", layer="F", rect=(226.5, 231, 258, 248.5), prio=3),
    dict(net="HS2_SW", layer="F", rect=(266.5, 231, 298, 248.5), prio=3),
    dict(net="HS1_SW", layer="B", pts=_poly_sw(226.5, 258, 231, 248.5, 235, 241, 197), prio=3),
    dict(net="HS2_SW", layer="B", pts=_poly_sw(266.5, 298, 231, 248.5, 260, 268, 197), prio=3),
]

SILK = [
    ("SELV  (AKÜ 48V TARAFI)", 60, 120, 3.0),
    ("TEHLİKE! 400VDC / 230VAC", 300, 136, 3.0),
    ("GÜÇLENDİRİLMİŞ İZOLASYON BARİYERİ", 150, 248, 1.5),
    ("10 kW Saf Sinüs Akıllı İnverter - Güç/Kontrol Kartı v0.1", 290, 248, 1.5),
    ("CERN-OHL-S-2.0  github.com/msyrt-sys/inverter-10kw", 62, 248, 1.2),
]
