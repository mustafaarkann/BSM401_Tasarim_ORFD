# BÖLÜM 4. PROTOTİP, UYGULAMA VE SONUÇLAR

Bu bölümde önce geliştirdiğimiz prototipi ve ekran çıktılarını tanıtıyoruz. Sonra eğitim çalışmalarını, ölçüm sonuçlarını ve hipotezlerin sınanmasını veriyoruz. Ardından yaptığımız testleri ve gereksinimlerin ne kadar karşılandığını gösteriyoruz. Son olarak çalışma sırasında karşılaştığımız sorunları ve bunları nasıl çözdüğümüzü anlatıyoruz.

Bölümdeki bütün sayılar `sonuclar/` klasöründeki dosyalardan alındı. Bu dosyaları `analiz.py` ve `sekiller.py` ile yeniden üretmek mümkün. Aksi belirtilmedikçe sayılar yüzde olarak verilmiş ve köşeli parantez içindeki aralıklar %95 güven aralığını gösteriyor.

## 4.1. Prototipin Tanıtımı

Prototipimiz iki parçadan oluşuyor:

1. **Eğitim ve değerlendirme hattı.** Bölüm 2'de anlattığımız Python modülleri ve Colab not defterleri. Bu hat modelleri eğitiyor, test görüntülerini değerlendiriyor, tabloları ve grafikleri üretiyor.
2. **Gösterim araçları.** Modelin çıktısını görerek anlamak için hazırladığımız iki araç:
   - Karşılaştırmalı demo videoları.
   - Tarayıcıdan kullanılabilen canlı deneme sayfası.

Üç bölgeli çıktıda kullandığımız renkler iki araçta da aynı:
- **Yeşil:** Sürülebilir.
- **Sarı:** Belirsiz.
- **Kırmızı:** Tehlikeli hata, yani model "sürülebilir" demiş ama gerçek etikette orası sürülemez. Kırmızıyı göstermek için gerçek etiket gerekiyor. Bu yüzden kırmızı yalnızca ORFD görüntülerinde görünüyor.

### 4.1.1. Demo videoları

`calistir.py demo` komutu bir sürüş kaydını kare kare modelden geçiriyor ve üç panelli bir video üretiyor:
- **Sol panel:** İki bölgeli çıktı.
- **Orta panel:** Üç bölgeli çıktı.
- **Sağ panel:** Gerçek etiket.

Her karenin üstünde, o karedeki tehlikeli hata oranı iki çıktı için ayrı ayrı yazıyor. Demo için doğrulama bölümünde tek başına en iyi sonucu veren DeepLabV3+ modelini kullandık. Topluluk daha iyiydi, ancak saniyede 4,8 görüntü işleyebildiği için video üretimi çok uzun sürecekti.

Videoları test bölümündeki en zor iki kayıttan hazırladık:
- **tes_03 (yağmurlu, karanlık):** 405 kare.
- **tes_01 (sisli, karanlık):** İlk 400 kare.

Bu iki videodan birer kare Şekil 4.1 ve Şekil 4.2'de verilmiştir.

![Şekil 4.1](sekiller/sekil_demo_tes03.png)

**Şekil 4.1.** Demo videosundan bir kare: DeepLabV3+, tes_03 kaydı (yağmurlu, karanlık), 1. kare. Soldan sağa: iki bölgeli çıktı, üç bölgeli çıktı, gerçek etiket.

![Şekil 4.2](sekiller/sekil_demo_tes01.png)

**Şekil 4.2.** Demo videosundan bir kare: DeepLabV3+, tes_01 kaydı (sisli, karanlık), 186. kare

İki şekilde de aynı durum görülüyor. Modelin hataları yolun kenarlarında toplanıyor. Belirsiz bölge (sarı) tam olarak bu kenarlara yerleşiyor.

Şekil 4.1'deki karede iki bölgeli çıktıda tehlikeli hata %8,34. Üç bölgeli çıktıda bu oran %3,16'ya iniyor. Sağ kenarda kalan kırmızı alan, modelin yanlış olduğu hâlde çok emin olduğu pikselleri gösteriyor. Belirsiz bölge bu pikselleri yakalayamıyor.

Şekil 4.2'deki sisli karede tehlikeli hata %5,95'ten %0,07'ye düşüyor. Bunun karşılığında yolun uzak kısmı ve kenarları sarıya dönüyor, yani bir miktar sürülebilir alandan vazgeçiliyor. Bu bedeli Bölüm 4.4'te sayısal olarak veriyoruz.

### 4.1.2. Canlı deneme sayfası

Canlı deneme sayfası, modeli kendi seçtiğimiz bir fotoğraf üzerinde denemek için hazırladığımız bir web sayfası (`canli.py`, `07_canli_deneme.ipynb`). Sayfayı Gradio kütüphanesiyle yazdık. Colab'da GPU üzerinde çalışıyor ve Gradio'nun verdiği geçici bir bağlantıyla tarayıcıdan açılıyor. Sayfada yapılabilenler:

- Fotoğraf yüklemek ya da ORFD test bölümünden rastgele bir kare seçmek.
- Modeli seçmek: PIDNet-S, DeepLabV3+, ROD ya da topluluk.
- "Temkin" kaydırıcısıyla üst eşiği değiştirmek.
- "Modelin kendi eşiği" düğmesiyle doğrulamada seçilen eşiğe dönmek.

Temkin kaydırıcısının değeri s (0 ile 3 arası) ile üst eşik t arasındaki ilişki şöyle:

{{denklem:temkin}}

s = 0 iken eşik 0,5 olur, yani belirsiz bölge kalmaz. s = 1, 2 ve 3 için eşik sırasıyla 0,95, 0,995 ve 0,9995 olur. Böylece 1'e çok yakın eşikler kaydırıcıda eşit aralıklarla diziliyor.

Sayfa, yeşil ve sarı alanın görüntüdeki payını yazıyor. ORFD karesinde ayrıca tehlikeli hatayı da gösteriyor. Aynı görüntü için olasılıklar bir kez hesaplanıp saklanıyor. Bu sayede kaydırıcı oynatıldığında model yeniden çalıştırılmıyor ve sonuç anında değişiyor.

Sayfaya bir de video sekmesi ekledik. Bu sekme yüklenen videonun ilk 60 saniyesini işliyor. Video sekmesini yalnızca kendi bilgisayarımızda sahte modelle denedik, Colab'da denemedik.

![Şekil 4.3](sekiller/sekil_canli_sayfa.png)

**Şekil 4.3.** Canlı deneme sayfası: veri setinin dışından, siyah-beyaz ve sisli bir orman yolu fotoğrafı üzerinde DeepLabV3+'ın çıktısı (eşik 0,998)

Şekil 4.3'te modeli veri setinin dışından aldığımız bir fotoğrafla denedik. Fotoğraf siyah-beyaz ve sisli, yolun üstü yapraklarla kaplı. Bu fotoğraf modelin eğitimde gördüğü görüntülerden oldukça farklı. Sonuç:
- Yolun yalnızca %6,6'sı yeşil kaldı.
- Görüntünün %18,8'i sarı oldu. Bu, doğrulamada hedeflediğimiz %10'un çok üstünde.
- Gökyüzüne yakın bir ağaç kümesi de belirsiz işaretlendi.

Model bu fotoğrafta yolu tam bulamadı. Ama ağaçları ve yamaçları "sürülebilir" de saymadı, emin olmadığı yeri sarı bıraktı. Biz bunu belirsiz bölgenin istediğimiz şekilde çalıştığına dair olumlu bir işaret olarak gördük. Model alışık olmadığı bir görüntüde susmayı seçiyor.

Bu sonuç tek bir fotoğrafa dayanıyor, bir ölçüm değil. Veri seti dışındaki görüntülerde başarının sistemli olarak ölçülmesi bu çalışmanın kapsamı dışında kaldı.

## 4.2. Eğitim Çalışmaları

Eğitimlerin hepsini Google Colab'da NVIDIA Tesla T4 GPU ile yaptık. Yapılan eğitimler:

- **PIDNet-S, tohum 0:**
  - Doğrulama IoU'su en yüksek 15. epokta oldu (%77,4).
  - Sonra aşırı öğrenme başladı ve 30. epokta %73,2'ye düştü.
  - Bölüm 3.4.4'te anlattığımız gibi 15. epoktaki ağırlıkları kullandık.
- **PIDNet-S, tohum 1:**
  - Doğrulama IoU'su yine %77,4 çıktı.
  - Test IoU'su tohum 0'dan 3,9 puan düşük çıktı (%87,9).
  - Bu fark, hafif modelin sonucunun eğitimin rastgeleliğine ne kadar bağlı olduğunu gösteriyor.
- **DeepLabV3+, tohum 0 ve 1:**
  - İki eğitimin sonuçları birbirine yakın: test IoU %93,7 ve %94,2.
  - Tohum 1'in eğitiminde Colab bağlantısı koptu. Eğitim 28. epoktan kaldığı yerden devam etti.
- **ROD, tohum 0:**
  - 12 epok yaklaşık 7 saat sürdü. Eğitim iki kez kesildi ve kaldığı yerden devam etti.
  - Doğrulama IoU'su en yüksek değerine 3. epokta ulaştı (%82,1). Sonra %80 civarında kaldı.
  - Eğitim kaybı 0,050'den 0,011'e düştüğü hâlde doğrulama sonucu iyileşmedi. Bu, modelin eğitim verisini erkenden ezberlediğini gösteriyor. 12 epok bu model için gereğinden uzunmuş.

Öneride her modeli üç kez eğitmeyi planlamıştık. Colab süresi yetmediği için PIDNet-S ve DeepLabV3+'ı ikişer, ROD'u bir kez eğittik. PIDNet-S'in tohum 2 eğitimi başlamıştı ama yarıda durdurduk ve kullanmadık. Bu kararların gerekçesi Bölüm 5'teki Değişiklik Yönetimi kısmında verilmiştir.

## 4.3. Genel Sonuçlar

Modellerin bütün bölümdeki sonuçları Tablo 4.1'de verilmiştir. İki kez eğitilen modellerde değer iki eğitimin ortalamasıdır. Şekil 4.4'te IoU değerleri güven aralıklarıyla birlikte gösterilmiştir.

**Tablo 4.1.** Modellerin genel sonuçları (test ve doğrulama bölümleri)

| Model | Bölüm | IoU | Tehlikeli hata (iki bölgeli) | Tehlikeli hata (üç bölgeli) | Azalma | Belirsiz alan | Duyarlılık (iki → üç bölgeli) |
|---|---|---|---|---|---|---|---|
| PIDNet-S | Test | 89,8 [85,9–92,4] | 2,70 | 0,18 | 92,5 | 4,9 | 92,2 → 77,1 |
| DeepLabV3+ | Test | 93,9 [92,6–95,1] | 3,08 | 0,18 | 94,2 | 4,5 | 96,8 → 83,5 |
| ROD | Test | 93,6 [91,9–95,2] | 3,37 | 0,31 | 90,9 | 3,5 | 96,8 → 87,4 |
| Topluluk | Test | 94,3 [92,7–95,7] | 2,47 | 0,12 | 95,2 | 3,9 | 96,6 → 84,9 |
| PIDNet-S | Doğrulama | 77,4 [74,2–80,0] | 8,72 | 2,17 | 76,0 | 9,8 | 83,6 → 58,4 |
| DeepLabV3+ | Doğrulama | 83,3 [81,1–85,5] | 4,52 | 0,65 | 85,9 | 9,1 | 86,7 → 60,9 |
| ROD | Doğrulama | 82,1 [80,5–84,3] | 7,68 | 2,38 | 69,1 | 10,0 | 88,1 → 61,6 |
| Topluluk | Doğrulama | 84,3 [82,4–86,5] | 3,99 | 0,35 | 91,1 | 9,9 | 87,4 → 58,5 |

![Şekil 4.4](../sonuclar/sekiller/sekil_iou.png)

**Şekil 4.4.** Modellerin IoU değerleri ve %95 güven aralıkları. İçi dolu işaret iki eğitimin ortalamasını, içi boş işaretler tek tek eğitimleri gösteriyor.

Tablo 4.1'den çıkan ilk gözlem şu: bütün modellerde test sonuçları doğrulama sonuçlarından çok daha yüksek. Örneğin PIDNet-S'in IoU'su testte %89,8, doğrulamada %77,4. Bunun en olası nedeni Bölüm 3.1.4'te anlattığımız eksik kayıt. Elimizdeki test bölümünde karlı hava ve alacakaranlık yok. Doğrulama bölümünün ise yarısına yakını karlı ve karanlık bir kayıttan oluşuyor. Bu yüzden her iki bölümün sonucunu birlikte verdik. Doğrulama sonucunu, modelin zor koşullardaki davranışı için daha temkinli bir tahmin olarak okuyoruz.

## 4.4. Belirsiz Bölgenin Etkisi

Belirsiz bölge bütün modellerde, hem testte hem doğrulamada tehlikeli hatayı büyük ölçüde azalttı (Şekil 4.5). İki bölgeli ve üç bölgeli çıktı arasındaki fark her model ve her bölüm için anlamlı çıktı, yani güven aralıkları sıfırı içermiyor. Test bölümündeki azalmalar:

- PIDNet-S: %92,5 [90,6–94,5].
- DeepLabV3+: %94,2 [93,3–97,0].
- ROD: %90,9 [87,4–94,0].
- Topluluk: %95,2 [93,2–97,0].

![Şekil 4.5](../sonuclar/sekiller/sekil_tehlikeli_hata.png)

**Şekil 4.5.** Belirsiz bölge olmadan ve belirsiz bölgeyle tehlikeli hata oranı (hata çubukları %95 güven aralığı)

Doğrulamada seçilen eşikler 1'e çok yakın çıktı: PIDNet-S'te 0,992 (tohum 0) ve 0,930 (tohum 1), DeepLabV3+'ta 0,998, ROD'da 0,989, toplulukta 0,988.

Bu, modellerin sürülebilir dedikleri piksellerin çok büyük kısmına 0,99'un üstünde olasılık verdiğini gösteriyor. Hatalı piksellerin önemli bir kısmı da bu "çok emin" görünen grubun içinde kalıyor.

Seçilen eşik test bölümünde belirsiz alanı %3,5–4,9 düzeyinde tuttu. Yani doğrulamada %10'luk sınıra göre seçilen eşik, testte daha az alan harcadı. Buna karşılık doğrulamadaki karlı ve karanlık kayıtta belirsiz alan bütün modellerde %10'u geçti, %10,9 ile %14,2 arasında kaldı (Tablo 4.4). Bu, eşiğin zor koşullarda daha fazla alanı belirsiz bıraktığını gösteriyor. Güvenlik açısından bu istenen bir davranış. Ancak sabit bir eşiğin her koşulda aynı alan payını garanti etmediğini de gösteriyor.

**Belirsiz bölgenin bedeli.** Belirsiz bölgenin bedelini duyarlılıktaki düşüş gösteriyor. Testte gerçek sürülebilir alanın:
- İki bölgeli çıktıda %92–97'si bulunuyor.
- Üç bölgeli çıktıda %77–87'si "sürülebilir" kalıyor.

Doğrulamada düşüş daha büyük: duyarlılık %84–88'den %58–62'ye iniyor. Demo videolarında da görüldüğü gibi vazgeçilen alanın çoğu yolun kenarları ve uzak kısmı. Bir araç için bu, yolun ortasında ilerlemeye devam edip kenarlarda temkinli olmak anlamına geliyor.

**Risk-kapsama eğrisi.** Şekil 4.6, belirsiz sayılan alan arttıkça tehlikeli hatanın nasıl düştüğünü eşikten bağımsız olarak gösteriyor. Tablo 4.2'de test bölümünde %5, %10 ve %15 düzeylerindeki değerler verilmiştir.

![Şekil 4.6](../sonuclar/sekiller/sekil_risk_kapsama.png)

**Şekil 4.6.** Risk-kapsama eğrileri (dikey çizgi: %10 hedef sınırı)

**Tablo 4.2.** Test bölümünde risk-kapsama değerleri (tohum 0; tehlikeli hata % / azalma %)

| Belirsiz alan | PIDNet-S | DeepLabV3+ | ROD | Topluluk |
|---|---|---|---|---|
| %0 (iki bölgeli) | 3,71 / – | 3,01 / – | 3,37 / – | 2,47 / – |
| %5 | 0,15 / 96,1 | 0,15 / 95,2 | 0,13 / 96,3 | 0,06 / 97,7 |
| %10 | 0,02 / 99,5 | 0,09 / 97,0 | 0,07 / 98,0 | 0,00 / 99,8 |
| %15 | 0,01 / 99,7 | 0,09 / 97,0 | 0,07 / 98,0 | 0,00 / 99,8 |

Testte eğrilerin hepsi belirsiz alan %5'e ulaşmadan hızla düşüyor ve sonra neredeyse sıfırda kalıyor. Doğrulamada ise düşüş daha yavaş.

Doğrulamada PIDNet-S ve ROD'un eğrileri birbirine yakın. DeepLabV3+ ve topluluğun eğrileri ise bu iki modelin belirgin olarak altında. Bu da topluluğun ve DeepLabV3+'ın güven puanlarının hatalı pikselleri daha iyi ayırdığını gösteriyor.

Tablo 4.2'de DeepLabV3+, ROD ve topluluk için %10 ile %15 düzeyleri aynı çıkıyor. Bu, Bölüm 3.6'da anlattığımız histogram çözünürlüğü sınırlamasından kaynaklanıyor. Bu modeller piksellerin büyük kısmına 0,999'un üstünde olasılık veriyor ve bu son kutunun içi ayrıştırılamıyor. Bu yüzden %15 düzeyindeki değerleri gerçek değerin üst sınırı olarak okumak gerekiyor.

## 4.5. Koşullara Göre Sonuçlar

Test bölümündeki koşul sonuçları Tablo 4.3'te, doğrulama bölümündeki koşul sonuçları Tablo 4.4'te verilmiştir. Koşul tablolarını her eğitim için ayrı hesapladık. Tabloda tohum 0 eğitimlerini ve topluluğu gösterdik.

**Tablo 4.3.** Test bölümünde koşullara göre IoU ve tehlikeli hata (iki bölgeli → üç bölgeli). Parantez içinde kare ve kayıt sayısı.

| Koşul | PIDNet-S | DeepLabV3+ | ROD | Topluluk |
|---|---|---|---|---|
| Güneşli (1.068; 3) | 92,9 · 1,42 → 0,11 | 93,7 · 1,65 → 0,02 | 93,7 · 1,93 → 0,06 | 94,1 · 1,34 → 0,04 |
| Yağmurlu (405; 1) | 87,8 · 10,88 → 0,74 | 94,9 · 3,48 → 0,37 | 95,1 · 4,08 → 0,53 | 95,1 · 3,94 → 0,32 |
| Sisli (720; 1) | 91,5 · 4,09 → 0,15 | 93,2 · 4,43 → 0,26 | 93,2 · 4,79 → 0,51 | 94,3 · 3,33 → 0,15 |
| Parlak ışık (359; 1) | 89,9 · 1,54 → 0,14 | 91,8 · 1,17 → 0,02 | 91,7 · 0,97 → 0,03 | 91,9 · 0,98 → 0,06 |
| Gün ışığı (709; 2) | 94,4 · 1,36 → 0,10 | 94,6 · 1,87 → 0,02 | 94,6 · 2,37 → 0,07 | 95,2 · 1,51 → 0,03 |
| Karanlık (1.125; 2) | 90,7 · 5,71 → 0,29 | 93,6 · 4,22 → 0,29 | 93,6 · 4,63 → 0,51 | 94,4 · 3,47 → 0,19 |

Biçim: IoU · tehlikeli hata (iki bölgeli) → tehlikeli hata (üç bölgeli), hepsi %.

**Tablo 4.4.** Doğrulama bölümünde koşullara göre sonuçlar. Her koşul tek bir kayıttan geliyor ve hava ile ışık birlikte değişiyor.

| Koşul (kare) | PIDNet-S | DeepLabV3+ | ROD | Topluluk | Belirsiz alan |
|---|---|---|---|---|---|
| Karlı + karanlık (587) | 77,0 · 5,43 → 0,83 | 82,1 · 4,19 → 0,51 | 80,5 · 11,15 → 4,20 | 82,5 · 4,16 → 0,50 | %10,9–14,2 |
| Güneşli + gün ışığı (356) | 78,2 · 18,07 → 7,57 | 88,0 · 6,09 → 0,81 | 86,1 · 3,66 → 0,29 | 89,2 · 4,96 → 0,27 | %5,4–9,6 |
| Yağmurlu + alacakaranlık (302) | 77,5 · 7,34 → 1,80 | 83,6 · 1,92 → 0,08 | 81,8 · 1,50 → 0,08 | 83,4 · 2,12 → 0,08 | %7,0–8,2 |

Tablolardan çıkardığımız sonuçlar şunlar:

1. **IoU koşullara göre az değişiyor, tehlikeli hata çok değişiyor.**
   - Testte DeepLabV3+, ROD ve topluluğun IoU'su bütün koşullarda %91,7 ile %95,2 arasında.
   - Aynı modellerin iki bölgeli tehlikeli hatası ise güneşli, gün ışığı ve parlak ışıkta %1–2,4. Yağmurlu, sisli ve karanlık koşullarda %3,3–4,8, yani yaklaşık iki katı.
   - Bu, bütün test bölümünün tek bir IoU ortalamasıyla verilmesinin (Bölüm 1.3) güvenlik açısından önemli farkları gizlediğini gösteriyor.
2. **En zor test koşulu hafif model için yağmur.**
   - PIDNet-S'in yağmurlu kayıttaki tehlikeli hatası %10,88. Bu oran diğer modellerin yaklaşık üç katı.
   - Bu kayıt, makaledeki sayılardan çıkan etikete göre karanlık koşulda (tes_03). Ancak Şekil 4.1'deki karede görüldüğü gibi görüntü bulutlu bir gündüz kadar aydınlık. Bu yüzden yağmurun ve ışığın etkisini bu kayıtta ayıramıyoruz.
3. **Belirsiz bölgeyle bütün test koşullarında tehlikeli hata en fazla %0,74'e iniyor.** En büyük kazanç da tam olarak en kötü koşullarda oluyor. Örneğin PIDNet-S'in yağmurdaki tehlikeli hatası %10,88'den %0,74'e iniyor.
4. **Doğrulamadaki en zor koşul karlı ve karanlık kayıt.**
   - Bütün modellerin IoU'su en düşük bu kayıtta.
   - ROD'un tehlikeli hatası belirsiz bölgeyle bile %4,20'de kalıyor.
   - Bu kayıt test bölümünde bulunmayan karlı koşulu temsil ediyor. Bu yüzden test sonuçlarının modellerin karda nasıl davranacağını göstermediğini düşünüyoruz.
5. **PIDNet-S'in doğrulamadaki güneşli kayıtta beklenmedik bir zayıflığı var.** Tehlikeli hata %18,07, belirsiz bölgeyle bile %7,57. Bu kayıtta IoU yüksek görünse de (%78,2) model sürülemez alanı fazlaca sürülebilir sayıyor. Tohum 1'de bu oran %10,39 → %1,22. Bu sonuç büyük ölçüde eğitimin rastgeleliğine bağlı görünüyor.

Bu bulguları kesin bir sıralama olarak değil, bir eğilim olarak yorumlamak gerekiyor. Test bölümünde yağmurlu, sisli ve parlak ışık koşulları tek bir kayıttan geliyor. Doğrulamada ise her koşul tek bir kayıt.

## 4.6. Modellerin Karşılaştırılması ve Topluluk

Modeller arasındaki farkları eşleştirilmiş blok önyüklemeyle sınadık (Bölüm 3.8). Test bölümünde anlamlı çıkan ve çıkmayan farklar Tablo 4.5'te verilmiştir.

**Tablo 4.5.** Test bölümünde modeller arasındaki farklar (A − B, yüzde puan, %95 güven aralığı)

| Karşılaştırma | IoU farkı | Tehlikeli hata farkı (iki bölgeli) | Tehlikeli hata farkı (üç bölgeli) |
|---|---|---|---|
| PIDNet-S − DeepLabV3+ | **−4,14** [−7,00; −2,45] | −0,38 [−1,26; 0,85] | 0,00 [−0,05; 0,12] |
| PIDNet-S − ROD | **−3,84** [−6,57; −2,05] | −0,67 [−1,87; 0,67] | −0,13 [−0,36; 0,04] |
| DeepLabV3+ − ROD | 0,30 [−0,23; 0,80] | −0,29 [−0,90; 0,19] | **−0,13** [−0,34; −0,03] |
| DeepLabV3+ − Topluluk | −0,35 [−0,87; 0,08] | **0,61** [0,25; 1,02] | 0,06 [−0,02; 0,10] |
| ROD − Topluluk | **−0,65** [−1,46; −0,07] | **0,90** [0,40; 1,61] | **0,19** [0,06; 0,41] |
| PIDNet-S − Topluluk | **−4,49** [−6,93; −3,07] | 0,23 [−0,42; 1,31] | **0,06** [0,02; 0,14] |

Kalın yazılanlar anlamlı farklardır (güven aralığı sıfırı içermiyor).

Bu karşılaştırmadan çıkan sonuçlar:

- **Hafif model IoU'da geride kalıyor.** PIDNet-S'in IoU'su diğer bütün modellerden anlamlı olarak düşük, aradaki fark yaklaşık 4 puan.
- **Hafif model güvenlikte geride kalmıyor.** Tehlikeli hatada PIDNet-S ile DeepLabV3+ ve ROD arasında anlamlı bir fark yok.
- **Büyük ön eğitimli model belirgin bir üstünlük sağlamadı.** DeepLabV3+ ile ROD'un IoU'su istatistiksel olarak ayırt edilemiyor (0,30 puan fark). Belirsiz bölgeli tehlikeli hatada ise DeepLabV3+ biraz daha iyi. ROD 29,4 milyon parametreli ve 20 kat yavaş olduğu hâlde bizim düzenimizde 4,4 milyon parametreli DeepLabV3+'tan iyi çıkmadı.
- **Topluluk en iyi sonucu verdi, ancak farkın bir kısmı belirsiz.**
  - ROD'dan bütün ölçütlerde anlamlı olarak iyi.
  - DeepLabV3+'a göre iki bölgeli tehlikeli hatada anlamlı olarak daha iyi (0,61 puan).
  - DeepLabV3+'a göre IoU ve üç bölgeli tehlikeli hatada fark anlamlı değil.
  - Doğrulamada topluluk DeepLabV3+'tan IoU'da (1,03 puan) ve üç bölgeli tehlikeli hatada (0,30 puan) anlamlı olarak daha iyi.

## 4.7. Performans Testi (Hız)

Hızı Bölüm 3.6'da anlattığımız gibi ölçtük. Sonuçlar Tablo 4.6'da verilmiştir.

**Tablo 4.6.** Modellerin büyüklüğü ve T4 GPU'daki hızı (tohum 0)

| Model | Parametre (milyon) | Girdi boyutu | Saniyede görüntü | N3 (≥ 30) |
|---|---|---|---|---|
| PIDNet-S | 7,7 | 640×352 | 93,1 | Sağlanıyor |
| DeepLabV3+ | 4,4 | 640×352 | 102,8 | Sağlanıyor |
| ROD | 29,4 (eğitilen 7,0) | 1024×576 | 5,3 | Sağlanmıyor |
| Topluluk | 41,5 | – | 4,8 (hesaplanan) | Sağlanmıyor |

Aynı modelin farklı Colab oturumlarında ölçülen hızı da farklı çıktı. Örneğin PIDNet-S'in tohum 1 eğitiminde 66,0, DeepLabV3+'ın tohum 1 eğitiminde 113,2 görüntü/sn ölçtük. Colab'da aynı fiziksel GPU'nun başka kullanıcılarla paylaşılıyor olabileceğini düşünüyoruz. Bu yüzden hız değerlerini kesin değil, yaklaşık olarak okumak gerekiyor.

Yine de sonuç açık. PIDNet-S ve DeepLabV3+ saniyede 30 görüntü sınırının üç katından hızlı. ROD ve topluluk ise bu sınırın çok altında kalıyor.

Belirsiz bölge hıza hiçbir yük getirmiyor. Modelin zaten ürettiği olasılık bir eşikle karşılaştırılıyor, o kadar.

Bu sonuçlara göre araç üzerinde anlık kullanım için DeepLabV3+ ya da PIDNet-S'i öneriyoruz. Topluluk ve ROD ise kayıtlı görüntülerin sonradan incelenmesi gibi hızın önemli olmadığı işler için uygun.

## 4.8. Hipotezlerin Sınanması

**H1 (PIDNet-S en az %75 IoU): Desteklendi, ancak doğrulamada sınırda.**
- Testte iki eğitimin ortalaması %89,8 [85,9–92,4]. Güven aralığının tamamı %75'in üstünde.
- Doğrulamada ortalama %77,4. Bu değer hedefin üstünde, ama güven aralığının alt ucu (%74,2) %75'in biraz altına iniyor.
- Doğrulamadaki karlı ve karanlık kayıtta tohum 0 %77,0, tohum 1 %75,1 IoU verdi.
- Sonuç: hafif model, elimizdeki test bölümünde hedefi rahatça geçiyor. En zor koşulda ise hedefin hemen üstünde kalıyor.

**H2 (belirsiz alan ≤ %10 iken tehlikeli hatada en az %30 azalma): Bütün modellerde açık farkla desteklendi.**
- Doğrulamada seçilen eşikle testte elde edilen azalma %90,9–95,2.
- Bu azalmanın güven aralıklarının alt ucu bile %87'nin üstünde.
- Risk-kapsama eğrisinde %10 düzeyinde azalma %97–99,8.
- Doğrulamada en düşük azalma ROD'da %69,1, yine %30 hedefinin çok üstünde.
- Hedefimiz baştan beklediğimizden çok daha kolay karşılandı. Bunun nedeni hataların büyük kısmının yol kenarlarında ve modelin zaten daha az emin olduğu piksellerde toplanması.

## 4.9. Literatürle Karşılaştırma

Kendi sonuçlarımızı yayımlanmış sonuçlarla karşılaştırırken bir noktaya dikkat etmek gerekiyor. Bizim test bölümümüz 2.193 görüntü, makaledeki test bölümü ise 2.555 görüntü. Eksik olan karlı ve alacakaranlık kaydı büyük olasılıkla zor bir kayıt. Bu yüzden sonuçlarımız yayımlanmış sonuçlarla tam olarak karşılaştırılabilir değil.

- **ROD:** [8]'de ORFD testinde %96,7 IoU bildiriliyor. Bizim yeniden eğittiğimiz modelde %93,6 çıktı. Fark 3,1 puan. Bu farkın nedenini kesin olarak bilmiyoruz. Eğitim ayrıntılarındaki farklılıklar ve yalnızca tek bir eğitim yapmış olmamız olası nedenler.
- **DeepLabV3+:** [8]'de ORFD için %65,5 IoU bildiriliyor. Biz aynı gövdeyle %93,9 elde ettik. Bu çok büyük farkın nedenini bilmiyoruz. Farkın, [8]'deki eğitim ayarlarıyla bizimkiler arasındaki farklardan kaynaklanması muhtemel. Bizim kurulumumuzda klasik bir bölütleme modeli, çok daha büyük ön eğitimli bir modelle aynı düzeye ulaştı. Bu, literatürdeki "klasik modeller %70'in altında kalıyor" bilgisinin (Bölüm 1.2) iyi ayarlanmış bir eğitimde geçerli olmayabileceğini gösteriyor. Bu bulgu, H1'in %75 hedefini seçerken dayandığımız varsayımı da zayıflatıyor.
- **Koşul bazlı ve belirsizlik sonuçları:** İncelediğimiz çalışmalarda koşullara ayrılmış sonuç ya da belirsiz bölge ölçümü bulunmadığı için bu sonuçlarımızı doğrudan karşılaştırabileceğimiz bir değer yok.

## 4.10. Testler

**Birim testleri.** Değerlendirme kodunu `test_degerlendirme.py` dosyasındaki altı testle sınadık:

1. Küçük bir örnekte IoU, tehlikeli hata ve duyarlılığın elle hesaplanan değerlerle karşılaştırılması.
2. Önerideki 1.000 piksellik örneğin (%8 → %5, %37,5 azalma) aynen çıkması.
3. Risk-kapsama eğrisinin doğru hesaplanması.
4. Eşik seçiminin belirsiz alan sınırını aşmaması.
5. Koşul tablolarındaki sayımların toplamının bütün bölümle tutarlı olması.
6. Olasılık haritasının etiket boyutuna doğru büyütülmesi.

Bunlara ek olarak histogram yöntemiyle hesaplanan ölçütlerin, 1280×720 boyutunda doğrudan hesapla aynı sonucu verdiğini kontrol ettik. Bütün testler geçti.

**Uçtan uca testler.** Her not defterini Colab'da çalıştırmadan önce kendi bilgisayarımızda sahte veriyle denedik. Rastgele görüntüler ve etiketlerle kurulmuş küçük bir sahte veri seti hazırladık. Bu veriyle üç modelin her biri için şu adımları sınadık:
- Eğitim.
- Bağlantı koptuktan sonra kaldığı yerden devam.
- Parça parça değerlendirme.
- Rapor üretimi.
- Topluluk ve demo.

Bu sayede birçok hatayı GPU süresi harcamadan bulduk. Ancak sahte veri gerçek verideki her durumu taşımadığı için iki hata ancak Colab'da ortaya çıktı (Bölüm 4.12).

**Performans testi.** Bölüm 4.7'de verilmiştir.

**Sızma testi.** Sistemimiz kullanıcı hesabı, kişisel veri ya da kalıcı bir sunucu içermiyor. Çalışma kayıtlı bir veri seti üzerinde yapılıyor. Canlı deneme sayfası ise yalnızca deneme süresince açık kalan geçici bir Gradio bağlantısıyla çalışıyor. Bu yüzden sızma testi yapmadık. Sistemin bir araçta ya da kalıcı bir web hizmeti olarak kullanılması durumunda böyle bir testin gerekeceğini Bölüm 6'da belirttik.

## 4.11. Gereksinimlerin Karşılanması

Bölüm 2.2'deki gereksinimlerin durumu Tablo 4.7'de verilmiştir.

**Tablo 4.7.** Gereksinimlerin karşılanma durumu

| No | Durum | Kanıt |
|---|---|---|
| F1 | Karşılandı | 23.660 dosyanın SHA-1 özeti resmi torrentle aynı (Bölüm 3.1.2) |
| F2 | Kısmen | 29 kayıt bulundu. Makalede 30 kayıt var, eksik kayıt yayımlanan veride yok (Tablo 3.1) |
| F3 | Karşılandı | İki kişi, kappa 0,46 / 0,73. Sayılar makaleyle tutarlı. Eğitim etiketleri kesin değil (Bölüm 3.2) |
| F4 | Karşılandı | Üç modelin eğitim günlükleri ve en iyi ağırlıkları Drive'da |
| F5 | Karşılandı | Olasılık haritaları 1280×720 boyutunda üretiliyor (birim testi 6) |
| F6 | Karşılandı | Birim testleri 1–2; Şekil 4.1–4.3 |
| F7 | Karşılandı | Doğrulamadaki belirsiz alan bütün modellerde ≤ %10 (Tablo 4.1) |
| F8 | Karşılandı | Tablo 4.1, 4.3, 4.4; birim testi 5 |
| F9 | Karşılandı | Blok önyükleme, 1.000 tekrar (Bölüm 3.8) |
| F10 | Karşılandı | Topluluk sonuçları (Tablo 4.1, 4.5) |
| F11 | Karşılandı | İki demo videosu ve canlı deneme sayfası (Bölüm 4.1). Video sekmesi Colab'da denenmedi |
| N1 | Karşılandı | Bölüm 4.8, H1 |
| N2 | Karşılandı | Bölüm 4.8, H2 |
| N3 | Kısmen | PIDNet-S ve DeepLabV3+ sağlıyor. ROD ve topluluk sağlamıyor (Tablo 4.6) |
| N4 | Karşılandı | Bağlantı birçok kez koptu (örneğin ROD'da iki, DeepLabV3+ tohum 1'de bir kez); her seferinde kaldığı yerden sürdü (Bölüm 4.2) |
| N5 | Karşılandı | Parça parça değerlendirmeden sonra bellek sorunu çıkmadı (Bölüm 4.12) |
| N6 | Karşılandı | Her sonuç klasöründe `ozet.json`; tablolar ve grafikler `analiz.py` ve `sekiller.py` ile yeniden üretiliyor; kod GitHub'da |
| N7 | Karşılandı | Bütün kod yerelde CPU ile sahte veride çalıştırıldı |

## 4.12. Karşılaşılan Sorunlar ve Çözümleri

Çalışma sırasında karşılaştığımız sorunlar ve bunlara bulduğumuz çözümler Tablo 4.8'de verilmiştir.

**Tablo 4.8.** Karşılaşılan sorunlar ve çözümleri

| Sorun | Nedeni | Çözüm |
|---|---|---|
| Veri seti resmi kanallardan indirilemedi | Torrentin paylaşanı yok; Baidu yurt dışından kayıt kabul etmiyor | Topluluk kopyası alındı ve SHA-1 ile doğrulandı (öneride B planı) |
| Gözle koşul etiketleri tutarsız çıktı (hava κ = 0,46) | Kameranın otomatik pozlaması; sis ve yağmurun görüntüde benzemesi | İki kişinin etiketleri makaledeki sayılara uyacak şekilde tamsayılı programlamayla birleştirildi |
| Değerlendirme sırasında Colab'ın belleği doldu ve oturum çöktü | Eğitim önbelleği ve işletim sisteminin dosya önbelleği belleği doldurdu | Değerlendirme 150 karelik parçalara bölündü; her parça ayrı bir süreçte çalışıyor |
| Colab bağlantısı uzun eğitimlerde, özellikle gece koptu | Colab'ın oturum sınırları | Her epok ayrı süreçte; durum Drive'a önce geçici adla yazılıp sonra yeniden adlandırılıyor; kaldığı yerden devam |
| Güven aralığı hesabı yaklaşık 20 GB bellek istedi | `.npz` dosyasındaki dizi her kare için yeniden açılıyordu | Diziler bir kez okunacak şekilde düzeltildi |
| Yerel testte eğitim takıldı | Windows'ta veri yükleyicinin yardımcı süreçleri takılıyor | Yardımcı süreç sayısı ortam değişkenine bağlandı (Colab'da 2, yerelde 0) |
| Topluluk raporu Colab'da hata verdi (KeyError) | İlk eğitimlerin özet dosyalarında parametre sayısı alanı yoktu | Alan yoksa "bilinmiyor" yazılacak şekilde düzeltildi |
| Demo komutu Colab'da hata verdi (ValueError) | Gerçek koşul dosyasında sahte veridekinden fazla sütun vardı | Dosya, ortak okuma fonksiyonuyla okunacak şekilde değiştirildi |
| Risk-kapsama eğrisinde %10 ve %15 aynı çıktı | Olasılıkların çoğu 0,999–1 kutusunda yığılıyor | Düzeltilmedi; sınırlama olarak raporlandı (Bölüm 3.6). Daha ince kutularla yeniden değerlendirme Bölüm 6'da öneriliyor |
| ROD 3. epoktan sonra iyileşmedi | Küçük çıktı ağının eğitim verisini çabuk ezberlemesi | En iyi epok doğrulamaya göre seçildiği için sonuca etkisi olmadı; ek süre harcanmış oldu |
| Planlanan sayıda eğitim yapılamadı | Colab süresi ve teslim tarihi | Eğitim sayısı azaltıldı (Bölüm 5, Değişiklik Yönetimi) |

Son iki hata (KeyError ve ValueError), sahte veriyle yaptığımız testlerin gerçek veriyi tam olarak temsil etmediği yerlerden çıktı. İki hata da Colab'da birkaç dakika içinde bulunup düzeltildi ve sonuçları etkilemedi. Bundan sonraki çalışmalarda sahte verinin dosya biçimlerini gerçek dosyalardan kopyalayarak üretmenin bu tür hataları önleyeceğini düşünüyoruz.
