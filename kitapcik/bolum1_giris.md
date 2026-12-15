# BÖLÜM 1. GİRİŞ

Arazide ilerleyen bir araç için ilk soru, önündeki zeminin neresinden geçebileceğidir. Şehir içinde şerit çizgileri, kaldırımlar ve trafik işaretleri bu soruyu büyük ölçüde cevaplar. Orman yolu, tarla ya da çayır gibi ortamlarda ise bunların hiçbiri yoktur; toprak yol, çimen, çamur ve çalı birbirine karışır. Ormancılık, tarım, yangınla mücadele ve arama-kurtarma araçları tam olarak bu tür zeminlerde çalışır. Sadece Türkiye'deki orman yollarının uzunluğu bile işin ölçeğini gösteriyor: Orman Genel Müdürlüğü 2025 yılı için 223.045 km orman üretim yolunun ve 26.128 km yangın emniyet yolunun bakımını planlamıştır [1].

Bu tasarım çalışmasında, sadece bir kamera görüntüsü kullanarak arazide aracın güvenle ilerleyebileceği alanı (sürülebilir alanı) bulan derin öğrenme modellerini eğittik ve bu modellerin ne kadar güvenilir olduğunu farklı hava ve ışık koşullarında ölçtük. Ayrıca modelin emin olmadığı yerleri ayrıca işaretleyen "belirsiz bölge" çıktısını ekledik ve bunun en tehlikeli hata türünü ne kadar azalttığını inceledik. Çalışmanın konusu, hazırladığımız TÜBİTAK 2209-A araştırma önerisiyle aynıdır; bu kitapçıkta önerinin dönem içinde gerçekleştirdiğimiz kısmı anlatılmaktadır.

## 1.1. Problemin Tanımı

Sürülebilir alan tespiti, arazi algılama çalışmalarının ana konularından biridir [2]. Bu problemde iki tür hata yapılabilir ve bunların sonuçları aynı değildir. Model sürülebilir bir yeri kaçırırsa araç gereksiz yere yavaşlar ya da başka bir yol arar; bu can sıkıcıdır ama tehlikeli değildir. Model sürülemez bir yeri sürülebilir sayarsa araç bir çukura, suya ya da engele doğru gidebilir. Biz bu çalışmada ikinci türe **tehlikeli hata** dedik ve değerlendirmeyi büyük ölçüde bu hatanın üzerine kurduk.

LiDAR (lazerle mesafe ölçen sensör) kullanan yöntemler arazide sürülebilir alanı başarıyla ayırabilmektedir [3], fakat bu sensörler aracın maliyetini ciddi şekilde artırır. Kamera ise ucuz ve her yerde bulunur. Kamera görüntüsünde sürülebilir alan, anlamsal bölütleme (semantic segmentation) ile bulunur: derin öğrenme modeli görüntüdeki her piksel için ayrı bir karar verir ve pikseli "sürülebilir" ya da "sürülemez" olarak işaretler. Kameranın zayıf tarafı ise görüntünün hava ve ışıktan çok etkilenmesidir. Gece, sis, yağmur ve kar görüntüyü bozar ve modelin kararını zorlaştırır.

Buradan iki soru çıkıyor. Birincisi, yalnız kamerayla çalışan bir model hangi koşullarda yeterince iyi, hangi koşullarda yetersiz? İkincisi, model yanıldığı yerde bunu belli edebilir mi? Sahada kullanılacak bir sistem için ikinci soru en az birincisi kadar önemli; çünkü emin olmadığını söyleyen bir model, aracın o bölgede yavaşlamasını ya da durmasını sağlayabilir.

## 1.2. Literatür Özeti

Bu çalışmada kullandığımız ORFD veri seti; orman, tarla, çayır ve kırsal yollarda, dört farklı hava ve dört farklı ışık koşulunda çekilmiş görüntülerden oluşur ve sürülebilir alanı doğrudan etiketler [4]. RUGD, RELLIS-3D ve GOOSE gibi diğer açık arazi veri setleri ise zemin ve nesne türlerini etiketler [5]-[7]; bu veri setlerinde sürülebilirliğin bu sınıflardan ayrıca çıkarılması gerekir. Bu yüzden konumuz için en uygun veri seti ORFD oldu.

ORFD üzerinde yayımlanan sonuçlarda başarım IoU (Intersection over Union) ile verilir. IoU, modelin sürülebilir dediği alan ile gerçek sürülebilir alanın kesişiminin birleşimine oranıdır; %100 tam örtüşme demektir. Veri setini yayımlayan çalışmada kamera ve LiDAR'ı birlikte kullanan model %82,3 IoU'ya ulaşmış, aynı model yalnız kamerayla %67,5'te kalmıştır [4]. Daha yeni bir çalışma olan ROD, çok büyük veriyle önceden eğitilmiş bir görsel modeli dondurup üzerine küçük bir çıktı ağı eğiterek yalnız kamerayla %96,7 IoU bildirmiştir; aynı çalışmada denenen DeepLabV3+ gibi klasik bölütleme modelleri ise %70'in altında kalmıştır [8]. Yakın tarihli başka bir çalışma da benzer şekilde büyük ön eğitimli bir görsel modeli arazi ortamına uyarlamıştır [9]. Bu sonuçlar Tablo 1.1'de özetlenmiştir.

**Tablo 1.1.** ORFD test bölümünde yayımlanmış sonuçlar

| Çalışma | Girdi | IoU (%) | Koşullara göre ayrı sonuç | Belirsiz bölge |
|---|---|---|---|---|
| OFF-Net [4] | Kamera ve LiDAR | 82,3 | Yok | Yok |
| OFF-Net [4] | Yalnız kamera | 67,5 | Yok | Yok |
| DeepLabV3+ (MobileNet) [8] | Yalnız kamera | 65,5 | Yok | Yok |
| ROD [8] | Yalnız kamera | 96,7 | Yok | Yok |

## 1.3. Literatürdeki Eksik ve Çalışmanın Katkısı

Taradığımız çalışmalar başarımı bütün test görüntülerinin tek bir ortalamasıyla veriyor [4], [8], [9]. Oysa ORFD'nin test bölümündeki görüntülerin önemli bir kısmı karanlıkta ve sisli havada çekilmiştir [4]. Şehir içi sürüş için hazırlanmış ve sis, gece, yağmur, kar koşullarına ayrılmış bir veri setinde, güncel bölütleme yöntemlerinin bu koşullarda zorlandığı gösterilmiştir [10]. Arazide ise ortalama IoU yüksek olsa bile modelin karanlıkta ya da siste ne kadar güvenilir olduğu bilinmiyor.

İkinci eksik, modelin yanıldığı yeri belli edip etmediği. Bölütleme modelleri her piksel için bir olasılık (güven puanı) üretir. Ancak bu puanın, yanlış "sürülebilir" kararlarını önceden ayırıp ayıramadığı ORFD için ölçülmemiş [4], [8]. Belirsizliği modelin içinde kullanan bir çalışma olsa da, emin olunmayan bölgenin ayrı tutulmasının güvenliğe etkisini raporlamamıştır [9].

Bu eksiklere göre çalışmamızın katkılarını üç başlıkta topladık:

1. **Koşullara ayrılmış değerlendirme:** Sonuçları bütün test bölümü için tek bir sayı olarak değil, hava ve ışık koşullarına ayırarak verdik. Bunun için veri setindeki sürüş kayıtlarına hava ve ışık etiketlerini iki kişi olarak ayrı ayrı yazdık ve birleştirdik.
2. **Belirsiz bölge:** Model her pikseli ikiye ayırmak yerine üçüncü bir seçenek de kullanıyor: belirsiz. Modelin sürülebilir dediği ama yeterince emin olmadığı pikseller belirsiz sayılıyor. Bu çıktının tehlikeli hatayı ne kadar azalttığını ve karşılığında görüntünün ne kadarının kararsız kaldığını ölçtük.
3. **Farklı modellerin aynı ölçüyle karşılaştırılması:** Hafif bir model (PIDNet-S [11]), yaygın kullanılan klasik bir model (DeepLabV3+ [14]) ve bu veri setinde en yüksek sonucu bildiren yaklaşım (ROD [8]) ile bunların birleşimi olan topluluk (ensemble) modelini aynı veri, aynı kod ve aynı ölçütlerle değerlendirdik. Sonuçların şans eseri olup olmadığını görmek için güven aralıklarını blok önyükleme (block bootstrap) yöntemiyle hesapladık.

## 1.4. Amaç, Araştırma Soruları ve Hipotezler

Çalışmanın amacı, yalnız kamera görüntüsüyle arazide sürülebilir alanı bulan derin öğrenme modellerinin güvenilirliğini hava ve ışık koşullarına göre ölçmek ve modele emin olmadığı bölgeleri bildirme yeteneği kazandırmaktır. Bu amaçla şu üç soruya cevap aradık:

1. Yalnız kamera kullanan bir model, arazide sürülebilir alanı hangi hava ve ışık koşullarında güvenilir biçimde ayırabiliyor?
2. Farklı yapıdaki modeller ve bunların topluluğu bu koşullarda birbirinden nasıl ayrışıyor?
3. Model, yanıldığı bölgeleri kendi güven puanıyla önceden işaretleyebiliyor mu?

Çalışmanın başında iki hipotez belirledik:

- **H1:** Hafif model (PIDNet-S), yalnız kamera görüntüsüyle en az %75 IoU'ya ulaşır.
- **H2:** Model, sürülebilir dediği ama en az emin olduğu pikselleri belirsiz olarak ayırdığında, ayrılan alan görüntünün %10'unu geçmeden, sürülebilir bırakılan alandaki tehlikeli hata oranı en az %30 azalır.

%75 sınırını, yayımlanmış çalışmalarda yalnız kamerayla çalışan klasik modeller için bildirilen sonuçların %70'i geçmemesine bakarak bu düzeyin üstünde seçtik [4], [8]. Belirsiz alan için %10 sınırı ise çıktının kullanışlı kalması için koyduk; görüntünün büyük kısmını "belirsiz" bırakan bir model hata yapmasa bile işe yaramaz.

## 1.5. Kapsam ve Sınırlar

Sürülebilir alanı veri setindeki tanımıyla, yani ortalama bir aracın güvenle ilerleyebildiği zemin olarak ele aldık; ORFD'nin verisi binek bir otomobille toplanmıştır [4]. Sürülebilirlik aslında araca göre değişir [12], fakat araç tipine göre ayrım yapmak, güzergâh planlamak, yeni veri toplamak ve modeli gerçek bir araçta denemek bu çalışmanın kapsamı dışındadır. Veri setindeki LiDAR verisini kullanmadık, sadece kamera görüntüleriyle çalıştık.

Çalışma tek bir veri seti ve kayıtlı görüntüler üzerinde yapıldı. Eğitimleri ücretsiz ve kısıtlı bir bulut GPU hizmetinde (Google Colab) yaptığımız için her modeli planladığımız kadar çok kez eğitemedik; bu değişiklikler ve gerekçeleri Bölüm 5'teki Değişiklik Yönetimi kısmında anlatılmıştır. Elimizdeki veri setinin test bölümünde bazı hava ve ışık koşulları hiç bulunmuyor; bu durum ve koşul etiketlerini nasıl çıkardığımız Bölüm 3'te ayrıntılı olarak verilmiştir.

## 1.6. Kitapçığın Düzeni

Bölüm 2'de sistemin gereksinimlerini, blok şemasını, yazılım mimarisini, kullandığımız araçları ve uyduğumuz mühendislik standartlarını anlattık. Bölüm 3'te veri setinin hazırlanmasını, modelleri, eğitimi, belirsiz bölge yöntemini ve değerlendirme ölçütlerini verdik. Bölüm 4'te sonuçları, hipotezlerin sınanmasını, performans ölçümlerini ve çalışma sırasında karşılaştığımız aksaklıkları tartıştık. Bölüm 5'te iş-zaman çizelgesini, görev dağılımını, maliyet analizini, değişiklik yönetimini ve ticarileşme planını sunduk. Bölüm 6'da ise sonuçları ve gelecekte yapılabilecek çalışmaları özetledik.
