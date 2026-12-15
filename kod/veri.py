# ORFD veri yardimcilari: paketleri acma, kayitlara ayirma, etiket okuma
import os, glob, tarfile, csv
import numpy as np
from PIL import Image

BOLUMLER = ('training', 'validation', 'testing')
KAYIT_ARALIGI_MS = 60_000  # ardisik iki kare arasinda 60 sn'den fazla bosluk varsa yeni kayit basliyor


def paketleri_ac(paket_klasoru, hedef='/content/ORFD'):
    """Drive'daki dogrulanmis tar paketlerini Colab diskine acar (zaten aciksa atlar)."""
    isaret = os.path.join(hedef, '.acildi')
    if os.path.exists(isaret):
        print('veri zaten acik:', hedef)
        return hedef
    os.makedirs(hedef, exist_ok=True)
    tarlar = sorted(glob.glob(os.path.join(paket_klasoru, 'orfd_paket_*.tar')))
    for t in tarlar:
        with tarfile.open(t) as tf:
            tf.extractall(hedef)
        print('acildi:', os.path.basename(t))
    open(isaret, 'w').close()
    return hedef


def zaman(dosya_adi):
    """'1620330240063.png' veya '1620330240063_fillcolor.png' -> 1620330240063 (ms)"""
    return int(os.path.basename(dosya_adi).split('.')[0].split('_')[0])


def kayitlara_ayir(veri_kok):
    """Her bolumdeki kareleri zaman damgasina gore surus kayitlarina ayirir.
    Donus: [{'kayit','bolum','dosya','zaman'}...] (zaman sirasinda)"""
    satirlar = []
    for bolum in BOLUMLER:
        klasor = os.path.join(veri_kok, bolum, 'image_data')
        if not os.path.isdir(klasor):
            continue
        adlar = sorted(os.listdir(klasor), key=zaman)
        no, onceki = 0, None
        for ad in adlar:
            z = zaman(ad)
            if onceki is not None and z - onceki > KAYIT_ARALIGI_MS:
                no += 1
            onceki = z
            satirlar.append({'kayit': f'{bolum[:3]}_{no + 1:02d}', 'bolum': bolum,
                             'dosya': ad, 'zaman': z})
    return satirlar


def kayit_ozeti(satirlar):
    ozet = {}
    for s in satirlar:
        o = ozet.setdefault(s['kayit'], {'kayit': s['kayit'], 'bolum': s['bolum'], 'kare': 0, 'dosyalar': []})
        o['kare'] += 1
        o['dosyalar'].append(s['dosya'])
    return list(ozet.values())


def goruntu_yolu(veri_kok, bolum, dosya):
    return os.path.join(veri_kok, bolum, 'image_data', dosya)


def etiket_yolu(veri_kok, bolum, dosya):
    return os.path.join(veri_kok, bolum, 'gt_image', dosya.split('.')[0] + '_fillcolor.png')


def etiket_oku(yol):
    """Veri setini yayimlayan calismadaki (OFF-Net) kuralin aynisi:
    RGB'de mavi kanal > 200 olan piksel 'surulebilir' (1), digerleri 'surulemez' (0)."""
    rgb = np.array(Image.open(yol).convert('RGB'))
    return (rgb[:, :, 2] > 200).astype(np.uint8)


def ortalama_parlaklik(yol, kucult=(160, 90)):
    return float(np.array(Image.open(yol).convert('L').resize(kucult)).mean())


def etiket_sablonu_yaz(ozet, csv_yolu):
    if os.path.exists(csv_yolu):
        print('zaten var, ustune yazilmadi:', csv_yolu)
        return
    with open(csv_yolu, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['kayit', 'bolum', 'kare', 'hava', 'isik', 'not'])
        for o in ozet:
            w.writerow([o['kayit'], o['bolum'], o['kare'], '', '', ''])
    print('yazildi:', csv_yolu)
