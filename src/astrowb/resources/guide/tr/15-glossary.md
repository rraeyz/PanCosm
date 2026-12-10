# Sözlük
Programın astronomi terimleri, her biri bir cümleyle. Türkçe rehber ve arayüz her biri için tek bir sabit sözcük kullanır (`resources/i18n/glossary.toml` listesi). Ayraç içinde İngilizcesi.

## Gökcisimleri {#glossary-objects}
- **değişen yıldız** (variable star) — parlaklığı zamanla değişen yıldız. {#glossary-variable-star}
- **örten çift** (eclipsing binary) — yörüngesini neredeyse yandan gördüğümüz, bu yüzden yıldızları sırayla birbirinin önünden geçen çift yıldız. {#glossary-eclipsing-binary}
- **ötegezegen** (exoplanet) — Güneş'ten başka bir yıldızın çevresinde dolanan gezegen. {#glossary-exoplanet}
- **asteroit** (asteroid) — Güneş'in çevresinde dolanan küçük kayalık cisim. {#glossary-asteroid}
- **kuyruklu yıldız** (comet) — Güneş'in çevresinde dolanan, Güneş'e yaklaşınca saç ve kuyruk geliştiren buzlu cisim. {#glossary-comet}

## Aletler ve gözlem {#glossary-instruments-observing}
- **teleskop** (telescope) — gökyüzünün ışığını toplayıp görüntü oluşturan optik. {#glossary-telescope}
- **kundak** (mount) — teleskobu yönelten ve gökyüzünün dönüşünü izleyen motorlu taşıyıcı. {#glossary-mount}
- **odaklayıcı** (focuser) — yıldızları keskin odağa getirmek için kamerayı ya da bir optik parçayı oynatan düzenek. {#glossary-focuser}
- **filtre tekerleği** (filter wheel) — kameranın önüne birkaç renk filtresinden birini getiren tekerlek. {#glossary-filter-wheel}
- **kamera** (camera) — görüntüyü kaydeden dedektör, genellikle bir CCD ya da CMOS yonga. {#glossary-camera}
- **kubbe** (dome) — teleskobun içinden baktığı yarıklı, dönen çatı. {#glossary-dome}
- **kılavuzlama** (guiding) — poz sırasında bir yıldızı izleyerek kundağın izlemesini düzeltmek. {#glossary-guiding}
- **kılavuz yıldızı** (guide star) — kılavuzlamanın izlediği yıldız. {#glossary-guide-star}
- **odak uzunluğu** (focal length) — teleskobun ışığı odakladığı uzaklık; piksel boyuyla birlikte piksel ölçeğini belirler. {#glossary-focal-length}
- **piksel ölçeği** (pixel scale) — bir pikselin gökyüzünde kapladığı açı, piksel başına yay saniyesi. {#glossary-pixel-scale}
- **poz** (exposure) — kameranın, poz süresiyle birlikte bir kaydı. {#glossary-exposure}
- **örtücü** (shutter) — kameraya giden ışık yolunu açıp kapayan parça. {#glossary-shutter}
- **seeing** (seeing) — çalkantılı havanın yıldız görüntülerini bulanıklaştırması; yıldızların FWHM'siyle ölçülür. {#glossary-seeing}
- **sintilasyon** (scintillation) — havanın yol açtığı hızlı parlaklık titremesi; parlak yıldızların fotometrisinde bir gürültü. {#glossary-scintillation}
- **hava kütlesi** (airmass) — ışığın geçtiği hava yolunun tepe noktasına göre uzunluğu (başucunda 1, 30° yükseklikte yaklaşık 2). {#glossary-airmass}
- **yükseklik** (altitude) — bir cismin ufkun üstündeki açısı. {#glossary-altitude}
- **azimut** (azimuth) — bir cismin ufuk boyunca yönü, kuzeyden doğuya doğru ölçülür. {#glossary-azimuth}
- **meridyen** (meridian) — gökyüzünde kutuplardan ve başucundan geçen, cismin en yükseğe çıktığı çizgi. {#glossary-meridian}
- **alacakaranlık** (twilight) — gün batımı (ya da doğumu) ile Güneş'in ufkun 18° altına inmesi arasındaki, gökyüzünün hâlâ aydınlık olduğu zaman. {#glossary-twilight}
- **sağ açıklık** (right ascension) — gökyüzünde boylam gibi doğu–batı koordinatı. {#glossary-right-ascension}
- **dik açıklık** (declination) — gökyüzünde enlem gibi kuzey–güney koordinatı. {#glossary-declination}

## Kalibrasyon ve görüntüler {#glossary-calibration-images}
- **bias** (bias) — sıfır süreli poz: kameranın elektronik ötelemesi; her kareden çıkarılır. {#glossary-bias}
- **dark kare** (dark frame) — örtücü kapalıyken alınan, karanlık akımı kaydeden poz. {#glossary-dark-frame}
- **karanlık akım** (dark current) — yonganın kendi ısısıyla ürettiği sinyal; poz süresi ve sıcaklıkla artar. {#glossary-dark-current}
- **flat** (flat) — düzgün aydınlatılmış bir alanın pozu: piksellerin eşit olmayan duyarlılığını, optiğin tozunu ve kenar kararmasını kaydeder. {#glossary-flat}
- **master kare** (master) — birçok bias, dark ya da flat karenin daha az gürültülü tek bir karede birleşimi. {#glossary-master}
- **kalibrasyon karesi** (calibration frame) — bilim karelerini düzeltmekte kullanılan bias, dark ya da flat kare. {#glossary-calibration-frame}
- **bilim karesi** (science frame) — gözlediğiniz cismin pozu. {#glossary-science-frame}
- **okuma gürültüsü** (read noise) — yonganın okunmasının eklediği, her pikselde ve pozda aynı olan gürültü. {#glossary-read-noise}
- **kazanç** (gain) — ADU başına elektron sayısı. {#glossary-gain}
- **ADU** (ADU) — kameranın yazdığı sayıların birimi (analog-sayısal birim). {#glossary-adu}
- **doyma** (saturation) — bir pikselin üstünde daha fazla ışık kaydetmediği, değerinin yanlış olduğu düzey. {#glossary-saturation}
- **doğrusallık** (linearity) — kaydedilen değerin alınan ışığı ne kadar yakından izlediği; doyma yakınında bozulur. {#glossary-linearity}
- **sıcak piksel** (hot pixel) — karanlık akımı ötekilerden çok yüksek olan piksel. {#glossary-hot-pixel}
- **kozmik ışın** (cosmic ray) — yongaya çarpıp tek bir karede keskin, parlak bir nokta ya da çizgi bırakan parçacık. {#glossary-cosmic-ray}
- **uydu izi** (satellite trail) — bir uydunun kare boyunca bıraktığı çizgi. {#glossary-satellite-trail}
- **üst üste toplama** (stack) — hizalanmış birçok karenin daha derin tek bir görüntüde birleştirilmesi. {#glossary-stack}
- **drizzle** (drizzle) — kareleri daha ince bir piksel ızgarasına birleştirip ayrıntılarını daha çok koruyan yöntem. {#glossary-drizzle}
- **mozaik** (mosaic) — daha geniş bir alanı kaplamak için yan yana birleştirilen kareler. {#glossary-mosaic}
- **plaka çözme** (plate solving) — bir karenin yıldızlarını bir katalogla eşleştirerek karenin gökyüzünde nereye baktığını bulmak. {#glossary-plate-solving}
- **WCS** (WCS) — FITS başlığındaki, pikselleri gök koordinatlarına çeviren dünya koordinat sistemi. {#glossary-wcs}
- **astrometri** (astrometry) — gökyüzündeki konumların ölçülmesi. {#glossary-astrometry}
- **FWHM** (FWHM) — bir yıldız görüntüsünün yarı yükseklikteki tam genişliği, keskinliğinin ölçüsü. {#glossary-fwhm}
- **PSF** (PSF) — nokta yayılım işlevi: bir ışık noktasının görüntüde aldığı biçim. {#glossary-psf}

## Fotometri {#glossary-photometry-terms}
- **fotometri** (photometry) — cisimlerin parlaklığının ölçülmesi. {#glossary-photometry}
- **diferansiyel fotometri** (differential photometry) — bir yıldızı aynı karedeki başka yıldızlara göre ölçmek; böylece hava ve bulutların etkisi birbirini götürür. {#glossary-differential-photometry}
- **açıklık** (aperture) — ışığı toplanan, yıldızın çevresindeki daire. {#glossary-aperture}
- **gök halkası** (sky annulus) — açıklığın çevresinde gök düzeyinin ölçüldüğü halka. {#glossary-sky-annulus}
- **arka plan** (background) — yıldızın altındaki gökyüzü ışığı; akısından çıkarılır. {#glossary-background}
- **merkez** (centroid) — bir yıldız görüntüsünün ışıkla ağırlıklı merkezi. {#glossary-centroid}
- **akı** (flux) — bir cisimden alınan ışık; burada açıklıkta toplanan ADU ya da elektron. {#glossary-flux}
- **kadir** (magnitude) — astronominin logaritmik parlaklık ölçeği: 5 kadir 100 kat demektir, büyük değer daha sönük demektir. {#glossary-magnitude}
- **karşılaştırma yıldızı** (comparison star) — hedefin ona göre ölçüldüğü, parlaklığı sabit yıldız. {#glossary-comparison-star}
- **kontrol yıldızı** (check star) — karşılaştırma yıldızının değişmediğini göstermek için hedef gibi ölçülen ikinci sabit yıldız. {#glossary-check-star}
- **standart yıldız** (standard star) — kadirleri doğru olarak yayımlanmış, ölçümleri standart sisteme taşımakta kullanılan yıldız. {#glossary-standard-star}
- **standart alan** (standard field) — birçok standart yıldızın bulunduğu alan. {#glossary-standard-field}
- **sıfır noktası** (zero point) — aletsel kadirleri standart kadirlere çeviren sabit. {#glossary-zero-point}
- **renk terimi** (colour term) — filtrenizle kameranızın standart sistemden farkının, yıldızın rengiyle orantılı düzeltmesi. {#glossary-colour-term}
- **sönümleme** (extinction) — yıldız ışığının havada sönükleşmesi; hava kütlesiyle artar. {#glossary-extinction}
- **sinyal/gürültü** (signal-to-noise) — akının hatasına oranı; tersi kabaca kadir cinsinden hatadır. {#glossary-signal-to-noise}

## Zaman ve ışık eğrileri {#glossary-time-light-curves}
- **ışık eğrisi** (light curve) — parlaklığın zamana göre değişimi. {#glossary-light-curve}
- **Jülyen günü** (Julian date) — astronomik zamanlar için kullanılan sürekli gün sayımı. {#glossary-julian-date}
- **UTC** (UTC) — saatlerin ve çoğu kamera başlığının sivil zaman ölçeği. {#glossary-utc}
- **barisentrik** (barycentric) — Güneş Sistemi'nin kütle merkezine göre; böylece Dünya'nın hareketi zamanları kaydırmaz. {#glossary-barycentric}
- **güneş merkezli** (heliocentric) — Güneş'in merkezine göre; barisentriğin eski bir yaklaşımı. {#glossary-heliocentric}
- **BJD** (BJD) — barisentrik Jülyen günü, zamanlamaların zaman ölçeği (BJD_TDB). {#glossary-bjd}
- **HJD** (HJD) — güneş merkezli Jülyen günü. {#glossary-hjd}
- **periyot** (period) — düzenli bir değişimin kendini yinelediği süre. {#glossary-period}
- **evre** (phase) — periyot içindeki konum, 0'dan 1'e. {#glossary-phase}
- **frekans** (frequency) — günde çevrim sayısı, periyodun tersi. {#glossary-frequency}
- **genlik** (amplitude) — bir değişimin büyüklüğü, ortalamasından tepesine. {#glossary-amplitude}
- **periyodogram** (periodogram) — periyodik bir sinyalin denenen periyotlara ya da frekanslara göre gücü. {#glossary-periodogram}
- **yanlış alarm olasılığı** (false-alarm probability) — yalnız gürültünün bulunan tepe kadar yüksek bir tepe oluşturma olasılığı. {#glossary-false-alarm-probability}
- **önbeyazlatma** (prewhitening) — bir sonrakini aramak için bulunan frekansı veriden çıkarmak. {#glossary-prewhitening}
- **minimum zamanı** (time of minimum) — bir tutulmanın en düşük parlaklık anı. {#glossary-time-of-minimum}
- **birincil minimum** (primary minimum) — örten çiftin daha derin tutulması. {#glossary-primary-minimum}
- **ikincil minimum** (secondary minimum) — daha sığ tutulma; dairesel yörüngede birincilden yarım periyot sonra. {#glossary-secondary-minimum}
- **efemer** (ephemeris) — minimum ya da geçiş zamanlarını öngören formül: bir başlangıç zamanı ve bir periyot. {#glossary-ephemeris}
- **O−C** (O−C) — gözlenen eksi hesaplanan: ölçülen bir zamanla efemerin öngörüsü arasındaki fark. {#glossary-o-c}
- **üçüncü cisim** (third body) — yörüngesi çifti ileri geri taşıyan, bu yüzden tutulmalarını erken ve geç getiren görünmeyen eş. {#glossary-third-body}
- **apsidal hareket** (apsidal motion) — dışmerkez bir yörüngenin yavaşça dönmesi; ikincil minimumu birincile göre kaydırır. {#glossary-apsidal-motion}
- **tutulma** (eclipse) — çiftin bir yıldızının ötekinin önünden geçmesi. {#glossary-eclipse}
- **geçiş** (transit) — bir gezegenin yıldızının önünden geçmesi. {#glossary-transit}
- **geçiş ortası** (mid-transit) — bir geçişin orta zamanı. {#glossary-mid-transit}
- **örtülme** (occultation) — gezegenin yıldızının arkasına geçmesi. {#glossary-occultation}
- **derinlik** (depth) — bir tutulmanın ya da geçişin en derin noktasında yitirilen ışık. {#glossary-depth}
- **süre** (duration) — bir tutulmanın ya da geçişin başından sonuna geçen zaman. {#glossary-duration}
- **kenar kararması** (limb darkening) — yıldız diskinin kenarında daha karanlık olması; geçişin tabanını yuvarlar. {#glossary-limb-darkening}

## Tayfçeker ve tayflar {#glossary-spectroscopy}
- **tayf** (spectrum) — bir cismin ışığının dalga boyuna göre açılmış hâli. {#glossary-spectrum}
- **dalga boyu** (wavelength) — ışığın renginin uzunluk olarak verilişi, ångström ya da nanometre. {#glossary-wavelength}
- **dağılma** (dispersion) — tayfın bir pikselinin kapladığı dalga boyu aralığı. {#glossary-dispersion}
- **ayırma gücü** (resolving power) — R = λ/Δλ, bir tayfçekerin ayırabildiği en ince dalga boyu ayrıntısı. {#glossary-resolving-power}
- **yarık** (slit) — tek bir cismin ışığını tayfçekere alan dar açıklık. {#glossary-slit}
- **uzun yarık** (long slit) — yarık boyunca tek bir tayf veren, uzun yarıklı tayfçeker. {#glossary-long-slit}
- **eşel** (echelle) — tayfı yongada üst üste dizilmiş birçok sıraya bölen, ayırma gücü yüksek tayfçeker. {#glossary-echelle}
- **ark lambası** (arc lamp) — çizgileri dalga boylarını kalibre eden, bilinen bir gazın lambası. {#glossary-arc-lamp}
- **ark çizgisi** (arc line) — ark lambasının bir salma çizgisi. {#glossary-arc-line}
- **çizgi listesi** (line list) — ark lambası çizgilerinin dalga boyu tablosu. {#glossary-line-list}
- **dalga boyu çözümü** (wavelength solution) — piksel konumunu dalga boyuna çeviren formül. {#glossary-wavelength-solution}
- **süreklilik** (continuum) — tayfın çizgilerin altındaki düzgün bölümü. {#glossary-continuum}
- **salma** (emission) — bir çizgide sürekliliğin üstüne eklenen ışık. {#glossary-emission}
- **eşdeğer genişlik** (equivalent width) — bir çizginin gücü: aynı alana sahip süreklilik şeridinin genişliği. {#glossary-equivalent-width}
- **tellürik** (telluric) — Dünya'nın havasından gelen: tayftaki su ve oksijen soğurma çizgileri. {#glossary-telluric}
- **dikine hız** (radial velocity) — bir cismin bize doğru ya da bizden uzağa hızı; çizgilerinin Doppler kaymasından ölçülür. {#glossary-radial-velocity}
- **çapraz ilinti** (cross-correlation) — bir şablonu tayf boyunca kaydırıp en iyi uyumu bularak kaymayı ölçmek. {#glossary-cross-correlation}
- **çift çizgili** (double-lined) — tayfında iki yıldızın da çizgileri görünen çift. {#glossary-double-lined}
- **tayf türü** (spectral type) — yıldızın tayfına göre, sıcaklığını izleyen sınıfı (O B A F G K M). {#glossary-spectral-type}
- **ışınım sınıfı** (luminosity class) — yıldızın büyüklüğüne ve parlaklığına göre sınıfı (I süperdevlerden V cücelere). {#glossary-luminosity-class}
- **küp** (cube) — veri küpü: her pikselinde bir tayf bulunan görüntü. {#glossary-cube}
- **spaksel** (spaxel) — veri küpünün bir uzaysal pikseli. {#glossary-spaxel}

## Uydurma ve yörüngeler {#glossary-fitting-orbits}
- **en küçük kareler** (least squares) — ağırlıklı artıkların karelerinin toplamını en küçük yaparak bir model uydurmak. {#glossary-least-squares}
- **artıklar** (residuals) — veri eksi uydurulan model. {#glossary-residuals}
- **belirsizlik** (uncertainty) — bir değerin hatası: büyük olasılıkla içinde bulunduğu aralık. {#glossary-uncertainty}
- **standart sapma** (standard deviation) — değerlerin ortalamaları çevresindeki yayılımı. {#glossary-standard-deviation}
- **rms** (rms) — karelerin ortalamasının karekökü, burada artıkların. {#glossary-rms}
- **ağırlık** (weight) — bir noktanın uydurmada ne kadar sayıldığı; genellikle hatasının karesinin tersi. {#glossary-weight}
- **aykırı nokta** (outlier) — ötekilerden ya da modelden çok uzak bir nokta. {#glossary-outlier}
- **kırpma** (clipping) — ortalamadan belirli sayıda standart sapmadan uzak noktaları dışarıda bırakmak; hiçbiri kalmayana dek yinelenir. {#glossary-clipping}
- **MCMC** (MCMC) — Markov zinciri Monte Carlo: her parametrenin belirsizliğini vermek için birçok parametre takımını olasılıklarıyla orantılı çekmek. {#glossary-mcmc}
- **Markov zinciri** (Markov chain) — her çekilişin yalnızca bir öncekine bağlı olduğu çekilişler dizisi. {#glossary-markov-chain}
- **önsel** (prior) — veriden önce bir parametre için varsayılan. {#glossary-prior}
- **sonsal** (posterior) — veri ve önsel verildiğinde parametrelerin olasılığı. {#glossary-posterior}
- **yörünge** (orbit) — bir cismin başka bir cismin çevresindeki yolu. {#glossary-orbit}
- **eğim** (inclination) — yörüngenin gökyüzüne göre eğikliği (yandan görülünce 90°). {#glossary-inclination}
- **dışmerkezlik** (eccentricity) — bir yörüngenin çemberden ne kadar uzak olduğu (çember için 0). {#glossary-eccentricity}
- **yarı büyük eksen** (semi-major axis) — eliptik bir yörüngenin uzun ekseninin yarısı. {#glossary-semi-major-axis}
