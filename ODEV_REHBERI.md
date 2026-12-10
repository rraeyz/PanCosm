# Ödev rehberi: ham FITS'ten ışık eğrisine ve fite

Bu rehber aynı ödevi iki yoldan anlatır:

- **Yol A:** Python ve Astropy ile, her adımı kendin yazarak.
- **Yol B:** Bizim programla, pencerelerden tıklayarak.

İkisini birlikte yapıp sonuçları karşılaştırman ödeve iyi bir "doğrulama" bölümü olur.

---

## 0. Önce: veri ve hazırlık

### 0.1 Hangi dosyalar lazım

Bir gecenin ham verisi dört türden oluşur:

| Tür | Ne işe yarar | Kaç tane |
|---|---|---|
| **Light** (bilim kareleri) | Hedef yıldızın görüntüleri | Olabildiğince çok (tutulma ya da geçiş boyunca) |
| **Bias** | Okuma sırasında eklenen sabit seviye (0 s poz) | 10–30 |
| **Dark** | Isıl akım (light ile **aynı poz süresi ve sıcaklık**) | 10–20 |
| **Flat** | Piksel duyarlılık farkları ve toz (light ile **aynı filtre**) | 10–20 |

Kendi gözlemin yoksa herkese açık arşivlerden bir gecenin **ham** (raw) verisini indirebilirsin. Hocanın verdiği bir veri seti de olabilir. Hedefin bilinen bir değişen yıldız (örneğin bir örten çift) ya da bilinen bir ötegezegen geçişi olsun: sonucu literatürle karşılaştırabilirsin.

### 0.1a Ham veriyi nereden ve nasıl indiririm

**1) LCO Bilim Arşivi (önerilen, ücretsiz, hesap gerekmez):** <https://archive.lco.global>

Las Cumbres Observatory'nin dünyaya dağılmış teleskoplarının verisi, gizlilik süresi (genellikle 12 ay) dolunca herkese açılır. Ham karelerle birlikte o gecenin bias, dark ve flat kareleri de vardır.

1. Sitede **Target** kutusuna hedefini yaz (ör. `WASP-12`, `HAT-P-32`, bir örten çift adı) ya da RA/Dec ver.
2. **Reduction level** olarak **Raw** seç. (Hazır kalibre kareler "Reduced/BANZAI" olur; ödevde kalibrasyonu kendin yapacağın için **Raw** al.)
3. **Observation type / Configuration type** olarak **EXPOSE** seç (bilim kareleri). Aynı gece, aynı teleskop (Site/Telescope/Instrument sütunları aynı) olan bir dizi seç.
4. Aynı **gece, teleskop ve kamera** için **BIAS**, **DARK** ve **SKYFLAT** karelerini ara. Flat'ler light'larla **aynı filtrede** olmalı.
5. Seçtiklerini işaretleyip **Download** (zip) ile indir ve 0.2'deki klasörlere ayır.

LCO dosyaları `.fits.fz` biçimindedir (sıkıştırılmış). Astropy bunları doğrudan okur. Veri 1. uzantıdadır; başlık için `fits.getheader(f, 1)` kullan. `fits.getdata(f)` veriyi kendisi bulur. Bizim program da `.fz` dosyalarını doğrudan açar.

**2) Hedef ve gece seçmek için:**

- Ötegezegen geçişi: **NASA Exoplanet Archive** (<https://exoplanetarchive.ipac.caltech.edu>), periyot ve geçiş zamanı. **Exoplanet Transit Database** (<http://var2.astro.cz/ETD>), geçmiş gözlemler ve geçiş tahminleri.
- Örten çift: **AAVSO VSX** (<https://www.aavso.org/vsx>), tür, periyot ve efemer.
- Arşivde hedefini bulunca, gözlem tarihi (DATE-OBS) bir geçişe ya da minimuma denk gelen geceyi seç. Bunu efemerden hesaplayabilir ya da bizim programın Planlama penceresinde görebilirsin.

**3) Başka açık arşivler:** ESO Science Archive (<https://archive.eso.org>, "raw" kareler ve kalibrasyonları; büyük teleskop verisi, işlemesi daha zor). Hocanın ya da gözlemevinin (ör. kendi teleskobunuz) verisi varsa en kolayı odur.

**Dikkat:** Arşivin "kalibre edilmiş" (reduced) ürünlerini alırsan kalibrasyon adımını göstermiş olmazsın. Ödev ham veriden başlamayı istiyor; **Raw** seç.

### 0.1b Hazır ışık eğrilerini kodla indirmek (TESS, ZTF, AAVSO)

Bunlar ham kare değil, **hazır ışık eğrisidir**. Kalibrasyon ve fotometri adımlarını atlarlar. Kendi ışık eğrini bunlarla karşılaştırmak, periyot bulmak ya da fite ek veri koymak için kullanılır. Gereken paketler: `pip install astroquery requests` (A.0'dakilere ek).

**TESS (MAST arşivi, astroquery ile):** 2 dakikalık SPOC ışık eğrisi. Zaman sütunu `TIME`, BJD_TDB − 2457000'dir (BTJD). Yani +2457000 eklemek yeter, ayrıca çevirmen gerekmez.

```python
import numpy as np
from astropy.io import fits
from astroquery.mast import Observations

obs = Observations.query_criteria(
    objectname="WASP-12",
    radius="0.001 deg",
    obs_collection="TESS",
    dataproduct_type="timeseries",
    provenance_name="SPOC",
)
print(len(obs), "sektör/gözlem bulundu")
urunler = Observations.get_product_list(obs)
lc = Observations.filter_products(urunler, productSubGroupDescription="LC")  # ışık eğrisi dosyaları
yollar = Observations.download_products(lc[:1], download_dir="tess")["Local Path"]  # ilkini indir

with fits.open(yollar[0]) as f:
    d = f[1].data
    print("Sektör", f[0].header["SECTOR"])
    iyi = (d["QUALITY"] == 0) & np.isfinite(d["PDCSAP_FLUX"])  # kaliteli noktalar
    bjd = d["TIME"][iyi] + 2457000.0  # BJD_TDB
    aki = d["PDCSAP_FLUX"][iyi] / np.nanmedian(d["PDCSAP_FLUX"][iyi])  # normalize akı
    aki_hata = d["PDCSAP_FLUX_ERR"][iyi] / np.nanmedian(d["PDCSAP_FLUX"][iyi])
```

Hepsini indirmek için `lc[:1]` yerine `lc` yaz. Her sektör ayrı dosyadır. `PDCSAP_FLUX` sistematikleri temizlenmiş akıdır; ham akı `SAP_FLUX`'tur. Hedefin 2 dakikalık verisi yoksa liste boş gelir. O zaman programın "TESS kesitlerini al" düğmesiyle tam çerçeve kesitlerinden (FFI) kendi fotometrini yapabilirsin. Alternatif olarak `lightkurve` paketi (`pip install lightkurve`) de aynı veriyi indirir: `lightkurve.search_lightcurve("WASP-12", author="SPOC").download()`.

**ZTF (IRSA ışık eğrisi servisi):** Kuzey göğü, g/r/i bantları, birkaç günde bir nokta. **Uyarı:** ZTF yaklaşık 13 kadirden parlak yıldızlarda doyar. Parlak hedeflerde (ör. WASP-12, V ≈ 11.7) hedefin kendisi gelmez, yalnızca sönük komşuları gelir. ZTF'yi **sönük** (≈ 13–20 kadir) değişen yıldızlar için kullan.

```python
import csv
import io

import numpy as np
import requests
from astropy.coordinates import SkyCoord

hedef = SkyCoord.from_name("HEDEFIN_ADI")  # ya da SkyCoord("06h30m32.8s +29d40m20s"); sönük (13–20 kadir) bir yıldız
url = "https://irsa.ipac.caltech.edu/cgi-bin/ZTF/nph_light_curves"
param = {
    "POS": f"CIRCLE {hedef.ra.deg} {hedef.dec.deg} 0.0006",  # yarıçap derece (≈ 2")
    "FORMAT": "csv",
    "BAD_CATFLAGS_MASK": "32768",
}
metin = requests.get(url, params=param, timeout=120).text
satirlar = [r for r in csv.DictReader(io.StringIO(metin)) if r["catflags"] == "0"]  # bayraklı noktalar atılır
r_bandi = [r for r in satirlar if r["filtercode"] == "zr"]  # "zg", "zr" ya da "zi"
print(len(satirlar), "nokta;", len(r_bandi), "tanesi r bandında")
hjd = np.array([float(r["hjd"]) for r in r_bandi])  # HJD (UTC)
kadir = np.array([float(r["mag"]) for r in r_bandi])
kadir_hata = np.array([float(r["magerr"]) for r in r_bandi])
```

Bantları **karıştırma**: her bandı ayrı ışık eğrisi olarak kullan. Yarıçap içinde birden çok nesne varsa `oid` sütunu her nesneyi ayırır; hedefe en yakın `ra`/`dec`'e sahip `oid`'i seç.

ZTF zamanı **HJD (UTC)**'dir. BJD_TDB'ye çevir (fark yaklaşık 70 s; çoğu TDB−UTC'den gelir):

```python
import astropy.units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time

palomar = EarthLocation(lat=33.3563 * u.deg, lon=-116.8650 * u.deg, height=1712 * u.m)  # ZTF'nin yeri
t = Time(hjd, format="jd", scale="utc", location=palomar)
t = t - t.light_travel_time(hedef, "heliocentric")  # HJD → gözlem anı (UTC)
bjd = (t.tdb + t.light_travel_time(hedef, "barycentric")).jd  # BJD_TDB
```

AAVSO'nun JD (UTC) zamanları için aynı kodu `heliocentric` satırı **olmadan** kullan (yer olarak gözlemcinin yeri bilinmez; yerin merkezi alınırsa hata en çok ~0.02 s olur, ödev için önemsizdir).

**AAVSO Uluslararası Veritabanı (görsel ve CCD gözlemleri):** Parlak değişen yıldızlar için en uzun kayıt. Zaman JD'dir (UTC). AAVSO'nun veri kullanım koşullarına uy ve raporda AAVSO gözlemcilerine teşekkür et.

```python
import csv
import io

import numpy as np
import requests

param = {"view": "api.delim", "ident": "RR Lyr", "delimiter": ","}
# İstersen tarih aralığı: param["fromjd"] = "2459000"; param["tojd"] = "2460000"
metin = requests.get("https://www.aavso.org/vsx/index.php", params=param, timeout=120).text
# sütun adlarını küçük harfe çevir (AAVSO'da büyük/küçük harf değişebilir)
satirlar = [
    {k.strip().lower(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(metin))
]
print(len(satirlar), "gözlem; sütunlar:", list(satirlar[0].keys()) if satirlar else "yok")
v_bandi = [r for r in satirlar if r.get("band") == "V" and r.get("fainterthan", "0") in ("0", "")]
jd = np.array([float(r["jd"]) for r in v_bandi])  # JD (UTC)
kadir = np.array([float(r["mag"]) for r in v_bandi])
```

`Vis.` bandı **göz kestirimidir** (çok daha hatalı), CCD verisiyle karıştırma. `fainterthan` işaretli satırlar ölçüm değil üst sınırdır ("bundan sönük"); ışık eğrisine koyma. Sütun adı beklenenden farklıysa (ör. `magnitude`), yukarıdaki `print` çıktısına bakıp kodu ona göre düzelt.

**Aynısı bizim programla:** **Işık eğrileri** penceresi → araç çubuğunda **İndir** ("Bir ışık eğrisi indir (TESS, Kepler, ZTF, AAVSO)"). Hedef adını yaz, kaynağı seç, indir. Program bandı ayırır, bayraklı noktaları ve üst sınırları ayrı tutar, zamanları BJD_TDB'ye çevirir. Elle indirdiğin bir CSV'yi (AAVSO, ZTF, ASAS-SN) **Yükle** ("CSV / AAVSO / ZTF / ASAS-SN yükle…") ile açabilirsin. Sonra **Periyot arama** ile periyodu bulursun.

### 0.2 Klasör düzeni

```
odev/
  raw/
    light/   bias/   dark/   flat/
  cal/        (kalibre kareler buraya yazılacak)
```

### 0.3 Başlıkları (header) kontrol et

Her FITS dosyasında şunlara bak: `IMAGETYP` (tür), `EXPTIME` (poz süresi), `FILTER`, `DATE-OBS` (pozun başlangıç zamanı, UTC), `GAIN`, `RDNOISE`, `CCD-TEMP`. Dark'ların poz süresi light'larla aynı değilse dark'ı ölçeklemen gerekir (aşağıda).

---

## YOL A — Astropy ile adım adım

### A.0 Kurulum

```bash
python -m venv odev-env
source odev-env/bin/activate        # Windows: odev-env\Scripts\activate
pip install numpy scipy matplotlib astropy photutils batman-package
```

### A.1 Dosyaları oku

```python
import glob
import numpy as np
from astropy.io import fits


def oku(desen):
    dosyalar = sorted(glob.glob(desen))
    veri = [fits.getdata(f).astype(np.float64) for f in dosyalar]
    basliklar = [fits.getheader(f, 1 if f.endswith(".fz") else 0) for f in dosyalar]  # .fz: başlık 1. uzantıda
    return dosyalar, np.array(veri), basliklar


_, bias, _ = oku("raw/bias/*.fit*")
_, dark, dark_h = oku("raw/dark/*.fit*")
_, flat, flat_h = oku("raw/flat/*.fit*")
light_dosya, light, light_h = oku("raw/light/*.fit*")
```

### A.2 Master bias

Medyan, tek tük kozmik ışın ve sıcak pikselleri dışarıda bırakır:

```python
master_bias = np.median(bias, axis=0)
```

### A.3 Master dark (bias çıkarılmış, saniye başına)

```python
t_dark = dark_h[0]["EXPTIME"]
master_dark = np.median(dark - master_bias, axis=0) / t_dark  # ADU / s
```

### A.4 Master flat (normalize)

```python
t_flat = flat_h[0]["EXPTIME"]
flat_temiz = flat - master_bias - master_dark * t_flat
flat_temiz /= np.median(flat_temiz, axis=(1, 2))[:, None, None]  # her flat'i kendi medyanına böl
master_flat = np.median(flat_temiz, axis=0)
```

### A.5 Light kareleri kalibre et

**Kalibre = (Light − Bias − Dark × t) / Flat**

```python
import os

os.makedirs("cal", exist_ok=True)
kalibre = []
for f, veri, h in zip(light_dosya, light, light_h):
    t = h["EXPTIME"]
    k = (veri - master_bias - master_dark * t) / master_flat
    kalibre.append(k)
    h["HISTORY"] = "bias, dark (scaled), flat corrected"
    fits.writeto("cal/" + os.path.basename(f), k.astype(np.float32), h, overwrite=True)
kalibre = np.array(kalibre)
```

Kontrol: bir kalibre kareyi aç (DS9 ya da matplotlib). Gökyüzü düz, toz halkaları ve köşe kararması (vignetting) yok olmalı.

### A.6 Yıldızları seç ve her karede bul

İlk karede hedefin ve 2–5 karşılaştırma yıldızının piksel konumlarını yaz. DS9'da imleçle okuyabilirsin. Karşılaştırma yıldızları hedefe yakın parlaklıkta, doymamış ve değişken olmamalı.

```python
from photutils.centroids import centroid_com, centroid_sources

# (x, y) piksel; ilk satır hedef, gerisi karşılaştırma yıldızları
yildizlar = np.array(
    [
        [512.3, 498.7],  # hedef
        [601.0, 455.2],  # K1
        [430.8, 560.1],
    ]
)  # K2

konumlar = []
onceki = yildizlar.copy()
for k in kalibre:
    x, y = centroid_sources(k, onceki[:, 0], onceki[:, 1], box_size=15, centroid_func=centroid_com)
    onceki = np.column_stack([x, y])  # teleskop kaydıysa bir sonraki kare buradan başlar
    konumlar.append(onceki.copy())
```

### A.7 Açıklık (aperture) fotometrisi

Açıklık yarıçapı yaklaşık 1.5–2 × FWHM olsun. Gök halkası yıldızdan uzak, başka yıldız içermeyen bir halka olsun.

```python
from astropy.stats import SigmaClip
from photutils.aperture import ApertureStats, CircularAnnulus, CircularAperture, aperture_photometry

r, r_ic, r_dis = 6.0, 12.0, 18.0  # piksel; kendi FWHM'ine göre seç
gain = light_h[0].get("GAIN", 1.0)  # e-/ADU (başlıkta yoksa kameranın belgesinden)
rdn = light_h[0].get("RDNOISE", 10.0)  # e- (başlıkta yoksa kameranın belgesinden)

aki, hata = [], []
for k, xy in zip(kalibre, konumlar):
    ap = CircularAperture(xy, r=r)
    an = CircularAnnulus(xy, r_in=r_ic, r_out=r_dis)
    gok = ApertureStats(k, an, sigma_clip=SigmaClip(sigma=3.0)).median  # piksel başına gök
    toplam = aperture_photometry(k, ap)["aperture_sum"].value
    net = toplam - gok * ap.area  # ADU
    # CCD denklemi (Howell): sinyal, gök ve okuma gürültüsü, elektron cinsinden
    sigma_e = np.sqrt(net * gain + ap.area * (gok * gain + rdn**2))
    aki.append(net)
    hata.append(sigma_e / gain)
aki, hata = np.array(aki), np.array(hata)
```

### A.8 Diferansiyel ışık eğrisi

```python
hedef = aki[:, 0]
karsi = aki[:, 1:].sum(axis=1)
oran = hedef / karsi
oran_hata = oran * np.sqrt((hata[:, 0] / hedef) ** 2 + (np.sqrt((hata[:, 1:] ** 2).sum(axis=1)) / karsi) ** 2)
dm = -2.5 * np.log10(oran / np.median(oran))  # göreli kadir
dm_hata = 1.0857 * oran_hata / oran
```

Kontrol: iki karşılaştırma yıldızının birbirine oranı (K1/K2) düz olmalı. Düz değilse biri değişkendir ya da bulut vardır; onu çıkar.

### A.9 Zaman: BJD_TDB

Yayın standardı **BJD_TDB**'dir. Pozun **ortasını** al: `DATE-OBS` pozun başlangıcıdır, `EXPTIME/2` ekle.

```python
import astropy.units as u
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.time import Time

yer = EarthLocation(lat=39.8 * u.deg, lon=32.8 * u.deg, height=1000 * u.m)  # gözlem yerin
hedef_koord = SkyCoord("13h38m48.1s -02d01m49.2s")  # hedefin koordinatları
t = Time([h["DATE-OBS"] for h in light_h], format="isot", scale="utc", location=yer)
t = t + np.array([h["EXPTIME"] for h in light_h]) / 2 * u.s
bjd = (t.tdb + t.light_travel_time(hedef_koord, "barycentric")).jd
```

### A.10 Grafik ve kaydetme

```python
import matplotlib.pyplot as plt

plt.errorbar(bjd - 2460000, dm, dm_hata, fmt=".", ms=3)
plt.gca().invert_yaxis()  # kadirde parlak yukarıda
plt.xlabel("BJD_TDB − 2460000")
plt.ylabel("Δm (kadir)")
plt.savefig("isik_egrisi.png", dpi=200)
np.savetxt("isik_egrisi.txt", np.column_stack([bjd, dm, dm_hata]), header="BJD_TDB dmag err")
```

### A.11 Fit

Ödevin hedefine göre iki seçenek var. **Önemli:** zamanı fitten önce bir referans tarihten çıkar (`x = bjd - T_REF`). 2 460 000 gibi büyük sayılarla doğrudan fit yapılırsa sayısal hassasiyet kaybolur ve hata çubuğu anlamsız çıkar (denedik: ±31 000 gün!).

**(a) Örten çiftin minimum zamanı.** Minimumun çevresine simetrik bir model, örneğin Gauss, oturt; merkez minimum zamanıdır:

```python
from scipy.optimize import curve_fit


def gauss(t, t0, derinlik, genislik, taban):
    return taban + derinlik * np.exp(-0.5 * ((t - t0) / genislik) ** 2)


T_REF = np.floor(bjd.min())
x = bjd - T_REF
p0 = [x[np.argmax(dm)], dm.max() - np.median(dm), np.ptp(x) / 6, np.median(dm)]  # genişlik: verinin 1/6'sı
p, kov = curve_fit(gauss, x, dm, p0=p0, sigma=dm_hata, absolute_sigma=True)
print(f"Minimum zamanı: {T_REF + p[0]:.6f} ± {np.sqrt(kov[0, 0]):.6f} BJD_TDB")
```

(Klasik yöntem Kwee–van Woerden 1956'dır; raporda ikisini karşılaştırabilirsin.)

**(b) Ötegezegen geçişi.** `batman` ile gerçek geçiş modeli (Mandel & Agol 2002):

```python
import batman

aki_norm = oran / np.median(oran)
aki_hata = oran_hata / np.median(oran)


def gecis(t, t0, rp, a, inc, taban):
    p = batman.TransitParams()
    p.t0, p.per, p.rp, p.a, p.inc = t0, PERIYOT, rp, a, inc
    p.ecc, p.w, p.u, p.limb_dark = 0.0, 90.0, [0.4, 0.25], "quadratic"
    return taban * batman.TransitModel(p, t).light_curve(p)


PERIYOT = 1.42  # gün, literatürden (NASA Exoplanet Archive)
T_REF = np.floor(bjd.min())
x = bjd - T_REF
p0 = [x[np.argmin(aki_norm)], 0.12, 7.0, 87.0, 1.0]
p, kov = curve_fit(gecis, x, aki_norm, p0=p0, sigma=aki_hata, absolute_sigma=True)
p[0] += T_REF  # Tc yeniden BJD_TDB
for ad, d, s in zip(["Tc", "Rp/R*", "a/R*", "i", "taban"], p, np.sqrt(np.diag(kov))):
    print(f"{ad} = {d:.6f} ± {s:.6f}")
```

Kenar kararması katsayıları (`u`) yıldızın sıcaklığına ve filtrene göre tablolardan alınmalı (Claret 2011/2017). Yukarıdaki değerler yalnızca örnektir.

**Raporda yaz:** χ²ᵣ (indirgenmiş ki-kare), artıklar (veri − model) grafiği ve sonucun literatürle farkı (kaç σ).

---

## YOL B — Bizim programla

Program Türkçe arayüzle anlatılıyor (Ayarlar → Dil).

### B.1 Kalibrasyon

1. Başlangıç penceresinde **Kalibrasyon**'a tıkla.
2. **Light kareler** kutusuna `raw/light` klasörünü ver (**Gözat…**).
3. **BDF** kutusuna `raw` klasörünü (bias/dark/flat'in olduğu yer) ver. Kareler başlıklarındaki türe göre kendiliğinden ayrılır; alt klasörler de okunur. Klasör yanlış yazılırsa kutu kırmızı olur.
4. **Tara**'ya bas. Tabloda her karenin türü, poz süresi ve filtresi görünür. Eksik ya da uyumsuz bir şey varsa altta yazılır.
5. "2. Master karelerin ve kalibre görüntülerin yazılacağı yeri seçin": `cal` klasörünü ver.
6. **3. Kalibre et**'e bas. Master bias, dark ve flat ile kalibre kareler yazılır; yanına bir kalibrasyon raporu da çıkar (rapora ekleyebilirsin).

### B.2 Fotometri

1. **Fotometri** penceresini aç. Soldaki aşamalar sırayla: Görüntüler → Alan → Yıldızlar → Açıklıklar → Ölç → Işık eğrisi → Zamanlama ve uyum → Rapor.
2. **Görüntüler:** **Görüntüleri seç…** ile `cal` içindeki kalibre kareleri seç. Kötü kareler (bulut, odak) için **Kötü kareleri bul** düğmesi var.
3. **Alan:** internet varsa alan kendiliğinden tanınır (Gaia, VSX). Alandaki değişen yıldızlar listelenir.
4. **Yıldızlar:** hedefi listeden seçip **Hedef yap**'a bas (ya da görüntüde yıldıza tıkla). Karşılaştırma yıldızları için **Karşılaştırma yıldızı öner** → **Bunları kullan**.
5. **Açıklıklar:** yarıçaplar yıldızın FWHM'ine göre kendiliğinden önerilir. İstersen değiştir.
6. **Ölç:** **Işık eğrisini ölç**'e bas. Zamanlar BJD_TDB'ye kendiliğinden çevrilir; hedef koordinatı kutuda görünür.
7. **Işık eğrisi:** eğri ve karşılaştırma yıldızlarının kendi aralarındaki saçılması görünür. **Dışa aktar** ile metin ya da CSV olarak kaydet.

### B.3 Fit

- **Örten çift:** **Zamanlama ve uyum** aşamasında **Minimum zamanı**. Minimum zamanı hatasıyla verilir (Kwee–van Woerden ve diğer yöntemler) ve O−C penceresine gönderilebilir.
- **Ötegezegen:** aynı aşamada **Geçişi uydur**. Daha ayrıntılı fit için ışık eğrisini **Ötegezegenler** penceresinde aç:
  1. Gezegen adını yaz, **Arşivden doldur** ile başlangıç değerlerini NASA arşivinden al.
  2. Kenar kararmasını **Yıldızdan** ile Claret tablolarından al.
  3. **Uydur** ile fit et.
  4. Hata için MCMC adım sayısı ver; Sonuçlar ve köşe grafiği çıkar.
- **Model (örten çift ışık eğrisi):** **Modeller** penceresinde ışık eğrisini aç, parametrelerin başlangıç değerlerini gir ya da kontrol et, sonra **Fit et**. Sonuçlar tablosu ve artıklar çıkar.

### B.4 Rapor

**Rapor** aşaması yöntem paragrafını, kullanılan ayarları ve kaynakları yazar. Ödevin "Yöntem" bölümüne temel olarak kullanabilirsin; kendi cümlelerinle yeniden yaz.

---

## Ödev raporu için kontrol listesi

- [ ] Veri: tarih, teleskop, kamera, filtre, poz süresi, kare sayıları
- [ ] Kalibrasyon: master bias, dark ve flat'in birer görüntüsü ve istatistikleri
- [ ] Fotometri: açıklık yarıçapları, karşılaştırma yıldızları (ad ya da koordinat), K1/K2 kontrol eğrisi
- [ ] Zaman: BJD_TDB'ye çevrim, pozun ortası
- [ ] Işık eğrisi grafiği, hata çubuklarıyla
- [ ] Fit: model, parametreler ± hataları, χ²ᵣ, artıklar grafiği
- [ ] Karşılaştırma: Yol A ile Yol B'nin sonuçları ve literatür değeri (farklar kaç σ?)
- [ ] Kaynaklar: Astropy, photutils, batman (Kreidberg 2015), Mandel & Agol 2002, Howell (CCD denklemi), Kwee & van Woerden 1956

## Sık yapılan hatalar

1. **Dark'ı ölçeklemeden çıkarmak:** dark'ın poz süresi light'tan farklıysa saniye başına dark kullan (A.3).
2. **Flat'i normalize etmemek:** bölünce kareler 10⁴ kat sönük çıkar.
3. **Pozun başını zaman almak:** minimum ya da geçiş zamanı EXPTIME/2 kadar kayar.
4. **Doymuş karşılaştırma yıldızı:** tepe değeri kameranın doğrusallık sınırına yakınsa kullanma.
5. **Tek karşılaştırma yıldızı:** değişken çıkarsa her şey bozulur; en az 2–3 kullan ve K1/K2'yi kontrol et.
