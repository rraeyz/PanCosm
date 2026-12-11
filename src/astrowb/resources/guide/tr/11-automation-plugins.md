# Otomasyon ve eklentiler
**Otomasyon** adımları kendi iş akışınızda zincirler — "klasördeki kareleri kalibre et → ışık eğrisini ölç → minimum zamanını bul → O-C" — ve tek seferde çalıştırır. **Eklentiler** kendi adımlarınızı ekler. Otomasyon penceresi Başlangıç sayfasındaki bloğundan ya da Pencere menüsünden açılır; kendi menüleri vardır: **Dosya → Yeni otomasyon** ve **Otomasyonu farklı kaydet…**, **Adımlar** (ekle, kaldır, yukarı ya da aşağı taşı) ve **Çalıştır** (otomasyonu çalıştır, çekim sırasını Gözlem penceresine gönder, sekanstan sonra işle).

![Otomasyon penceresi](images/tr/window-automation.jpg)

## Hazır şablonlar {#automation-plugins-ready-templates}
**Otomasyon** penceresi hazır şablonları ("şablon" diye işaretli) ve kendi otomasyonlarınızı listeler:

- **Örten çift gecesi** — akşam karanlığından şafağa bir sekans, sonra kalibrasyon, karşılaştırma yıldızları, ışık eğrisi, minimum zamanı (Kwee–van Woerden) ve O-C.
- **Ötegezegen geçişi** — aynısı, geçiş ortası için yamuk fitiyle.
- **Gece sonu kalibrasyonu ve yığma** — şafakta dark ve bias, sonra master'lar, kalibrasyon ve yığılmış bir görüntü.
- **Tayf gecesi → RV → yörünge** — her uzun yarık karesi arkla indirgenir, bir şablona göre dikine hızlar ölçülür ve tek çizgili yörünge fit edilir.
- **Değişen yıldız: ışık eğrisi → periyot** — ışık eğrisi ve Lomb–Scargle periyot araması.

Açıklamasını ve adımlarını görmek için birini seçin.

## Bir otomasyonu çalıştırmak {#automation-plugins-running-automation}
1. Sağdaki **Girdiler**'i doldurun (klasör ve dosyaların **…** düğmesi vardır). Yalnızca hiçbir adımın üretemediği şeyler sorulur: ör. ham kare klasörü ve hedefin konumu.
2. **Çalıştır**'a basın. Her adım Görevler panelinde normal bir görev olarak çalışır ve projeye kaydedilir; bir sonraki, öncekinin bitmesiyle başlar. Düğmenin altındaki satır hangi adımın çalıştığını söyler.
3. Bitince son adımın sonuçları (ör. minimum zamanı ve O-C) altta gösterilir. Bir adım başarısız olursa otomasyon orada durur ve hata gösterilir.

## Gözlem kısmı {#automation-plugins-observing-part}
Gözlem sekansı olan şablonlarda **Gözlem penceresine** vardır: hedefi, başlangıç ve bitişi (ör. dusk ve dawn) ve poz satırlarını doldurur. Koordinatları ekleyin, poz sürelerini kontrol edin ve oradan başlatın. Göndermeden önce **Sekanstan sonra işle**'ı işaretlerseniz, sekans bitince (hava yüzünden erken dursa da, kare çekildiyse) otomasyon sekansın klasöründe kendiliğinden çalışır. Gözlemevi uzaktaysa kareler önce bu bilgisayara kopyalanır, sonra işlenir.

## Kendi otomasyonunuzu kurmak {#automation-plugins-building-your-own}
1. **Yeni** boş bir otomasyon başlatır (ya da bir şablondan başlayıp değiştirin).
2. **Adımlar, sırayla**'nın altındaki listeden bir adım seçip **Adım ekle**'ye basın. **Kaldır**, **Yukarı** ve **Aşağı** sırayı değiştirir.
3. Bir adımı seçince **ayarları** görünür:
   - **←** ile başlayan satırlar girdileridir. Bir girdi varsayılan olarak önceki bir adımın ürettiği (ya da Girdiler'e yazılan) aynı adlı veriyi alır. Bağlamak için başka bir ad yazın, ör. yığma adımının `images` ← `calibrated`;
   - `ad.alan` bir sonucun tek bir alanını ya da her satırın o alanını alır: ör. yörüngenin `time` ← `rvs.bjd`;
   - süslü parantezli metin dosya adı kurar, ör. `{output_dir}/{item}_1d.fits`;
   - diğer satırlar adımın parametreleridir; sayı, `true`/`false`, `null`, `[1, 2]` gibi liste ya da metin yazın.
4. **Farklı kaydet…** onu bir adla ayar klasörünüzde (`automations`) saklar; listede bir dahaki sefere görünür.

Adımlar kartlardan bir zincir olarak görünür; her kartta adımın başlığı ve ayarlarının tek satırlık özeti vardır. Bir adım, adım kitaplığından zincire, bırakıldığı yere sürüklenerek de eklenebilir. Seçili adım için **Hata olursa:** *dur* (başarısız bir adım çalıştırmayı bitirir), *atla* (adım dışarıda kalır; onun sonuçlarına gereken sonraki adımlar başarısız olur) ya da *devam et* (çalıştırma sonraki adımla, ya da yinelenen bir adımın sonraki öğesiyle sürer) seçer. **Buradan çalıştır** için bir karta sağ tıklayın. Bir çalıştırmadan önce **Çalıştırma planı** her adımın girdilerini ve her birinin nereden geldiğini (önceki bir adımın çıktısı, form, otomasyonun kendi değeri) ve neyin eksik olduğunu listeler; soruyu atlamak için **Bir daha sorma**'yı işaretleyin. **Durdur** bir çalıştırmayı bitirir. **Zamanla…** otomasyonu seçtiğiniz yerel saatte çalıştırır (bugün, geçtiyse yarın); **Şablon olarak kaydet** onu listede şablon olarak tutar.

Otomasyonlar düz JSON dosyalarıdır; paylaşılabilir: dosyayı başka bir kullanıcının `automations` klasörüne kopyalayın.

## Betik ve komut satırı {#automation-plugins-scripting}
Programın her adımı pencere açılmadan da çalışır: her gece aynı biçimde işlenen gözlemler ya da daha büyük bir
çalışma için.

**Komut satırı.** `astrowb-cli steps` bütün adımları listeler, `astrowb-cli help photometry.light_curve` bir adımın
girdilerini, ayarlarını ve çıktılarını gösterir. Fotometri penceresinde **Dosya → Dışa aktar → Komut satırı için
tarif (.json)…** son ölçümü kaydeder; bu tarif pencere olmadan yeniden çalışır, başka bir gecenin karelerinde de
(ilk kare plaka çözümlüyse yıldızlar gökteki konumlarıyla bulunur) ve ışık eğrisi dosyasını yazar:

```
astrowb-cli recipe gece.json --set images='["g2/f001.fits", "g2/f002.fits"]' output=g2.lc.ecsv
```

**Python.** Her adım `astrowb.api` içinde bir fonksiyondur, yardımı `help()` ile görülür; sonuçlar tablo olarak
okunabilir:

```python
from astrowb import api

lc = api.photometry.light_curve(images=kareler, target_xy=[512, 300], comps_xy=[[400, 280]])["light_curve"]
out = api.timeseries.period(time=lc["time"], flux=lc["rel_flux"], p_min=0.1, p_max=2.0)
print(out["best"])
periyodogram = out.to_table()  # periyotlar ve güç, bir astropy Table olarak
```

## Eklentiler {#automation-plugins-plugins}
**Nedir:** eklenti, uygulamaya kendinizin eklediği küçük bir araçtır — uygulamada olmayan bir hesap ya da yalnızca grubunuzun ihtiyaç duyduğu bir iş için. Tek bir Python dosyasıdır. Eklentiler klasörüne konunca **Eklentiler** menüsünde görünür, girdileri için küçük bir form açar, yerleşik her adım gibi çalışır (arka planda, ilerleme ve İptal ile, projeye kaydedilerek) ve bir otomasyonun adımı olarak da kullanılabilir.

**Denemek için programlama bilmeniz gerekmez.** **Eklentiler → Örnek eklentileri kur** hazır üç eklenti ekler:
- **plugin.exposure_time** — istenen sinyal/gürültü için kaç saniye poz verileceği; yıldızın kadiri, sisteminizin sıfır noktası, gökyüzü, okuma gürültüsü ve açıklıktan (CCD denklemi). Yalnızca sayılar, dosya gerekmez.
- **plugin.sky_level** — bir FITS görüntüsünde gökyüzü düzeyi ve gürültüsü (geceleri karşılaştırmak ya da flatları denetlemek için).
- **plugin.light_curve_summary** — bir ışık eğrisi CSV dosyasının nokta sayısı, zaman aralığı, milikadir olarak saçılması ve en derin noktası.

**Eklentiler** menüsünden birini seçin, formu doldurun, Tamam'a basın; sonuç hazır olunca bir pencerede açılır. Hatası olan bir eklenti nedeniyle birlikte "Yüklenemedi" diye listelenir; uygulamayı asla durdurmaz. Eklentiler, kurduğunuz her program gibi sizin yetkilerinizle çalışır: yalnızca güvendiğiniz dosyaları kullanın.

## Kendi eklentinizi yazmak {#automation-plugins-writing-your-own-plugin}
**Eklentiler → Eklenti klasörünü aç** ile klasörü açın, örneklerden birini kopyalayın, adını değiştirip düzenleyin. Gökyüzü örneğinin tamamı şudur:

```python
from astrowb.engine.steps import step


@step("plugin.sky_level", inputs=("image",), outputs=("sky",), sigma=3.0)
def sky_level(inputs, params, ctx):
    """Median sky level and noise of a FITS image (stars clipped)."""
    from astropy.io import fits
    from astropy.stats import sigma_clipped_stats

    data = fits.getdata(inputs["image"])
    _, median, std = sigma_clipped_stats(data, sigma=params["sigma"])
    return {"sky": {"median": float(median), "noise": float(std)}}
```

- `@step`'ten sonra tırnak içindeki yazı aracın adıdır; `plugin.` ile başlamalıdır.
- `inputs` formun sorduklarıdır (dosya yolları ya da sayılar); onlardan sonraki sözcükler (`sigma=3.0`) varsayılan değerleriyle ayarlardır.
- İşlev bunları `inputs["image"]` ve `params["sigma"]` olarak alır ve sonuçları bir sözlük olarak döndürür (sayılar, yazılar, listeler).
- Uzun işlerde arada `ctx.progress(0.5, "mesaj")`, döngülerin içinde `ctx.check()` çağırın ki İptal çalışsın.
- numpy, scipy, astropy, photutils ve matplotlib her zaman vardır. Dosyayı kaydedin; Eklentiler menüsü bir sonraki açılışında onu bulur.
