# Degerlendirme kodu: IoU, tehlikeli hata orani, duyarlilik, belirsiz bolge,
# risk-kapsama egrisi ve kosul (hava/isik) bazli tablo.
#
# Tanimlar (arastirma onerisindeki gibi):
#   p      : modelin pikselin surulebilir olma olasiligi (0..1)
#   p > 0.5 ise model "surulebilir" der (iki bolgeli cikti)
#   IoU            = TP / (TP + FP + FN)         (surulebilir sinifi)
#   tehlikeli hata = FP / (TP + FP)              (surulebilir denilenlerden gercekte surulemez olanlar, 1 - kesinlik)
#   duyarlilik     = TP / (TP + FN)
#   Uc bolgeli cikti: 0.5 < p < ust_esik ise "belirsiz", p >= ust_esik ise "surulebilir".
#   belirsiz orani = belirsiz piksel / butun pikseller
#
# Butun olcutler kare kare toplanan sayimlardan hesaplanir (veri seti duzeyinde, ORFD'deki gibi).
# Her kare icin surulebilir denilen piksellerin olasiliklari bir histogramda tutulur. Boylece
# ayni kayitlardan hem esik secimi, hem risk-kapsama egrisi, hem de kosul ve bootstrap hesaplari
# goruntuleri tekrar modelden gecirmeden yapilabilir.
import csv
import numpy as np
from PIL import Image

KUTU = 500                 # (0.5, 1] araligi 500 kutuya bolunur, kutu genisligi 0.001
GENISLIK = 0.5 / KUTU


def kutu_no(p):
    """0.5 < p <= 1 olan olasiliklarin kutu numarasi (0..KUTU-1)"""
    return np.minimum(((p - 0.5) / GENISLIK).astype(np.int64), KUTU - 1)


def kutu_alt_siniri(k):
    return 0.5 + k * GENISLIK


def boyuta_getir(olasilik, yukseklik=720, genislik=1280):
    """Model kucuk boyutta cikti verdiyse olasilik haritasini etiket boyutuna (1280x720)
    cift dogrusal (bilinear) olarak buyutur. Degerlendirme her zaman etiket boyutunda yapilir."""
    if olasilik.shape == (yukseklik, genislik):
        return olasilik.astype(np.float32)
    img = Image.fromarray(olasilik.astype(np.float32), mode='F')
    return np.array(img.resize((genislik, yukseklik), Image.BILINEAR), dtype=np.float32)


def kare_say(olasilik, etiket):
    """Tek kare icin sayimlar. olasilik: HxW float (0..1), etiket: HxW 0/1 (1 = surulebilir)
    Donus: {'fn','tn','dogru','yanlis'}; 'dogru' ve 'yanlis' surulebilir denilen piksellerin
    kutu histogramlari (gercekte surulebilir / gercekte surulemez)."""
    assert olasilik.shape == etiket.shape, (olasilik.shape, etiket.shape)
    p = olasilik.ravel()
    g = etiket.ravel().astype(bool)
    pozitif = p > 0.5
    k = kutu_no(p[pozitif])
    gp = g[pozitif]
    return {
        'fn': int(np.count_nonzero(g & ~pozitif)),
        'tn': int(np.count_nonzero(~g & ~pozitif)),
        'dogru': np.bincount(k[gp], minlength=KUTU).astype(np.int64),
        'yanlis': np.bincount(k[~gp], minlength=KUTU).astype(np.int64),
    }


def topla(kareler):
    """Kare sayimlarini toplar (butun test, bir kosul ya da bir bootstrap ornegi icin)"""
    t = {'fn': 0, 'tn': 0, 'dogru': np.zeros(KUTU, np.int64), 'yanlis': np.zeros(KUTU, np.int64)}
    for s in kareler:
        t['fn'] += s['fn']
        t['tn'] += s['tn']
        t['dogru'] += s['dogru']
        t['yanlis'] += s['yanlis']
    return t


def olcutler(t, ust_esik=None):
    """Toplanmis sayimlardan olcutler. ust_esik verilirse uc bolgeli cikti icin de hesaplar.
    ust_esik kutu sinirina yuvarlanir (0.001 adim)."""
    tp, fp = int(t['dogru'].sum()), int(t['yanlis'].sum())
    fn, tn = t['fn'], t['tn']
    toplam = tp + fp + fn + tn
    s = {
        'piksel': toplam,
        'iou': tp / (tp + fp + fn) if tp + fp + fn else float('nan'),
        'tehlikeli_hata': fp / (tp + fp) if tp + fp else 0.0,
        'duyarlilik': tp / (tp + fn) if tp + fn else float('nan'),
    }
    if ust_esik is not None:
        k = int(round((ust_esik - 0.5) / GENISLIK))
        k = min(max(k, 0), KUTU)
        b_tp, b_fp = int(t['dogru'][:k].sum()), int(t['yanlis'][:k].sum())   # belirsize ayrilanlar
        tp3, fp3 = tp - b_tp, fp - b_fp
        s['ust_esik'] = kutu_alt_siniri(k)
        s['belirsiz_orani'] = (b_tp + b_fp) / toplam if toplam else 0.0
        s['tehlikeli_hata_3'] = fp3 / (tp3 + fp3) if tp3 + fp3 else 0.0
        s['duyarlilik_3'] = tp3 / (tp + fn) if tp + fn else float('nan')
        s['azalma'] = 1 - s['tehlikeli_hata_3'] / s['tehlikeli_hata'] if s['tehlikeli_hata'] > 0 else 0.0
    return s


def risk_kapsama(t, duzeyler=(0.05, 0.10, 0.15)):
    """Risk-kapsama egrisi: belirsiz orani c'ye ulasana kadar surulebilir denilen
    piksellerden en az emin olunanlar belirsiz sayilir. Esik onceden secilmez.
    Sinirdaki kutunun bir kismi gerekiyorsa o kutudaki dogru/yanlis orani korunarak alinir.
    Donus: [{'belirsiz_orani','tehlikeli_hata','duyarlilik','azalma'}...]"""
    tp, fp = int(t['dogru'].sum()), int(t['yanlis'].sum())
    gercek_pozitif = tp + t['fn']
    toplam = tp + fp + t['fn'] + t['tn']
    ilk = fp / (tp + fp) if tp + fp else 0.0
    kum_d = np.concatenate([[0], np.cumsum(t['dogru'])])
    kum_y = np.concatenate([[0], np.cumsum(t['yanlis'])])
    kum = kum_d + kum_y
    sonuc = []
    for c in duzeyler:
        hedef = c * toplam
        if hedef >= kum[-1]:          # surulebilir denilenlerin hepsi belirsiz
            bd, by = float(tp), float(fp)
        else:
            k = int(np.searchsorted(kum, hedef, side='right')) - 1   # tam alinan kutu sayisi
            kalan = hedef - kum[k]
            kutu = t['dogru'][k] + t['yanlis'][k]
            oran = kalan / kutu if kutu else 0.0
            bd = kum_d[k] + oran * t['dogru'][k]
            by = kum_y[k] + oran * t['yanlis'][k]
        tp3, fp3 = tp - bd, fp - by
        th = fp3 / (tp3 + fp3) if tp3 + fp3 > 0 else 0.0
        sonuc.append({'belirsiz_orani': c, 'tehlikeli_hata': th,
                      'duyarlilik': tp3 / gercek_pozitif if gercek_pozitif else float('nan'),
                      'azalma': 1 - th / ilk if ilk > 0 else 0.0})
    return sonuc


def esik_sec(t, en_fazla_belirsiz=0.10):
    """Dogrulama bolumunde: belirsiz orani en_fazla_belirsiz'i gecmeyecek bicimde tehlikeli
    hata oranini en aza indiren ust esik. Esik kutu sinirlari uzerinde aranir."""
    en_iyi = None
    for k in range(KUTU + 1):
        s = olcutler(t, kutu_alt_siniri(k))
        if s['belirsiz_orani'] > en_fazla_belirsiz:
            break                          # esik buyudukce belirsiz orani artar, devam etmeye gerek yok
        if en_iyi is None or s['tehlikeli_hata_3'] < en_iyi['tehlikeli_hata_3']:
            en_iyi = s
    return en_iyi['ust_esik'], en_iyi


# ---------------- kosul bazli tablo ----------------

def kosul_etiketleri_oku(yol):
    """veri/kosul_etiketleri.csv -> {kayit: {'hava':..., 'isik':...}}"""
    with open(yol, encoding='utf-8-sig') as f:
        return {r['kayit']: {'hava': r['hava'], 'isik': r['isik']}
                for r in csv.DictReader(f, delimiter=';')}


def kosul_tablosu(kareler, kayit_listesi, etiketler, ust_esik=None):
    """kareler: kare_say ciktilari, kayit_listesi: her karenin kaydi (ayni sirada),
    etiketler: kosul_etiketleri_oku ciktisi.
    Donus: satirlar listesi (tum bolum, her hava, her isik ve her hava+isik birlesimi icin)."""
    gruplar = {('tumu', 'tumu'): list(range(len(kareler)))}
    for i, kayit in enumerate(kayit_listesi):
        e = etiketler[kayit]
        gruplar.setdefault(('hava', e['hava']), []).append(i)
        gruplar.setdefault(('isik', e['isik']), []).append(i)
        gruplar.setdefault(('hava+isik', e['hava'] + '+' + e['isik']), []).append(i)
    satirlar = []
    for (tur, deger), idx in gruplar.items():
        s = olcutler(topla(kareler[i] for i in idx), ust_esik)
        s.update({'tur': tur, 'kosul': deger, 'kare': len(idx),
                  'kayit_sayisi': len({kayit_listesi[i] for i in idx})})
        satirlar.append(s)
    return satirlar


def tablo_yaz(satirlar, yol):
    sutunlar = ['tur', 'kosul', 'kare', 'kayit_sayisi', 'iou', 'tehlikeli_hata', 'duyarlilik',
                'ust_esik', 'belirsiz_orani', 'tehlikeli_hata_3', 'duyarlilik_3', 'azalma']
    with open(yol, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(sutunlar)
        for s in satirlar:
            w.writerow([f'{s[c]:.4f}' if isinstance(s.get(c), float) else s.get(c, '') for c in sutunlar])


# ---------------- kare sayimlarini diske yazma (Colab kopsa da kaybolmasin) ----------------

def sayimlari_kaydet(yol, dosyalar, kareler):
    np.savez_compressed(yol, dosya=np.array(dosyalar),
                        fn=np.array([s['fn'] for s in kareler], np.int64),
                        tn=np.array([s['tn'] for s in kareler], np.int64),
                        dogru=np.stack([s['dogru'] for s in kareler]),
                        yanlis=np.stack([s['yanlis'] for s in kareler]))


def sayimlari_yukle(yol):
    # npz icindeki her dizi bir kez okunur (d['dogru'] her cagrida butun diziyi yeniden acar)
    with np.load(yol) as d:
        dosya, fn, tn, dogru, yanlis = (d[k] for k in ('dosya', 'fn', 'tn', 'dogru', 'yanlis'))
    kareler = [{'fn': int(fn[i]), 'tn': int(tn[i]), 'dogru': dogru[i], 'yanlis': yanlis[i]}
               for i in range(len(dosya))]
    return list(dosya), kareler
