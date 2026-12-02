# Maliyet Analizi — 10 kW Saf Sinüs Akıllı İnverter (rev 0.1, 1 prototip)

**Tarih:** 14 Kasım 2026 · **Kur:** 1 USD = 50,24 TL, 1 EUR = 56,12 TL (11.11.2026 serbest piyasa)
Satır satır döküm: [`output/MALIYET.csv`](../output/MALIYET.csv) (`python3 tools/gen_cost.py` ile yeniden üretilir).

## 1. Özet

| Kalem | TL | Not |
|---|---:|---|
| **A. Kart üstü elektronik parçalar** (vergiler dahil) | **≈ 39.100** | 140 kalem, 459 parça, %10 pasif yedeği dahil |
| B. PCB üretimi (4 katman, 420×250 mm, 2–3 oz, 5 adet min.) | ≈ 18.000 – 30.000 | teklif alınmalı (tahmin) |
| C. Kart dışı güç parçaları ve mekanik | ≈ 30.000 – 45.000 | manyetikler, soğutucu, kontaktör, bara, kutu (tahmin) |
| **İlk prototip toplamı** | **≈ 90.000 – 115.000** | işçilik, test ekipmanı ve akü hariç |

> **Karşılaştırma:** Türkiye'de hazır 10 kW 48 V akıllı inverterler **≈ 35.000 TL** (kullanıcı bildirimi) ile
> **≈ 47.700 TL** (Ortec 10.2 kW MPPT, idefix) arasında satılıyor.
> Tek prototip, hazır ürünün yaklaşık 2 katına mal oluyor. Bu proje ancak öğrenme/Ar-Ge veya seri üretim hedefiyle
> mantıklı. 100+ adet üretimde parça maliyeti tahminen %40–60 düşer (LCSC/fabrika fiyatları, PCB panel fiyatı).

## 2. A — Kart üstü parçalar (BOM)

| Alt kalem | TL |
|---|---:|
| Distribütörden ithal parçalar (15 kalem, fiyatı araştırılmış) | 20.474 |
| Distribütörden ithal parçalar (103 kalem pasif/konnektör, tipik fiyat tahmini) | 3.372 |
| Türkiye perakende (IRFP4468, Görsü Elektronik) | 4.952 |
| Gümrük vergisi (~%2 ortalama, GTİP'e göre değişir) | 477 |
| KDV %20 (ithal + yerli) | 5.855 |
| Gümrük müşaviri + vekalet + antrepo (tahmin) | 4.000 |
| **Toplam** | **≈ 39.130** |

### En pahalı 15 kalem (vergisiz)

| Adet | Parça | Birim TL | Toplam TL | Kaynak |
|---:|---|---:|---:|---|
| 8 | 560 µF / 450 V snap-in (Rubycon 450VXT) | 822 | 6.577 | DigiKey €14,65 |
| 16 | IRFP4468PBF 100 V MOSFET | 309 | 4.952 | Görsü Elektronik (TL) |
| 8 | C6D20065D SiC Schottky | 422 | 3.372 | Mouser $8,39 |
| 4 | C3M0025065K SiC MOSFET | 756 | 3.022 | DigiKey $15,04 |
| 4 | MGJ2D121505SC izoleli DC-DC | 438 | 1.750 | Mouser $8,71 |
| 16 | 1000 µF / 63 V low-ESR | 86 | 1.375 | Nichicon UHW ~$1,71 |
| 4 | AMC1351DWV izoleli yükselteç | 254 | 1.015 | DigiKey $5,05 |
| 1 | ACS772LCB-100B akım sensörü | 758 | 758 | DigiKey $15,09 |
| 8 | 4,7 µF / 100 V film | 75 | 603 | tahmin |
| 2 | UCC21520DW izoleli sürücü | 230 | 460 | DigiKey $4,58 |
| 3 | 2,2 µF / 630 V MKP | 142 | 426 | Bürklin €2,53 |
| 1 | STM32G474RET6 | 418 | 418 | ABD distribütörleri $8,32 |
| 4 | UCC27211DDA | 90 | 362 | Avnet $1,03–2,38 |
| 1 | ESP32-S3-WROOM-1U-N8R8 | 362 | 362 | ReelPart $7,20 |
| 2 | LM5164DDA | 126 | 251 | $1,61–3,78 |

Kartın **%60'ı yalnızca 5 güç kalemi**: bara kondansatörleri, MOSFET'ler, SiC diyot/MOSFET'ler.

## 3. B — PCB üretimi (tahmin)
- 420×250 mm = 0,105 m²; 4 katman; 3 oz dış katmanda JLCPCB 4 katmanda yalnızca 2 oz dış/2 oz iç sunuyor →
  **2 oz ile JLCPCB** ya da **3 oz için PCBWay/PCBCart** (heavy copper, 1 oz'a göre 1,3–3,2× fiyat).
- 5 adet için kabaca $350–600 + kargo + ithalat vergileri → **≈ 18.000 – 30.000 TL**. Kesin fiyat için Gerber'ler
  (`output/gerber/`) ile online teklif alın. Türkiye'deki ağır bakır üreticilerinden de teklif istemeye değer
  (ithalat/müşavir masrafı yok).

## 4. C — Kart dışı parçalar (tahmin, aralık)

| Kalem | TL |
|---|---:|
| 2× HF trafo (PQ65/50 N97 nüve €24,91/adet ×2, makara, Litz/folyo) | 9.000 – 12.000 |
| 2× AC çıkış şoku 400 µH / 60 A (Kool Mµ toroid yığını) + 2× DC şok 150 µH | 8.000 – 14.000 |
| Soğutucu barlar (3 sıra) + 2 fan + izolasyon pedleri | 5.000 – 8.000 |
| Akü DC kontaktörü/ayırıcı + 300 A DC sigorta + ön şarj | 4.000 – 8.000 |
| AC çıkış + bypass kontaktörleri (2P 63 A) | 2.500 – 4.000 |
| Bakır baralar, pabuçlar, 35–70 mm² kablo, cıvatalar | 2.500 – 4.000 |
| LEM HTFS 400-P akü akım sensörü, 2× CT, NTC'ler, HMI LCD, U.FL anten | 1.500 – 2.500 |
| Kutu | 2.000 – 4.000 |

## 5. Maliyeti düşürme önerileri
1. **Toplu sipariş:** Tüm ithal kalemleri tek siparişte toplayın; müşavir masrafı (≈ 4.000 TL) sabit olduğu için
   2–3 kart için birden almak birim maliyeti belirgin düşürür.
2. **LCSC/JLCPCB montaj:** SMD pasiflerin ve TI entegrelerinin LCSC fiyatları 2–4× daha ucuz
   (ör. UCC21520 ≈ $1, LM5164 ≈ $0,6, MGJ2 muadili ≈ $1,4). Muadiller için veri sayfası doğrulaması şart.
3. **Bara kondansatörleri:** 105 °C 3000 saatlik muadiller (Lelon, Aishi, Jianghai) %40–50 daha ucuz;
   ömür hesabını sıcaklığa göre yapın.
4. **DC-DC MOSFET'leri:** Türkiye stoğunda bulunan IRFP4310Z (≈ 132 TL) daha ucuz ama 4,5 mΩ → kayıp ~%70 artar;
   önermiyorum. Fiyat/performans için TOLL kılıf + IMS kart düşünülebilir (rev 0.2).
5. **SiC tarafı:** 25 mΩ yerine 15 mΩ (C3M0015065K) ısıl olarak önerilmişti; bu kalemi ≈ +2.500 TL artırır,
   ama daha küçük soğutucu ile kısmen geri kazanılır.

## 6. Varsayımlar ve sınırlar
- Fiyatlar 1–10 adet birim fiyatıdır, stok/kur değişimine açıktır. "Tahmin" etiketli 103 kalem küçük
  pasif/konnektördür (toplamın ≈ %9'u).
- Şubat 2026'dan beri Türkiye'de posta/hızlı kargoda basitleştirilmiş gümrük beyanı kaldırıldı; distribütör
  siparişleri müşavir üzerinden çekilir. Gümrük vergisi oranı GTİP'e göre değişir (yarı iletkenlerde genellikle %0,
  kondansatör/DC-DC'de ~%2–3); müşavirle teyit edin. Firma adına alımda KDV indirilebilir.
- Özdisan gibi Türk yetkili distribütörler çoğu parça için "fiyat sorunuz" gösteriyor; bu kanaldan alım müşavir
  masrafını ortadan kaldırır, birim fiyat genelde %10–30 daha yüksektir.
- İşçilik, montaj, test ekipmanı (izole prob, yük bankası, izolasyon test cihazı) ve akü dahil değildir.

## Kaynaklar
- Kur: [BloombergHT 11.11.2026](https://www.bloomberght.com/dolar-ve-euro-kuru-bugun-ne-kadar-oldu-11-kasim-2026-doviz-fiyatlari-pkh2-3794153)
- IRFP4468: [Görsü Elektronik](https://gorsuelektronik.com/en/product/irfp4468pbf-to-247-100v-290a-520w-2-6m-n-channel-mosfet) ·
  direnc.net IRFP serisi: [direnc.net](https://www.direnc.net/irfp-serisi-mosfet)
- C3M0025065K: [DigiKey](https://www.digikey.com/en/products/detail/wolfspeed-inc/C3M0025065K/13670509) ·
  C6D20065D: [element14](https://sg.element14.com/wolfspeed/c6d20065d/sic-schottky-diode-650v-20a-to/dp/4258104)
- UCC21520: [DigiKey](https://www.digikey.my/en/products/detail/texas-instruments/UCC21520DWR/6148231) ·
  AMC1351: [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/AMC1351DWVR/15853909) ·
  MGJ2D121505SC: [Future](https://www.futureelectronics.com/p/electromechanical--power-supplies--dc-dc/mgj2d121505sc-murata-power-solutions-8141339)
- ACS772: [DigiKey](https://www.digikey.sg/en/products/detail/allegro-microsystems/ACS772LCB-100B-PFF-T/25889078) ·
  LNK306: [Octopart](https://octopart.com/part/power-integrations/LNK306DG-TL) ·
  UCC27211/LM5164: [findchips](https://findchips.com/search/ucc27211dda?f=dsa), [LCSC](https://www.lcsc.com/product-detail/image/LM5164DDAR_C477928.html)
- STM32G474RET6: [DigiKey](https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G474RET6/10326780),
  [Özdisan](https://www.ozdisan.com/en/p/microcontrollers-218/stm-stm32g474ret6-638144) ·
  ESP32-S3-WROOM-1U: [ReelPart](https://www.reelpart.com/?p=381754)
- 560 µF/450 V: [DigiKey](https://www.digikey.de/en/products/detail/rubycon/450VXT560MEFCSN35X35/19250556) ·
  1000 µF/63 V: [ichome](https://ichome.com/product-detail/nichicon/uhw1j102mhd), [direnc.net](https://www.direnc.net/1000uf-63v-kondansator-26x16-en)
- Film: [Bürklin B32674](https://www.buerklin.com/en/p/epcos/film-capacitors/b32674d6225k000/37D1016/),
  [RS KEMET R46](https://uk.rs-online.com/web/p/film-capacitors/8752291P)
- PQ65 nüve: [DigiKey](https://www.digikey.nl/en/products/detail/tdk/B65982Q0100K097/14307042) ·
  Kool Mµ: [DigiKey](https://www.digikey.co.uk/en/products/detail/magnetics-a-division-of-spang-co/0079439A7/18626692)
- PCB: [JLCPCB kabiliyetler](https://jlcpcb.com/capabilities/pcb-capabilities),
  [ağır bakır fiyat rehberi](https://www.bestpcbs.com/blog/2026/11/4-layer-heavy-copper-pcb-cost-guide/?format=md)
- Gümrük 2026: [Daily Sabah](https://www.dailysabah.com/business/economy/turkiye-scraps-duty-free-limit-for-overseas-shopping),
  [Mouser TR](https://www.mouser.com.tr/c)
- Hazır ürün: [Ortec 10.2 kW (idefix)](https://www.idefix.com/or-tec-ortec-102kw-mppt-akilli-inverter-48v-p-20918051)
