# 10 kW Saf Sinüs Akıllı İnverter — Tasarım Dokümanı (rev 0.1)

> ⚠️ **Uyarı:** Bu kart 400 VDC ve 230 VAC ile çalışır, ikisi de öldürücüdür. 48 V tarafında ise yüzlerce amperlik
> kısa devre akımı vardır. İlk enerjilendirmeyi izole bir trafo, akım sınırlı bir DC kaynak ve ön şarj üzerinden yapın.
> Bu rev 0.1 bir **mühendislik taslağıdır**, üretime hazır değildir (bkz. §9).

## 1. Özellikler

| Parametre | Değer |
|---|---|
| Sürekli çıkış gücü | 10 kW (cos φ = 1), 30 s boyunca %150 aşırı yük hedefi |
| Çıkış | 230 VAC ±%2, 50 Hz, THD < %3 (saf sinüs) |
| DC giriş | 48 V LiFePO4 (16S): 42–58.4 V, nominal 51.2 V |
| Maks. giriş akımı | ≈ 256 A (42 V, η = %93) |
| Hedef verim | %93 (DC-DC %95.5 × inverter %98) |
| İzolasyon | Akü (SELV) ↔ 400 V/AC: güçlendirilmiş yalıtım (HF trafo + izoleli sürücüler/yükselteçler) |
| Kontrol | STM32G474RET6 (HRTIM 184 ps çözünürlük, 5 ADC, karşılaştırıcılar) |
| Akıllı arayüz | ESP32-S3 (WiFi + BLE, OTA; STM32'yi de UART bootloader üzerinden günceller) |
| Haberleşme | CAN (BMS, Pylontech uyumlu RJ45), RS485 Modbus, USB-C (servis), HMI (I²C LCD + 3 buton) |
| Koruma | Aşırı akım (CT + HRTIM FLT), bara aşırı/düşük gerilim, aşırı sıcaklık (4× NTC), akü UVLO, çıkış kısa devre |

## 2. Blok yapısı

```
 48V akü ═╦═ 16×1000µF ═╦═ PSFB-A (8× IRFP4468) ══ trafo A 1:11 ══ SiC doğrultucu A ══ L 150µH ═╗
          ║             ╚═ PSFB-B (8× IRFP4468) ══ trafo B 1:11 ══ SiC doğrultucu B ══ L 150µH ═╣
          ║                                                                                     ║
   [SELV: STM32G474 + ESP32-S3 + CAN/RS485]    ┆ izolasyon ┆    400V bara (8×560µF/450V) ═══════╝
          │  PWM ──────── UCC21520 ────────────┆──────────────▶ SiC tam köprü (4× C3M0025065K)
          │  ADC ◀─────── AMC1351 ×4 ──────────┆──────────────── V_BUS, V_OUT, V_GRID, I_OUT (ACS772)
                                                                      ║
                                                LC filtre 2×400µH + 9.4µF X2 ══ 230VAC çıkış
```

Kart üzerindeki 9 şema sayfası:
`01 Akü girişi` · `02/03 DC-DC A/B` · `04 400 V bara + HV yardımcı besleme` · `05 SiC inverter` · `06 AC çıkış & algılama` ·
`07 Yardımcı besleme (SELV)` · `08 STM32G474` · `09 ESP32-S3 / CAN / RS485 / HMI`

## 3. Güç katı hesapları

### 3.1 DC-DC (2 × 5 kW faz kaydırmalı tam köprü, ZVS, 50 kHz)
- Köprü başına giriş akımı: 5.4 kW / 42 V ≈ **128 A**; anahtar pozisyonu başına RMS ≈ 128/√2 ≈ 91 A.
- Pozisyon başına 2 paralel IRFP4468 (100 V, 2.6 mΩ @25 °C, ≈ 4.5 mΩ @100 °C):
  iletim kaybı ≈ (45.5 A)² × 4.5 mΩ ≈ **9.3 W / MOSFET** → 16 MOSFET'te ≈ 150 W (ZVS sayesinde anahtarlama kaybı küçük).
- Trafo oranı: n = V_bus / (V_in,min × D_eff) = 400 / (42 × 0.86) ≈ **11** → 2:22 sarım, PQ65/50 N97 ferrit,
  primer 2 tur Litz (≈ 120 mm² eşdeğer) veya bakır folyo.
- Primer akım trafosu (1:100, 10 Ω yük) → tepe akım modu kontrolü + HRTIM FLT donanım koruması (trafo doyumunu önler).
- Sekonder: 4× C6D20065D SiC Schottky (ters kurtarma yok); çıkış şoku 150 µH / 15 A (kart dışı).

### 3.2 400 V bara
- 8 × 560 µF / 450 V = 4.48 mF. 100 Hz dalgalanma: ΔV_pp = P / (ω·C·V) = 10 000 / (314 × 4.48 mF × 400) ≈ **17.8 V (%4.4)**.
- 100 Hz dalgalanma akımı ≈ P/(√2·V) ≈ 17.7 A → kondansatör başına ≈ 2.2 A (LGU serisi 120 Hz'de ≈ 2.3 A).
- Pasif boşaltma: 2 dizi × 300 kΩ (eşdeğer 150 kΩ) → τ = 150 kΩ × 4.48 mF ≈ 670 s; 400 V → 60 V ≈ **21 dk**.
  Bu yavaştır: kapak üstüne uyarı etiketi koyun veya kapatmada inverter köprüsüyle **aktif boşaltma** yapın.
  **Servis öncesi her zaman ölçün.**
- HV yardımcı besleme: LNK306 yüksek taraf buck, 400 V → 12 V/150 mA (HVG domaini: AMC1351 HV tarafı, ACS772, kapı
  besleme modülleri). Böylece SELV'den HV'ye **hiçbir güç** geçmez; bariyeri yalnızca sinyal geçer.

### 3.3 İnverter (SiC tam köprü, unipolar SPWM 20 kHz)
- I_out = 10 kW / 230 V = 43.5 A RMS, 61.5 A tepe.
- C3M0025065K (25 mΩ @25 °C, ≈ 35 mΩ @125 °C): kol başına iletim ≈ 43.5² × 35 mΩ ≈ 66 W → anahtar başına ≈ 33 W.
  > Isıl bütçe sıkı ise **C3M0015065K (15 mΩ)** ile aynı footprint'te değiştirilebilir (önerilen).
- LC filtre: L = 2 × 400 µH (Kool-Mu 77439 toroid, 60 A), C = 2 × 4.7 µF X2.
  Unipolar PWM'de etkin frekans 40 kHz → ΔI_pp,max = V_dc / (8·L_toplam·f_sw) = 400 / (8 × 800 µH × 20 kHz) ≈ **3.1 A**.
  Rezonans f_c = 1/(2π√(800 µH × 9.4 µF)) ≈ **1.84 kHz** (50 Hz'in çok üstünde, 40 kHz'in çok altında).
- Kapı sürüşü: UCC21520 (5.7 kV_rms güçlendirilmiş), +15/−5 V MGJ2D121505SC, R_g = 4.7 Ω, Kelvin source.

### 3.4 Algılama
| Sinyal | Eleman | Ölçek |
|---|---|---|
| V_BUS | 4×499 k + 20 k → AMC1351 | 400 V → 4.0 V giriş |
| V_OUT (L−N) | iki adet 1/100 bölücü → AMC1351 diferansiyel | ±325 V → ±3.25 V |
| V_GRID | iki adet 1/200 bölücü → AMC1351 | ±325 V → ±1.6 V |
| I_OUT | ACS772LCB-100B → AMC1351 | ±100 A |
| I_PRI_A/B | CT 1:100 + 10 Ω | 100 A → 1.0 V |
| V_BAT | 200 k / 10 k | 60 V → 2.86 V |
| I_BAT | harici LEM HTFS 400-P | ±400 A |

## 4. PCB

### 4.1 Katman yapısı (önerilen)
| Katman | Bakır | Kullanım |
|---|---|---|
| F.Cu | 3 oz (105 µm) | Anahtarlama düğümleri (PA/PB_SW, HS1/HS2_SW), sinyal |
| In1.Cu | 2 oz (70 µm) | SELV: **GND** düzlemi · HV: **HVG_GND** düzlemi |
| In2.Cu | 2 oz (70 µm) | SELV: **BAT+** (kontrol bölgesinde **+3V3**) · HV: **HVB_BUS** |
| B.Cu | 3 oz (105 µm) | SELV: **BAT+** (kontrol bölgesinde GND) · HV: bara/köprü kanalları |

- Boyut **420 × 250 mm**, kalınlık 2.0 mm, FR-4 Tg ≥ 170 °C, **CTI ≥ 600 V (PLC 0)**, HV tarafına konformal kaplama.
- 48 V tarafında köprü başına 128 A: dört katman paralel olsa da bakır yetmez → **BAT+/GND/SW yollarına lehimli bakır
  baralar** (ör. 10×2 mm Cu) veya maske açıklığı + kalay takviyesi uygulayın. M8 akü cıvataları bu baraların uçlarıdır.
- TO-247'ler kart kenarlarında dikey dizilir: üst kenar = DC-DC B + doğrultucu B, alt kenar = DC-DC A + SiC inverter +
  doğrultucu A. Her sıra kendi alüminyum soğutucu barına (izolasyon pedi ile, soğutucu PE'ye bağlı) vidalanır.

### 4.2 İzolasyon ve DRC kuralları (`kicad/inverter10k.kicad_dru`)
| Kural | Değer | Gerekçe |
|---|---|---|
| SELV ↔ HV (tüm `HV_*` net sınıfları) | ≥ **6.4 mm** hava aralığı | IEC 62477-1 güçlendirilmiş, OVC II, 400 V |
| Bariyer yarığı | x = 204 mm, 2 mm genişlik, 3 parça | yüzey kaçak yolu ≥ 8 mm (izolatör gövdesi altından geçer) |
| HV ↔ PE | ≥ 3.2 mm | temel yalıtım |
| HV sınıfları arası (dış/iç) | 1.6 / 0.8 mm | IPC-2221 B4 ×2 (kaplamalı) |
| LV güç netleri | 0.3 mm | ≤ 60 V |

Bariyeri yalnızca şunlar geçer: 2× UCC21520, 4× AMC1351 ve (kart dışında) iki HF trafo.
Net adlandırması sınıfları belirler: `HVB_*`, `HVG_*`, `HS1_*`, `HS2_*`, `HTA_*`, `HTB_*`, `ACO_L*`, `ACO_N*`, `GRID_*`, `HAX_*`.

### 4.3 Kart dışı bileşenler (cıvata pedleri ile bağlanır)
2× HF güç trafosu (PQ65/50), 2× DC çıkış şoku (150 µH), 2× AC çıkış şoku (400 µH), 2× primer CT, akü akım sensörü,
akü sigortası (≥ 300 A, DC sınıfı) + ayırıcı, ön şarj direnci + kontaktörü, çıkış ve bypass kontaktörleri (bobinleri karttan
12 V ile sürülür), soğutucular + 2 fan, HMI paneli, WiFi anteni (U.FL).

## 5. Kontrol — STM32G474 pin ataması (özet)

| İşlev | Pinler |
|---|---|
| DC-DC A (HRTIM A/B) | PA8–PA11 → PWM_A1H/L, PWM_A2H/L |
| DC-DC B (HRTIM C/D) | PB12–PB15 → PWM_B1H/L, PWM_B2H/L |
| İnverter (HRTIM E/F) | PC8/PC9 → PWM_E1/E2 (kol 1), PC6/PC7 → PWM_F1/F2 (kol 2) |
| Hata | PA15 HRTIM_FLT, PA12 → INV_DIS (UCC21520 DIS, varsayılan pull-up = kapalı) |
| ADC | PC0 V_BUS, PC1 V_OUT, PC2 V_GRID, PC3 I_OUT, PA0 V_BAT, PA1 I_BAT, PA7/PB1 I_PRI_A/B, PA5/PA6/PC4/PC5 NTC1–4 |
| Haberleşme | PB6/PB7 USART1 ↔ ESP32, PB3/PB4 FDCAN3, PC10/PC11/PC12 USART3 RS485 |
| Diğer | PB0/PA4 fan PWM, PA3/PB10 fan takometre, PB5/PD2/PB11 kontaktörler, PB2/PC14/PC15 LED, PC13 RUN butonu |

ESP32-S3: IO17/IO18 UART, IO4 → STM32 NRST, IO5 → BOOT0 (OTA güncelleme), IO8/IO9 I²C (HMI), IO10–12 butonlar,
IO13 buzzer, IO19/IO20 USB.

## 6. Yazılım mimarisi (öneri)
- **STM32 (gerçek zamanlı):** 20 kHz ISR'de inverter gerilim (dış) + akım (iç) PR/PI döngüsü, SOGI-PLL ile şebeke senkronu
  (bypass geçişi), DC-DC için tepe akım modlu faz kaydırma + bara gerilim döngüsü, yazılım yumuşak başlangıç, koruma
  durum makinesi.
- **ESP32-S3 (akıllı):** WiFi web paneli / MQTT / Modbus-TCP köprüsü, BLE kurulum, BMS CAN çözümleme (SOC, şarj limitleri),
  veri kaydı, STM32 ve kendisi için OTA.

## 7. Dosyalar ve yeniden üretim
Her şey `tools/design.py` içindeki tek netlist + yerleşimden üretilir:

```bash
tools/build.sh
```
→ `kicad/` (proje, 9 sayfalık şema, PCB, DRC kuralları) ve `output/` (Gerber, delik, BOM, dizgi, PDF şema, görseller, DRC raporu).
Şema ↔ PCB netlist tutarlılığı `kicad-cli` netlist çıktısı ile doğrulanmıştır (0 fark).

## 8. Doğrulama durumu (rev 0.1)
- ✅ İzolasyon ve clearance DRC: **0 ihlal** (özel kurallar dâhil)
- ✅ Şema ↔ PCB netlistleri birebir aynı
- ⚠️ Kalan DRC maddeleri kozmetik: serigrafi çakışmaları, kütüphane footprint uyarıları, ESP32 modülünün 0.2 mm termal delikleri
- 🟡 **Sinyal yönlendirmesi ≈ %83:** Freerouting 2.5 ile yönlendirildi; izolasyon kurallarını ihlal eden izler
  otomatik söküldü (`tools/import_ses.py`). 120 bağlantı elle çizilmeyi bekliyor

## 9. Üretimden önce yapılması gerekenler
1. **Kalan 120 bağlantının yönlendirmesi** (KiCad'de elle); kapı döngüleri < 20 mm, CT/ADC izleri GND düzlemi üzerinde.
2. **Pin dizilimlerini datasheet'lerden doğrulayın** (bellekten girildi): STM32G474RET6 (CubeMX ile), AMC1351 (pin 6),
   LNK306DG, ACS772LCB, UCC27211DDA, UCC21520DW, LM5164DDA, TPS62130RGT, TCAN1042V, THVD1450, BAT54S, RJ45 BMS pinleri.
3. AMC1351 ortak mod giriş aralığını V_OUT/V_GRID bölücüleriyle kontrol edin; gerekirse bölücü oranını 1/200'e çekin.
4. Isıl tasarım: soğutucu R_th ≤ 0.1 K/W (DC-DC sırası başına), zorlamalı hava; SiC için 15 mΩ seçeneğini değerlendirin.
5. Manyetiklerin tasarımı ve ölçümü (kaçak endüktans → ZVS aralığı), primer RC snubber değerlerinin ayarı.
6. Ön şarj sırası: K_PRE kapat → bara %90 → ana akü kontaktörü; çıkış kontaktörü yalnızca V_OUT senkronken.
7. Güvenlik testleri: yüksek gerilim dayanım (SELV↔HV 4.2 kV DC 60 s), kaçak akım, kısa devre, IEC 62109-1/-2 / EN 62477-1.
