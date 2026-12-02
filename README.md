# 10 kW Saf Sinüs Akıllı İnverter — Açık Donanım

[![Donanım: CERN-OHL-S-2.0](https://img.shields.io/badge/donan%C4%B1m-CERN--OHL--S--2.0-blue)](LICENSES/CERN-OHL-S-2.0.txt)
[![Yazılım: MIT](https://img.shields.io/badge/yaz%C4%B1l%C4%B1m-MIT-green)](LICENSES/MIT.txt)
[![Doküman: CC BY-SA 4.0](https://img.shields.io/badge/dok%C3%BCman-CC%20BY--SA%204.0-lightgrey)](LICENSES/CC-BY-SA-4.0.txt)
![Durum: rev 0.1 taslak](https://img.shields.io/badge/durum-rev%200.1%20taslak-orange)

48 V akü → 2×5 kW izoleli PSFB DC-DC → 400 V bara → SiC tam köprü → 230 VAC 50 Hz.
STM32G474 kontrol, ESP32-S3 WiFi/BLE (OTA), CAN (BMS), RS485 (Modbus). KiCad 7/8 ile açılır.

![Blok şeması](web/wordpress/media/blok-semasi-tr.png)

> ⚠️ **Uyarı:** 400 VDC ve 230 VAC öldürücüdür; 48 V tarafı yüzlerce amperlik kısa devre akımı verebilir.
> Bu bir **mühendislik taslağıdır (rev 0.1)**, üretime hazır değildir. Yüksek gerilim deneyiminiz yoksa üretmeyin.
> Tasarım **hiçbir garanti olmaksızın** sunulur (bkz. lisanslar).

![PCB üst katman](output/pcb_top.png)

## İçerik

| Klasör | İçerik |
|---|---|
| `kicad/` | KiCad projesi (`inverter10k.kicad_pro`), 9 sayfalık hiyerarşik şema, 4 katmanlı PCB, izolasyon DRC kuralları, özel footprint'ler |
| `output/` | Gerber + delik, `BOM.csv`, `dizgi_pos.csv`, `sema.pdf`, katman görselleri, `drc_report.txt` |
| `docs/TASARIM.md` | Hesaplar, katman yapısı, izolasyon kuralları, pin ataması, **üretim öncesi yapılacaklar** |
| `docs/MALIYET.md` | Türkiye fiyatlarıyla maliyet analizi (satır dökümü: `output/MALIYET.csv`) |
| `web/wordpress/` | Web sitesi paketi: TR + EN WordPress yazıları ve görseller (`KURULUM.md`) |
| `tools/` | `design.py` (tek kaynak netlist + yerleşim) ve üreticiler |
| `LICENSES/` | Lisans metinleri |

## Durum (rev 0.1)
- ✅ İzolasyon ve aralık DRC'si: 0 ihlal (özel kurallar: SELV ↔ HV ≥ 6,4 mm)
- ✅ Şema ↔ PCB netlistleri birebir aynı
- 🟡 Sinyallerin ≈ %83'ü Freerouting ile yönlendirildi; 120 bağlantı elle çizilecek
- 🟡 Entegre pin dizilimleri bellekten girildi, datasheet'lerle doğrulanmalı
- ❌ Manyetik tasarım, ısıl test, yazılım ve güvenlik testleri yapılmadı

Ayrıntılar: [`docs/TASARIM.md`](docs/TASARIM.md) §8–9.

## Yeniden üretme

Gereksinimler: KiCad 7.0+ (Python `pcbnew` modülüyle), `rsvg-convert`, `pdftoppm`, Python 3 + Pillow.

```bash
tools/build.sh                # mevcut kartı koruyarak tüm çıktıları yeniler
tools/build.sh --regen-pcb    # kartı design.py'den SIFIRDAN üretir (çizilmiş izler silinir!)
python3 tools/gen_web.py      # WordPress paketini üretir
```

Otomatik yönlendirme için [Freerouting](https://github.com/freerouting/freerouting) 2.5 (Java 25) kullanıldı;
`tools/import_ses.py` sonucu karta aktarır ve izolasyon kurallarını ihlal eden izleri söker.

## Katkı
Hata bildirimi ve düzeltmeler için issue / pull request açabilirsiniz. Özellikle değerli katkılar:
pin dizilimi doğrulaması, kalan bağlantıların yönlendirilmesi, HF trafo tasarımı ve kontrol yazılımı.

## Lisans

| Ne | Lisans |
|---|---|
| Donanım tasarımı (`kicad/`, `output/`, `tools/design.py` içindeki devre tanımı) | [CERN-OHL-S-2.0](LICENSES/CERN-OHL-S-2.0.txt) |
| Yazılım ve betikler (`tools/*.py`, `tools/*.sh`) | [MIT](LICENSES/MIT.txt) |
| Dokümanlar ve görseller (`docs/`, `web/`, `README.md`) | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) |

CERN-OHL-S güçlü karşılıklılık içerir: Bu tasarımı değiştirip dağıtan veya ürün olarak satan herkes, değiştirilmiş
kaynak dosyalarını da aynı lisansla paylaşmak zorundadır.

`tools/design.py` hem devreyi tanımlayan hem de çalıştırılabilir bir dosyadır. İçindeki devre tanımı (bileşenler,
netler, yerleşim) CERN-OHL-S-2.0, Python kodu MIT kapsamındadır.

---

## English summary

Open-hardware **10 kW pure sine wave smart inverter**: 48 V battery → two isolated 5 kW phase-shifted full-bridge
DC-DC stages → 400 V DC bus → SiC full bridge → 230 V AC / 50 Hz. Control by STM32G474 (HRTIM), WiFi/BLE and OTA by
ESP32-S3, CAN for BMS, RS485 Modbus. 420 × 250 mm, 4-layer KiCad design with custom isolation DRC rules
(≥ 6.4 mm SELV ↔ HV).

**Status:** rev 0.1 engineering draft, **not production-ready**: ~83 % auto-routed, 120 connections left,
pinouts must be verified against datasheets. Lethal voltages — build only if you are qualified.
Documentation is mainly in Turkish; an English write-up is in `web/wordpress/yazi-en.html`.

**License:** hardware CERN-OHL-S-2.0 · software MIT · documentation CC BY-SA 4.0.
