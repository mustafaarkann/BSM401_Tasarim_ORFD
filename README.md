# BSM401 Bilgisayar Mühendisliği Tasarımı

ORFD veri setinde yalnızca kamerayla sürülebilir alan tespiti, hava/ışık koşullarına göre değerlendirme ve belirsiz bölge.

Mustafa Arkan (B231210089), Murat Haktan Balım (B231210083). Danışman: İsmail Öztel.

## Klasörler
- `kod/`: Python kodları ve Colab not defterleri (01-07 sırayla çalıştırıldı)
- `veri/kosul_etiketleri.csv`: kayıtların hava/ışık etiketleri
- `sonuclar/<model>_t<tohum>/`: her eğitimin değerlendirme sayımları ve özeti
- `sonuclar/tablolar`, `sonuclar/sekiller`: bootstrap tabloları ve grafikler

## Çalıştırma
Eğitim ve değerlendirme Colab'da (T4 GPU) yapıldı, ağırlıklar Drive'da duruyor. Tablolar ve grafikler bilgisayarda üretilebilir:

    cd kod
    python analiz.py ../sonuclar
    python sekiller.py ../sonuclar
    python test_degerlendirme.py
