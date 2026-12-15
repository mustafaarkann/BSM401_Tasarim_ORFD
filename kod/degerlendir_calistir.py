# Degerlendirme, not defterinden ayri sureclerde ve parca parca (ornegin 150 kare) calisir.
# Her parcanin sayimlari Drive'a ayri dosya olarak yazilir. Bir parca cokerse yalnizca o parca
# tekrarlanir, bitmis parcalar atlanir.
#   python degerlendir_calistir.py <tohum> parca <bolum> <bas> <son>
#   python degerlendir_calistir.py <tohum> rapor
import os, sys, csv, time, json, faulthandler
faulthandler.enable()
import numpy as np, psutil

CALISMA = '/content/drive/MyDrive/BSM401_Tasarim'
VERI = '/content/ORFD'
TOHUM = int(sys.argv[1])
IS = sys.argv[2]
CIKTI = f'{CALISMA}/modeller/pidnet_s_t{TOHUM}'
PARCA = f'{CIKTI}/parcalar'

import veri as V, degerlendirme as D
satirlar = list(csv.DictReader(open(f'{CALISMA}/kayitlar.csv')))
dosyalar = {b: [s['dosya'] for s in satirlar if s['bolum'] == b] for b in V.BOLUMLER}
kayitlari = {b: [s['kayit'] for s in satirlar if s['bolum'] == b] for b in V.BOLUMLER}


def bellek():
    v = psutil.virtual_memory()
    return (f'surec {psutil.Process().memory_info().rss >> 20} MB | sistem kullanilan {v.used >> 20} MB, '
            f'onbellek {(getattr(v, "cached", 0) + getattr(v, "buffers", 0)) >> 20} MB, bos {v.available >> 20} MB')


if IS == 'parca':
    import torch, egitim as E
    bolum, bas, son = sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    son = min(son, len(dosyalar[bolum]))
    yol = f'{PARCA}/{bolum}_{bas:05d}.npz'
    if os.path.exists(yol):
        sys.exit(0)
    os.makedirs(PARCA, exist_ok=True)
    cihaz = torch.device('cuda')
    model = E.pidnet_s('/content/PIDNet', egitim=True)
    model.load_state_dict(torch.load(f'{CIKTI}/en_iyi.pt', map_location='cpu'))
    model.to(cihaz).eval()
    secilen = dosyalar[bolum][bas:son]
    t0, kareler = time.time(), []
    for i, (d, p) in enumerate(zip(secilen, E.olasilik_haritalari(model, E.DiskGoruntuleri(VERI, bolum, secilen), cihaz, yigin=1))):
        kareler.append(D.kare_say(p, V.etiket_oku(V.etiket_yolu(VERI, bolum, d))))
        if i % 50 == 0:
            print(f'  {bolum} {bas + i}: {bellek()}', flush=True)
    D.sayimlari_kaydet(yol + '.gecici.npz', secilen, kareler)
    os.replace(yol + '.gecici.npz', yol)
    print(f'{bolum} {bas}-{son} bitti ({time.time() - t0:.0f} sn)', flush=True)

elif IS == 'rapor':
    def bolum_sayimlari(bolum):
        hepsi_d, hepsi_k = [], []
        for ad in sorted(f for f in os.listdir(PARCA) if f.startswith(bolum + '_') and f.endswith('.npz') and 'gecici' not in f):
            d, k = D.sayimlari_yukle(f'{PARCA}/{ad}')
            hepsi_d += d; hepsi_k += k
        assert hepsi_d == dosyalar[bolum], f'{bolum}: {len(hepsi_d)}/{len(dosyalar[bolum])} kare var, eksik parca'
        D.sayimlari_kaydet(f'{CIKTI}/sayimlar_{bolum}.npz', hepsi_d, hepsi_k)
        return hepsi_k

    dog_k, test_k = bolum_sayimlari('validation'), bolum_sayimlari('testing')
    esik, _ = D.esik_sec(D.topla(dog_k), 0.10)
    print(f'dogrulamada secilen ust esik: {esik:.3f}')
    for ad, k in (('dogrulama', dog_k), ('test', test_k)):
        s = D.olcutler(D.topla(k), esik)
        print(f"{ad:9s} IoU {100*s['iou']:.1f}  tehlikeli hata {100*s['tehlikeli_hata']:.2f}% -> {100*s['tehlikeli_hata_3']:.2f}%  "
              f"(azalma {100*s['azalma']:.1f}%, belirsiz {100*s['belirsiz_orani']:.1f}%)  duyarlilik {100*s['duyarlilik']:.1f} -> {100*s['duyarlilik_3']:.1f}")
    etiketler = D.kosul_etiketleri_oku(f'{CALISMA}/kosul_etiketleri.csv')
    for bolum, k in (('validation', dog_k), ('testing', test_k)):
        tablo = D.kosul_tablosu(k, kayitlari[bolum], etiketler, esik)
        D.tablo_yaz(tablo, f'{CIKTI}/kosul_tablosu_{bolum}.csv')
        print(f'--- {bolum}')
        for s in tablo:
            if s['tur'] != 'hava+isik':
                print(f"{s['tur']:5s} {s['kosul']:14s} {s['kare']:5d} kare  IoU {100*s['iou']:5.1f}  tehlikeli {100*s['tehlikeli_hata']:5.2f}% -> {100*s['tehlikeli_hata_3']:5.2f}%  belirsiz {100*s['belirsiz_orani']:4.1f}%")
    rk = D.risk_kapsama(D.topla(test_k), (0.05, 0.10, 0.15))
    print('risk-kapsama (test):', [(r['belirsiz_orani'], round(100 * r['tehlikeli_hata'], 2), round(100 * r['azalma'], 1)) for r in rk])
    import torch, egitim as E
    model = E.pidnet_s('/content/PIDNet', egitim=True)
    model.load_state_dict(torch.load(f'{CIKTI}/en_iyi.pt', map_location='cpu'))
    cihaz = torch.device('cuda')
    fps = E.hiz_olc(model, cihaz, n=1000)
    print(f'hiz: {fps:.1f} goruntu/sn ({torch.cuda.get_device_name(0)}, {E.GIRIS_G}x{E.GIRIS_Y})')
    json.dump({'esik': esik, 'fps': fps, 'gpu': torch.cuda.get_device_name(0), 'risk_kapsama_test': rk},
              open(f'{CIKTI}/ozet.json', 'w'), indent=1)
