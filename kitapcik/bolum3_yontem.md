# BÖLÜM 3. YÖNTEM

Yöntemimiz üç adımdan oluşuyor: verinin hazırlanması, modellerin eğitilmesi ve modellerin güvenilirliğinin ölçülmesi. Bütün modelleri aynı veriyle, aynı değerlendirme koduyla ve aynı ölçütlerle değerlendirdik. Böylece sonuçlar birbiriyle doğrudan karşılaştırılabiliyor. Bu bölümde her adımda ne yaptığımızı ve o yolu neden seçtiğimizi anlatıyoruz. Tercihlerimizin kısa bir özeti bölümün sonundaki Tablo 3.4'te verilmiştir.

## 3.1. Veri Seti ve Hazırlanması

### 3.1.1. Veri setinin seçimi

Çalışmada ORFD veri setini kullandık [4]. Bu veri setini üç nedenle seçtik:

1. Sürülebilir alan doğrudan etiketlenmiş. Hangi zemin türünün sürülebilir sayılacağına ayrıca karar vermemiz gerekmedi.
2. Görüntüler dört hava (güneşli, yağmurlu, sisli, karlı) ve dört ışık (parlak ışık, gün ışığı, alacakaranlık, karanlık) koşulunda çekilmiş.
3. Aynı veri seti üzerinde yayımlanmış sonuçlar var (Tablo 1.1). Bu sayede kendi sonuçlarımızı literatürle karşılaştırabildik.

RUGD, RELLIS-3D ve GOOSE gibi veri setleri zemin ve nesne türlerini etiketliyor [5]-[7]. Bunlarda sürülebilirliği sınıflardan ayrıca türetmek gerekirdi. Bu da sonuçları bizim yaptığımız seçime bağlı hâle getirirdi.

### 3.1.2. Verinin indirilmesi ve doğrulanması

Veri setinin resmi dağıtım kanalları (torrent ve Baidu) bizim için çalışmadı. Torrentin paylaşanı yoktu, Baidu ise yurt dışından kayıt kabul etmiyordu. Bu yüzden öneride risk tablosuna yazdığımız B planını uyguladık: veri setini başka araştırmacıların Google Drive'a yüklediği bir kopyadan aldık.

Resmi olmayan bir kopyanın değiştirilmiş ya da eksik olma ihtimali vardı. Bu yüzden her dosyanın SHA-1 özetini [25] hesapladık ve resmi torrent dosyasındaki özetlerle karşılaştırdık. Görüntü ve etiket klasörlerindeki 23.660 dosyanın hepsi birebir aynı çıktı. Doğrulamayı `dogrulama.py` ile yaptık.

Veri seti Colab'ın geçici diskine her oturumda yeniden açılıyor. Bunu hızlandırmak için doğrulanmış dosyaları 12 tar paketine böldük ve Drive'da sakladık.

### 3.1.3. Etiketlerin ikili hâle getirilmesi

ORFD'de her piksel üç etiketten birini alıyor: geçilebilir alan, geçilemez alan ve ulaşılamaz alan (örneğin gökyüzü). Veri setini yayımlayan çalışmanın kuralını aynen uyguladık [4]. Geçilebilir alanı "sürülebilir" (1), diğer ikisini "sürülemez" (0) saydık. Etiket görüntüsünde mavi kanalı 200'ün üzerinde olan pikseller geçilebilir alandır. Aynı kuralı kullanmamızın nedeni, sonuçlarımızın yayımlanmış sonuçlarla aynı tanım üzerinden karşılaştırılabilmesidir.

### 3.1.4. Bölümler ve sürüş kayıtları

Veri setinin orijinal eğitim, doğrulama ve test ayrımını değiştirmeden kullandık. Bu ayrımda her sürüş kaydı yalnız bir bölümde yer alıyor. Aynı kayıttan art arda çekilmiş, birbirine çok benzeyen görüntüler hem eğitimde hem testte bulunsaydı sonuçlar yapay olarak yüksek çıkardı. Bölümleri şöyle kullandık:
- **Eğitim bölümü:** Modeli eğitmek için.
- **Doğrulama bölümü:** En iyi epoku ve belirsiz bölge eşiğini seçmek için.
- **Test bölümü:** Yalnızca son ölçüm için. Hiçbir ayarı test sonucuna bakarak değiştirmedik.

Veri setinde kayıt bilgisi ayrıca verilmiyor. Bu yüzden kayıtları dosya adlarındaki zaman damgalarından çıkardık. Art arda iki kare arasında 60 saniyeden uzun boşluk varsa yeni bir kayıt başlıyor kabul ettik (`veri.py`). Bu kuralla toplam 29 kayıt bulduk: eğitimde 21, doğrulamada 3, testte 5. Kayıtlar hem koşul etiketlemesinde (Bölüm 3.2) hem güven aralıklarının hesabında (Bölüm 3.8) kullanıldı.

Elimizdeki kopyadaki görüntü sayıları, veri seti makalesindeki sayılarla tam aynı değil (Tablo 3.1). En büyük fark test bölümünde. Makalede 2.555 görüntü var, bizde 2.193 görüntü var. Koşul sayılarını karşılaştırdığımızda eksik olanın karlı havada ve alacakaranlıkta çekilmiş 359 karelik kayıt olduğunu gördük. Geriye kalan küçük farkların (testte 3, eğitimde 6 görüntü) nedenini bulamadık. SHA-1 doğrulaması bu kopyanın resmi torrentle aynı olduğunu gösterdiği için, bu kaydın yayımlanan veride de bulunmadığını düşünüyoruz. Sonuç olarak test bölümünde karlı hava ve alacakaranlık koşulları hiç yok. Bu iki koşula yalnız doğrulama bölümünde bakabildik.

**Tablo 3.1.** Bölümlerdeki görüntü ve kayıt sayıları

| Bölüm | Makaledeki görüntü sayısı [4] | Bizdeki görüntü sayısı | Kayıt sayısı |
|---|---|---|---|
| Eğitim | 8.398 | 8.392 | 21 |
| Doğrulama | 1.245 | 1.245 | 3 |
| Test | 2.555 | 2.193 | 5 |
| Toplam | 12.198 | 11.830 | 29 |

## 3.2. Hava ve Işık Koşullarının Etiketlenmesi

ORFD'de koşul bilgisi her görüntü için ayrı verilmiyor. Makalede yalnızca her bölümde her koşuldan kaç görüntü olduğu yazıyor [4]. Koşul bazlı analiz yapabilmek için her kayda bir hava ve bir ışık etiketi vermemiz gerekti.

İkimiz her kaydın örnek görüntülerine bakarak etiketleri birbirimizden bağımsız yazdık. İki etiketleyici arasındaki uyumu Cohen kappa katsayısıyla ölçtük. Bu katsayı, rastlantıyla beklenen uyumun ötesindeki uyumu gösteriyor. Sonuçlar:
- Hava için kappa 0,46 çıktı.
- Işık için kappa 0,73 çıktı.

Hava etiketlerindeki uyumun düşük olması bize gözle etiketlemenin tek başına güvenilir olmadığını gösterdi. Bunun bir nedeni kameranın otomatik pozlaması. Gece çekilmiş görüntüler alacakaranlık gibi görünebiliyor. Hafif sis ve yağmur da görüntüde birbirine benziyor.

Bu yüzden etiketleri makaledeki sayılarla tutarlı olacak şekilde birleştirdik (`etiket_birlestir.py`). Problemi bir tamsayılı doğrusal programlama problemi olarak yazdık:
- Her kayda tek bir koşul atanıyor.
- Her koşuldaki toplam görüntü sayısı makaledeki sayıyı geçemiyor.
- Bu kısıtlar altında, iki etiketleyicinin etiketlerinden en az ayrılan atama seçiliyor.

Problemi SciPy'nin `milp` çözücüsüyle çözdük. Etiketlerin kesinlik düzeyi bölümden bölüme değişiyor:
- **Doğrulama bölümü:** Makaledeki sayılara uyan tek bir çözüm var.
- **Test bölümü:** Makaledeki sayılara uyan birden çok çözüm vardı. Hangisinin doğru olduğuna görüntülere tekrar bakarak karar verdik.
- **Eğitim bölümü:** Sayılara uyan birden çok çözüm var. Bu yüzden eğitim etiketlerini kesin saymadık ve yalnızca koşulların eğitimde ne kadar temsil edildiğini göstermek için kullandık.

Sonuçta ortaya çıkan koşul dağılımı Tablo 3.2'de verilmiştir.

**Tablo 3.2.** Koşullara göre görüntü sayıları (bizdeki veri; parantez içinde kayıt sayısı)

| Koşul | Eğitim* | Doğrulama | Test |
|---|---|---|---|
| Güneşli | 3.799 | 356 (1) | 1.068 (3) |
| Yağmurlu | 2.433 | 302 (1) | 405 (1) |
| Sisli | 1.136 | 0 | 720 (1) |
| Karlı | 1.024 | 587 (1) | 0 |
| Parlak ışık | 1.018 | 0 | 359 (1) |
| Gün ışığı | 4.250 | 356 (1) | 709 (2) |
| Alacakaranlık | 926 | 302 (1) | 0 |
| Karanlık | 2.198 | 587 (1) | 1.125 (2) |

\* Eğitim bölümündeki etiketler makaledeki sayılara uyan çözümlerden biridir, kesin değildir.

Tablo 3.2'den önemli bir sınırlama çıkıyor. Doğrulama ve test bölümlerinde hava ile ışık birlikte değişiyor. Örneğin doğrulamadaki karlı görüntülerin hepsi karanlıkta ve tek bir kayıtta çekilmiş. Bu yüzden "kar mı zorladı, karanlık mı?" sorusunu bu veriyle ayıramayız. Koşul sonuçlarını kesin bir sıralama olarak değil, bir eğilim olarak yorumladık ve her sonucun kaç kayıttan geldiğini de verdik.

## 3.3. Modeller

Üç farklı yapıda model seçtik. Her birinin karşılaştırmada ayrı bir rolü var (Tablo 3.3).

**PIDNet-S (hafif model) [11].** Gerçek zamanlı çalışmak için tasarlanmış bir evrişimli ağ. Görüntüyü üç ayrı dalda işliyor: ayrıntı dalı, genel bağlam dalı ve nesne sınırları dalı. Bizim ölçtüğümüz parametre sayısı 7,7 milyon. Bu modeli seçmemizin nedeni, araç üzerindeki sınırlı işlem gücünde çalışabilecek bir modelin hangi koşullarda yeterli kaldığını görmekti. Hipotez H1 bu modelle ilgili. Eğitime PIDNet'in yayımladığı ImageNet ön eğitimli ağırlıklarla başladık.

**DeepLabV3+ (klasik model) [14].** Anlamsal bölütlemede yaygın kullanılan, kodlayıcı-kod çözücü yapısında bir model. Gövde olarak MobileNetV2'yi seçtik. Toplam parametre sayısı 4,4 milyon. Bu seçimin nedeni, ROD çalışmasında ORFD için verilen %65,5'lik DeepLabV3+ sonucunun da MobileNet gövdesiyle alınmış olması [8]. Aynı gövdeyi kullanınca kendi sonucumuzu bu yayımlanmış sonuçla doğrudan karşılaştırabildik. Gövde ImageNet ağırlıklarıyla başlatıldı (`segmentation_models_pytorch` kütüphanesi).

**ROD (ön eğitimli model) [8].** ORFD'de yalnız kamerayla en yüksek sonucu bildiren yaklaşım. Çok büyük veriyle önceden eğitilmiş EfficientSAM ViT-S görsel modelinin kodlayıcısı donduruluyor, yani ağırlıkları değişmiyor. Yalnızca kodlayıcının çıkardığı özellikleri sürülebilirlik haritasına çeviren küçük bir çıktı ağı eğitiliyor. Modeli kurarken [8]'in açık kaynak kodundaki çıktı ağını (SegHead) aynen kullandık. Kodlayıcının ağırlıklarını EfficientSAM'in yayımladığı dosyadan aldık. Bu modelin toplam parametre sayısı 29,4 milyon, eğitilen kısmı 7,0 milyon. ROD'u, literatürdeki en iyi sonuçla aynı koşullarda kendimiz ölçebilmek ve hafif modelin neyi kaybettiğini görebilmek için seçtik.

**Tablo 3.3.** Modeller ve eğitim ayarları

| | PIDNet-S | DeepLabV3+ | ROD |
|---|---|---|---|
| Rolü | Hafif model | Klasik model | Ön eğitimli, en iyi bildirilen |
| Toplam / eğitilen parametre (milyon) | 7,7 / 7,7 | 4,4 / 4,4 | 29,4 / 7,0 |
| Başlangıç ağırlıkları | ImageNet | ImageNet (gövde) | EfficientSAM (dondurulmuş) |
| Girdi boyutu | 640×352 | 640×352 | 1024×576 (1024×1024'e doldurulur) |
| Kayıp fonksiyonu | PIDNet kaybı (OHEM + sınır) | Çapraz entropi | Çapraz entropi |
| Eniyileme | SGD, momentum 0,9, ağırlık azaltma 5·10⁻⁴ | SGD, momentum 0,9, ağırlık azaltma 5·10⁻⁴ | AdamW |
| Öğrenme oranı | 0,01, poly (0,9) | 0,01, poly (0,9) | 10⁻³, poly (0,9) |
| Yığın boyutu | 8 | 8 | 8 |
| Epok sayısı | 30 | 30 | 12 |
| Doğrulama sıklığı | 5 epokta bir | 5 epokta bir | 3 epokta bir |
| Eğitim sayısı (tohum) | 2 | 2 | 1 |

## 3.4. Eğitim

### 3.4.1. Girdi boyutu

Görüntüler 1280×720 boyutunda. PIDNet-S ve DeepLabV3+ için girdileri 640×352'ye küçülttük. Bunun iki nedeni vardı:
- Tam boyutla eğitim T4 GPU'da hem bellek hem süre bakımından bütçemizi aşıyordu.
- Bu iki modelin kodlayıcısı görüntüyü 32 kat küçülttüğü için girdi kenarlarının 32'nin katı olması gerekiyor. 640×352, orijinal en-boy oranına (640×360) en yakın uygun boyut.

ROD'da girdiyi 1024×576'ya küçülttük ve [8]'deki gibi alt kısmını sıfırla doldurarak 1024×1024 yaptık. Çünkü EfficientSAM kodlayıcısı 1024×1024 girdiyle eğitilmiş. Modelin çıktısındaki doldurulmuş kısmı kestik.

Değerlendirmeyi ise her zaman orijinal boyutta yaptık. Modelin ürettiği olasılık haritasını çift doğrusal (bilinear) yöntemle 1280×720'ye büyüttük ve etiketle bu boyutta karşılaştırdık. Böylece farklı girdi boyutları kullanan modeller aynı piksellerde ölçülmüş oldu.

### 3.4.2. Veri çoğaltma

Düşük ışığa ve kötü havaya dayanıklılık için eğitim görüntülerine her adımda rastgele değişiklikler uyguladık (`egitim.py`):
- %50 olasılıkla yatay çevirme (etiket de çevriliyor).
- Kontrastı 0,6 ile 1,4 arasında rastgele bir katsayıyla çarpma.
- Parlaklığa −40 ile +40 arasında rastgele bir değer ekleme.
- %30 olasılıkla Gauss bulanıklığı (çekirdek 3, 5 ya da 7). Bununla sis ve hareket bulanıklığına benzer bir etki elde etmeyi amaçladık.

Bu değişiklikleri seçmemizin nedeni şu: veri setindeki koşulların farkı büyük ölçüde parlaklık, kontrast ve netlikte görünüyor. Görüntünün geometrisini bozan dönüşümleri (döndürme, büyük kırpma) kullanmadık. Çünkü kamera araca sabit ve ufuk çizgisi hep aynı yerde.

### 3.4.3. Kayıp fonksiyonu ve eniyileme

PIDNet-S'i, modelin resmi kodundaki kayıp fonksiyonu ve ayarlarla eğittik [11]. Bu kayıp dört terimin toplamı:
- Yardımcı daldaki çapraz entropi, 0,4 ağırlıkla.
- Ana çıktıdaki zor örnek madenciliği (OHEM) çapraz entropisi.
- Sınır dalındaki ağırlıklı ikili çapraz entropi, 20 ağırlıkla.
- Sınıra yakın piksellerde ana çıktının OHEM kaybı.

Sınır etiketini, sürülebilir alan etiketinin kenarlarından Canny yöntemiyle çıkardık. Resmi ayarları kullanmamızın nedeni, modeli kendi yazarlarının önerdiği hâliyle denemek istememiz. Böylece hafif modelin başarısını yanlış ayarlara bağlamamış olduk.

DeepLabV3+'ı düz çapraz entropiyle ve PIDNet-S ile aynı SGD ayarlarıyla eğittik. Amacımız iki evrişimli model arasındaki farkın eğitim ayarlarından değil, model yapısından gelmesiydi.

ROD'u [8]'de verilen ayarlarla eğittik: AdamW, öğrenme oranı 10⁻³, çapraz entropi. Bu modelde yalnızca çıktı ağı güncelleniyor. Bu yüzden eğitim sırasında dondurulmuş kodlayıcıyı da hep değerlendirme kipinde tuttuk.

Üç modelde de öğrenme oranını "poly" kuralıyla her adımda azalttık:

{{denklem:lr}}

Burada η₀ başlangıç öğrenme oranını, k o anki adımı, K toplam adım sayısını gösterir. Eşitliğin solundaki değer k. adımda kullanılan öğrenme oranıdır.

Eğitimi karma hassasiyetle (16 bit, `torch.autocast`) yaptık. Bu sayede T4'te hem bellek hem süre kazandık.

### 3.4.4. Epok sayısı ve en iyi modelin seçimi

PIDNet-S ve DeepLabV3+'ı 30 epok, ROD'u 12 epok eğittik. ROD'un bir epoku yaklaşık 35 dakika sürüyor. 12 epok da yaklaşık 7 saat ediyor. Bu, Colab bütçemizde ayırabileceğimiz en uzun süreydi.

Eğitim sırasında belirli aralıklarla doğrulama bölümünde IoU'yu ölçtük:
- PIDNet-S ve DeepLabV3+'ta 5 epokta bir.
- ROD'da 3 epokta bir.

Doğrulama IoU'su en yüksek olan ağırlıkları "en iyi model" olarak kaydettik ve bütün sonuçları bu ağırlıklarla verdik. Böylece aşırı öğrenme başlasa bile test sonucu etkilenmedi. Örneğin PIDNet-S'in en iyi epoku 15. epok oldu, sonrasında doğrulama IoU'su düştü. Seçimi test bölümüne bakarak değil doğrulama bölümüne bakarak yaptığımız için test sonucu iyimser çıkmıyor.

### 3.4.5. Tekrarlanabilirlik

Her epoku ayrı bir Python sürecinde çalıştırdık ve epok sonunda durumu Drive'a kaydettik (Bölüm 2.4). Her epokta rastgele sayı üreticilerinin tohumunu "tohum × 1000 + epok" olarak yeniden ayarladık. Böylece bağlantı koptuğunda eğitim kaldığı yerden aynı veri sırası ve aynı çoğaltmalarla devam edebildi.

Öneride her modeli üç farklı tohumla eğitmeyi planlamıştık. Colab süresinin yetmemesi yüzünden PIDNet-S ve DeepLabV3+'ı ikişer, ROD'u bir kez eğittik. Bu değişikliğin gerekçesi Bölüm 5'teki Değişiklik Yönetimi kısmında anlatılmıştır.

## 3.5. Belirsiz Bölge

Model her piksel için 0 ile 1 arasında bir sürülebilirlik olasılığı p üretiyor. Olağan kullanımda p > 0,5 olan piksel sürülebilir, diğerleri sürülemez sayılıyor. Biz buna **iki bölgeli çıktı** dedik.

**Üç bölgeli çıktıda** bir üst eşik t ekledik:
- p ≤ 0,5 ise piksel **sürülemez**,
- 0,5 < p < t ise piksel **belirsiz**,
- p ≥ t ise piksel **sürülebilir**.

Örneğin t = 0,8 ise 0,93 olasılıklı bir piksel sürülebilir, 0,58 olasılıklı piksel belirsiz, 0,30 olasılıklı piksel ise sürülemez sayılıyor.

Bu tasarımı üç nedenle seçtik:
1. **Alt sınırı 0,5'te sabit tuttuk.** Tehlikeli hata yalnızca "sürülebilir" denilen piksellerde oluşuyor. Zaten sürülemez denilen bir pikseli belirsiz yapmak tehlikeli hatayı azaltmıyor, sadece belirsiz alanı büyütüyor. Bu yüzden belirsiz bölgeyi yalnız 0,5'in üstünde tanımladık. Bu durumda hiçbir pikselin kararı tersine dönmüyor. Model yalnızca sürülebilir dediği ama en az emin olduğu pikselleri karar dışında bırakıyor. Bu yaklaşım, emin olunmayan tahminleri reddeden seçici sınıflandırma fikrinin bölütlemeye uygulanmasıdır [16].
2. **Güven ölçüsü olarak modelin kendi olasılığını kullandık.** Bu ölçü ek bir model ya da aynı görüntünün birden çok kez işlenmesini gerektirmiyor. Bu yüzden hız kaybı yok. Bu da araç üzerinde kullanılacak bir sistem için önemli.
3. **Eşiği doğrulama bölümünde seçip testte değiştirmedik.** Her model için ayrı olarak, doğrulama bölümünde belirsiz bırakılan piksel oranı %10'u geçmeyecek şekilde tehlikeli hatayı en aza indiren eşiği seçtik (`degerlendirme.esik_sec`). Eşiği 0,5 ile 1 arasında 0,001 adımla taradık. Seçilen eşiği test bölümünde hiç değiştirmedik. Böylece eşiğin görmediği verilere ne kadar taşınabildiğini de ölçebildik.

Seçilen eşikler 0,93 ile 0,998 arasında çıktı (Bölüm 4). Bu değerlerin 1'e bu kadar yakın olması, modellerin sürülebilir dedikleri piksellerin çoğuna çok yüksek olasılık verdiğini gösteriyor.

## 3.6. Değerlendirme Ölçütleri

Bütün ölçütleri sürülebilir sınıfı için hesapladık. Kullandığımız kısaltmalar:
- **DP (doğru pozitif):** Model sürülebilir dedi, gerçekte de sürülebilir.
- **YP (yanlış pozitif):** Model sürülebilir dedi, gerçekte sürülemez. Bu tehlikeli hatadır.
- **YN (yanlış negatif):** Model sürülemez dedi, gerçekte sürülebilir.

Bu kısaltmalarla ölçütler şöyle hesaplanıyor. IoU, literatürle karşılaştırmak için kullandığımız ana başarım ölçütü:

{{denklem:iou}}

Tehlikeli hata oranı (TH), modelin "sürülebilir" dediği piksellerin ne kadarında yanıldığını gösteriyor. Bu oran kesinlik (precision) ölçütünün tümleyeni:

{{denklem:th}}

Tehlikeli hatayı bu şekilde tanımlamamızın nedeni şu: araç yalnızca sürülebilir denilen yere gidecek. Bu yüzden asıl önemli olan o alanın içindeki hata payı.

Duyarlılık, gerçekte sürülebilir olan alanın ne kadarının bulunduğunu gösteriyor. Belirsiz bölgenin bedelini, yani vazgeçilen sürülebilir alanı bu ölçütle görüyoruz:

{{denklem:duy}}

Denklem (3.2), (3.3) ve (3.4)'te DP, YP ve YN, yukarıda tanımlanan piksel sayılarının bütün karelerdeki toplamıdır.

Belirsiz alan oranı (BAO), belirsiz işaretlenen piksellerin bütün piksellere oranıdır:

{{denklem:bao}}

Burada B belirsiz işaretlenen piksel sayısını, N ise değerlendirilen görüntülerdeki bütün piksel sayısını gösterir.

Azalma, belirsiz bölgenin tehlikeli hatayı ne kadar düşürdüğünü gösteriyor. Hipotez H2 bu ölçütle sınanıyor:

{{denklem:azalma}}

Burada TH₂ aynı modelin iki bölgeli, TH₃ ise üç bölgeli çıktısının tehlikeli hata oranıdır. Azalmayı her zaman aynı modelin iki bölgeli çıktısına göre hesapladık.

**Hız**, saniyede işlenen görüntü sayısıdır. Ölçümü T4 GPU'da, tek görüntüyle, modelin kendi girdi boyutunda ve 16 bit hassasiyetle yaptık. Önce 20 görüntüyle ısınma yaptık, sonra 1.000 görüntünün süresini ölçtük.

Ölçütleri her kare için ayrı ayrı hesaplayıp ortalamasını almadık. Önce bütün karelerin piksel sayımlarını topladık, ölçütü bu toplamdan hesapladık. ORFD'deki sonuçlar da bu şekilde veriliyor [4]. Koşul tablolarında aynı hesabı yalnız o koşuldaki karelerle yaptık.

**Risk-kapsama eğrisi.** Eşikten bağımsız bir görünüm için risk-kapsama eğrisini de hesapladık [16]. Bu eğride sürülebilir denilen pikseller güven sırasına diziliyor. En az emin olunanlar, belirsiz alan oranı %5, %10 ve %15'e ulaşana kadar belirsiz sayılıyor. Her düzeyde kalan tehlikeli hata oranı veriliyor. H2'yi %10 düzeyinde sınadık.

**Hesap düzeni.** Değerlendirmeyi bir kez yaptık. Her kare için doğru ve yanlış "sürülebilir" piksellerin olasılıklarını 0,5–1 aralığında 500 kutulu (0,001 genişlikli) bir histogramda sakladık. Eşik seçimi, risk-kapsama eğrisi, koşul tabloları ve güven aralıkları bu sayımlardan hesaplandı. Bu sayede modelleri tekrar çalıştırmamız gerekmedi (Bölüm 2.4).

Bu düzenin bilinen bir sınırlaması var. Olasılıkların çok büyük kısmı son kutuda, yani 0,999 ile 1 arasında yığılıyor. Bu kutunun içi ayrıştırılamıyor. Bu yüzden DeepLabV3+, ROD ve toplulukta risk-kapsama eğrisinin %10 ve %15 düzeyleri aynı değeri veriyor. Bu sorunu çözmek bütün modellerin yeniden değerlendirilmesini gerektiriyordu. Zaman kısıtı yüzünden bunu yapamadık. Sonuçları yorumlarken bu sınırlamayı göz önünde tuttuk (Bölüm 4).

**Kodun doğrulanması.** Değerlendirme kodunu altı birim testiyle sınadık (`test_degerlendirme.py`). Bu testlerden biri önerideki elle hesaplanmış örnek: 1.000 piksellik bir görüntüde tehlikeli hata %8'den %5'e iniyor, yani %37,5 azalıyor. Ayrıca histogram yöntemiyle hesaplanan ölçütlerin, gerçek boyutta (1280×720) doğrudan hesapla aynı sonucu verdiğini kontrol ettik.

## 3.7. Topluluk (Ensemble)

Topluluk modelinde üç farklı modelin (PIDNet-S, DeepLabV3+ ve ROD, tohum 0) aynı piksel için ürettiği sürülebilirlik olasılıklarının ortalamasını aldık [15]. Bu ortalamayı tek bir modelin çıktısı gibi değerlendirdik. Eşiğini de aynı yöntemle doğrulama bölümünde seçtik.

Topluluğu iki nedenle denedik:
1. Ek eğitim gerektirmiyor.
2. Farklı yapıdaki modeller farklı yerlerde yanıldığı için ortalamanın hem başarımı hem güven puanının kalitesini artırması bekleniyor [15].

Topluluğun hızını, üç modelin art arda çalıştığını varsayarak hesapladık:

{{denklem:hiz}}

Burada hₜ topluluğun, h₁, h₂ ve h₃ ise sırasıyla PIDNet-S, DeepLabV3+ ve ROD'un saniyede işlediği görüntü sayısıdır.

Öneride aynı modelin farklı tohumlarla eğitilmiş üç kopyasının topluluğu da vardı. Tohum sayısı azaldığı için bunu yapmadık (Bölüm 5).

## 3.8. İstatistiksel Değerlendirme

Aynı sürüş kaydındaki art arda çekilmiş kareler birbirine çok benziyor. Bu yüzden kareleri bağımsız gözlem saymak güven aralıklarını olduğundan dar gösterirdi. Bunu önlemek için %95 güven aralıklarını **blok önyükleme (moving block bootstrap)** yöntemiyle hesapladık (`bootstrap.py`, `analiz.py`). Yöntemin adımları şöyle:

1. **Blok uzunluğunu belirledik.** Her kayıt içinde, art arda karelerin IoU değerleri arasındaki ilişkiyi (otokorelasyon) hesapladık. Bu ilişkinin ilk kez 0,1'in altına düştüğü uzaklığı blok uzunluğu aldık. Bunu her eğitim için ayrı hesapladık ve bütün eğitimlerin en büyüğünü kullandık. Sonuçta doğrulama bölümünde 50, test bölümünde 113 kare çıktı.
2. **Örnekleri oluşturduk.** Bir kaydın içindeki art arda gelen kareleri bloklar hâlinde, yerine koyarak rastgele seçtik. Bunu bölümdeki kare sayısına ulaşılana kadar sürdürdük. Böylece bir önyükleme örneği oluştu. Bu işlemi 1.000 kez tekrarladık.
3. **Aralıkları hesapladık.** Her örnekte ölçütleri yeniden hesapladık. 1.000 değerin %2,5 ve %97,5'lik dilimlerini güven aralığı olarak verdik.

Bütün eğitimleri aynı önyükleme örnekleri üzerinde değerlendirdik. Bu sayede iki modelin farkını her örnekte ayrı ayrı hesaplayabildik, yani karşılaştırmalar eşleştirilmiş oldu. İki model arasındaki ya da iki bölgeli ve üç bölgeli çıktı arasındaki farkın güven aralığı sıfırı içermiyorsa farkı anlamlı saydık.

Bir modelin birden çok eğitimi olduğunda ortalamayı tohumların ortalaması olarak verdik. Değişkenliği ise iki tohum arasındaki farkla gösterdik. İki değerle standart sapma hesaplamak anlamlı olmadığı için standart sapma vermedik.

**Hipotezlerin sınanması.**
- **H1:** PIDNet-S'in IoU'su tohumların ortalamasıyla en az %75 ise H1 desteklenmiş sayılıyor. Test bölümünde zor koşullar (karlı hava, alacakaranlık) eksik olduğu için doğrulama bölümündeki değeri de ayrıca verdik.
- **H2:** Belirsiz alan %10'u geçmeden tehlikeli hatadaki azalma en az %30 ise ve bu azalmanın güven aralığı sıfırı içermiyorsa H2 desteklenmiş sayılıyor.

## 3.9. Yöntem Tercihlerinin Özeti

Bu bölümde anlattığımız tercihler ve gerekçeleri Tablo 3.4'te bir arada verilmiştir.

**Tablo 3.4.** Yöntem tercihleri ve gerekçeleri

| Konu | Tercihimiz | Gerekçe | Seçmediğimiz seçenek |
|---|---|---|---|
| Veri seti | ORFD [4] | Sürülebilir alan doğrudan etiketli; koşullar çeşitli; yayımlanmış sonuçlar var | RUGD, RELLIS-3D, GOOSE [5]-[7] |
| Verinin kaynağı | Topluluk kopyası + SHA-1 doğrulaması | Resmi kanallar çalışmadı; özetler kopyanın resmiyle aynı olduğunu gösterdi | Resmi torrent, Baidu |
| Bölümler | Orijinal ayrım, kayıt bazlı | Benzer kareler eğitimle testi karıştırmasın; literatürle karşılaştırılabilsin | Rastgele ayrım |
| Koşul etiketi | İki kişi bağımsız + makaledeki sayılara uydurma | Gözle etiketleme tek başına güvenilir değil (hava κ = 0,46) | Tek kişinin etiketi |
| Hafif model | PIDNet-S [11] | Gerçek zamanlı çalışmak için tasarlanmış; araç üzerinde çalışabilir | — |
| Klasik model | DeepLabV3+ (MobileNetV2) [14] | [8]'deki sonuçla aynı gövde, doğrudan karşılaştırma | Başka gövdeler |
| Ön eğitimli model | ROD [8] | ORFD'de en yüksek bildirilen sonuç; açık kaynak kodu var | DINOv2 [17] (öneride B planıydı; ROD'un kodu çalıştığı için gerek kalmadı) |
| Güven ölçüsü | Modelin kendi olasılığı | Ek hesap ve ek model gerektirmiyor | Çoklu çalıştırma, ek belirsizlik ağı |
| Belirsiz bölgenin yeri | 0,5 < p < t | Yalnız tehlikeli hata olabilecek pikselleri hedefliyor; hiçbir karar tersine dönmüyor | 0,5'in iki yanında simetrik bant |
| Eşik seçimi | Doğrulamada, belirsiz ≤ %10, testte sabit | Test verisine bakmadan seçim; görülmemiş veriye taşınabilirlik ölçülüyor | Testte seçim |
| Ölçütlerin hesabı | Veri seti düzeyinde toplam sayım | ORFD'deki hesapla aynı | Kare ortalaması |
| Güven aralığı | Blok önyükleme, 1.000 tekrar | Art arda kareler bağımsız değil | Kare bazlı önyükleme |
