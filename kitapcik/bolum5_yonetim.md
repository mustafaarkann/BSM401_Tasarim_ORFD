# BÖLÜM 5. PROJE YÖNETİMİ

Bu bölümde projenin nasıl yürütüldüğünü anlatıyoruz:
- İş-zaman çizelgesi.
- Görev dağılımı.
- Maliyet ve enerji analizi.
- Değişiklik yönetimi.
- Ticarileşme planı.

## 5.1. İş-Zaman Çizelgesi

TÜBİTAK 2209-A önerisinde projeyi altı aylık bir süre için üç iş paketine bölmüştük. Her iş paketi iki ay sürecekti:
- **İP1:** Veri hazırlığı ve temel model.
- **İP2:** Model eğitimi ve karşılaştırma.
- **İP3:** Güvenilirlik analizi ve gösterim.

Tasarım dersi kapsamında aynı iş paketlerini tek bir dönemde tamamladık. Uygulama kısmı (veri, eğitim, analiz) Aralık ayının ilk yarısında yoğunlaştı. Gerçekleşen çizelge Tablo 5.1'de verilmiştir.

**Tablo 5.1.** Gerçekleşen iş-zaman çizelgesi

| Tarih | İş | İş paketi | Çıktı |
|---|---|---|---|
| Ekim – Kasım 2026 | Konu seçimi, literatür taraması, TÜBİTAK 2209-A önerisinin hazırlanması | Hazırlık | Araştırma önerisi |
| 11–12 Aralık | Veri setinin indirilmesi ve SHA-1 doğrulaması; kayıtlara ayırma; koşul etiketleme | İP1 | `dogrulama.py`, `veri.py`, `kosul_etiketleri.csv` |
| 12 Aralık | Değerlendirme kodu ve birim testleri | İP1 | `degerlendirme.py`, `test_degerlendirme.py` |
| 12–13 Aralık | PIDNet-S'in ilk eğitimi ve değerlendirmesi | İP1 | `pidnet_s_t0` sonuçları |
| 13 Aralık | Üç model için ortak kod; DeepLabV3+ eğitimi | İP2 | `modeller.py`, `calistir.py`, `deeplabv3p_t0` |
| 13–14 Aralık | ROD eğitimi (yaklaşık 7 saat) | İP2 | `rod_t0` |
| 14 Aralık | PIDNet-S ve DeepLabV3+ tohum 1 eğitimleri | İP2 | `pidnet_s_t1`, `deeplabv3p_t1` |
| 15 Aralık | Blok önyükleme ve analiz; topluluk; demo videoları; canlı deneme sayfası; GitHub deposu | İP2, İP3 | Tablolar, şekiller, videolar, `canli.py` |
| 15–20 Aralık | Tasarım kitapçığının yazılması | – | Bu kitapçık |
| 20 Aralık | Kitapçığın danışmana gönderilmesi | – | PDF |
| 28 Aralık | Ciltli nüshanın teslimi | – | Mavi cilt |

Önerideki başarı ölçütleriyle karşılaştırınca durum şöyle:
- **İP1 tamamlandı.** Görüntü sayılarındaki fark Bölüm 3.1.4'te açıklandı.
- **İP2 tamamlandı.** Eğitim sayısı azaltıldı (Bölüm 5.4).
- **İP3'ün analiz ve gösterim kısmı tamamlandı.** Kod GitHub'da herkese açık.
- **Henüz yapılmayanlar:** Eğitilmiş modellerin paylaşılması ve sonuçların bir bildiri olarak sunulması (Bölüm 6).

## 5.2. Görev Dağılımı

Görev dağılımı Tablo 5.2'de verilmiştir.

**Tablo 5.2.** Görev dağılımı

| İş | Mustafa Arkan | Murat Haktan Balım |
|---|---|---|
| Literatür taraması ve araştırma önerisi | ✓ | ✓ |
| Veri setinin indirilmesi ve doğrulanması | ✓ | |
| Hava ve ışık koşullarının etiketlenmesi (bağımsız iki etiketleyici) | ✓ | ✓ |
| Yazılımın tasarımı ve kodlanması | ✓ | |
| Colab'da eğitimlerin ve değerlendirmelerin yürütülmesi | ✓ | ✓ |
| Sonuçların analizi, tablolar ve şekiller | ✓ | |
| Demo videoları ve canlı deneme sayfası | ✓ | |
| Tasarım kitapçığının hazırlanması | ✓ | ✓ |

Koşul etiketlemesinde iki etiketleyicinin birbirinden bağımsız çalışması yöntemin bir gereğiydi (Bölüm 3.2). Bu yüzden bu işi ikimiz ayrı ayrı yaptık.

## 5.3. Maliyet ve Enerji Analizi

### 5.3.1. Proje sırasındaki donanım ve hizmet maliyeti

Projede yeni bir donanım satın almadık. Analiz, grafik ve testler için kendi dizüstü bilgisayarlarımızı kullandık. Eğitim ve değerlendirme için Google Colab'ı kullandık. Colab'da GPU kullanımı "compute unit" (işlem birimi) adlı birimlerle ölçülüyor. Bu birimlerden öğrenci kampanyası kapsamında ücretsiz yararlandık. NVIDIA T4 GPU saatte yaklaşık 1,32 birim harcıyor. Kullanımımızı bu birimlerle izledik.

GPU kullanımını eğitim kayıtlarındaki sürelerden tahmin ettik (Tablo 5.3).

**Tablo 5.3.** Tahmini GPU kullanımı (NVIDIA T4)

| İş | Yaklaşık süre (saat) | Yaklaşık compute unit |
|---|---|---|
| PIDNet-S ve DeepLabV3+ eğitimleri (4 tam + 1 yarım; her biri ~1,7 saat eğitim + ~0,25 saat değerlendirme) | 9 | 12 |
| ROD eğitimi ve değerlendirmesi | 8 | 10,5 |
| Topluluk değerlendirmesi, demo videoları ve canlı deneme sayfası | 3 | 4 |
| Veri hazırlama, denemeler ve hata ayıklama | 2 | 2,5 |
| **Toplam** | **≈ 22** | **≈ 29** |

Projede parasal bir harcama yapmadık: Colab'ın işlem birimlerinden öğrenci kampanyasıyla ücretsiz yararlandık, Drive için de ek bir ücret ödemedik.

Önerideki ön hesapta bütün deneyler için yaklaşık 300 GPU saati öngörmüştük. Gerçekte bunun onda birinden azını kullandık. Farkın nedenleri:
- Eğitim sayısı 9'dan 5'e indi.
- Girdi boyutu küçültüldü.
- Karma hassasiyet kullanıldı.
- Değerlendirme bir kez yapılıp sayımlar saklandığı için hiçbir model yeniden çalıştırılmadı (Bölüm 3.6).

### 5.3.2. Araç üzerinde kullanım için donanım maliyeti

Projede bir araç donanımı kurmadık. Yine de sistemin bir araçta çalışması için gereken donanımın maliyetini, üreticilerin ve satıcıların yayımladığı fiyatlarla hesapladık. Araç üzerinde kullanım için gömülü bir GPU bilgisayarı olarak NVIDIA Jetson Orin Nano 8GB'ı, kamera olarak da bu bilgisayarla uyumlu bir IMX219 kamera modülünü örnek aldık. Bu donanımda modellerimizi denemediğimiz için seçim yalnızca maliyet ve enerji hesabı içindir.

İki durumu karşılaştırdık:
- **Prototip (tek adet):** Modül, taşıyıcı kart ve güç adaptörünü birlikte içeren geliştirme kiti kullanılır.
- **Adetli seri üretim (1.000 adet ve üzeri):** Modül ayrı alınır, bir taşıyıcı kart üzerine takılır.

Fiyatlar Tablo 5.4'te verilmiştir. Bütün fiyatlar ABD doları cinsinden, vergi ve kargo hariçtir.

**Tablo 5.4.** Araç üzerinde kullanım için donanım maliyeti (birim başına, ABD doları)

| Bileşen | Prototip (1 adet) | Seri üretim (1.000+ adet) | Kaynak |
|---|---|---|---|
| Jetson Orin Nano Super geliştirme kiti (modül + taşıyıcı kart + adaptör) | 399 | – | [27] |
| Jetson Orin Nano 8GB modülü | – | 399 | [27] |
| Taşıyıcı kart (Seeed reComputer Super J401) | – | 159 | [28] |
| Kamera modülü (Arducam IMX219, Jetson Orin uyumlu) | 19,95 | 19,95 | [29] |
| **Toplam** | **≈ 419** | **≈ 578** | |

Tabloda ilk bakışta beklenmeyen bir sonuç var: seri üretimde birim maliyet prototipten yüksek çıkıyor. Bunun nedeni geliştirme kitinin, içindeki modülün tek başına satış fiyatıyla aynı fiyattan satılması. Seri üretimde ise taşıyıcı kart ayrıca alınmak zorunda. Seri üretimdeki fiyatlar için şunlara dikkat etmek gerekiyor:
- Modül fiyatı NVIDIA'nın 1.000 adet ve üzeri alımlar için önerdiği fiyattır [27].
- Taşıyıcı kart ve kamera için toplu alım fiyatı bulamadık. Tabloda tek adet fiyatlarını kullandık, bu yüzden bu iki kalem seri üretimde daha düşük olabilir.
- Seri üretimde maliyeti düşürmenin asıl yolu, yalnızca gereken bağlantıları içeren özel bir taşıyıcı kart tasarlamak ya da daha ucuz olan 4GB modülü (1.000+ adette 349 dolar [27]) kullanmaktır. Hafif modellerimiz için 4GB belleğin yetip yetmediği denenmelidir.
- Kutu, kablo, depolama birimi ve araca montaj giderleri tabloya dahil değildir.

### 5.3.3. Enerji analizi

**Eğitim sırasındaki enerji.** Bir cihazın tükettiği enerji, ortalama gücüyle çalışma süresinin çarpımıdır:

{{denklem:enerji}}

Burada E enerjiyi (kWh), P ortalama gücü (kW), T ise çalışma süresini (saat) gösterir. NVIDIA T4'ün güç değeri 70 W'tır [30]. Yaklaşık 22 saatlik kullanım için GPU'nun tükettiği enerjinin üst sınırı E = 0,07 kW × 22 saat ≈ 1,5 kWh olur. Sunucunun işlemcisi, belleği ve soğutması bu hesaba dahil değil. Bunlarla birlikte gerçek tüketim birkaç katı olabilir. Yine de bu değer, bir evin günlük elektrik tüketiminden düşük bir mertebede.

**Araç üzerinde çalışma sırasındaki enerji.** Araç üzerinde önemli olan, sistemin çalışırken harcadığı güç. Jetson Orin Nano 8GB'ın NVIDIA tarafından tanımlanmış güç modları var. Her mod, modülün harcayabileceği en yüksek gücü (güç bütçesini) sınırlıyor: 7 W, 15 W ve 25 W [31]. Bu modları kullanarak sistemi dört durumda inceledik (Tablo 5.5):
- **Uyku:** Araç dururken sistem askıya alınır (Jetson'da "SC7" derin uyku durumu). NVIDIA'nın belgelerinde Orin Nano için bu durumun güç değerini bulamadık [32]. Bu yüzden tabloya bir sayı yazmadık.
- **Minimum:** Modül en düşük güç modunda (7 W) çalışır.
- **Aktif:** Modül varsayılan 15 W modunda çalışır. Normal sürüş sırasında beklenen durum budur.
- **Maksimum:** Modül 25 W modunda, en yüksek hızda çalışır.

**Tablo 5.5.** Jetson Orin Nano 8GB'ın güç modlarına göre enerji tüketimi (üst sınır)

| Durum | Güç bütçesi (W) | 1 saatlik enerji (Wh) | 30 kare/sn'de kare başına enerji (J) |
|---|---|---|---|
| Uyku (SC7) | Bilinmiyor | – | – |
| Minimum | 7 | 7 | 0,23 |
| Aktif | 15 | 15 | 0,50 |
| Maksimum | 25 | 25 | 0,83 |

Kare başına enerjiyi güç bütçesini saniyedeki kare sayısına bölerek bulduk (örneğin 15 W / 30 kare/sn = 0,5 J). Tablodaki değerler ölçüm değil, güç bütçesine göre hesaplanmış üst sınırlardır. Modellerimizi Jetson'da çalıştırmadığımız için seçilen modda 30 kare/sn hıza ulaşılıp ulaşılamayacağını bilmiyoruz. Kamera ve taşıyıcı kartın tüketimi de tabloya dahil değildir.

Bu hesap, hafif modellerin araç üzerindeki değerini de gösteriyor:
- DeepLabV3+ T4'te saniyede 102,8 görüntü işliyor. 30 kare/sn'lik bir kamera için GPU'nun ancak üçte birinden azını kullanıyor. Bu pay, daha düşük güç modlarında çalışabilmek için bir yedek sağlıyor.
- ROD aynı iş için tek bir T4'ün altı katı işlem gücüne ihtiyaç duyuyor. Bu yüzden gömülü bir bilgisayarda gerçek zamanlı çalışması beklenmiyor.

## 5.4. Değişiklik Yönetimi

Çalışma sırasında önerideki plandan bazı noktalarda ayrıldık. Her değişikliği karar anında not ettik. Değişiklikler, nedenleri ve sonuçlara etkileri Tablo 5.6'da verilmiştir.

**Tablo 5.6.** Plandan yapılan değişiklikler

| No | Planlanan | Gerçekleşen | Neden | Sonuçlara etkisi |
|---|---|---|---|---|
| D1 | Veri seti resmi kanaldan indirilecek | Topluluk kopyası alındı, SHA-1 ile doğrulandı | Resmi kanallar çalışmadı (öneride B planı) | Yok; dosyalar resmi kopyayla birebir aynı |
| D2 | 30 kayıt, test bölümünde 2.555 görüntü ve bütün koşullar | 29 kayıt, testte 2.193 görüntü; karlı ve alacakaranlık testte yok | Bu kayıt yayımlanan veride bulunmuyor | Bu iki koşula yalnızca doğrulamada bakılabildi; test sonuçları literatürle tam karşılaştırılamıyor (Bölüm 4.9) |
| D3 | Ayrışan etiketler birlikte yeniden izlenerek düzeltilecek | Etiketler makaledeki sayılara uyacak şekilde tamsayılı programlamayla birleştirildi; test bölümünde görsel kontrol yapıldı | Gözle etiketleme tek başına güvenilir çıkmadı (hava κ = 0,46) | Doğrulama ve test etiketleri makaleyle tutarlı; eğitim etiketleri kesin değil |
| D4 | Her model üç kez eğitilecek | PIDNet-S ve DeepLabV3+ iki, ROD bir kez eğitildi (14 Aralık kararı) | ROD'un bir eğitimi ~7 saat sürüyor; teslime az zaman kaldı; gece bağlantı kopuyordu; hipotezler iki tohumda da açıkça sağlanıyordu | Standart sapma yerine iki tohum arasındaki fark verildi; ROD için tohum değişkenliği bilinmiyor |
| D5 | Topluluk iki biçimde kurulacak: aynı modelin üç eğitimi ve üç farklı model | Yalnızca üç farklı modelin topluluğu kuruldu | Tohum sayısı azaldı (D4) | Aynı modelin tohumlarından kurulan topluluğun etkisi ölçülemedi |
| D6 | Eğitimler TÜBİTAK bütçesinden alınacak bulut GPU hizmetiyle yapılacak (~300 GPU saati) | Kendi Colab hesabımızla, yaklaşık 22 GPU saati | Önerinin destek takvimi ders takvimiyle örtüşmediği için kendi imkânlarımızla çalıştık | Eğitim sayısı ve süresi kısıtlandı (D4) |
| D7 | Değerlendirme tek seferde yapılacak | Değerlendirme 150 karelik parçalara bölündü, her parça ayrı süreçte çalıştı | Colab'ın belleği doldu ve oturum çöktü | Sonuçlar aynı; yalnızca çalışma biçimi değişti |
| D8 | Gösterimde doğrulamada IoU'su en yüksek model kullanılacak (topluluk) | Demo videolarında DeepLabV3+ kullanıldı | Topluluk saniyede 4,8 görüntü işliyor, video üretimi çok uzun sürecekti | Videolar en iyi tek modeli gösteriyor |
| D9 | Gösterim yalnızca video ile yapılacak | Ek olarak canlı deneme sayfası hazırlandı | Modeli farklı fotoğraflarda ve eşiklerde denemek istedik | Planın dışında ek bir çıktı (Bölüm 4.1.2) |
| D10 | Kod baştan bir sürüm denetimi deposunda tutulacak | Kod önce Drive'da tutuldu; Git deposu 15 Aralık'ta kuruldu | Uygulama birkaç güne sıkıştığı için depoyu geç kurduk | İlk günlerin değişiklik geçmişi yok; her sonucun ayarları `ozet.json`'da kayıtlı olduğu için sonuçlar yeniden üretilebiliyor |
| D11 | ROD [8]'deki ayarlarla 12 epok | Aynı, ancak en iyi sonuç 3. epokta alındı | – | Sonuç etkilenmedi; yaklaşık 5 saatlik GPU süresi gereksiz harcandı |

Değişikliklerin hiçbiri araştırma sorularını ya da hipotezleri değiştirmedi. En önemli etkiler D2 ve D4'ten geliyor:
- **D2:** Test bölümünde karlı hava ve alacakaranlık yok. Bu yüzden bu koşullardaki başarı hakkında söyleyebileceklerimiz tek bir doğrulama kaydına dayanıyor.
- **D4:** Eğitim sayısı azaldı. Bu yüzden özellikle hafif modelin tohumlar arasındaki büyük farkı (test IoU'sunda 3,9 puan) iki değere dayanıyor.

İki konuyu da Bölüm 6'da gelecek çalışma olarak önerdik.

## 5.5. Ticarileşme Planı

### 5.5.1. Ürün fikri ve değer önerisi

Çalışmanın ticari karşılığı, arazi araçları için **kamera tabanlı bir sürülebilir alan algılama yazılım modülü**. Modülün iki ayırt edici özelliği var:

1. **Düşük maliyet.** Modül yalnızca kamera kullanıyor. LiDAR tabanlı sistemlere göre donanım maliyeti çok daha düşük. Bölüm 4.7'deki sonuçlara göre hafif modeller tek bir orta düzey GPU'da gerçek zamanlı çalışabiliyor.
2. **Güvenlik katmanı.** Modül emin olmadığı alanı "belirsiz" olarak ayrıca bildiriyor. Bölüm 4.4'te gösterdiğimiz gibi bu, testte görüntünün %3,5–4,9'unu belirsiz bırakma karşılığında tehlikeli hatayı %90'ın üzerinde azaltıyor. Araç kontrol sistemi belirsiz bölgede yavaşlayabiliyor, sürücüyü uyarabiliyor ya da başka bir sensöre başvurabiliyor. Bu özellik ek bir hesap yükü getirmiyor.

Bunlara ek olarak koşul bazlı değerlendirme yöntemimiz, bir müşteriye "bu sistem hangi hava ve ışık koşulunda ne kadar güvenilir" sorusunun cevabını sayısal olarak verebiliyor. Bu da ürünün sınırlarını açıkça belirtmeyi sağlıyor.

### 5.5.2. Hedef kullanıcılar

- Tarım makineleri üreticileri. Tarla içi ve tarla yolu otonom ya da sürücü destekli sürüş için.
- Orman araçları ve yangınla mücadele araçları. Orman yollarında görüşün düşük olduğu koşullarda sürücü desteği için.
- Arama-kurtarma ve savunma alanında çalışan insansız kara aracı geliştiricileri.
- Üniversiteler ve araştırma grupları. Arazi robotiği çalışmalarında hazır bir algılama ve değerlendirme aracı olarak.

### 5.5.3. İş modeli

Üç aşamalı bir yol düşünüyoruz:

1. **Açık kaynak çekirdek.** Değerlendirme kodu ve yöntem açık kaynak olarak kalır. Bu, araştırma topluluğunda görünürlük ve güven sağlar. Kodumuz zaten GitHub'da herkese açık.
2. **Uyarlama ve danışmanlık.** Bir müşterinin kendi aracından ve bölgesinden toplanan görüntülerle modelin yeniden eğitilmesi, koşul bazlı güvenilirlik raporunun hazırlanması ve belirsiz bölge eşiğinin müşterinin güvenlik hedefine göre ayarlanması. Proje bazlı ücretlendirilir.
3. **Gömülü yazılım lisansı.** Araç üzerindeki gömülü bir bilgisayarda çalışmak üzere optimize edilmiş modülün araç başına ya da yıllık lisansla satılması.

### 5.5.4. Ticarileşmeye kadar yapılması gerekenler

Bu çalışma bir araştırma prototipi. Ürün hâline gelmesi için aşağıdaki adımlar gerekiyor:

1. **Lisans incelemesi.**
   - Kullandığımız ORFD veri setinin ve ön eğitimli ağırlıkların ticari kullanım koşulları ayrıca incelenmeli.
   - ROD'un açık kaynak kodunda bir lisans belirtilmemiş. Bu kod ticari bir üründe kullanılamaz.
   - Bölüm 4.6'daki sonuçlar, ROD yerine DeepLabV3+ ya da PIDNet-S gibi modellerin de yeterli olduğunu gösterdiği için bu bir engel değil.
2. **Yerli veri seti.** Türkiye'deki orman ve tarım yollarında, özellikle kar, sis ve gece koşullarında görüntü toplanıp etiketlenmeli. Test bölümümüzde karlı koşul yoktu.
3. **Gömülü donanımda deneme.** Modelin araç üzerinde kullanılabilecek gömülü bir GPU'da hızı ve güç tüketimi ölçülmeli.
4. **Sahada deneme.** Modül gerçek bir araç üzerinde, kontrollü bir alanda denenmeli.
5. **Güvenlik süreci.** Ürünün bir araçta kullanılabilmesi için ISO 26262, ISO 21448 ve ISO/PAS 8800 [19]-[21] çerçevesinde bir güvenlik değerlendirmesinden geçmesi gerekiyor (Bölüm 2.6).

### 5.5.5. Destek ve finansman

Bu adımlar için öncelikle şu kaynakları değerlendirmeyi düşünüyoruz:
- TÜBİTAK 2209-A projemizin sonuçları.
- Yerli veri seti için yeni bir araştırma projesi başvurusu.
- Girişim aşamasında TÜBİTAK 1512 Bireysel Genç Girişim (BiGG) programı.
- Üniversitemizin teknoloji transfer ofisi ve teknoparkı.

### 5.5.6. Riskler

- Büyük araç ve tarım makinesi üreticileri kendi algılama sistemlerini geliştirebilir.
- Yalnız kamera kullanan sistemler, kötü koşullarda tek başına yeterli olmayabilir. Bölüm 4.5'teki bulgular bunu gösteriyor.
- Bu yüzden ürünü bir LiDAR alternatifi olarak değil, düşük maliyetli araçlar için birincil algılayıcı ya da pahalı sistemlerde ek bir güvenlik katmanı olarak konumlandırmak daha gerçekçi.
