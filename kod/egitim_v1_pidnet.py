# PIDNet-S egitimi ve tahmini (ORFD, iki sinif: surulemez=0, surulebilir=1)
# Kayip fonksiyonu PIDNet makalesi ve resmi kodundaki gibi:
#   0.4 * CE(P dali) + 1.0 * OHEM-CE(ana cikti) + 20 * agirlikli BCE(sinir dali) + OHEM-CE(ana cikti, sinir olasiligi > 0.8 olan pikseller)
import os, time, math, random
import numpy as np
import cv2
import torch
import torch.nn as nn
import torch.nn.functional as F

import veri as V
import degerlendirme as D

GIRIS_G, GIRIS_Y = 640, 352      # egitim/tahmin girdi boyutu (1280x720'nin yarisi, 32'ye bolunebilir)
ETIKET_G, ETIKET_Y = 1280, 720   # degerlendirme her zaman orijinal boyutta
IGNORE = 255
ORT = np.array([0.485, 0.456, 0.406], np.float32)   # ImageNet ortalama / std
STD = np.array([0.229, 0.224, 0.225], np.float32)


# ---------------- onbellek: goruntuleri bir kez kucultup diske yaz (her epokta PNG cozmemek icin) ----------------

def onbellek_hazirla(veri_kok, bolum, dosyalar, klasor, etiket_de=True):
    os.makedirs(klasor, exist_ok=True)
    g_yol, e_yol = f'{klasor}/{bolum}_goruntu.u8', f'{klasor}/{bolum}_etiket.u8'
    tamam = f'{klasor}/{bolum}.tamam'
    n = len(dosyalar)
    if not os.path.exists(tamam):
        t0 = time.time()
        g = np.memmap(g_yol, np.uint8, 'w+', shape=(n, GIRIS_Y, GIRIS_G, 3))
        e = np.memmap(e_yol, np.uint8, 'w+', shape=(n, GIRIS_Y, GIRIS_G)) if etiket_de else None
        for i, d in enumerate(dosyalar):
            img = cv2.cvtColor(cv2.imread(V.goruntu_yolu(veri_kok, bolum, d)), cv2.COLOR_BGR2RGB)
            g[i] = cv2.resize(img, (GIRIS_G, GIRIS_Y), interpolation=cv2.INTER_AREA)
            if etiket_de:
                m = V.etiket_oku(V.etiket_yolu(veri_kok, bolum, d))
                e[i] = cv2.resize(m, (GIRIS_G, GIRIS_Y), interpolation=cv2.INTER_NEAREST)
            if (i + 1) % 1000 == 0:
                print(f'  {bolum}: {i + 1}/{n}')
        g.flush()
        if etiket_de:
            e.flush()
        open(tamam, 'w').close()
        print(f'  {bolum} onbellegi hazir ({(time.time() - t0) / 60:.1f} dk)')
    g = np.memmap(g_yol, np.uint8, 'r', shape=(n, GIRIS_Y, GIRIS_G, 3))
    e = np.memmap(e_yol, np.uint8, 'r', shape=(n, GIRIS_Y, GIRIS_G)) if etiket_de else None
    return g, e


def sinir_haritasi(etiket):
    """PIDNet resmi kodundaki gibi: etiketin kenarlari (Canny) genisletilir."""
    kenar = cv2.Canny(etiket * 255, 0.1, 0.2)
    kenar = cv2.dilate(kenar, np.ones((4, 4), np.uint8), iterations=1)
    return (kenar > 50).astype(np.float32)


def normalize(img):
    x = (img.astype(np.float32) / 255.0 - ORT) / STD
    return torch.from_numpy(x.transpose(2, 0, 1).copy())


class EgitimVerisi(torch.utils.data.Dataset):
    """Veri cogaltma (oneride yazildigi gibi): parlaklik, kontrast, bulaniklik + yatay cevirme."""
    def __init__(self, goruntuler, etiketler, cogalt=True):
        self.g, self.e, self.cogalt = goruntuler, etiketler, cogalt

    def __len__(self):
        return len(self.g)

    def __getitem__(self, i):
        img = np.array(self.g[i])
        m = np.array(self.e[i])
        if self.cogalt:
            if random.random() < 0.5:
                img, m = img[:, ::-1], m[:, ::-1]
            a = random.uniform(0.6, 1.4)                 # kontrast
            b = random.uniform(-40, 40)                   # parlaklik
            img = np.clip(img.astype(np.float32) * a + b, 0, 255).astype(np.uint8)
            if random.random() < 0.3:
                k = random.choice([3, 5, 7])
                img = cv2.GaussianBlur(img, (k, k), 0)    # bulaniklik (sis / hareket benzeri)
        m = np.ascontiguousarray(m)
        return normalize(img), torch.from_numpy(m.astype(np.int64)), torch.from_numpy(sinir_haritasi(m))


# ---------------- model ----------------

def pidnet_s(pidnet_klasoru, onegitim_yolu=None, egitim=True):
    import sys
    if pidnet_klasoru not in sys.path:
        sys.path.insert(0, pidnet_klasoru)
    from models.pidnet import PIDNet
    model = PIDNet(m=2, n=3, num_classes=2, planes=32, ppm_planes=96, head_planes=128, augment=egitim)
    if onegitim_yolu:
        durum = torch.load(onegitim_yolu, map_location='cpu')
        durum = durum.get('state_dict', durum)
        durum = {k[7:] if k.startswith('module.') else k: v for k, v in durum.items()}
        md = model.state_dict()
        uyan = {k: v for k, v in durum.items() if k in md and v.shape == md[k].shape}
        md.update(uyan)
        model.load_state_dict(md)
        print(f'ImageNet on egitimi: {len(uyan)}/{len(md)} katman yuklendi')
    return model


# ---------------- kayip ----------------

def ohem_ce(logit, hedef, esik=0.9, en_az=131072):
    """Zor ornek madenciligi: modelin dogru sinifa verdigi olasilik esikten dusuk olan pikseller
    (en az en_az piksel) uzerinden ortalama alinir."""
    kayip = F.cross_entropy(logit, hedef, ignore_index=IGNORE, reduction='none').view(-1)
    gecerli = hedef.view(-1) != IGNORE
    kayip = kayip[gecerli]
    if kayip.numel() == 0:
        return logit.sum() * 0
    with torch.no_grad():
        p = F.softmax(logit, 1).gather(1, hedef.clamp(max=logit.shape[1] - 1).unsqueeze(1)).view(-1)[gecerli]
        sirali, _ = p.sort()
        esik_deger = max(float(sirali[min(en_az, sirali.numel() - 1)]), esik)
    secilen = kayip[p < esik_deger]
    return secilen.mean() if secilen.numel() else kayip.mean()


def agirlikli_bce(sinir_logit, sinir_hedef):
    n, _, h, w = sinir_logit.shape
    log_p = sinir_logit.permute(0, 2, 3, 1).reshape(1, -1)
    hedef = sinir_hedef.view(1, -1)
    poz, neg = hedef == 1, hedef == 0
    agirlik = torch.zeros_like(log_p)
    toplam = poz.sum() + neg.sum()
    agirlik[poz] = neg.sum().float() / toplam
    agirlik[neg] = poz.sum().float() / toplam
    return F.binary_cross_entropy_with_logits(log_p, hedef, agirlik, reduction='mean')


def pidnet_kaybi(ciktilar, etiket, sinir):
    h, w = etiket.shape[-2:]
    p, ana, d = [F.interpolate(c, (h, w), mode='bilinear', align_corners=False) for c in ciktilar]
    k_p = F.cross_entropy(p, etiket, ignore_index=IGNORE)
    k_ana = ohem_ce(ana, etiket)
    k_sinir = 20.0 * agirlikli_bce(d, sinir)
    sinir_etiket = torch.where(torch.sigmoid(d[:, 0]) > 0.8, etiket, torch.full_like(etiket, IGNORE))
    k_bas = ohem_ce(ana, sinir_etiket)
    return 0.4 * k_p + k_ana + k_sinir + k_bas, {'p': k_p.item(), 'ana': k_ana.item(), 'sinir': k_sinir.item(), 'bas': k_bas.item()}


# ---------------- tahmin ve degerlendirme ----------------

@torch.no_grad()
def olasilik_haritalari(model, goruntuler, cihaz, yigin=8):
    """Kucuk boyuttaki girdilerden, orijinal boyutta (720x1280) surulebilir olasiligi uretir (generator)."""
    model.eval()
    for i in range(0, len(goruntuler), yigin):
        x = torch.stack([normalize(np.array(g)) for g in goruntuler[i:i + yigin]]).to(cihaz)
        with torch.autocast(device_type=cihaz.type, enabled=cihaz.type == 'cuda'):
            cikti = model(x)
        ana = cikti[1] if isinstance(cikti, (list, tuple)) else cikti
        ana = F.interpolate(ana.float(), (ETIKET_Y, ETIKET_G), mode='bilinear', align_corners=False)
        p = F.softmax(ana, 1)[:, 1].cpu().numpy()
        for j in range(p.shape[0]):
            yield p[j]


def bolumu_degerlendir(model, goruntuler, veri_kok, bolum, dosyalar, cihaz):
    """Her kare icin degerlendirme sayimlari (orijinal boyuttaki etikete gore)."""
    kareler = []
    for d, p in zip(dosyalar, olasilik_haritalari(model, goruntuler, cihaz)):
        etiket = V.etiket_oku(V.etiket_yolu(veri_kok, bolum, d))
        kareler.append(D.kare_say(p, etiket))
    return kareler


# ---------------- egitim dongusu (kaldigi yerden devam eder) ----------------

def egit(model, egitim_g, egitim_e, dogrulama_g, dogrulama_dosyalar, veri_kok, cikti, cihaz,
         epok=30, yigin=8, lr=0.01, tohum=0, dogrulama_araligi=5, isci=2):
    os.makedirs(cikti, exist_ok=True)
    random.seed(tohum); np.random.seed(tohum); torch.manual_seed(tohum)
    model.to(cihaz)
    opt = torch.optim.SGD(model.parameters(), lr=lr, momentum=0.9, weight_decay=5e-4)
    olcek = torch.amp.GradScaler('cuda', enabled=cihaz.type == 'cuda')   # yari hassasiyetli hesaplama
    yukleyici = torch.utils.data.DataLoader(EgitimVerisi(egitim_g, egitim_e), batch_size=yigin, shuffle=True,
                                            num_workers=isci, drop_last=True, pin_memory=cihaz.type == 'cuda',
                                            generator=torch.Generator().manual_seed(tohum))
    toplam_adim = epok * len(yukleyici)
    son, en_iyi = f'{cikti}/son.pt', f'{cikti}/en_iyi.pt'
    baslangic, en_iyi_iou, gunluk = 0, -1.0, []
    if os.path.exists(son):
        k = torch.load(son, map_location='cpu', weights_only=False)
        model.load_state_dict(k['model']); opt.load_state_dict(k['opt']); olcek.load_state_dict(k['olcek'])
        baslangic, en_iyi_iou, gunluk = k['epok'], k['en_iyi_iou'], k['gunluk']
        torch.set_rng_state(k['rng'])
        print(f'kaldigi yerden devam: epok {baslangic}, en iyi dogrulama IoU {en_iyi_iou:.4f}')
    for e in range(baslangic, epok):
        model.train()
        t0, toplam = time.time(), 0.0
        for adim, (x, m, s) in enumerate(yukleyici):
            genel = e * len(yukleyici) + adim
            for g in opt.param_groups:                    # poly ogrenme orani
                g['lr'] = lr * (1 - genel / toplam_adim) ** 0.9
            x, m, s = x.to(cihaz, non_blocking=True), m.to(cihaz, non_blocking=True), s.to(cihaz, non_blocking=True)
            with torch.autocast(device_type=cihaz.type, enabled=cihaz.type == 'cuda'):
                ciktilar = model(x)
            kayip, parca = pidnet_kaybi([c.float() for c in ciktilar], m, s)
            opt.zero_grad(set_to_none=True)
            olcek.scale(kayip).backward()
            olcek.step(opt); olcek.update()
            toplam += kayip.item()
        satir = {'epok': e + 1, 'kayip': toplam / len(yukleyici), 'sure_dk': (time.time() - t0) / 60}
        if (e + 1) % dogrulama_araligi == 0 or e + 1 == epok:
            s = D.olcutler(D.topla(bolumu_degerlendir(model, dogrulama_g, veri_kok, 'validation', dogrulama_dosyalar, cihaz)))
            satir['dogrulama_iou'] = s['iou']
            if s['iou'] > en_iyi_iou:
                en_iyi_iou = s['iou']
                torch.save(model.state_dict(), en_iyi)
        gunluk.append(satir)
        print(satir)
        torch.save({'model': model.state_dict(), 'opt': opt.state_dict(), 'olcek': olcek.state_dict(),
                    'epok': e + 1, 'en_iyi_iou': en_iyi_iou, 'gunluk': gunluk, 'rng': torch.get_rng_state()},
                   son + '.gecici')
        os.replace(son + '.gecici', son)                  # yarim yazilmis dosya kalmasin
    return gunluk


@torch.no_grad()
def hiz_olc(model, cihaz, n=1000, yigin=1):
    """Saniyede islenen goruntu (dogrulugun olculdugu girdi boyutunda, tek goruntu)."""
    model.eval().to(cihaz)
    x = torch.randn(yigin, 3, GIRIS_Y, GIRIS_G, device=cihaz)
    for _ in range(20):
        model(x)
    if cihaz.type == 'cuda':
        torch.cuda.synchronize()
    t0 = time.time()
    for _ in range(n):
        model(x)
    if cihaz.type == 'cuda':
        torch.cuda.synchronize()
    return n * yigin / (time.time() - t0)


class DiskGoruntuleri:
    """Onbellek kullanmadan, goruntuleri istendikce diskten okuyup kucultur (degerlendirmede bellek az kalsin diye)."""
    def __init__(self, veri_kok, bolum, dosyalar):
        self.veri_kok, self.bolum, self.dosyalar = veri_kok, bolum, dosyalar

    def __len__(self):
        return len(self.dosyalar)

    def _oku(self, d):
        img = cv2.cvtColor(cv2.imread(V.goruntu_yolu(self.veri_kok, self.bolum, d)), cv2.COLOR_BGR2RGB)
        return cv2.resize(img, (GIRIS_G, GIRIS_Y), interpolation=cv2.INTER_AREA)

    def __getitem__(self, i):
        if isinstance(i, slice):
            return [self._oku(d) for d in self.dosyalar[i]]
        return self._oku(self.dosyalar[i])
