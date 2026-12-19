# BÖLÜM 6. SONUÇ VE ÖNERİLER

Bu bölümde önce araştırma sorularına ve hipotezlere bulduğumuz cevapları özetliyoruz. Ardından çalışmanın katkılarını, sınırlamalarını ve gelecekte yapılabilecek çalışmaları veriyoruz. Son olarak bu projeden edindiğimiz kazanımları anlatıyoruz.

## 6.1. Sonuçlar

Bu çalışmada yalnız kamera görüntüsüyle arazide sürülebilir alanı bulan dört modeli aynı veri, aynı kod ve aynı ölçütlerle değerlendirdik. Bu modeller PIDNet-S, DeepLabV3+, ROD ve bu üçünün topluluğu. Modellere emin olmadıkları alanı ayrıca bildiren bir "belirsiz bölge" çıktısı ekledik. Bölüm 1.4'teki araştırma sorularına bulduğumuz cevaplar şunlar:

**1. Yalnız kamera kullanan bir model hangi koşullarda güvenilir?**
- Elimizdeki test bölümünde bütün modeller ve eğitimler her koşulda yaklaşık %85 ve üzerinde IoU'ya ulaştı. En düşük değer %85,0 (PIDNet-S tohum 1, parlak ışık).
- Koşullar arasındaki asıl fark IoU'da değil, tehlikeli hatada ortaya çıktı. Yağmurlu, sisli ve karanlık koşullarda modelin "sürülebilir" dediği alandaki hata payı, güneşli ve gün ışığındaki koşullara göre yaklaşık iki kat daha büyük.
- Hafif modelin tohum 0 eğitiminde yağmurlu kayıtta bu oran %10,9'a çıktı (tohum 1'de %5,6).
- Test bölümünde bulunmayan karlı ve karanlık koşul, doğrulama bölümünde bütün modeller için en zor koşul oldu.
- Sonuç olarak yalnız kamera, iyi koşullarda yeterli görünüyor. Kötü hava ve düşük ışıkta ise modelin hata payı belirgin olarak artıyor. Bu yüzden ortalama tek bir IoU değeri, güvenlik açısından önemli farkları gizliyor.

**2. Farklı modeller ve topluluk nasıl ayrışıyor?**
- Hafif model (PIDNet-S) IoU'da diğerlerinden yaklaşık 4 puan geride kaldı. İki bölgeli tehlikeli hatada ise diğerlerinden anlamlı olarak farklı değil.
- Büyük ön eğitimli model (ROD), 4,4 milyon parametreli DeepLabV3+'tan daha iyi bir sonuç vermedi. Üstelik yaklaşık 20 kat yavaş.
- Topluluk en düşük tehlikeli hatayı verdi. Ancak üç modeli art arda çalıştırdığı için gerçek zamanlı kullanıma uygun değil.
- Anlık kullanım için DeepLabV3+ ya da PIDNet-S'i uygun bulduk. Kayıtlı görüntülerin incelenmesi için topluluğu uygun bulduk.

**3. Model yanıldığı bölgeleri önceden işaretleyebiliyor mu?**
- Evet, büyük ölçüde. Modelin kendi çıktı olasılığına dayanan basit bir eşikle, görüntünün %3,5–4,9'unu belirsiz bırakarak testte tehlikeli hatayı %90,9–95,2 azalttık. Bu azalma bütün modellerde istatistiksel olarak anlamlı.
- Bu işlem hıza hiçbir yük getirmiyor.
- Bedeli, sürülebilir alanın bir kısmından vazgeçilmesi: duyarlılık testte %92–97'den %77–87'ye iniyor.
- Belirsiz bölge çoğunlukla yol kenarlarına yerleşiyor. Model veri setinin dışındaki bir fotoğrafta da emin olmadığı alanı sürülebilir saymak yerine belirsiz bıraktı.

**Hipotezler:**
- **H1 (hafif model en az %75 IoU):** Desteklendi. Testte ortalama %89,8. Doğrulamada ortalama %77,4 ile sınırda kaldı, çünkü güven aralığının alt ucu %74,2.
- **H2 (belirsiz alan ≤ %10 iken tehlikeli hatada en az %30 azalma):** Bütün modellerde açık farkla desteklendi.

## 6.2. Çalışmanın Katkıları

1. ORFD üzerinde yayımlanmış sonuçlardan farklı olarak, sonuçları hava ve ışık koşullarına ayırarak verdik. Bunun için 29 sürüş kaydının koşul etiketlerini çıkardık. Bu etiketleri iki bağımsız etiketleyici ve makaledeki sayılarla tutarlılık kontrolüyle elde ettik.
2. Belirsiz bölgenin tehlikeli hatayı ne kadar azalttığını ve bunun bedelini (vazgeçilen sürülebilir alan) dört model için ölçtük.
3. Sonuçların şans eseri olup olmadığını, art arda karelerin bağımsız olmadığını hesaba katan blok önyükleme yöntemiyle sınadık.
4. Kodu, koşul etiketlerini ve sonuçları GitHub'da herkese açık olarak paylaştık. Böylece sonuçlarımız başkaları tarafından yeniden üretilebilir.

## 6.3. Sınırlamalar

- Elimizdeki test bölümünde karlı hava ve alacakaranlık koşulları yok. Bu koşullar hakkındaki bulgularımız tek bir doğrulama kaydına dayanıyor.
- Doğrulama ve test bölümlerinde hava ile ışık birlikte değişiyor ve birçok koşul tek bir kayıttan geliyor. Koşul sonuçları kesin bir sıralama değil, eğilim olarak yorumlanmalı.
- Eğitim sayısı planlanandan az. Hafif modelin iki eğitimi arasında test IoU'sunda 3,9 puan fark var. Bu da tek bir eğitime dayanan sonuçların yanıltıcı olabileceğini gösteriyor.
- Olasılık histogramının çözünürlüğü (0,001) 1'e çok yakın olasılıkları ayırmaya yetmedi. Bu, bazı risk-kapsama değerlerini etkiledi.
- Bütün değerlendirme tek bir veri setinde ve kayıtlı görüntülerde yapıldı. Model gerçek bir araçta denenmedi.
- Sürülebilirliği veri setinin tanımıyla, binek bir otomobil için ele aldık. Farklı araç tipleri için sürülebilirlik farklı olabilir.

## 6.4. Gelecekte Yapılabilecek Çalışmalar

1. **Yerli ve daha dengeli bir veri seti.** Türkiye'deki orman ve tarım yollarında kar, sis ve gece koşullarında görüntü toplanması. Hava ve ışık koşullarının birbirinden bağımsız değiştiği kayıtlarla etkilerinin ayrılması.
2. **Daha fazla eğitim.** Her modelin en az üç kez eğitilmesi. Aynı modelin farklı eğitimlerinden kurulan topluluğun denenmesi.
3. **Daha ince olasılık histogramı.** Olasılıkların logaritmik ölçekte ya da ham çıktı (logit) üzerinden saklanması. Böylece 0,999'un üstündeki değerler de ayrıştırılabilir.
4. **Güven puanının iyileştirilmesi.** Modellerin aşırı emin olduğu görüldü: seçilen eşikler 0,93 ile 0,998 arasındaydı ve çoğu 0,99'a çok yakındı. Sıcaklık ölçekleme gibi kalibrasyon yöntemleri ya da ham çıktıya dayalı güven ölçüleri [18] denenebilir.
5. **Koşula göre eşik.** Sabit bir eşik, zor koşullarda daha fazla alanı belirsiz bıraktı. Görüntünün parlaklığına ya da modelin genel belirsizliğine göre ayarlanan bir eşik denenebilir.
6. **Zamansal tutarlılık.** Video karelerinin art arda geldiği bilgisi kullanılarak, tek karelik hataların ve belirsiz alanın azaltılması.
7. **Gömülü donanım ve saha denemesi.** Hafif modellerin araç üzerinde kullanılabilecek gömülü bir bilgisayarda hız ve güç ölçümü ve kontrollü bir alanda gerçek araçla denenmesi. Sistem kalıcı bir hizmete dönüşürse sızma testi gibi güvenlik testlerinin yapılması.
8. **Bildiri.** Önerideki hedef doğrultusunda sonuçların uluslararası bir bildiri olarak sunulması.

## 6.5. Kazanımlarımız

Bu proje boyunca derin öğrenmeyle görüntü bölütleme modellerinin eğitilmesini ve değerlendirilmesini uygulamalı olarak öğrendik. Bir sonucun yalnızca ortalamasıyla değil, güven aralığıyla ve hangi koşulda elde edildiğiyle birlikte verilmesinin önemini gördük.

Sınırlı ve kesintili bir hesaplama ortamında çalışmak bize yazılım tasarımı açısından da önemli dersler verdi:
- Kaldığı yerden devam edebilen bir kod yazmanın önemi.
- İşi küçük parçalara bölmenin faydası.
- Kodu önce sahte veriyle denemenin kısıtlı GPU süremizi korumadaki faydası.

Plandan sapmak zorunda kaldığımız her noktada kararımızı ve gerekçesini kaydetmenin, sonuçları dürüstçe raporlamayı kolaylaştırdığını da deneyimledik.
