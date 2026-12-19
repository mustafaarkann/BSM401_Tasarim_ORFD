# ÖN KISIM

## KAPAK BİLGİLERİ

- **Ders:** BSM 401 BİLGİSAYAR MÜHENDİSLİĞİ TASARIMI
- **Başlık (en fazla 3 satır):**
  - BELİRSİZLİK TABANLI SÜRÜLEBİLİR ALAN TESPİTİ:
  - ARAZİ ORTAMINDA TEK KAMERA PERFORMANSININ
  - HAVA VE IŞIK KOŞULLARINA GÖRE ANALİZİ
- **Öğrenciler:**
  - B231210089 - Mustafa ARKAN
  - B231210083 - Murat Haktan BALIM
- **Bölüm:** BİLGİSAYAR MÜHENDİSLİĞİ
- **Danışman:** Doç. Dr. İsmail ÖZTEL
- **Dönem:** 2026-2027 Güz Dönemi

## ÖNSÖZ

Arazide ilerleyen bir aracın önündeki zeminin neresinden güvenle geçebileceğini bilmesi, otonom ve sürücü destekli araçların temel sorunlarından biri. Bu tasarım çalışmasında bu soruyu yalnızca bir kamera görüntüsüyle cevaplamaya çalıştık. Bunu yaparken yalnızca modellerin ne kadar başarılı olduğuna değil, hangi koşulda zayıfladıklarına ve yanıldıkları yeri belli edip edemediklerine de baktık.

Çalışmanın konusu, TÜBİTAK 2209-A Üniversite Öğrencileri Araştırma Projeleri Destekleme Programı'na sunduğumuz araştırma önerisiyle aynıdır. Bu kitapçıkta önerinin dönem içinde gerçekleştirdiğimiz kısmını anlattık. Plandan ayrıldığımız noktaları da gerekçeleriyle birlikte açıkça yazdık.

Çalışma boyunca bize yol gösteren danışman hocamız Doç. Dr. İsmail ÖZTEL'e teşekkür ederiz. ORFD veri setini ve kullandığımız modellerin kodlarını açık olarak paylaşan araştırmacılara da teşekkür ederiz. Bu paylaşımlar olmasaydı bu çalışmayı bir dönemde yapmamız mümkün olmazdı.

## SİMGELER VE KISALTMALAR LİSTESİ

| Simge / Kısaltma | Açıklama |
|---|---|
| p | Modelin bir piksel için ürettiği sürülebilir olma olasılığı |
| t | Belirsiz bölgenin üst eşiği |
| κ | Cohen kappa uyum katsayısı |
| DP | Doğru pozitif |
| YP | Yanlış pozitif (tehlikeli hata) |
| YN | Yanlış negatif |
| AdamW | Ağırlık azaltmalı Adam eniyileme yöntemi |
| CUDA | NVIDIA GPU'ları için paralel hesaplama platformu |
| FP16 | 16 bitlik kayan noktalı sayı (yarı hassasiyet) |
| GA | Güven aralığı |
| GPU | Grafik işlem birimi |
| H1, H2 | Birinci ve ikinci hipotez |
| IoU | Kesişim / birleşim oranı (Intersection over Union) |
| İP | İş paketi |
| LiDAR | Lazerle mesafe ölçen algılayıcı (Light Detection and Ranging) |
| OHEM | Zor örnek madenciliği (Online Hard Example Mining) |
| ORFD | Arazi sürülebilir alan veri seti (Off-Road Freespace Detection) |
| PIDNet-S | PIDNet ağının küçük sürümü |
| ROD | Yalnız kamerayla hızlı arazi sürülebilir alan tespiti yöntemi (RGB-Only Fast and Efficient Off-Road Freespace Detection) |
| SGD | Olasılıksal gradyan inişi (Stochastic Gradient Descent) |
| SHA-1 | Güvenli özet algoritması 1 (Secure Hash Algorithm 1) |
| SOTIF | Amaçlanan işlevin güvenliği (Safety of the Intended Functionality) |
| UML | Birleşik modelleme dili (Unified Modeling Language) |
| ViT | Görüntü dönüştürücüsü (Vision Transformer) |

## ÖZET

**Anahtar kelimeler:** Sürülebilir alan tespiti, anlamsal bölütleme, arazi algılama, belirsizlik, derin öğrenme

Arazide ilerleyen bir araç için en tehlikeli hatalardan biri, geçilemeyecek bir yeri geçilebilir saymaktır. Bu tasarım çalışmasında, yalnız kamera görüntüsüyle arazide sürülebilir alanı bulan derin öğrenme modellerinin güvenilirliğini hava ve ışık koşullarına göre ölçtük. Modellere emin olmadıkları alanı ayrıca bildiren bir "belirsiz bölge" çıktısı ekledik.

ORFD veri seti üzerinde dört model aynı veri, aynı kod ve aynı ölçütlerle değerlendirildi:
- Hafif bir model (PIDNet-S).
- Klasik bir model (DeepLabV3+).
- Büyük ön eğitimli bir modelin gövdesini kullanan yaklaşım (ROD).
- Bu üç modelin topluluğu.

Veri setinin sürüş kayıtlarına hava ve ışık etiketleri iki kişi tarafından bağımsız olarak verildi. Etiketler, veri seti makalesindeki sayılarla tutarlı olacak şekilde birleştirildi. Belirsiz bölge, modelin "sürülebilir" dediği ama en az emin olduğu piksellerden oluşuyor. Bu bölgenin eşiği, belirsiz alan %10'u geçmeyecek şekilde doğrulama bölümünde seçildi. Güven aralıkları, art arda karelerin bağımsız olmadığını hesaba katan blok önyükleme yöntemiyle hesaplandı.

Test bölümünde modellerin IoU değerleri %89,8 ile %94,3 arasında çıktı. Hafif model %75'lik hedefi testte rahatça, en zor koşulları içeren doğrulama bölümünde ise sınırda geçti. Koşullar arasındaki asıl fark IoU'da değil, tehlikeli hata oranında görüldü. Yağmurlu, sisli ve karanlık koşullarda bu oran, güneşli ve gün ışığındaki koşullara göre yaklaşık iki kat yüksekti. Belirsiz bölge, görüntünün %3,5–4,9'unu belirsiz bırakarak tehlikeli hatayı bütün modellerde %90'ın üzerinde ve anlamlı olarak azalttı. Bunun bedeli, sürülebilir alanın bir kısmından, çoğunlukla yol kenarlarından vazgeçilmesi oldu.

PIDNet-S ve DeepLabV3+ saniyede 90'ın üzerinde görüntü işleyerek gerçek zamanlı kullanıma uygun bulundu. Büyük ön eğitimli model ise daha yavaş olmasına rağmen klasik modelden daha iyi bir sonuç vermedi. Çalışmanın kodu ve koşul etiketleri herkese açık olarak paylaşıldı.

## ÖZGEÇMİŞ (bilgi bekleniyor)

Şablona göre her öğrenci için üçüncü şahıs ağzından kısa bir özgeçmiş yazılacak: doğum tarihi ve yeri, ilk-orta-lise eğitimi, üniversiteye giriş yılı ve yaptığı stajlar.
