# Butun egitimlerin sonuclarini birlestirir: %95 guven araliklari (blok onyukleme),
# model ortalamalari, eslestirilmis karsilastirmalar.
#   python analiz.py <sonuclar klasoru>
# Girdi: <sonuclar>/<model>_t<tohum>/{ozet.json, sayimlar_validation.npz, sayimlar_testing.npz}
# Cikti: <sonuclar>/tablolar/*.csv ve ekrana ozet
import os, sys, csv, json
import numpy as np
import degerlendirme as D
import bootstrap as B

MODEL_ADI = {'pidnet_s': 'PIDNet-S', 'deeplabv3p': 'DeepLabV3+', 'rod': 'ROD', 'topluluk': 'Topluluk'}
BOLUM_ADI = {'validation': 'dogrulama', 'testing': 'test'}
TEKRAR = 1000
OLCUTLER = ('iou', 'tehlikeli_hata', 'tehlikeli_hata_3', 'azalma', 'belirsiz_orani', 'duyarlilik', 'duyarlilik_3')


def egitimleri_bul(kok):
    sonuc = []
    for ad in sorted(os.listdir(kok)):
        k = os.path.join(kok, ad)
        if '_t' in ad and all(os.path.exists(f'{k}/{f}') for f in ('ozet.json', 'sayimlar_validation.npz', 'sayimlar_testing.npz')):
            model, tohum = ad.rsplit('_t', 1)
            sonuc.append((model, int(tohum), k))
    return sonuc


def csv_yaz(yol, satirlar):
    with open(yol, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, list(satirlar[0].keys()), delimiter=';')
        w.writeheader()
        w.writerows(satirlar)


def yuzde(x):
    return round(100 * float(x), 2)


def main(kok):
    egitimler = egitimleri_bul(kok)
    print('egitimler:', [f'{m}_t{t}' for m, t, _ in egitimler])
    cikti = os.path.join(kok, 'tablolar')
    os.makedirs(cikti, exist_ok=True)

    veri = {}          # (model, tohum, bolum) -> kare dizileri
    kayitlar = {}      # bolum -> kayit numaralari
    for model, tohum, k in egitimler:
        esik = json.load(open(f'{k}/ozet.json'))['esik']
        for bolum in BOLUM_ADI:
            dosyalar, kareler = D.sayimlari_yukle(f'{k}/sayimlar_{bolum}.npz')
            r = B.kayit_numaralari(dosyalar)
            if bolum in kayitlar:
                assert np.array_equal(kayitlar[bolum], r), 'egitimler arasinda kare sirasi farkli'
            kayitlar[bolum] = r
            veri[(model, tohum, bolum)] = (esik, B.kare_dizileri(kareler, esik))

    # blok uzunlugu: her bolumde butun egitimlerin kare IoU otokorelasyonundan en buyugu
    # (ayni bloklar butun egitimlerde kullanilsin ki karsilastirmalar eslestirilmis olsun)
    L, ornek, blok_satir = {}, {}, []
    for bolum in BOLUM_ADI:
        uz = []
        for model, tohum, _ in egitimler:
            l, acf = B.blok_uzunlugu(B.kare_iou(veri[(model, tohum, bolum)][1]), kayitlar[bolum])
            uz.append(l)
            blok_satir.append({'bolum': bolum, 'egitim': f'{model}_t{tohum}', 'blok_uzunlugu': l,
                               'acf_1': round(acf[0], 3), 'acf_10': round(acf[9], 3), 'acf_50': round(acf[min(49, len(acf) - 1)], 3)})
        L[bolum] = max(uz)
        ornek[bolum] = B.ornekler(kayitlar[bolum], L[bolum], TEKRAR, tohum=0)
        sayi = np.bincount(kayitlar[bolum])
        print(f'{bolum}: {len(kayitlar[bolum])} kare, {len(sayi)} kayit {sayi.tolist()}, blok uzunlugu {L[bolum]} (egitimlere gore {uz})')
    csv_yaz(f'{cikti}/blok_uzunlugu.csv', blok_satir)

    # her egitim: nokta degeri + %95 GA
    dagilim, satirlar = {}, []
    for model, tohum, _ in egitimler:
        for bolum in BOLUM_ADI:
            esik, d = veri[(model, tohum, bolum)]
            nokta = B.olcutler_toplamdan(**{a: v.sum() for a, v in d.items()})
            orn = B.ornek_olcutleri(d, ornek[bolum])
            dagilim[(model, tohum, bolum)] = orn
            s = {'model': MODEL_ADI[model], 'tohum': tohum, 'bolum': BOLUM_ADI[bolum], 'ust_esik': esik}
            for o in OLCUTLER:
                a, u = B.aralik(orn[o])
                s[o] = yuzde(nokta[o]); s[o + '_alt'] = yuzde(a); s[o + '_ust'] = yuzde(u)
            satirlar.append(s)
    csv_yaz(f'{cikti}/egitim_sonuclari.csv', satirlar)

    # model ortalamalari (tohumlar uzerinden): nokta = tohumlarin ortalamasi,
    # GA = her bootstrap orneginde tohumlarin ortalamasi alinarak
    modeller = sorted({m for m, _, _ in egitimler}, key=list(MODEL_ADI).index)
    ort, ort_satir = {}, []
    for m in modeller:
        tohumlar = sorted(t for mm, t, _ in egitimler if mm == m)
        for bolum in BOLUM_ADI:
            s = {'model': MODEL_ADI[m], 'tohum_sayisi': len(tohumlar), 'bolum': BOLUM_ADI[bolum]}
            ort[(m, bolum)] = {}
            for o in OLCUTLER:
                noktalar = [next(x[o] for x in satirlar if x['model'] == MODEL_ADI[m] and x['tohum'] == t and x['bolum'] == BOLUM_ADI[bolum]) for t in tohumlar]
                orn = np.mean([dagilim[(m, t, bolum)][o] for t in tohumlar], axis=0)
                ort[(m, bolum)][o] = orn
                a, u = B.aralik(orn)
                s[o] = round(float(np.mean(noktalar)), 2)
                s[o + '_tohum_farki'] = round(float(np.max(noktalar) - np.min(noktalar)), 2) if len(tohumlar) > 1 else ''
                s[o + '_alt'] = yuzde(a); s[o + '_ust'] = yuzde(u)
            ort_satir.append(s)
    csv_yaz(f'{cikti}/model_ortalamalari.csv', ort_satir)

    # eslestirilmis karsilastirmalar (ayni bootstrap ornekleri): fark ve %95 GA; GA sifiri icermiyorsa anlamli
    kars = []
    for bolum in BOLUM_ADI:
        for i, a in enumerate(modeller):
            for b in modeller[i + 1:]:
                for o in ('iou', 'tehlikeli_hata', 'tehlikeli_hata_3'):
                    fark = ort[(a, bolum)][o] - ort[(b, bolum)][o]
                    alt, ust = B.aralik(fark)
                    nokta = np.mean([x[o] for x in ort_satir if x['model'] == MODEL_ADI[a] and x['bolum'] == BOLUM_ADI[bolum]]) - \
                            np.mean([x[o] for x in ort_satir if x['model'] == MODEL_ADI[b] and x['bolum'] == BOLUM_ADI[bolum]])
                    kars.append({'bolum': BOLUM_ADI[bolum], 'karsilastirma': f'{MODEL_ADI[a]} - {MODEL_ADI[b]}', 'olcut': o,
                                 'fark': round(float(nokta), 2), 'alt': yuzde(alt), 'ust': yuzde(ust),
                                 'anlamli': 'evet' if alt > 0 or ust < 0 else 'hayir'})
        # iki bolgeli -> uc bolgeli cikti (belirsiz bolgenin etkisi), her model icin
        for m in modeller:
            fark = ort[(m, bolum)]['tehlikeli_hata'] - ort[(m, bolum)]['tehlikeli_hata_3']
            alt, ust = B.aralik(fark)
            x = next(x for x in ort_satir if x['model'] == MODEL_ADI[m] and x['bolum'] == BOLUM_ADI[bolum])
            kars.append({'bolum': BOLUM_ADI[bolum], 'karsilastirma': f'{MODEL_ADI[m]}: iki bolgeli - uc bolgeli', 'olcut': 'tehlikeli_hata',
                         'fark': round(x['tehlikeli_hata'] - x['tehlikeli_hata_3'], 2), 'alt': yuzde(alt), 'ust': yuzde(ust),
                         'anlamli': 'evet' if alt > 0 or ust < 0 else 'hayir'})
    csv_yaz(f'{cikti}/karsilastirmalar.csv', kars)

    # ekrana ozet
    print('\n=== egitimler (%95 GA, blok onyukleme, 1000 tekrar) ===')
    for s in satirlar:
        print(f"{s['model']:10s} t{s['tohum']} {s['bolum']:9s} IoU {s['iou']:5.1f} [{s['iou_alt']:5.1f}, {s['iou_ust']:5.1f}]  "
              f"tehlikeli {s['tehlikeli_hata']:5.2f} [{s['tehlikeli_hata_alt']:.2f}, {s['tehlikeli_hata_ust']:.2f}] -> "
              f"{s['tehlikeli_hata_3']:5.2f} [{s['tehlikeli_hata_3_alt']:.2f}, {s['tehlikeli_hata_3_ust']:.2f}]  "
              f"azalma {s['azalma']:5.1f} [{s['azalma_alt']:.1f}, {s['azalma_ust']:.1f}]  belirsiz {s['belirsiz_orani']:4.1f}")
    print('\n=== model ortalamalari ===')
    for s in ort_satir:
        print(f"{s['model']:10s} ({s['tohum_sayisi']} egitim) {s['bolum']:9s} IoU {s['iou']:5.1f} [{s['iou_alt']:5.1f}, {s['iou_ust']:5.1f}] "
              f"tohum farki {s['iou_tohum_farki']}  tehlikeli {s['tehlikeli_hata']:.2f} -> {s['tehlikeli_hata_3']:.2f}  azalma {s['azalma']:.1f} [{s['azalma_alt']:.1f}, {s['azalma_ust']:.1f}]")
    print('\n=== karsilastirmalar ===')
    for s in kars:
        print(f"{s['bolum']:9s} {s['karsilastirma']:38s} {s['olcut']:16s} fark {s['fark']:6.2f} [{s['alt']:6.2f}, {s['ust']:6.2f}]  anlamli: {s['anlamli']}")


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '../sonuclar')
