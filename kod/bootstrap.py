# Blok onyukleme (block bootstrap) ile %95 guven araliklari.
# Ayni surus kaydindaki ardisik kareler birbirine cok benzedigi icin bagimsiz sayilmaz.
# Bu yuzden kareler tek tek degil, bir kaydin icindeki ardisik L karelik bloklar halinde
# yeniden orneklenir (L: kare IoU'larinin ardisik iliskisinin kayboldugu uzaklik).
# Girdi: degerlendirme.py'nin kaydettigi kare sayimlari (sayimlar_<bolum>.npz).
import numpy as np
import degerlendirme as D
import veri as V


def kayit_numaralari(dosyalar):
    """Dosya adlarindaki zaman damgalarindan kayit numarasi (veri.kayitlara_ayir ile ayni kural)."""
    no, onceki, sonuc = 0, None, []
    for ad in dosyalar:
        z = V.zaman(ad)
        if onceki is not None and z - onceki > V.KAYIT_ARALIGI_MS:
            no += 1
        onceki = z
        sonuc.append(no)
    return np.array(sonuc)


def kare_dizileri(kareler, ust_esik):
    """Her kare icin tp, fp, fn, tn ve ust esige gore belirsize ayrilan tp/fp (bd, by)."""
    k = min(max(int(round((ust_esik - 0.5) / D.GENISLIK)), 0), D.KUTU)
    dogru = np.stack([s['dogru'] for s in kareler])
    yanlis = np.stack([s['yanlis'] for s in kareler])
    return {'tp': dogru.sum(1), 'fp': yanlis.sum(1),
            'fn': np.array([s['fn'] for s in kareler], np.int64),
            'tn': np.array([s['tn'] for s in kareler], np.int64),
            'bd': dogru[:, :k].sum(1), 'by': yanlis[:, :k].sum(1)}


def olcutler_toplamdan(tp, fp, fn, tn, bd, by):
    """Toplanmis sayimlardan olcutler (dizi de alabilir: her bootstrap ornegi icin bir deger)."""
    tp, fp, fn, tn, bd, by = (np.asarray(x, float) for x in (tp, fp, fn, tn, bd, by))
    tp3, fp3 = tp - bd, fp - by
    th = fp / np.maximum(tp + fp, 1)
    th3 = fp3 / np.maximum(tp3 + fp3, 1)
    return {'iou': tp / np.maximum(tp + fp + fn, 1),
            'tehlikeli_hata': th,
            'tehlikeli_hata_3': th3,
            'azalma': np.where(th > 0, 1 - th3 / np.where(th > 0, th, 1), 0.0),
            'belirsiz_orani': (bd + by) / np.maximum(tp + fp + fn + tn, 1),
            'duyarlilik': tp / np.maximum(tp + fn, 1),
            'duyarlilik_3': tp3 / np.maximum(tp + fn, 1)}


def kare_iou(d):
    payda = d['tp'] + d['fp'] + d['fn']
    return np.where(payda > 0, d['tp'] / np.maximum(payda, 1), np.nan)


def otokorelasyon(x, kayit, en_fazla):
    """Kayit icinde (her kaydin kendi ortalamasi cikarilarak) gecikme 1..en_fazla icin ortak otokorelasyon."""
    parcalar = []
    for r in np.unique(kayit):
        v = x[kayit == r]
        v = v[~np.isnan(v)]
        parcalar.append(v - v.mean())
    pay0 = sum(float(v @ v) for v in parcalar)
    acf = []
    for h in range(1, en_fazla + 1):
        pay = sum(float(v[:-h] @ v[h:]) for v in parcalar if len(v) > h)
        acf.append(pay / pay0 if pay0 else 0.0)
    return np.array(acf)


def blok_uzunlugu(x, kayit, esik=0.1, en_fazla=None):
    """Otokorelasyonun ilk kez esigin altina dustugu gecikme. Hic dusmezse en_fazla."""
    if en_fazla is None:
        en_fazla = int(min(np.bincount(kayit)[np.bincount(kayit) > 0]) // 2)
    acf = otokorelasyon(x, kayit, en_fazla)
    alt = np.nonzero(acf < esik)[0]
    return int(alt[0] + 1) if len(alt) else en_fazla, acf


def bloklar(kayit, L):
    """Her kaydin icindeki butun ardisik L karelik bloklarin (hareketli blok) baslangic indisleri.
    L'den kisa kayit tek blok sayilir."""
    sonuc = []
    for r in np.unique(kayit):
        idx = np.nonzero(kayit == r)[0]
        if len(idx) <= L:
            sonuc.append(idx)
        else:
            sonuc += [idx[s:s + L] for s in range(len(idx) - L + 1)]
    return sonuc


def ornekler(kayit, L, tekrar=1000, tohum=0):
    """Her ornek: toplam kare sayisina ulasana kadar rastgele bloklar (yerine koyarak), sonra kirpma."""
    rng = np.random.default_rng(tohum)
    b = bloklar(kayit, L)
    n = len(kayit)
    sonuc = []
    for _ in range(tekrar):
        secilen, toplam = [], 0
        while toplam < n:
            blok = b[rng.integers(len(b))]
            secilen.append(blok)
            toplam += len(blok)
        sonuc.append(np.concatenate(secilen)[:n])
    return sonuc


def ornek_olcutleri(d, indisler):
    """Her bootstrap ornegi icin olcutler (anahtar -> dizi)."""
    toplamlar = {k: np.array([v[i].sum() for i in indisler]) for k, v in d.items()}
    return olcutler_toplamdan(**toplamlar)


def aralik(degerler, guven=0.95):
    a = (1 - guven) / 2
    return float(np.nanquantile(degerler, a)), float(np.nanquantile(degerler, 1 - a))
