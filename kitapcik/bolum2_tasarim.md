# BÖLÜM 2. SİSTEMİN TASARIMI

Bu bölümde geliştirdiğimiz sistemin genel yapısını, gereksinimlerini, birimler arasındaki veri akışını, yazılım mimarisini ve kullandığımız araçları anlattık. Projede yeni bir donanım tasarlamadık; sistemin tamamı yazılımdan oluşuyor ve hazır bir bulut GPU hizmeti üzerinde çalışıyor. Bu yüzden donanımla ilgili kısımları (maliyet, enerji) gerçekte kullandığımız hesaplama kaynağı ve sistemin araçta çalışması için gereken örnek bir gömülü donanım üzerinden ele aldık (Bölüm 5.3).

## 2.1. Sistemin Genel Yapısı

Sistemin blok şeması Şekil 2.1'de verilmiştir. Kameradan gelen 1280×720 boyutundaki renkli görüntü önce modelin girdi boyutuna küçültülüp normalize edilir. Bölütleme modeli her piksel için iki sınıflı bir çıktı üretir; bu çıktıdan softmax ile her pikselin sürülebilir olma olasılığı (p) hesaplanır. Olasılık haritası tekrar orijinal boyuta büyütülür ve üç bölgeli karar birimine gelir.

Üç bölgeli karar biriminde iki eşik vardır. Alt eşik 0,5'te sabittir: p ≤ 0,5 olan pikseller sürülemez sayılır. Üst eşik (t) ise her model için doğrulama bölümünde seçilir. p, 0,5 ile t arasındaysa piksel belirsiz, t ya da üstündeyse sürülebilir sayılır. Böylece model sürülebilir dediği ama yeterince emin olmadığı pikselleri ayrıca işaretlemiş olur. Çıktı, görüntünün üzerine renkli olarak çizilir: yeşil sürülebilir, sarı belirsiz. Gerçek bir araçta sarı bölge, aracın yavaşlaması ya da durması için kullanılabilir.

![Şekil 2.1](sekiller/sekil_blok_sema.png)

**Şekil 2.1.** Sistemin blok şeması

Bölütleme modeli olarak üç farklı model ve bunların topluluğu kullanılabilir. Hangi modelin kullanılacağı, eğitilmiş ağırlık dosyası (en_iyi.pt) ve doğrulamada seçilmiş üst eşik birlikte değiştirilerek belirlenir; sistemin diğer birimleri değişmez.

## 2.2. Gereksinimler

Gereksinimleri öneri aşamasındaki hedeflerden ve çalışma sırasında ortaya çıkan ihtiyaçlardan çıkardık. Her gereksinime bir numara verdik ve nasıl doğrulanacağını yazdık; böylece Bölüm 4'te her gereksinimin karşılanıp karşılanmadığını tek tek gösterebildik. Fonksiyonel gereksinimler Tablo 2.1'de, fonksiyonel olmayan gereksinimler Tablo 2.2'de verilmiştir.

**Tablo 2.1.** Fonksiyonel gereksinimler

| No | Gereksinim | Nasıl doğrulanır |
|---|---|---|
| F1 | Sistem, ORFD veri setinin dosyalarının bozulmadan indirildiğini kontrol etmelidir. | Her dosya, resmi torrent dosyasındaki SHA-1 özetleriyle karşılaştırılır. |
| F2 | Sistem, görüntüleri zaman damgalarına göre sürüş kayıtlarına ayırmalıdır. | Kayıt sayısı ve kare sayıları veri seti makalesiyle karşılaştırılır. |
| F3 | Her kayda hava ve ışık koşulu etiketi verilmelidir. | İki kişinin bağımsız etiketleri karşılaştırılır (kappa), sayılar makaledeki dağılımla kontrol edilir. |
| F4 | Sistem, üç farklı bölütleme modelini aynı eğitim verisiyle eğitebilmelidir. | Her model için eğitim günlüğü ve en iyi ağırlık dosyası oluşur. |
| F5 | Sistem, her piksel için sürülebilir olasılığı üretmelidir. | Olasılık haritası 0 ile 1 arasında, 1280×720 boyutunda olmalıdır. |
| F6 | Sistem, pikselleri sürülebilir, belirsiz ve sürülemez olarak üç bölgeye ayırmalıdır. | Elle hesaplanmış küçük örnekle birim testi. |
| F7 | Üst eşik, belirsiz alan doğrulama bölümünün %10'unu geçmeyecek şekilde otomatik seçilmelidir. | Seçilen eşikte doğrulama bölümündeki belirsiz alan oranı raporlanır. |
| F8 | Sistem IoU, tehlikeli hata, duyarlılık ve belirsiz alan oranını bütün bölüm ve her koşul için ayrı hesaplamalıdır. | Birim testleri ve koşul tablolarının toplamının bütün bölümle tutarlı olması. |
| F9 | Sonuçlar için %95 güven aralıkları hesaplanmalıdır. | Blok önyükleme ile 1.000 tekrar. |
| F10 | Birden çok modelin olasılıkları birleştirilerek topluluk sonucu üretilebilmelidir. | Topluluk için aynı ölçütler hesaplanır. |
| F11 | Model çıktısı video ve web sayfası üzerinde gösterilebilmelidir. | Demo videoları ve canlı deneme sayfası. |

**Tablo 2.2.** Fonksiyonel olmayan gereksinimler

| No | Gereksinim | Ölçüt |
|---|---|---|
| N1 | Doğruluk (H1) | Hafif modelde en az %75 IoU |
| N2 | Güvenlik (H2) | Belirsiz alan ≤ %10 iken tehlikeli hatada en az %30 azalma |
| N3 | Hız | Tek model, T4 GPU'da gerçek zamanlı çalışabilmeli (saniyede en az 30 görüntü; araç kameraları genelde saniyede 30 kare çeker) |
| N4 | Kesintiye dayanıklılık | Colab bağlantısı koptuğunda eğitim ve değerlendirme kaldığı yerden devam etmeli, yarım yazılmış dosya kalmamalı |
| N5 | Bellek | Değerlendirme, Colab'ın 12,7 GB'lık sistem belleğini doldurmamalı |
| N6 | Yeniden üretilebilirlik | Her sonucun hangi model, tohum ve eşikle üretildiği kayıtlı olmalı; tablolar ve grafikler tek komutla yeniden üretilebilmeli |
| N7 | Taşınabilirlik | Kod hem Colab'da (GPU) hem kendi bilgisayarımızda (CPU) çalışabilmeli |

## 2.3. Veri Akışı

Şekil 2.2'de sistemin birimleri arasındaki veri akışı gösterilmiştir. Şekilde dikdörtgenler işlemleri (ve bunları yapan Python dosyalarını), üstü ve altı çizgili kutular ise diskte tutulan verileri gösterir.

![Şekil 2.2](sekiller/sekil_veri_akisi.png)

**Şekil 2.2.** Sistemin veri akış şeması

Akış dokuz adımdan oluşur:

1. **Doğrulama:** Drive'a yüklenmiş veri seti 12 paket hâlinde tutulur. Her paketteki görüntü ve etiket dosyaları, veri setinin resmi torrent dosyasındaki SHA-1 özetleriyle karşılaştırılır.
2. **Açma ve kayıtlara ayırma:** Paketler Colab'ın diskine açılır. Görüntülerin adı çekildiği anın zaman damgasıdır; art arda iki kare arasında 60 saniyeden uzun boşluk varsa yeni bir sürüş kaydı başlamış sayılır. Sonuç kayitlar.csv dosyasına yazılır.
3. **Koşul etiketleri:** Her kayıt için hava ve ışık etiketi iki kişi tarafından ayrı ayrı yazılır, sonra birleştirilir (kosul_etiketleri.csv).
4. **Eğitim:** Eğitim bölümündeki görüntülerle model eğitilir. Her epok ayrı bir süreçte çalışır ve sonunda durum Drive'a kaydedilir. Doğrulama IoU'su en yüksek olan ağırlıklar en_iyi.pt olarak saklanır.
5. **Değerlendirme:** Doğrulama ve test görüntüleri 150'şer karelik parçalar hâlinde işlenir. Her kare için olasılık haritasının kendisi değil, sayımlar saklanır (bkz. 2.4).
6. **Rapor:** Parçalar birleştirilir, üst eşik doğrulamada seçilir, ölçütler ve koşul tabloları hesaplanır, hız ölçülür. Sonuç ozet.json ve sayimlar_*.npz dosyalarına yazılır.
7. **Analiz:** Bütün eğitimlerin sayımları bilgisayarımıza indirilir; blok önyükleme ile güven aralıkları ve model karşılaştırmaları hesaplanır (csv tabloları).
8. **Grafikler:** Tablolardan kitapçıktaki grafikler üretilir.
9. **Gösterim:** Eğitilmiş modelle demo videoları ve canlı deneme sayfası hazırlanır.

Birimler arasındaki veri biçimleri şöyledir: görüntüler 1280×720 PNG, etiketler aynı boyutta PNG maske, kayıt ve koşul bilgisi csv, model ağırlıkları PyTorch'un .pt biçimi, sayımlar NumPy'ın sıkıştırılmış .npz biçimi, özetler JSON.

### 2.3.1. Verinin kavramsal modeli

Projede bir veritabanı kullanmadık; veriler dosyalarda duruyor. Yine de dosyalar arasındaki ilişki basit bir varlık-ilişki modeliyle gösterilebilir. Bir **bölüm** (eğitim, doğrulama, test) birden çok **kayıt** içerir; bir kayıt birden çok **kare** içerir ve her karenin bir **etiket** maskesi vardır. Her kaydın bir **hava** ve bir **ışık** koşulu vardır; bir koşul birden çok kayıtta görülebilir. Her **eğitim** (model ve tohum) için her karenin bir **sayım** kaydı tutulur. Bu ilişkiler kayitlar.csv (kare → kayıt → bölüm), kosul_etiketleri.csv (kayıt → hava, ışık) ve sayimlar_*.npz (eğitim × kare) dosyalarıyla sağlanır. Dosyalar kare adı ve kayıt adı üzerinden birbirine bağlanır.

## 2.4. Yazılım Mimarisi

Kodu, her biri tek bir işten sorumlu Python modüllerine ayırdık. Modüller ve aralarındaki kullanım ilişkileri Şekil 2.3'teki UML diyagramında verilmiştir. Python modülleri sınıf olmadığı için diyagramda «modül» kalıbıyla gösterilmiştir; EgitimVerisi, DiskGoruntuleri, Tanim ve ROD ise gerçek sınıflardır.

![Şekil 2.3](sekiller/sekil_uml_moduller.png)

**Şekil 2.3.** Yazılım modüllerinin UML diyagramı

- **veri:** Paketleri açar, görüntüleri kayıtlara ayırır, etiket dosyalarını okur.
- **modeller:** Üç modelin kurulumunu, kayıp fonksiyonlarını ve eğitim ayarlarını (Tanim sınıfı) tutar. Yeni bir model eklemek için sadece MODELLER sözlüğüne bir satır eklemek yeterlidir.
- **egitim:** Eğitim verisini hazırlar, veri çoğaltmayı uygular, olasılık haritalarını üretir ve hızı ölçer.
- **degerlendirme:** Bütün ölçütleri hesaplar. Bütün modeller aynı kodla değerlendirildiği için sonuçlar doğrudan karşılaştırılabilir.
- **calistir:** Not defterinden çağrılan komut satırı arayüzüdür (egit, parca, rapor, demo).
- **bootstrap ve analiz:** Güven aralıklarını ve model karşılaştırmalarını hesaplar.
- **canli:** Canlı deneme sayfasını kurar.

Mimaride üç önemli tasarım kararı var. Bunların hepsi çalışma sırasında karşılaştığımız sorunlardan çıktı:

**Her işin ayrı süreçte çalışması:** İlk denemelerimizde eğitim ve değerlendirmeyi not defterinin içinde çalıştırdık; Colab'ın sistem belleği doldu ve not defteri çöktü. Bu yüzden her epok ve her 150 karelik değerlendirme parçası ayrı bir Python süreci olarak çalışıyor. Süreç bitince belleği tamamen boşalıyor.

**Kaldığı yerden devam etme:** Colab'ın bağlantısı sık sık koptu. Bu yüzden her epokun sonunda eğitimin durumu, her değerlendirme parçasının sonunda da sayımlar Drive'a kaydediliyor. Dosyalar önce geçici bir adla yazılıyor ve yazma bitince asıl adına çevriliyor; bağlantı yazma sırasında koparsa yarım dosya kalmıyor. Not defteri yeniden çalıştırıldığında biten epoklar ve parçalar atlanıyor.

**Olasılık haritası yerine sayım saklama:** Değerlendirmede 3438 karenin olasılık haritalarını saklamak, kare başına 1280×720 sayı olduğu için gigabaytlarca yer tutardı. Bunun yerine her kare için doğru ve yanlış piksellerin olasılıklarını (0,5; 1] aralığında 500 kutulu bir histograma sayıyoruz. Bu sayımlardan istenen her üst eşik için IoU, tehlikeli hata ve belirsiz alan yeniden hesaplanabiliyor; modeli tekrar çalıştırmak gerekmiyor. Bir eğitimin bütün sayımları yaklaşık 4 MB tutuyor. Bu yöntemin bir sınırlaması olarak, kutu genişliği 0,001 olduğu için çok yüksek eşiklerdeki küçük farklar ayırt edilemiyor (bkz. Bölüm 4).

Bir karenin değerlendirilmesi Şekil 2.4'teki UML etkinlik diyagramında gösterilmiştir.

![Şekil 2.4](sekiller/sekil_uml_etkinlik.png)

**Şekil 2.4.** Bir değerlendirme parçasının UML etkinlik diyagramı

## 2.5. Kullanılan Araçlar ve Teknolojiler

Kullandığımız araçlar ve ne için kullandığımız Tablo 2.3'te verilmiştir.

**Tablo 2.3.** Kullanılan araçlar ve teknolojiler

| Araç | Kullanım amacı |
|---|---|
| Python 3 | Bütün kodlar |
| PyTorch | Modellerin eğitimi ve çalıştırılması |
| segmentation-models-pytorch | DeepLabV3+ modeli (MobileNetV2 gövdeli) |
| PIDNet resmi kodu (GitHub) | PIDNet-S modeli ve ImageNet ön eğitimli ağırlıkları |
| ROD açık kaynak kodu (GitHub) ve EfficientSAM | ROD modelinin dondurulmuş gövdesi |
| NumPy, SciPy | Sayımlar, ölçütler, bootstrap |
| OpenCV, Pillow | Görüntü okuma, yeniden boyutlandırma, video yazma |
| Matplotlib | Grafikler ve şemalar |
| Gradio | Canlı deneme sayfası |
| Google Colab (NVIDIA Tesla T4, 16 GB) | Eğitim ve değerlendirme |
| Google Drive | Veri paketleri, ağırlıklar ve sonuçların saklanması |
| Git ve GitHub | Sürüm kontrolü |

### 2.5.1. Donanım ve yazılım gereksinimleri

Eğitim ve değerlendirme için CUDA destekli bir GPU gerekiyor. Biz Colab'ın sağladığı NVIDIA Tesla T4 (16 GB bellek) ile çalıştık; girdi boyutu en büyük olan model ROD'du (1024×576, yığın boyutu 8). Colab sanal makinesinde 12,7 GB sistem belleği ve yaklaşık 100 GB geçici disk var; veri seti her oturumda bu diske açılıyor. Veri paketleri, model ağırlıkları ve sonuçlar Google Drive'da saklandı. Analiz, grafikler ve testler için GPU gerekmiyor; bunları kendi bilgisayarımızda çalıştırdık. Gerekli Python kütüphaneleri Tablo 2.3'te verilmiştir.

## 2.6. Mühendislik Standartları

Tasarım sırasında aşağıdaki standartları ve kabul görmüş kuralları referans aldık (Tablo 2.4). Projemiz bir ürün olmadığı ve bir sertifikasyon sürecinden geçmediği için bu standartlara "uygunluk" iddia etmiyoruz; ilgili kısımlarını tasarım kararlarımızda yol gösterici olarak kullandık.

**Tablo 2.4.** Referans alınan standartlar ve projede nasıl kullanıldıkları

| Standart | Konusu | Projede nasıl kullanıldı |
|---|---|---|
| ISO 26262 [19] | Karayolu araçlarında fonksiyonel güvenlik | Hataların eşit olmadığı, tehlikeli hatanın ayrıca ele alınması gerektiği fikri. Ölçütleri bu yüzden tehlikeli hata üzerine kurduk. |
| ISO 21448 (SOTIF) [20] | Arıza olmadan, algılamanın yetersizliğinden doğan tehlikeler | Kamera modelinin karanlık ve sis gibi koşullarda yetersiz kalabileceği bu standardın ana konusu. Koşul bazlı değerlendirme ve belirsiz bölge bu yetersizliği görünür hâle getirmek için tasarlandı. |
| ISO/PAS 8800 [21] | Karayolu araçlarında yapay zekâ ve güvenlik | Eğitim, doğrulama ve test verisinin ayrı tutulması; eşiğin yalnızca doğrulamada seçilmesi; performansın çalışma koşullarına göre raporlanması. |
| ISO/IEC/IEEE 29148 [22] | Gereksinim mühendisliği | Gereksinimlerin numaralandırılması ve her birine doğrulama yöntemi yazılması (Tablo 2.1, 2.2). |
| ISO/IEC 25010 [23] | Yazılım ürün kalitesi modeli | Fonksiyonel olmayan gereksinimleri performans verimliliği, güvenilirlik ve taşınabilirlik başlıklarına göre belirledik. |
| UML 2.5.1 [24] | Yazılım modelleme dili | Şekil 2.3 ve 2.4'teki diyagramlar. |
| FIPS 180-4 (SHA-1) [25] | Güvenli özet fonksiyonları | Veri setinin bozulmadan indirildiğinin doğrulanması (F1). |
| PEP 8 [26] | Python kod yazım kuralları | Kod düzeni ve adlandırma. Değişken ve fonksiyon adlarını Türkçe ve ASCII karakterlerle yazdık. |
