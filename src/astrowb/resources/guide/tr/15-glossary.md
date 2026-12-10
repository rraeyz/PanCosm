# Sözlük
Programın astronomi terimleri, her biri bir cümleyle. Türkçe rehber ve arayüz her biri için tek bir sabit sözcük kullanır (`resources/i18n/glossary.toml` listesi). Ayraç içinde İngilizcesi.

## Gökcisimleri {#glossary-objects}
- **değişen yıldız** (variable star) — parlaklığı zamanla değişen yıldız.
- **örten çift** (eclipsing binary) — yörüngesini neredeyse yandan gördüğümüz, bu yüzden yıldızları sırayla birbirinin önünden geçen çift yıldız.
- **ötegezegen** (exoplanet) — Güneş'ten başka bir yıldızın çevresinde dolanan gezegen.
- **asteroit** (asteroid) — Güneş'in çevresinde dolanan küçük kayalık cisim.
- **kuyruklu yıldız** (comet) — Güneş'in çevresinde dolanan, Güneş'e yaklaşınca saç ve kuyruk geliştiren buzlu cisim.

## Aletler ve gözlem {#glossary-instruments-observing}
- **teleskop** (telescope) — gökyüzünün ışığını toplayıp görüntü oluşturan optik.
- **kundak** (mount) — teleskobu yönelten ve gökyüzünün dönüşünü izleyen motorlu taşıyıcı.
- **odaklayıcı** (focuser) — yıldızları keskin odağa getirmek için kamerayı ya da bir optik parçayı oynatan düzenek.
- **filtre tekerleği** (filter wheel) — kameranın önüne birkaç renk filtresinden birini getiren tekerlek.
- **kamera** (camera) — görüntüyü kaydeden dedektör, genellikle bir CCD ya da CMOS yonga.
- **kubbe** (dome) — teleskobun içinden baktığı yarıklı, dönen çatı.
- **kılavuzlama** (guiding) — poz sırasında bir yıldızı izleyerek kundağın izlemesini düzeltmek.
- **kılavuz yıldızı** (guide star) — kılavuzlamanın izlediği yıldız.
- **odak uzunluğu** (focal length) — teleskobun ışığı odakladığı uzaklık; piksel boyuyla birlikte piksel ölçeğini belirler.
- **piksel ölçeği** (pixel scale) — bir pikselin gökyüzünde kapladığı açı, piksel başına yay saniyesi.
- **poz** (exposure) — kameranın, poz süresiyle birlikte bir kaydı.
- **örtücü** (shutter) — kameraya giden ışık yolunu açıp kapayan parça.
- **seeing** (seeing) — çalkantılı havanın yıldız görüntülerini bulanıklaştırması; yıldızların FWHM'siyle ölçülür.
- **sintilasyon** (scintillation) — havanın yol açtığı hızlı parlaklık titremesi; parlak yıldızların fotometrisinde bir gürültü.
- **hava kütlesi** (airmass) — ışığın geçtiği hava yolunun tepe noktasına göre uzunluğu (başucunda 1, 30° yükseklikte yaklaşık 2).
- **yükseklik** (altitude) — bir cismin ufkun üstündeki açısı.
- **azimut** (azimuth) — bir cismin ufuk boyunca yönü, kuzeyden doğuya doğru ölçülür.
- **meridyen** (meridian) — gökyüzünde kutuplardan ve başucundan geçen, cismin en yükseğe çıktığı çizgi.
- **alacakaranlık** (twilight) — gün batımı (ya da doğumu) ile Güneş'in ufkun 18° altına inmesi arasındaki, gökyüzünün hâlâ aydınlık olduğu zaman.
- **sağ açıklık** (right ascension) — gökyüzünde boylam gibi doğu–batı koordinatı.
- **dik açıklık** (declination) — gökyüzünde enlem gibi kuzey–güney koordinatı.

## Kalibrasyon ve görüntüler {#glossary-calibration-images}
- **bias** (bias) — sıfır süreli poz: kameranın elektronik ötelemesi; her kareden çıkarılır.
- **dark kare** (dark frame) — örtücü kapalıyken alınan, karanlık akımı kaydeden poz.
- **karanlık akım** (dark current) — yonganın kendi ısısıyla ürettiği sinyal; poz süresi ve sıcaklıkla artar.
- **flat** (flat) — düzgün aydınlatılmış bir alanın pozu: piksellerin eşit olmayan duyarlılığını, optiğin tozunu ve kenar kararmasını kaydeder.
- **master kare** (master) — birçok bias, dark ya da flat karenin daha az gürültülü tek bir karede birleşimi.
- **kalibrasyon karesi** (calibration frame) — bilim karelerini düzeltmekte kullanılan bias, dark ya da flat kare.
- **bilim karesi** (science frame) — gözlediğiniz cismin pozu.
- **okuma gürültüsü** (read noise) — yonganın okunmasının eklediği, her pikselde ve pozda aynı olan gürültü.
- **kazanç** (gain) — ADU başına elektron sayısı.
- **ADU** (ADU) — kameranın yazdığı sayıların birimi (analog-sayısal birim).
- **doyma** (saturation) — bir pikselin üstünde daha fazla ışık kaydetmediği, değerinin yanlış olduğu düzey.
- **doğrusallık** (linearity) — kaydedilen değerin alınan ışığı ne kadar yakından izlediği; doyma yakınında bozulur.
- **sıcak piksel** (hot pixel) — karanlık akımı ötekilerden çok yüksek olan piksel.
- **kozmik ışın** (cosmic ray) — yongaya çarpıp tek bir karede keskin, parlak bir nokta ya da çizgi bırakan parçacık.
- **uydu izi** (satellite trail) — bir uydunun kare boyunca bıraktığı çizgi.
- **üst üste toplama** (stack) — hizalanmış birçok karenin daha derin tek bir görüntüde birleştirilmesi.
- **drizzle** (drizzle) — kareleri daha ince bir piksel ızgarasına birleştirip ayrıntılarını daha çok koruyan yöntem.
- **mozaik** (mosaic) — daha geniş bir alanı kaplamak için yan yana birleştirilen kareler.
- **plaka çözme** (plate solving) — bir karenin yıldızlarını bir katalogla eşleştirerek karenin gökyüzünde nereye baktığını bulmak.
- **WCS** (WCS) — FITS başlığındaki, pikselleri gök koordinatlarına çeviren dünya koordinat sistemi.
- **astrometri** (astrometry) — gökyüzündeki konumların ölçülmesi.
- **FWHM** (FWHM) — bir yıldız görüntüsünün yarı yükseklikteki tam genişliği, keskinliğinin ölçüsü.
- **PSF** (PSF) — nokta yayılım işlevi: bir ışık noktasının görüntüde aldığı biçim.

## Fotometri {#glossary-photometry}
- **fotometri** (photometry) — cisimlerin parlaklığının ölçülmesi.
- **diferansiyel fotometri** (differential photometry) — bir yıldızı aynı karedeki başka yıldızlara göre ölçmek; böylece hava ve bulutların etkisi birbirini götürür.
- **açıklık** (aperture) — ışığı toplanan, yıldızın çevresindeki daire.
- **gök halkası** (sky annulus) — açıklığın çevresinde gök düzeyinin ölçüldüğü halka.
- **arka plan** (background) — yıldızın altındaki gökyüzü ışığı; akısından çıkarılır.
- **merkez** (centroid) — bir yıldız görüntüsünün ışıkla ağırlıklı merkezi.
- **akı** (flux) — bir cisimden alınan ışık; burada açıklıkta toplanan ADU ya da elektron.
- **kadir** (magnitude) — astronominin logaritmik parlaklık ölçeği: 5 kadir 100 kat demektir, büyük değer daha sönük demektir.
- **karşılaştırma yıldızı** (comparison star) — hedefin ona göre ölçüldüğü, parlaklığı sabit yıldız.
- **kontrol yıldızı** (check star) — karşılaştırma yıldızının değişmediğini göstermek için hedef gibi ölçülen ikinci sabit yıldız.
- **standart yıldız** (standard star) — kadirleri doğru olarak yayımlanmış, ölçümleri standart sisteme taşımakta kullanılan yıldız.
- **standart alan** (standard field) — birçok standart yıldızın bulunduğu alan.
- **sıfır noktası** (zero point) — aletsel kadirleri standart kadirlere çeviren sabit.
- **renk terimi** (colour term) — filtrenizle kameranızın standart sistemden farkının, yıldızın rengiyle orantılı düzeltmesi.
- **sönümleme** (extinction) — yıldız ışığının havada sönükleşmesi; hava kütlesiyle artar.
- **sinyal/gürültü** (signal-to-noise) — akının hatasına oranı; tersi kabaca kadir cinsinden hatadır.

## Zaman ve ışık eğrileri {#glossary-time-light-curves}
- **ışık eğrisi** (light curve) — parlaklığın zamana göre değişimi.
- **Jülyen günü** (Julian date) — astronomik zamanlar için kullanılan sürekli gün sayımı.
- **UTC** (UTC) — saatlerin ve çoğu kamera başlığının sivil zaman ölçeği.
- **barisentrik** (barycentric) — Güneş Sistemi'nin kütle merkezine göre; böylece Dünya'nın hareketi zamanları kaydırmaz.
- **güneş merkezli** (heliocentric) — Güneş'in merkezine göre; barisentriğin eski bir yaklaşımı.
- **BJD** (BJD) — barisentrik Jülyen günü, zamanlamaların zaman ölçeği (BJD_TDB).
- **HJD** (HJD) — güneş merkezli Jülyen günü.
- **periyot** (period) — düzenli bir değişimin kendini yinelediği süre.
- **evre** (phase) — periyot içindeki konum, 0'dan 1'e.
- **frekans** (frequency) — günde çevrim sayısı, periyodun tersi.
- **genlik** (amplitude) — bir değişimin büyüklüğü, ortalamasından tepesine.
- **periyodogram** (periodogram) — periyodik bir sinyalin denenen periyotlara ya da frekanslara göre gücü.
- **yanlış alarm olasılığı** (false-alarm probability) — yalnız gürültünün bulunan tepe kadar yüksek bir tepe oluşturma olasılığı.
- **önbeyazlatma** (prewhitening) — bir sonrakini aramak için bulunan frekansı veriden çıkarmak.
- **minimum zamanı** (time of minimum) — bir tutulmanın en düşük parlaklık anı.
- **birincil minimum** (primary minimum) — örten çiftin daha derin tutulması.
- **ikincil minimum** (secondary minimum) — daha sığ tutulma; dairesel yörüngede birincilden yarım periyot sonra.
- **efemer** (ephemeris) — minimum ya da geçiş zamanlarını öngören formül: bir başlangıç zamanı ve bir periyot.
- **O−C** (O−C) — gözlenen eksi hesaplanan: ölçülen bir zamanla efemerin öngörüsü arasındaki fark.
- **üçüncü cisim** (third body) — yörüngesi çifti ileri geri taşıyan, bu yüzden tutulmalarını erken ve geç getiren görünmeyen eş.
- **apsidal hareket** (apsidal motion) — dışmerkez bir yörüngenin yavaşça dönmesi; ikincil minimumu birincile göre kaydırır.
- **tutulma** (eclipse) — çiftin bir yıldızının ötekinin önünden geçmesi.
- **geçiş** (transit) — bir gezegenin yıldızının önünden geçmesi.
- **geçiş ortası** (mid-transit) — bir geçişin orta zamanı.
- **örtülme** (occultation) — gezegenin yıldızının arkasına geçmesi.
- **derinlik** (depth) — bir tutulmanın ya da geçişin en derin noktasında yitirilen ışık.
- **süre** (duration) — bir tutulmanın ya da geçişin başından sonuna geçen zaman.
- **kenar kararması** (limb darkening) — yıldız diskinin kenarında daha karanlık olması; geçişin tabanını yuvarlar.

## Tayfçeker ve tayflar {#glossary-spectroscopy}
- **tayf** (spectrum) — bir cismin ışığının dalga boyuna göre açılmış hâli.
- **dalga boyu** (wavelength) — ışığın renginin uzunluk olarak verilişi, ångström ya da nanometre.
- **dağılma** (dispersion) — tayfın bir pikselinin kapladığı dalga boyu aralığı.
- **ayırma gücü** (resolving power) — R = λ/Δλ, bir tayfçekerin ayırabildiği en ince dalga boyu ayrıntısı.
- **yarık** (slit) — tek bir cismin ışığını tayfçekere alan dar açıklık.
- **uzun yarık** (long slit) — yarık boyunca tek bir tayf veren, uzun yarıklı tayfçeker.
- **eşel** (echelle) — tayfı yongada üst üste dizilmiş birçok sıraya bölen, ayırma gücü yüksek tayfçeker.
- **ark lambası** (arc lamp) — çizgileri dalga boylarını kalibre eden, bilinen bir gazın lambası.
- **ark çizgisi** (arc line) — ark lambasının bir salma çizgisi.
- **çizgi listesi** (line list) — ark lambası çizgilerinin dalga boyu tablosu.
- **dalga boyu çözümü** (wavelength solution) — piksel konumunu dalga boyuna çeviren formül.
- **süreklilik** (continuum) — tayfın çizgilerin altındaki düzgün bölümü.
- **salma** (emission) — bir çizgide sürekliliğin üstüne eklenen ışık.
- **eşdeğer genişlik** (equivalent width) — bir çizginin gücü: aynı alana sahip süreklilik şeridinin genişliği.
- **tellürik** (telluric) — Dünya'nın havasından gelen: tayftaki su ve oksijen soğurma çizgileri.
- **dikine hız** (radial velocity) — bir cismin bize doğru ya da bizden uzağa hızı; çizgilerinin Doppler kaymasından ölçülür.
- **çapraz ilinti** (cross-correlation) — bir şablonu tayf boyunca kaydırıp en iyi uyumu bularak kaymayı ölçmek.
- **çift çizgili** (double-lined) — tayfında iki yıldızın da çizgileri görünen çift.
- **tayf türü** (spectral type) — yıldızın tayfına göre, sıcaklığını izleyen sınıfı (O B A F G K M).
- **ışınım sınıfı** (luminosity class) — yıldızın büyüklüğüne ve parlaklığına göre sınıfı (I süperdevlerden V cücelere).
- **küp** (cube) — veri küpü: her pikselinde bir tayf bulunan görüntü.
- **spaksel** (spaxel) — veri küpünün bir uzaysal pikseli.

## Uydurma ve yörüngeler {#glossary-fitting-orbits}
- **en küçük kareler** (least squares) — ağırlıklı artıkların karelerinin toplamını en küçük yaparak bir model uydurmak.
- **artıklar** (residuals) — veri eksi uydurulan model.
- **belirsizlik** (uncertainty) — bir değerin hatası: büyük olasılıkla içinde bulunduğu aralık.
- **standart sapma** (standard deviation) — değerlerin ortalamaları çevresindeki yayılımı.
- **rms** (rms) — karelerin ortalamasının karekökü, burada artıkların.
- **ağırlık** (weight) — bir noktanın uydurmada ne kadar sayıldığı; genellikle hatasının karesinin tersi.
- **aykırı nokta** (outlier) — ötekilerden ya da modelden çok uzak bir nokta.
- **kırpma** (clipping) — ortalamadan belirli sayıda standart sapmadan uzak noktaları dışarıda bırakmak; hiçbiri kalmayana dek yinelenir.
- **MCMC** (MCMC) — Markov zinciri Monte Carlo: her parametrenin belirsizliğini vermek için birçok parametre takımını olasılıklarıyla orantılı çekmek.
- **Markov zinciri** (Markov chain) — her çekilişin yalnızca bir öncekine bağlı olduğu çekilişler dizisi.
- **önsel** (prior) — veriden önce bir parametre için varsayılan.
- **sonsal** (posterior) — veri ve önsel verildiğinde parametrelerin olasılığı.
- **yörünge** (orbit) — bir cismin başka bir cismin çevresindeki yolu.
- **eğim** (inclination) — yörüngenin gökyüzüne göre eğikliği (yandan görülünce 90°).
- **dışmerkezlik** (eccentricity) — bir yörüngenin çemberden ne kadar uzak olduğu (çember için 0).
- **yarı büyük eksen** (semi-major axis) — eliptik bir yörüngenin uzun ekseninin yarısı.
