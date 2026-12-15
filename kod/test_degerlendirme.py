# degerlendirme.py icin elle hesaplanmis kucuk orneklerle test.
# Calistirma: python test_degerlendirme.py   (hata yoksa "hepsi gecti" yazar)
import os, tempfile
import numpy as np
import degerlendirme as d


def yakin(a, b, tol=1e-9):
    assert abs(a - b) < tol, (a, b)


def test_kucuk_iou():
    # 2x3 goruntu, elle:
    # etiket   1 1 0      olasilik 0.9 0.2 0.7
    #          1 0 0               0.6 0.1 0.4
    # surulebilir denilen (p>0.5): (0,0) (0,2) (1,0) -> TP=2 [(0,0),(1,0)], FP=1 [(0,2)]
    # kacirilan: (0,1) -> FN=1, TN=2
    # IoU = 2/(2+1+1) = 0.5, tehlikeli hata = 1/3, duyarlilik = 2/3
    et = np.array([[1, 1, 0], [1, 0, 0]], np.uint8)
    p = np.array([[0.9, 0.2, 0.7], [0.6, 0.1, 0.4]], np.float32)
    s = d.olcutler(d.topla([d.kare_say(p, et)]))
    yakin(s['iou'], 0.5)
    yakin(s['tehlikeli_hata'], 1 / 3)
    yakin(s['duyarlilik'], 2 / 3)


def oneri_ornegi():
    # Arastirma onerisindeki ornek: 1000 piksel, model 500'unu surulebilir der, 40'i hatali (%8).
    # En az emin olunan 100'u (p=0.55) belirsize ayrilir, bunlarin 20'si hatali.
    # Geriye 400 piksel, 20 hata kalir -> %5, azalma %37,5.
    # Surulemez denilen 500 pikselin 60'i aslinda surulebilir (FN), 440'i dogru (TN).
    p = np.concatenate([np.full(100, 0.55), np.full(400, 0.95), np.full(500, 0.2)]).astype(np.float32)
    et = np.concatenate([np.r_[np.ones(80), np.zeros(20)],       # belirsiz olacak 100 piksel
                         np.r_[np.ones(380), np.zeros(20)],      # emin olunan 400 piksel
                         np.r_[np.ones(60), np.zeros(440)]]).astype(np.uint8)
    return d.kare_say(p.reshape(20, 50), et.reshape(20, 50))


def test_oneri_ornegi():
    t = d.topla([oneri_ornegi()])
    s = d.olcutler(t, ust_esik=0.8)
    yakin(s['tehlikeli_hata'], 0.08)
    yakin(s['iou'], 460 / 560)
    yakin(s['duyarlilik'], 460 / 520)
    yakin(s['belirsiz_orani'], 0.10)
    yakin(s['tehlikeli_hata_3'], 0.05)
    yakin(s['azalma'], 0.375)
    yakin(s['duyarlilik_3'], 380 / 520)


def test_risk_kapsama():
    t = d.topla([oneri_ornegi()])
    r = d.risk_kapsama(t, (0.05, 0.10, 0.6))
    # %5: p=0.55 kutusundan 50 piksel alinir (40 dogru, 10 hatali) -> 30/450
    yakin(r[0]['tehlikeli_hata'], 30 / 450)
    yakin(r[1]['tehlikeli_hata'], 0.05)
    yakin(r[1]['azalma'], 0.375)
    # %60 > surulebilir denilen %50 -> hepsi belirsiz
    yakin(r[2]['duyarlilik'], 0.0)


def test_esik_sec():
    t = d.topla([oneri_ornegi()])
    esik, s = d.esik_sec(t, 0.10)
    assert 0.55 < esik <= 0.95, esik
    yakin(s['tehlikeli_hata_3'], 0.05)
    assert s['belirsiz_orani'] <= 0.10
    # sinir %5 olursa 0.55 kutusu ayrilamaz, esik 0.55'i gecemez
    esik2, s2 = d.esik_sec(t, 0.05)
    assert esik2 <= 0.55
    yakin(s2['tehlikeli_hata_3'], 0.08)


def test_kosul_tablosu_ve_toplam():
    # iki kare iki farkli kosulda; tumu satiri iki karenin toplami olmali
    a = oneri_ornegi()
    et = np.array([[1, 1, 0], [1, 0, 0]], np.uint8)
    b = d.kare_say(np.array([[0.9, 0.2, 0.7], [0.6, 0.1, 0.4]], np.float32), et)
    etiketler = {'k1': {'hava': 'gunesli', 'isik': 'gunisigi'}, 'k2': {'hava': 'sisli', 'isik': 'karanlik'}}
    satirlar = d.kosul_tablosu([a, b], ['k1', 'k2'], etiketler, ust_esik=0.8)
    bul = {(s['tur'], s['kosul']): s for s in satirlar}
    yakin(bul[('tumu', 'tumu')]['iou'], (460 + 2) / (560 + 4))   # veri seti duzeyinde, ortalama degil
    yakin(bul[('hava', 'sisli')]['iou'], 0.5)
    yakin(bul[('isik', 'gunisigi')]['tehlikeli_hata_3'], 0.05)
    assert bul[('hava+isik', 'sisli+karanlik')]['kare'] == 1
    with tempfile.TemporaryDirectory() as g:
        d.tablo_yaz(satirlar, os.path.join(g, 't.csv'))
        yol = os.path.join(g, 's.npz')
        d.sayimlari_kaydet(yol, ['a.png', 'b.png'], [a, b])
        dosyalar, geri = d.sayimlari_yukle(yol)
        assert dosyalar == ['a.png', 'b.png']
        yakin(d.olcutler(d.topla(geri))['iou'], bul[('tumu', 'tumu')]['iou'])


def test_boyuta_getir():
    p = np.full((360, 640), 0.7, np.float32)
    b = d.boyuta_getir(p)
    assert b.shape == (720, 1280)
    yakin(float(b.mean()), 0.7, 1e-5)


if __name__ == '__main__':
    for ad, f in list(globals().items()):
        if ad.startswith('test_'):
            f()
            print('gecti:', ad)
    print('hepsi gecti')
