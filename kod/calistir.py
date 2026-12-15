# Butun isler not defterinden ayri sureclerde calisir (Colab'in bellegi dolunca not defteri cokmesin diye).
#   python calistir.py egit   <model> <tohum>                  -> bir epok egitir; cikis kodu 10 = devam edecek, 0 = egitim bitti
#   python calistir.py parca  <model> <tohum> <bolum> <bas> <son>  -> bir parca karenin degerlendirme sayimlari
#   python calistir.py rapor  <model> <tohum>                  -> esik secimi, olcutler, kosul tablolari, hiz
#   <model> = topluluk (tohum 0): TOPLULUK'taki modellerin olasiliklarinin ortalamasi (ensemble); parca ve rapor ayni
#   python calistir.py demo   <model> <tohum> <kayit> [kare]   -> <CALISMA>/demo/ altina karsilastirmali video
# Ciktilar: <CALISMA>/modeller/<model>_t<tohum>/
import os, sys, csv, time, json, random, faulthandler
faulthandler.enable()
import numpy as np

CALISMA = os.environ.get('CALISMA', '/content/drive/MyDrive/BSM401_Tasarim')
VERI = os.environ.get('VERI', '/content/ORFD')
ONBELLEK = os.environ.get('ONBELLEK', '/content/onbellek')
CIHAZ = os.environ.get('CIHAZ', 'cuda')   # yerel denemede 'cpu'

import veri as V, degerlendirme as D


def listeler():
    satirlar = list(csv.DictReader(open(f'{CALISMA}/kayitlar.csv')))
    dosyalar = {b: [s['dosya'] for s in satirlar if s['bolum'] == b] for b in V.BOLUMLER}
    kayitlari = {b: [s['kayit'] for s in satirlar if s['bolum'] == b] for b in V.BOLUMLER}
    return dosyalar, kayitlari


def cikti_klasoru(model_adi, tohum):
    return f'{CALISMA}/modeller/{model_adi}_t{tohum}'


TOPLULUK = (('pidnet_s', 0), ('deeplabv3p', 0), ('rod', 0))   # her modelin ilk egitimi


def bolum_sayimlari(model, tanim, cihaz, bolum, dosyalar):
    import egitim as E
    g = E.DiskGoruntuleri(VERI, bolum, dosyalar, tanim.boyut)
    return [D.kare_say(p, V.etiket_oku(V.etiket_yolu(VERI, bolum, d)))
            for d, p in zip(dosyalar, E.olasilik_haritalari(model, tanim, g, cihaz))]


def olasiliklar(model_adi, tohum, cihaz, bolum, dosyalar):
    """Kare kare 720x1280 surulebilir olasiligi. Topluluk icin uyelerin ortalamasi."""
    import egitim as E
    uyeler = TOPLULUK if model_adi == 'topluluk' else ((model_adi, tohum),)
    akislar = []
    for m, t in uyeler:
        model, tanim = degerlendirme_modeli(m, t, cihaz)
        akislar.append(E.olasilik_haritalari(model, tanim, E.DiskGoruntuleri(VERI, bolum, dosyalar, tanim.boyut), cihaz))
    for ps in zip(*akislar):
        yield ps[0] if len(ps) == 1 else np.mean(ps, axis=0)


def egit(model_adi, tohum):
    import torch, egitim as E, modeller as M
    tanim = M.MODELLER[model_adi]
    cikti = cikti_klasoru(model_adi, tohum)
    os.makedirs(cikti, exist_ok=True)
    son, en_iyi = f'{cikti}/son.pt', f'{cikti}/en_iyi.pt'
    durum = torch.load(son, map_location='cpu', weights_only=False) if os.path.exists(son) else None
    e = durum['epok'] if durum else 0
    if e >= tanim.epok:
        print(f'{model_adi} t{tohum}: egitim zaten bitmis ({e} epok)')
        return 0
    dosyalar, _ = listeler()
    cihaz = torch.device(CIHAZ)
    # her epok kendi tohumuyla: kaldigi yerden devam edince de ayni sira ve ayni cogaltma
    random.seed(tohum * 1000 + e); np.random.seed(tohum * 1000 + e); torch.manual_seed(tohum * 1000 + e)
    model = M.model_kur(model_adi, egitim_icin=durum is None).to(cihaz)
    opt = tanim.optimizer(model, tanim.lr)
    olcek = torch.amp.GradScaler('cuda', enabled=CIHAZ == 'cuda')
    en_iyi_iou, gunluk = -1.0, []
    if durum:
        tanim.kaydedilen(model).load_state_dict(durum['model'])
        opt.load_state_dict(durum['opt']); olcek.load_state_dict(durum['olcek'])
        en_iyi_iou, gunluk = durum['en_iyi_iou'], durum['gunluk']
    del durum

    g, et = E.onbellek_hazirla(VERI, 'training', dosyalar['training'], ONBELLEK, tanim.boyut)
    yukleyici = torch.utils.data.DataLoader(E.EgitimVerisi(g, et), batch_size=tanim.yigin, shuffle=True,
                                            num_workers=int(os.environ.get("ISCI", 2)), drop_last=True, pin_memory=CIHAZ == 'cuda',
                                            generator=torch.Generator().manual_seed(tohum * 1000 + e))
    toplam_adim = tanim.epok * len(yukleyici)
    model.train()
    t0, toplam = time.time(), 0.0
    for adim, (x, m, s) in enumerate(yukleyici):
        M.poly(opt, tanim.lr, e * len(yukleyici) + adim, toplam_adim)
        x, m, s = x.to(cihaz, non_blocking=True), m.to(cihaz, non_blocking=True), s.to(cihaz, non_blocking=True)
        with torch.autocast(device_type=CIHAZ, enabled=CIHAZ == 'cuda'):
            ciktilar = model(x)
        kayip = tanim.kayip(ciktilar, m, s)
        opt.zero_grad(set_to_none=True)
        olcek.scale(kayip).backward()
        olcek.step(opt); olcek.update()
        toplam += kayip.item()
        if adim % 200 == 0:
            print(f'  epok {e + 1} adim {adim}/{len(yukleyici)} kayip {kayip.item():.3f}', flush=True)
    satir = {'epok': e + 1, 'kayip': toplam / len(yukleyici), 'sure_dk': (time.time() - t0) / 60}
    if (e + 1) % tanim.dogrulama_araligi == 0 or e + 1 == tanim.epok:
        s = D.olcutler(D.topla(bolum_sayimlari(model, tanim, cihaz, 'validation', dosyalar['validation'])))
        satir['dogrulama_iou'] = s['iou']
        if s['iou'] > en_iyi_iou:
            en_iyi_iou = s['iou']
            torch.save(tanim.kaydedilen(model).state_dict(), en_iyi)
            satir['en_iyi'] = True
    gunluk.append(satir)
    print(satir, flush=True)
    torch.save({'model': tanim.kaydedilen(model).state_dict(), 'opt': opt.state_dict(), 'olcek': olcek.state_dict(),
                'epok': e + 1, 'en_iyi_iou': en_iyi_iou, 'gunluk': gunluk}, son + '.gecici')
    os.replace(son + '.gecici', son)              # yarim yazilmis dosya kalmasin
    json.dump(gunluk, open(f'{cikti}/gunluk.json', 'w'), indent=1)
    return 0 if e + 1 >= tanim.epok else 10


def degerlendirme_modeli(model_adi, tohum, cihaz):
    import torch, modeller as M
    tanim = M.MODELLER[model_adi]
    model = M.model_kur(model_adi, egitim_icin=False)
    M.agirlik_yukle(model, tanim, f'{cikti_klasoru(model_adi, tohum)}/en_iyi.pt')
    return model.to(cihaz).eval(), tanim


def parca(model_adi, tohum, bolum, bas, son):
    import torch
    dosyalar, _ = listeler()
    klasor = f'{cikti_klasoru(model_adi, tohum)}/parcalar'
    yol = f'{klasor}/{bolum}_{bas:05d}.npz'
    if os.path.exists(yol):
        return 0
    os.makedirs(klasor, exist_ok=True)
    cihaz = torch.device(CIHAZ)
    secilen = dosyalar[bolum][bas:son]
    t0 = time.time()
    with torch.no_grad():
        kareler = [D.kare_say(p, V.etiket_oku(V.etiket_yolu(VERI, bolum, d)))
                   for d, p in zip(secilen, olasiliklar(model_adi, tohum, cihaz, bolum, secilen))]
    D.sayimlari_kaydet(yol + '.gecici.npz', secilen, kareler)
    os.replace(yol + '.gecici.npz', yol)
    print(f'  {model_adi} t{tohum} {bolum} {bas}-{bas + len(secilen)} bitti ({time.time() - t0:.0f} sn)', flush=True)
    return 0


def rapor(model_adi, tohum):
    import torch
    dosyalar, kayitlari = listeler()
    cikti = cikti_klasoru(model_adi, tohum)
    klasor = f'{cikti}/parcalar'

    def sayimlar(bolum):
        d_, k_ = [], []
        for ad in sorted(f for f in os.listdir(klasor) if f.startswith(bolum + '_') and f.endswith('.npz') and 'gecici' not in f):
            d, k = D.sayimlari_yukle(f'{klasor}/{ad}')
            d_ += d; k_ += k
        assert d_ == dosyalar[bolum], f'{bolum}: {len(d_)}/{len(dosyalar[bolum])} kare var, eksik parca'
        D.sayimlari_kaydet(f'{cikti}/sayimlar_{bolum}.npz', d_, k_)
        return k_

    dog_k, test_k = sayimlar('validation'), sayimlar('testing')
    esik, _ = D.esik_sec(D.topla(dog_k), 0.10)
    print(f'===== {model_adi} (tohum {tohum}) =====')
    print(f'dogrulamada secilen ust esik: {esik:.3f}')
    ozet = {'model': model_adi, 'tohum': tohum, 'esik': esik}
    for ad, k in (('dogrulama', dog_k), ('test', test_k)):
        s = D.olcutler(D.topla(k), esik)
        ozet[ad] = s
        print(f"{ad:9s} IoU {100*s['iou']:.1f}  tehlikeli hata {100*s['tehlikeli_hata']:.2f}% -> {100*s['tehlikeli_hata_3']:.2f}%  "
              f"(azalma {100*s['azalma']:.1f}%, belirsiz {100*s['belirsiz_orani']:.1f}%)  duyarlilik {100*s['duyarlilik']:.1f} -> {100*s['duyarlilik_3']:.1f}")
    etiketler = D.kosul_etiketleri_oku(f'{CALISMA}/kosul_etiketleri.csv')
    for bolum, k in (('validation', dog_k), ('testing', test_k)):
        tablo = D.kosul_tablosu(k, kayitlari[bolum], etiketler, esik)
        D.tablo_yaz(tablo, f'{cikti}/kosul_tablosu_{bolum}.csv')
        print(f'--- {bolum}')
        for s in tablo:
            if s['tur'] != 'hava+isik':
                print(f"{s['tur']:5s} {s['kosul']:14s} {s['kare']:5d} kare  IoU {100*s['iou']:5.1f}  tehlikeli {100*s['tehlikeli_hata']:5.2f}% -> {100*s['tehlikeli_hata_3']:5.2f}%  belirsiz {100*s['belirsiz_orani']:4.1f}%")
    rk = D.risk_kapsama(D.topla(test_k), (0.05, 0.10, 0.15))
    ozet['risk_kapsama_test'] = [{k: float(v) for k, v in r.items()} for r in rk]
    print('risk-kapsama (test):', [(r['belirsiz_orani'], round(100 * float(r['tehlikeli_hata']), 2), round(100 * float(r['azalma']), 1)) for r in rk])
    if model_adi == 'topluluk':
        # uyeler sirayla calistigi icin hiz: 1 / (1/fps1 + 1/fps2 + ...)
        uye = [json.load(open(f'{cikti_klasoru(m, t)}/ozet.json')) for m, t in TOPLULUK]
        ozet['uyeler'] = [f'{m}_t{t}' for m, t in TOPLULUK]
        # eski ozetlerde parametre sayisi yok: o zaman nan yazilir, rapora sonradan elle eklenir
        ozet['parametre_milyon'] = sum(u.get('parametre_milyon', float('nan')) for u in uye)
        ozet['fps'] = 1 / sum(1 / u['fps'] for u in uye)
        ozet['gpu'] = uye[0]['gpu']
        print(f"uyeler {ozet['uyeler']}, parametre {ozet['parametre_milyon']:.1f} M, hiz {ozet['fps']:.1f} goruntu/sn")
        json.dump(ozet, open(f'{cikti}/ozet.json', 'w'), indent=1, default=float)
        return 0
    import egitim as E
    cihaz = torch.device(CIHAZ)
    model, tanim = degerlendirme_modeli(model_adi, tohum, cihaz)
    ozet['parametre_milyon'] = sum(p.numel() for p in model.parameters()) / 1e6
    ozet['egitilen_parametre_milyon'] = sum(p.numel() for p in tanim.kaydedilen(model).parameters()) / 1e6
    ozet['fps'] = E.hiz_olc(model, tanim.boyut, cihaz, n=300 if CIHAZ == 'cuda' else 2)
    ozet['gpu'] = torch.cuda.get_device_name(0) if CIHAZ == 'cuda' else 'cpu'
    ozet['girdi'] = f'{tanim.boyut[0]}x{tanim.boyut[1]}'
    print(f"parametre {ozet['parametre_milyon']:.1f} M (egitilen {ozet['egitilen_parametre_milyon']:.1f} M), "
          f"hiz {ozet['fps']:.1f} goruntu/sn ({ozet['gpu']}, {ozet['girdi']})")
    json.dump(ozet, open(f'{cikti}/ozet.json', 'w'), indent=1, default=float)
    return 0


KOSUL_ADI = {'gunesli': 'güneşli', 'yagmurlu': 'yağmurlu', 'karli': 'karlı', 'karanlik': 'karanlık',
             'gunisigi': 'gün ışığı', 'alacakaranlik': 'alacakaranlık'}


def yazi_tipi(boyut):
    """Turkce harfleri olan bir yazi tipi (Colab'da DejaVu matplotlib ile geliyor, Windows'ta Arial)"""
    from PIL import ImageFont
    try:
        from matplotlib import font_manager
        return ImageFont.truetype(font_manager.findfont('DejaVu Sans'), boyut)
    except ImportError:
        for ad in ('DejaVuSans.ttf', 'arial.ttf'):
            try:
                return ImageFont.truetype(ad, boyut)
            except OSError:
                pass
        return ImageFont.load_default(boyut)


def demo(model_adi, tohum, kayit, kare=None):
    """Bir test kaydi icin uc panelli video: iki bolgeli cikti | uc bolgeli cikti | gercek etiket.
    Yesil = surulebilir, sari = belirsiz, kirmizi = tehlikeli hata (surulebilir denmis ama degil)."""
    import torch, cv2
    from PIL import Image, ImageDraw
    satirlar = list(csv.DictReader(open(f'{CALISMA}/kayitlar.csv')))
    secilen = [s for s in satirlar if s['kayit'] == kayit]
    bolum = secilen[0]['bolum']
    dosyalar = [s['dosya'] for s in secilen][:kare]
    esik = json.load(open(f'{cikti_klasoru(model_adi, tohum)}/ozet.json'))['esik']
    kosul = {k: (v['hava'], v['isik']) for k, v in D.kosul_etiketleri_oku(f'{CALISMA}/kosul_etiketleri.csv').items()}
    yazi = yazi_tipi(22)
    ad = {'pidnet_s': 'PIDNet-S', 'deeplabv3p': 'DeepLabV3+', 'rod': 'ROD', 'topluluk': 'Topluluk'}[model_adi]
    G, Y, UST = 640, 360, 70
    os.makedirs(f'{CALISMA}/demo', exist_ok=True)
    yol = f'{CALISMA}/demo/{model_adi}_t{tohum}_{kayit}.mp4'
    yazici = cv2.VideoWriter(yol + '.gecici.mp4', cv2.VideoWriter_fourcc(*'mp4v'), 10, (3 * G, Y + UST))

    def boya(img, maske, renk, a=0.45):
        img[maske] = (img[maske] * (1 - a) + np.array(renk) * a).astype(np.uint8)

    top2 = top3 = 0
    with torch.no_grad():
        for i, (d, p) in enumerate(zip(dosyalar, olasiliklar(model_adi, tohum, torch.device(CIHAZ), bolum, dosyalar))):
            img = cv2.cvtColor(cv2.imread(V.goruntu_yolu(VERI, bolum, d)), cv2.COLOR_BGR2RGB)
            et = V.etiket_oku(V.etiket_yolu(VERI, bolum, d)).astype(bool)
            yol2, kesin = p > 0.5, p >= esik
            belirsiz = yol2 & ~kesin
            a, b, c = img.copy(), img.copy(), img.copy()
            boya(a, yol2 & et, (0, 200, 0)); boya(a, yol2 & ~et, (230, 0, 0), 0.7)
            boya(b, kesin & et, (0, 200, 0)); boya(b, belirsiz, (255, 210, 0), 0.6); boya(b, kesin & ~et, (230, 0, 0), 0.7)
            boya(c, et, (0, 200, 0))
            h2 = np.count_nonzero(yol2 & ~et) / max(np.count_nonzero(yol2), 1)
            h3 = np.count_nonzero(kesin & ~et) / max(np.count_nonzero(kesin), 1)
            top2 += h2; top3 += h3
            tuval = Image.new('RGB', (3 * G, Y + UST), (25, 25, 25))
            for j, (x, baslik) in enumerate(((a, f'İki bölgeli: tehlikeli hata %{100*h2:.2f}'.replace('.', ',')),
                                             (b, f'Üç bölgeli: tehlikeli hata %{100*h3:.2f}'.replace('.', ',')),
                                             (c, 'Gerçek etiket'))):
                tuval.paste(Image.fromarray(cv2.resize(x, (G, Y), interpolation=cv2.INTER_AREA)), (j * G, UST))
                ImageDraw.Draw(tuval).text((j * G + 12, UST - 32), baslik, font=yazi, fill=(240, 240, 240))
            h, isik = (KOSUL_ADI.get(k, k) for k in kosul.get(kayit, ('?', '?')))
            ImageDraw.Draw(tuval).text((12, 6), f'{ad} | kayıt {kayit} ({h}, {isik}) | kare {i + 1}/{len(dosyalar)} | '
                                       'yeşil: sürülebilir  sarı: belirsiz  kırmızı: tehlikeli hata', font=yazi, fill=(200, 200, 200))
            yazici.write(cv2.cvtColor(np.array(tuval), cv2.COLOR_RGB2BGR))
    yazici.release()
    os.replace(yol + '.gecici.mp4', yol)
    n = len(dosyalar)
    print(f'{yol}: {n} kare; kare ortalamasi tehlikeli hata %{100*top2/n:.2f} -> %{100*top3/n:.2f}', flush=True)
    return 0


if __name__ == '__main__':
    is_ = sys.argv[1]
    if is_ == 'egit':
        sys.exit(egit(sys.argv[2], int(sys.argv[3])))
    elif is_ == 'parca':
        sys.exit(parca(sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), int(sys.argv[6])))
    elif is_ == 'rapor':
        sys.exit(rapor(sys.argv[2], int(sys.argv[3])))
    elif is_ == 'demo':
        sys.exit(demo(sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else None))
