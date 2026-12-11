# Modeller
**Modeller** penceresi ayrık bir örten çiftin ya da geçiş yapan bir gezegenin ışık eğrisine fiziksel bir model fit eder ve bunu tayfsal yörüngeyle birleştirip mutlak boyutları verir. Modeller kendi penceresinde açılır (Başlangıç sayfasındaki bloğu ya da Pencere menüsü); parametreler ve uydurmalar için kendi Düzen → Geri al / İleri al menüsü vardır. Menüleri: **Dosya → Aç…** ışık eğrisini seçer (ya da dosyayı pencereye bırakın), **Dosya → Bir model eğrisiyle karşılaştır…** ve **Dosya → Dışa aktar** (sonuçlar, PHOEBE, WD, ExoClock / ETD); **Fit** (fit, posterior, MCMC, mutlak boyutlar) ve **Görsel yörünge** (ölçümleri yükle, yörüngeyi fit et).

![Modeller penceresi](images/tr/window-orbits.jpg)

## Model {#orbits-models-model}
Keplerci bir yörüngede kenar kararmalı iki küre. Ayrık çiftlere ve geçişlere uyar. Yakın, biçimi bozulmuş ya da temaslı çiftler Roche modeli ister: onun yerine PHOEBE'ye ya da WD'ye aktarın.

## Işık eğrisi fit etmek {#orbits-models-fitting-light-curve}
1. **Işık eğrisini** seçin (Fotometri penceresinden ya da başka bir kaynaktan CSV; bir zaman sütunu ve göreli akı ya da kadir).
2. **Periyot (gün)** ve **Birincil minimum (BJD)** verin (O−C penceresinden).
3. Başlangıç değerleri: **r1 + r2** (yarıçaplar toplamı, a cinsinden), **k = r2 / r1**, **Yörünge eğimi (°)**, **Yüzey parlaklığı oranı J**, **Üçüncü ışık**, dış merkezlilik terimleri ve her yıldızın kenar kararması **u1, u2**. Fit edilecek parametreleri işaretleyin. Her birinin yanında **Alt** ve **Üst** onu sınırlar (boş: programın kendi sınırları), **Önsel dağılım** da sınırlar arasındaki MCMC önselini seçer: *Düzgün* (varsayılan) ya da *Log-düzgün* (yalnızca pozitif sınırlarla).
4. **Fit**: sonuç i, r1, r2, ışık oranı L2/L1 ve e'yi hatalarıyla, rms'i ve χ²ᵣ'yi verir. Grafik veriyi, modeli ve artıkları (O−C) evreye karşı gösterir. **Sonuçları dışa aktar (CSV / LaTeX)…** tüm parametreleri (serbestler hatalarıyla, sabitler işaretli, örneklenmişse MCMC değerleri), türetilen ve mutlak büyüklükleri makaleye hazır bir tablo olarak yazar.

Denetimler sol rayda yukarıdan aşağı aşamalardır: **Veri**, **Sistem**, **Yıldızlar**, **Ekler**, **Uyumla** ve **Belirsizlik**. Bir uydurmadan sonra sonuç sekmeleri arasında şunlar vardır:
- **Artık denetimleri:** her veri kümesi için artıklar evreye karşı gruplanmış ortalamalarıyla, yanında öz ilintileri, ve nokta sayısı, rms, χ²ᵣ, Durbin–Watson istatistiği, p değeriyle bir normallik testi (Shapiro–Wilk; 5000 noktadan itibaren D'Agostino–Pearson) ve **İşaretli aralıklar** tablosu: gruplanmış ortalama artığın sıfırdan kendi standart hatasının 3 katından fazla saptığı, grafikte gölgelenen evreler. İlintili ya da işaretli artıklar modelin bir şeyi kaçırdığını söyler; aralıklar yalnızca evre ve işaretle adlandırılır.
- **Uyum geçmişi:** bu oturumun her uydurması; **Bu değerleri geri yükle** bir çalıştırmanın parametrelerini geri koyar.
- **Rapor:** tablo başlığıyla birlikte sonuç metni.

Işık eğrisinin altındaki **Sistem** paneli uydurulan yıldızları grafikte farenin altındaki evrede çizer: **Gözlemcinin gördüğü gibi** ya da **Yörünge düzleminin üstünden** (gözlemcinin göremediği yüzler soluk); **Resmi kaydet…** onu PNG olarak yazar.

**Bir parametreyi tara…** (Uyumla aşamasında) işaretli bir parametreyi bir ızgaranın her değerinde (**Başlangıç**, **Bitiş**, **Adım**) sabit tutar ve diğer işaretli parametreleri her birinde uydurur: parametreye karşı χ², en küçüğü ve 1σ aralığıyla, verinin onu ne kadar keskin belirlediğini söyler. **En iyi değeri başlangıç olarak kullan** en küçük değeri tabloya geri alır.

## MCMC belirsizlikleri {#orbits-models-mcmc-uncertainties}
En küçük kareler fitinin hataları parametrelerin bağımsız olduğunu varsayar; örten çiftlerde ve geçişlerde değildirler (eğim, yarıçaplar ve kenar kararması birbirinin yerini tutar). **MCMC belirsizlikleri**'ni işaretleyin; fitin çevresinde sonsal dağılım, seçtiğiniz **adım** sayısıyla örneklenir (yakınsayınca duran diferansiyel evrim zincirleri): her serbest parametre medyan −/+ 16. ve 84. yüzdelikleriyle verilir; **Sonsal dağılım…** köşe grafiğini (histogramlar ve çiftler) gösterir, ilişkiler bir bakışta görünür. 2000 adım için 1000 nokta başına yaklaşık bir dakika sürer; arka planda çalışır ve iptal edilebilir.

## Mutlak boyutlar {#orbits-models-absolute-dimensions}
Tayf penceresinde çift çizgili bir yörünge (K1, K2) varsa **Tayftaki çift çizgili yörüngeyle mutlak boyutlar**'ı işaretleyin: kütleler M1, M2, yarıçaplar R1, R2 (Güneş birimi), ayrıklık a ve iki yıldızın log g değerleri hata yayılımıyla hesaplanır.

## PHOEBE ve diğer modeller {#orbits-models-phoebe-other-models}
- **Fit et ve PHOEBE için dışa aktar…** ışık eğrisini (`lc.txt`), varsa dikine hızları (`rv1.txt`, `rv2.txt`) ve fit edilen parametreleri PHOEBE adlarıyla (`start.json`) bir Roche modeline başlangıç olarak yazar.
- **Fit et ve WD için dışa aktar…** gözlemleri Wilson-Devinney programının sütun düzeninde (`lc.dat`: zaman, akı, ağırlık) ve fit edilen değerleri WD adlarıyla `wd_parameters.txt` dosyasına yazar: PERIOD, HJD0, XINCL, E, PERR0 (radyan), EL3 ve çift çizgili yörünge varsa RM (q), yarıçaplardan hesaplanan yüzey potansiyelleri PHSV ve PCSV, VGA ve A. Bunları kullandığınız WD sürümünün girdi dosyasına yazın; sıcaklıklar, albedolar ve çekim kararması sizin ayarınızdır.
- **Fit et ve ExoClock / ETD için dışa aktar…** (geçişler) iki geçiş zamanlama projesinin yükleme dosyalarını yazar — `<ad>_ExoClock.txt` (BJD_TDB, göreli akı, hata) ve `<ad>_ETD.txt` (BJD_TDB, kadir, hata) — ve `<ad>_summary.txt` dosyasına bu geçişin orta zamanı Tc ± hata (verinin yakınındaki çevrim, fit edilen T0 ve periyottan), derinlik, süre T14, Rp/R*, a/R* ve eğikliği yazar. T0 ve periyodu Planlama penceresindeki efemeris sorgusundan girin, T0'ı (ve biçimi) fit edin, sonra yükleyin; gözlem ayrıntıları (gözlemci, filtre, poz) projelerin kendi formlarına girilir. WASP-12 b'nin gerçek bir geçişiyle denendi (TESS 20. sektör, hedef piksel dosyası burada ölçüldü, ±3,6 saatlik tek geçiş): Tc, NASA SPOC ışık eğrisindeki aynı geçişten 47 sn, bütün sektörün efemerisinden 42 ± 70 sn farklı; derinlik %1,59 (SPOC %1,58).
- **Bir model eğrisiyle karşılaştır…** başka yerde hesaplanmış bir eğriyi (iki sütun: evre ya da zaman, ve akı) verinizin üstüne çizer.

## Görsel çift yıldız yörüngesi {#orbits-models-visual-binary-orbit}
**Görsel çift yıldız yörüngesi** sekmesi, çözümlenmiş bir çift yıldızın yedi yörünge öğesini yoldaşın konum ölçümlerine uydurur.
1. Ölçümleri yazın ya da **yükleyin**; her satıra bir tane, WDS sırasıyla: dönem (yıl), konum açısı θ (derece, kuzeyden doğuya), ayrıklık ρ (yay saniyesi) ve isteğe bağlı olarak ρ'nun (″) ve θ'nın (°) hatası. `#` ile başlayan satırlar atlanır. En az 7 ölçüm gerekir (yedi öğe); çok daha fazlası daha iyidir.
2. İsterseniz **en kısa** ve **en uzun dönemi** (yıl) sınırlayın; öntanımlı olarak ölçümlerin kapsadığı sürenin 0,5 ile 10 katı aranır.
3. Kepler'in üçüncü yasasından toplam kütleyi, M1 + M2 = a³ / (ϖ³ P²), almak için **paralaksı** (mas) girin.
4. **Yörüngeyi uydur**: aralıktaki her dönem, her periastron evresi ve 0 ile 0,95 arası dışmerkezlikler doğrusal Thiele–Innes çözümüyle denenir, sonra yedi öğe birlikte iyileştirilir (Levenberg–Marquardt). Tablo P, T, e, a, i, Ω, ω değerlerini uydurmanın kovaryansından gelen 1σ hatalarla (indirgenmiş χ² ile ölçeklenmiş), ayrıklıkların rms'ini ve kütleyi verir. Grafik görünür yörüngeyi (gökyüzündeki gibi doğu solda), ölçümleri ve O−C çizgilerini gösterir.

Dikine hızlar olmadan Ω ve ω birlikte 180° döndürülebilir: program Ω'yı 0 ile 180° arasında verir. Kısa bir dönem aralığının daha uzun gerçek bir dönemi gizlemediğini denetleyin: farklı aralıklar için χ²ᵣ'yi karşılaştırın. Yöntem: Heintz (1978), *Double Stars*; USNO yörünge kataloglarının kuralları (Beşinci Katalog: Hartkopf, Mason & Worley 2001, AJ 122, 3472; Altıncı Katalog ORB6 olarak sürüyor).
