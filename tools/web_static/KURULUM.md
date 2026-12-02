# WordPress'e yükleme (TR + EN)

Bu klasör, projeyi WordPress sitende iki ayrı yazı olarak yayınlamak için gereken her şeyi içerir.

| Dosya | Ne işe yarar |
|---|---|
| `yazi-tr.html`, `yazi-en.html` | Gutenberg blokları. Kod düzenleyiciye yapıştırılır |
| `baslik-tr.txt`, `baslik-en.txt` | 1. satır: yazı başlığı, 2. satır: kalıcı bağlantı (slug) |
| `media/` | Görseller ve indirilebilir dosyalar (≈ 8 MB) |
| `onizleme-tr.html`, `onizleme-en.html` | Yüklemeden önce tarayıcıda bakmak için yerel önizleme |
| `medya_yolu_degistir.sh` | Medyayı farklı bir adrese yüklersen yazılardaki yolları günceller |

## 1. Medyayı yükle
**Önerilen (FTP / cPanel Dosya Yöneticisi):** `media/` klasörünün **içeriğini**
`wp-content/uploads/inverter10k/` klasörüne kopyala. Yazılar bu yolu kullanıyor, başka bir şey yapmana gerek yok.

**Medya Kütüphanesi ile yüklersen:** WordPress dosyaları `wp-content/uploads/YYYY/AA/` altına koyar. O zaman
yapıştırmadan önce yolları güncelle:

```bash
./medya_yolu_degistir.sh "https://siteniz.com/wp-content/uploads/2026/12/"
```

> Not: Bazı kurulumlar `.zip` / `.csv` yüklemesini engeller; bu durumda FTP yolunu kullan.
> WordPress bir alt klasördeyse (ör. `siteniz.com/blog/`) de betiği tam adresle çalıştır.

## 2. Türkçe yazıyı oluştur
1. **Yazılar → Yeni ekle**. Başlığa `baslik-tr.txt` dosyasının 1. satırını yaz.
2. Sağ üstteki **⋮ → Kod düzenleyici** (kısayol: `Ctrl+Shift+Alt+M`).
3. `yazi-tr.html` dosyasının tamamını yapıştır, sonra **Kod düzenleyiciden çık**.
4. Yazı ayarlarında **Bağlantı / Kalıcı bağlantı** alanına 2. satırdaki slug'ı yaz:
   `10-kw-saf-sinus-akilli-inverter`.
5. **Öne çıkan görsel:** `pcb-ust-katman.jpg` veya `blok-semasi-tr.png`.
6. Kategori/etiket ekle (ör. Elektronik, Güç Elektroniği, KiCad) ve **Yayımla**.

## 3. İngilizce yazıyı oluştur
Aynı adımlar; `yazi-en.html` ve slug `10-kw-pure-sine-smart-inverter`.

## 4. Diller arası bağlantı
- Yazıların en üstünde karşı dile giden bir bağlantı var (`/10-kw-pure-sine-smart-inverter/` gibi). Bu,
  **Ayarlar → Kalıcı bağlantılar → "Yazı adı"** seçiliyse çalışır.
- **Polylang / WPML** kullanıyorsan: TR yazısının dilini Türkçe, EN yazısınınkini İngilizce yap ve iki yazıyı
  birbirinin çevirisi olarak bağla. Dil değiştirici menü bunu otomatik gösterir; o zaman en üstteki bağlantı
  paragrafını silebilirsin (veya EN yazı `/en/...` altına düşerse bağlantıyı güncelle).

## 5. Sorun giderme
- **"Bu blok beklenmeyen içerik içeriyor"** uyarısı çıkarsa: bloğa tıkla → **Blok kurtarmayı dene**.
  (WordPress sürümüne göre birkaç blokta olabilir; içerik kaybolmaz.)
- **"Ayrıntılar" (details) bloğu** WordPress 6.3+ ister. Daha eskiyse bu iki bölüm düz metin olarak görünür.
- Görseller görünmüyorsa medya yolunu kontrol et (adım 1).

## Yayın öncesi kontrol listesi
- [ ] GitHub deposunun herkese açık olduğunu kontrol et (yazıda bağlantı var): github.com/msyrt-sys/inverter-10kw
- [ ] Maliyet rakamları Kasım 2026 kuruyla hesaplandı (1 USD = 50,24 TL); geç yayınlarsan güncelle.
- [ ] Güvenlik uyarısını kaldırma: 400 V DC / 230 V AC öldürücüdür.

## Paketi yeniden üretmek
Tasarım değişirse proje kökünde:
```bash
tools/build.sh && python3 tools/gen_web.py
```
