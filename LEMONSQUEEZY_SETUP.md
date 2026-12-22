# LemonSqueezy: canlıya geçiş adımları

Bu adımları patron yapar. Hiçbir gizli anahtar gerekmez ve depoya yazılmaz.
**Hepsi bitmeden `PAYMENT_MODE = "live"` yapılmaz.**

## 1. Mağaza onayı
LemonSqueezy panelinde mağaza "In review" değil, etkin görünmeli.

## 2. İki üründe de lisans anahtarını aç
Ürünü düzenle, **License keys** bölümünü aç:

| Ürün | Fiyat | Activation limit |
|---|---|---|
| Full Report | 9 $ | **1** |
| 3-Report Bundle | 19 $ | **3** |

Activation limit, müşterinin kaç rapor açabileceğidir. "Unlimited" bırakılırsa tek
ödemeyle sınırsız rapor açılır.

## 3. Dönüş linkini değiştir
İki üründe de hem **Confirmation modal** hem **Email receipt** bölümündeki buton linki:

```
https://prop-firm-honest-advisor-i3qugmvz9vnb7jw2im4vny.streamlit.app/?license_key=[license_key]
```

Eski `?paid=1` linki silinmeli, artık bir şey açmıyor.

## 4. Üç numarayı Streamlit'e yaz
Streamlit Cloud, uygulama, **Settings, Secrets**:

```
LEMONSQUEEZY_STORE_ID = "..."
LEMONSQUEEZY_VARIANT_FULL = "..."
LEMONSQUEEZY_VARIANT_BUNDLE = "..."
PAYMENT_MODE = "live"
```

Numaralar eksikse uygulama satış yapmaz: müşteri ödeyip raporu açamamasın diye.

## 5. Kendi üstünde dene
LemonSqueezy test modunda, test kartıyla bir satın alma yap:
1. Dönüş linki uygulamayı açıyor mu?
2. CSV yükleyince "Open my full report" ile rapor açılıyor mu?
3. Aynı anahtarla ikinci, farklı bir dosya kilitli kalıyor mu?
4. Paketle üç rapor açılıp dördüncü kilitli kalıyor mu?

## Bilmen gerekenler
- Müşteri raporu tekrar görmek isterse, raporu açtığı sayfanın linkini saklamalı ve
  aynı dosyayı yüklemeli. Linki kaybederse panelden o anahtarın limitini bir artır.
- İade yaptığın siparişin lisans anahtarını panelden kapat.
- Ürün listesinde şu sözleri kullanma: investment advice, trading signals,
  guaranteed pass, financial consulting.
