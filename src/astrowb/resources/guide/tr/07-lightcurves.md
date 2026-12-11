# Işık eğrileri ve O−C
İki pencere. **Işık eğrileri ve periyot** penceresinde **Periyot arama**, **Frekans analizi** ve **Değişen yıldız arama** sekmeleri vardır (Başlangıç sayfasındaki bloğu ya da Pencere menüsü); oradaki Düzen → Geri al / İleri al gösterilen sekmeye uygulanır. Dört sekme daha vardır: **Çok yıldız** bir klasördeki her ışık eğrisi dosyasını Lomb–Scargle ile arar, her yıldız için katlanmış eğrisiyle bir satır verir (Periyot aramada açmak için birine çift tıklayın); **Örtülme** düzgün örneklenmiş bir ışık eğrisine kare kuyu uydurur ve kayboluş ile yeniden görünüş zamanlarını, süreyi ve kadir düşüşünü verir; **Tutulma zamanları** Periyot arama ışık eğrisinin her tutulmasını yıldızın kendi şablonuyla zamanlar (**Tüm tutulmaları zamanla**) ve O−C'ye gönderir (**O−C'ye gönder**); **Zaman–frekans** WWZ'yi ya da kayan genelleştirilmiş Lomb–Scargle'ı ışık eğrisinin altında aynı zaman ekseniyle, sırtıyla birlikte çizer. **O−C** kendi penceresidir (bloğu ya da Pencere menüsü): Fotometride bulunan minimum zamanları ve frekans analizinin maksimumları oraya kendiliğinden gelir. Işık eğrilerinde **Veri** (nokta silme, aykırı noktalar, gruplama, akı ↔ kadir, geri al), **Arama** (periyot, frekanslar, değişen yıldızlar) ve **Gönder** menüleri ile **Dosya → Işık eğrisi** (indir, kaydet) vardır; O−C'de **Efemeris** (bul, doğrusal, ikinci derece, fit) ve **Modeller** (üçüncü cisim, apsidal hareket, MCMC), **Dosya** menüsünde de veritabanlarından minimumlar ve kayıtlı bir uydurma vardır.

![Işık eğrileri ve periyot penceresi](images/tr/window-timeseries.jpg)

![O−C penceresi](images/tr/window-oc.jpg)

## Periyot arama {#lightcurves-period-search}
Fotometri penceresinde ölçülen ışık eğrisi kendiliğinden kullanılır; ya da **CSV / AAVSO / ZTF / ASAS-SN yükle…** (zaman ve parlaklık tablosu).

Değişimin biçimine göre **yöntemi** seçin (her birinin tek satırlık özeti için listenin üzerine gelin):

- **Lomb–Scargle (zonklayan yıldızlar)** — her deneme periyodunda bir sinüs dalgası uydurur ve değişimin en büyük kısmını açıklayanı seçer. Sinüs biçimli değişimler için: zonklayan yıldızlar, dönme ve lekeler. **Genelleştirilmiş Lomb–Scargle** sinüsü kendi ortalama düzeyiyle, her noktayı hatasıyla ağırlıklandırarak uydurur; **Tarih dengelemeli DFT** aynısını gerçek gözlem zamanları üzerinde dikleştirilmiş fonksiyonlarla yapar.
- **BLS (geçişler, Algol türü örtmeler)** (kutu en küçük kareler) — her deneme periyodunda kısa, kutu biçimli bir düşüş uydurur.
- **PDM (her biçim)** (evre saçılımı en küçükleme) — biçim varsaymaz: veriyi her deneme periyoduyla katlar ve noktaların en düzgün üst üste bindiği periyodu seçer; örneğin iki minimumlu örten çiftler için. **Örtülü PDM** on evre aralığını iki kez sayar, ikincisinde aralıkları yarım aralık kaydırarak; **Jurkevich** on evre aralığının ortalamaları çevresindeki saçılımı tüm noktaların ortalaması çevresindeki saçılımla karşılaştırır.
- **ANOVA (çok harmonikli, her düzgün biçim)** — her deneme periyodunda iki harmonikli bir eğri uydurur ve istatistiksel olarak sınar. RR Lyrae ve sefeid gibi sinüs olmayan düzgün biçimler için. **Çok harmonikli AoV** sekiz harmonik kullanır; çevrimin yaklaşık 1/16'sı kadar dar tutulmaları izler.
- **İp uzunluğu (örten çiftler, az nokta)** — katlanmış noktalar evre sırasıyla birleştirilir: ip ne kadar kısaysa katlama o kadar düzgündür. **Koşullu entropi (seyrek tarama verisi)** katlanmış eğrinin ne kadar ince olduğunu ölçer; Algol türü çiftler için değildir, periyodun yarısını seçebilir.
- **Çok bantlı Lomb–Scargle** — birkaç bant birlikte aranır (her bant için bir ortalama, ortak bir biçim); ışık eğrisinde iki ya da daha çok bant varsa kendiliğinden seçilir.

**Yöntemleri karşılaştır** (**Ara**'nın yanında) her yöntemi aynı periyot aralığında çalıştırır ve her birinin en iyi periyodunu, en yüksek gücünü, yanlış alarm olasılığını ve en iyi tepesi için bir notu, örneğin bir yanılsama (ya da yöntemin neden başarısız olduğunu; çok bantlı arama yalnızca iki ya da daha çok bantla) tabloya döker; o yöntemin periyodogramını görmek ve periyoduna katlamak için bir satıra çift tıklayın.

Her yöntemin nasıl çalıştığı, formülleri ve kaynakları: **Yöntemlerin matematiği** (bu kılavuzun ayrı bir bölümü).

**TESS ve Kepler:** bir yıldız adı (ya da TIC / KIC numarası) yazın, TESS, Kepler ya da K2 seçin ve **İndir**'e basın. Görevin kendi ışık eğrileri (aletsel eğilimleri düzeltilmiş PDCSAP akısı) MAST arşivinden gelir; işaretli noktalar atılır, her sektör ya da çeyrek normalleştirilip birleştirilir, zamanlar BJD_TDB'dir. Ayar klasöründe saklanır; ikinci indirme anında olur. Sonra periyodu aşağıdaki gibi arayın.

**ZTF ve AAVSO:** ZTF'yi (Zwicky Transient Facility ışık eğrileri, IRSA'dan, yıldızın konumuyla bulunur) ya da AAVSO'yu (AAVSO Uluslararası Veritabanındaki gözlemler) seçip **İndir**'e basın. AAVSO, ZTF ya da ASAS-SN Sky Patrol'dan indirilmiş dosyalar **CSV yükle…** ile de açılır. Tek bant tutulur (en çok noktası olan), üst sınırlar ve bayraklı noktalar atılır, kadirler göreli akıya çevrilir ve zamanlar BJD_TDB'ye dönüştürülür; böylece bu veriler TESS'le ya da kendi verinizle birleştirilebilir.

**En kısa** ve **en uzun periyodu** ayarlayın (en uzun, varsayılan olarak zaman aralığının yarısıdır) ve **Ara**'ya basın. Periyodogram ve en iyi periyoda göre katlanmış ışık eğrisi gösterilir. Katlanmış eğriyi kontrol edin: periyodun yarısı ya da iki katı sık görülen bir yanılsamadır, özellikle minimumları eşit örten çiftlerde. Sonucun altındaki ⚠ satırı ona ne zaman güvenilemeyeceğini söyler: ışık eğrisi aranan periyotların iki çevriminden kısadır (daha uzun gözleyin), en iyi periyot zaman aralığının yarısından uzundur ya da periyodogram aralığın kenarında en yüksektir (aralığı genişletin).

**Evre aralıkları** katlanmış noktaların üstüne ortalama eğriyi çizer. **Işık eğrisini düzenleme:** *Aykırı noktaları at (σ)*, *Zamanda grupla (dk)*, *Tıklayarak nokta sil* (sonra grafikte bir noktaya tıklayın), *Akı ↔ kadir* ve *Düzenlemeleri geri al*. Periyot arama ve frekans analizi düzenlenmiş eğriyi kullanır. *Aykırı noktaları at* her noktayı zamandaki komşularıyla (periyot bulunduktan sonra katlanmış eğrideki komşularıyla da) karşılaştırır; tutulmalar ve zonklamalar silinmez. **Hatalar:** ışık eğrisinde varsa (Fotometri penceresinden, TESS / Kepler / ZTF / AAVSO indirmelerinden ya da CSV dosyasının üçüncü sütunundan), hata çubukları olarak çizilir, her düzenlemeyi izler (aykırı noktalar, gruplama — her ortalamanın hatası —, silinen noktalar, akı ↔ kadir) ve Lomb–Scargle ile BLS aramalarını 1/σ² ile ağırlıklandırır; **Kaydet** onları üçüncü sütun olarak yazar.

## Frekans analizi {#lightcurves-frequency-analysis}
Birden çok modlu zonklayan yıldızlar için (δ Scuti, γ Dor, β Cep), Period04 gibi. **En yüksek frekansı** (gün başına çevrim) girin ve **Frekansları analiz et**'e basın:

1. Genlik spektrumu (düzensiz örnekleme için Deeming Fourier dönüşümü) hesaplanır.
2. En yüksek tepe sinüs olarak fit edilir, çıkarılır (**prewhitening**) ve artıklarda yeniden aranır.
3. Her yeni frekans öncekilerle birlikte fit edilir (frekans, genlik, evre hepsi serbest).
4. Sonraki tepenin **S/G**'si (genliği / ±1 c/g içindeki ortalama artık genlik) sınırın altına düşünce durur; Breger ölçütü 4'tür.

Tablo her frekansı, periyodu, genliği ve evreyi hatalarıyla (Montgomery & O'Donoghue 1999) ve S/G ile verir. Grafikler özgün spektrumu, S/G sınırıyla artık spektrumu ve **spektral pencereyi** gösterir: pencerede 1 c/g'de tepe varsa günlük boşluklar her gerçek frekansın ±1 c/g'sinde takma (alias) üretir; bir frekansa inanmadan önce takmasıyla karşılaştırın. **CLEAN uygulanmış spektrumu da göster** işaretlenirse bu takmalar giderilmiş spektrum da çizilir (CLEAN, Roberts, Lehár ve Dreher 1987): gerçek frekans kalır, takmaları düşer.

**Maksimum zamanları** verinin kapsadığı her çevrim için ölçülür (fit edilen eğrinin her maksimumu çevresinde parabol); ışık eğrisi kadir ise *Değerler kadir* kutusunu işaretleyin. **Maksimumları O-C diyagramına gönder** onları O-C listesine ekler.

## O-C diyagramı (O−C penceresi) {#lightcurves-o-c-diagram-o}
O-C (gözlenen eksi hesaplanan), minimum zamanlarının sabit bir periyottan nasıl saptığını gösterir.

Pencerenin aşamaları sol rayda yukarıdan aşağı sıralanır: **Minimumlar**, **Efemeris**, **Model**, **Belirsizlik** ve **Uyum ve rapor**.

1. **Minimumlar:** **minimum zamanlarını** her satıra bir tane olmak üzere yazın ya da yapıştırın: `zaman [hata] [I/II] [kaynak]` — ör. `2459876.43215 0.00021 I TESS`. Ya da **Dosya yükle…** (sütunları tanınmayan bir dosya, her sütunun ne tuttuğunu söylediğiniz bir pencere açar). Zamanlar BJD ya da HJD olabilir; karıştırmayın. Metnin altındaki tablo okunan her minimumu bir **Use** kutusu, ağırlığı ve yöntemiyle (CCD, pe, pg, vis) gösterir; **Yapıştır** minimumları başka yerden kopyalanmış metinle, örneğin bir makaledeki tabloyla değiştirir; **Yönteme göre ağırlık** görsel, fotografik ve elektronik minimumların ağırlıklarını 1, 3 ve 10 ile çarpar.
   **Veritabanlarından…** yayımlanmış minimum hizmetlerini kaynak gösterimleriyle listeler: **Getir** *Villanova Kepler EB kataloğu*nun (KIC numarasıyla) ve *BAV Lichtenknecker veritabanı*nın (yıldızın adıyla) minimumlarını alır; diğerleri için (VarAstro, AAVSO'daki B. Nelson O−C dosyaları, Kreiner'in öğeleri, TIDAK) **Sayfayı aç** web sayfalarını açar. Alınan minimumlar kaynaklarıyla eklenir; listede zaten olan (aynı tür, 0,002 gün içinde) yeniden eklenmez. Listeniz BJD_TDB ise HJD zamanları yıldızın koordinatlarıyla dönüştürülür (önce **Bul**'a basın); dönüştürülemeyen bir minimum eklenmez ve satır nedenini söyler.
2. **Efemeris:** bir **Referans T0** ve **Periyot (gün)** verin: her minimumun çevrimi bunlardan hesaplanır.
   Ya da **Yıldız** kutusuna yıldızın adını yazıp **Bul**'a basın: T0 ve periyot AAVSO VSX'ten gelir. T0 boş kalırsa ilk birincil minimum kullanılır. **Katalog efemerisinden beri ne değişti?** en yeni minimumları bulunan efemerisle karşılaştırır ve planlama için hâlâ iyi olup olmadığını söyler.
3. **Model:** **Doğrusal efemeris** ya da **İkinci derece (periyot değişimi)** (ya da sonraki bölümdeki bir model) seçin, sonra **Uyum ve rapor** aşamasında **Fit et ve O-C çiz**'e basın. **Sonuçları dışa aktar (CSV / LaTeX)…** uydurulan değerleri 1σ hatalarıyla, makaledeki gibi yuvarlanmış olarak ve modeli adlandıran bir başlıkla yazar; **Minimum tablosu…** son uydurmanın her minimumunu çevrimi, O−C'si ve artığıyla listeler.

Sonuç yeni T0 ve P'yi hatalarıyla verir; ikinci derece fit ayrıca saniye/yıl olarak periyot değişim hızı dP/dt'yi ve indirgenmiş χ²'yi verir. Birincil minimumlar daire, ikinciller kare ile çizilir; alttaki grafik artıkları gösterir. **Seçileni dışarıda bırak** tabloda ya da diyagramda seçilen minimumları fitin dışına alır (içi boş çizilir); **Seçileni geri getir** onları geri koyar.

Doğrusal ya da ikinci derece bir fitten sonra:
- **Efemer'i Planlama'ya gönder** yıldızı, uydurulan efemerisle, en son çevrime taşınmış olarak bir Planlama hedefi yapar (ikinci derece fitte o andaki periyotla).
- **Konumumdaki sonraki minimumlar** önümüzdeki 30 gecenin, profilinizdeki konumdan (Ayarlar → Profiller; yükseklik sınırı: profilin ufku, yoksa 20°) gözlenebilen minimumlarını UTC zamanı, yüksekliği ve fitten gelen belirsizliğiyle listeler; yıldızın koordinatları için **Bul** gerekir. Tabloyu kopyalamak ya da dışa aktarmak için sağ tıklayın.

**Dosya → Kayıtlı bir uydurmayı aç…** projenin günlüğünde saklanan bir üçüncü cisim ya da apsidal uydurmayı köşe grafiğiyle, yeniden örneklemeden tekrar gösterir.

## Üçüncü cisim ve apsidal hareket {#lightcurves-third-body-apsidal-motion}
- **Üçüncü cisim (ışık-zaman etkisi):** örten çift üçüncü bir yıldızla ortak kütle merkezi etrafında döner; örtmeler bu yörünge boyunca erken ve geç gelir (Irwin 1952). Başlangıç değeri gerekmez: yörünge, dış merkezli olanlar da, minimumların ortanca aralığının iki katından (en az zaman aralıklarının 1/50'si) zaman aralıklarının üç katına kadar üçüncü cisim periyotlarında aranır, sonra en küçük karelerle iyileştirilir. Fit üçüncü cismin periyodunu P3 (yıl), yarı genliği A (dakika), dış merkezliliği e, ω açısını ve üçüncü yıldızın kütlesi için alt sınır olan kütle fonksiyonunu f(m3) verir. Birden fazla P3'e yayılmış en az 8 minimum gerekir.
- **Apsidal hareket:** dış merkezli yörüngede apsis çizgisi döner; birincil ve ikincil minimumlar zıt yönlerde salınır. İki türü de (I ve II), her birinden en az üç tane girin; fit e'yi, 0. çevrimdeki ω'yı, dω/dE'yi (çevrim başına derece) ve apsidal periyodu U (yıl) verir. Minimum zamanları her dış merkezlilik için tam olarak hesaplanır (Lacy 1992); yörünge kenardan görülür alınır (i = 90°: pencerede eğim alanı yoktur).
- **MCMC belirsizlikleri:** bu iki modelde kutuyu işaretlerseniz fitten sonra bir Markov zinciri (diferansiyel evrim zincirleri) çalışır: e ve ω dahil her parametrenin, f(m3) ve U'nun %68 aralığı; parametreler birbirine bağlı olduğunda dürüst hatalar (OCFit'teki gibi). Birkaç saniye sürer; daha çok adım daha kararlı hatalar verir. Doğrusal ve kuadratik efemeris doğrusal problemlerdir; en küçük kareler hataları zaten kesindir, kutu kapalıdır.
- **Modelleri karşılaştır** (Model aşaması): doğrusal, ikinci ve üçüncü derece efemerisler, parçalı efemeris (bir periyot sıçraması) ve doğrusal efemeris üzerinde bir sinüs ile sönümlü bir sinüs, **Modeller** sekmesinde χ², χ²ᵣ, BIC, AIC ve ΔBIC ile yan yana. Tablonun altında: BIC'in hangi modeli tercih ettiği, parabolün F testi, s/yıl ve g/Myıl olarak dP/dt (zonklayan yıldızların maksimum O−C'si için birim) ve gözlemcilerin yazdığı biçimde güncellenmiş efemeris. Ağırlıklar hatalardan ya da yönteme göre gelir (görsel 1, fotoğrafik 3, elektronik 10); dayanıklı fit (Huber ya da 3σ ayıklama) aykırı noktaların efemerisleri çekmesini önler. Düz sinüsü yenen sönümlü bir sinüs, değişimin tam periyodik olmadığını söyler: üçüncü cisimden çok bir manyetik çevrim.
- **Periyodogram** sekmesi: her fitten sonra artıklarının periyodogramı ve yanlış alarm olasılığıyla en yüksek tepesi. **En yüksek tepeyi ışık-zaman etkisi olarak fit et**, periyodu bu tepe çevresinde aranan bir üçüncü cisim fit eder.
- **Manyetik çevrim (Applegate)…**: dalgayı etkin yıldızın manyetik çevrimi yapabilir mi (Applegate 1992)? Yıldızın kütlesini, yarıçapını, sıcaklığını, ışınım gücünü ve çiftin ayrıklığını yazın; üçüncü cismin (ya da sinüsün) yarı genliği ve periyodundan gereken enerjiyi yıldızın bir çevrimde yaydığıyla karşılaştırır (Tian vd. 2009; Völschow vd. 2016'nın iki bölgeli modeli) ve enerji bakımından mümkün olup olmadığını söyler.

## O-C diyagramını okumak {#lightcurves-reading-o-c-diagram}
- Eğimli düz bir çizgi: periyot biraz yanlış — fit onu düzeltir.
- Bir parabol: periyot değişiyor (kütle aktarımı, manyetik etkinlik, açısal momentum kaybı).
- Bir dalga: üçüncü bir cismin ışık yolu zaman etkisi ya da apsidal hareket (dış merkezli sistemlerde birincil ve ikincil minimumların zıt yönde kayması).
- Hatalar önemlidir: hatası verilmeyen minimumlar eşit ağırlık alır.

## Deneyin (alıştırma verisi) {#lightcurves-try-it-practice}
**Yardım → İlk gece için alıştırma verisi…** seçtiğiniz klasöre bu bölüm için iki dosya daha yazar:

1. `pulsator.csv` — iki frekansta zonklayan bir yıldızın 27 günü. Işık eğrileri → Frekans analizinde açıp
   çalıştırın: bulunan ilk frekans **8,123 c/g** (genlik 10 mmag), ikincisi **11,470 c/g**.
2. `minima.txt` — periyodu 0,8123456 g olan bir örten çiftin 12 yıllık birincil minimumları. O−C penceresinde
   T0 = 2455000,1234 ve bu periyotla yükleyin, Üçüncü cisim'i seçip fit edin: üçüncü cismin periyodu yaklaşık
   **2900 gün**, ışık-yolu-zamanı genliği yaklaşık **0,005 g** (7 dakika) çıkar. Ya da Doğrusal efemeris ile fit
   edin: **Periyodogram** sekmesinin en yüksek tepesi 2900 gün dolayındadır; **En yüksek tepeyi ışık-zaman etkisi
   olarak fit et** aynı üçüncü cismi verir.

Bu sayıları buluyorsanız adımlar makinenizde olması gerektiği gibi çalışıyor.

