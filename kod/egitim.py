# Modellerden bagimsiz egitim parcalari: onbellek, veri cogaltma, tahmin, hiz olcumu.
# Modele ozgu kisimlar (kurulum, kayip, optimizasyon) modeller.py dosyasinda.
# (Ilk PIDNet-S egitiminde kullanilan surum: egitim_v1_pidnet.py)
import os, time, random
import numpy as np
import cv2
import torch
import torch.nn.functional as F

import veri as V

ETIKET_G, ETIKET_Y = 1280, 720   # degerlendirme her zaman orijinal boyutta
IGNORE = 255
ORT = np.array([0.485, 0.456, 0.406], np.float32)   # ImageNet ortalama / std (EfficientSAM da ayni degerleri kullaniyor)
STD = np.array([0.229, 0.224, 0.225], np.float32)


# ---------------- onbellek: goruntuleri bir kez kucultup diske yaz ----------------

def onbellek_hazirla(veri_kok, bolum, dosyalar, klasor, boyut, etiket_de=True):
    """boyut = (genislik, yukseklik). Goruntuler ve etiketler bu boyutta uint8 dosyalara yazilir."""
    g_, y_ = boyut
    os.makedirs(klasor, exist_ok=True)
    on = f'{klasor}/{bolum}_{g_}x{y_}'
    n = len(dosyalar)
    if not os.path.exists(on + '.tamam'):
        t0 = time.time()
        g = np.memmap(on + '_goruntu.u8', np.uint8, 'w+', shape=(n, y_, g_, 3))
        e = np.memmap(on + '_etiket.u8', np.uint8, 'w+', shape=(n, y_, g_)) if etiket_de else None
        for i, d in enumerate(dosyalar):
            img = cv2.cvtColor(cv2.imread(V.goruntu_yolu(veri_kok, bolum, d)), cv2.COLOR_BGR2RGB)
            g[i] = cv2.resize(img, (g_, y_), interpolation=cv2.INTER_AREA)
            if etiket_de:
                m = V.etiket_oku(V.etiket_yolu(veri_kok, bolum, d))
                e[i] = cv2.resize(m, (g_, y_), interpolation=cv2.INTER_NEAREST)
            if (i + 1) % 1000 == 0:
                print(f'  {bolum} {g_}x{y_}: {i + 1}/{n}', flush=True)
        g.flush()
        if etiket_de:
            e.flush()
        del g, e
        open(on + '.tamam', 'w').close()
        print(f'  {bolum} {g_}x{y_} onbellegi hazir ({(time.time() - t0) / 60:.1f} dk)', flush=True)
    g = np.memmap(on + '_goruntu.u8', np.uint8, 'r', shape=(n, y_, g_, 3))
    e = np.memmap(on + '_etiket.u8', np.uint8, 'r', shape=(n, y_, g_)) if etiket_de else None
    return g, e


class DiskGoruntuleri:
    """Onbellek kullanmadan, goruntuleri istendikce diskten okuyup kucultur."""
    def __init__(self, veri_kok, bolum, dosyalar, boyut):
        self.veri_kok, self.bolum, self.dosyalar, self.boyut = veri_kok, bolum, dosyalar, boyut

    def __len__(self):
        return len(self.dosyalar)

    def _oku(self, d):
        img = cv2.cvtColor(cv2.imread(V.goruntu_yolu(self.veri_kok, self.bolum, d)), cv2.COLOR_BGR2RGB)
        return cv2.resize(img, self.boyut, interpolation=cv2.INTER_AREA)

    def __getitem__(self, i):
        if isinstance(i, slice):
            return [self._oku(d) for d in self.dosyalar[i]]
        return self._oku(self.dosyalar[i])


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


# ---------------- tahmin ----------------

@torch.no_grad()
def olasilik_haritalari(model, tanim, goruntuler, cihaz, yigin=1):
    """Kucuk boyuttaki girdilerden, orijinal boyutta (720x1280) surulebilir olasiligi uretir (generator)."""
    model.eval()
    for i in range(0, len(goruntuler), yigin):
        x = torch.stack([normalize(np.array(g)) for g in goruntuler[i:i + yigin]]).to(cihaz)
        with torch.autocast(device_type=cihaz.type, enabled=cihaz.type == 'cuda'):
            cikti = model(x)
        ana = tanim.ana_cikti(cikti)
        ana = F.interpolate(ana.float(), (ETIKET_Y, ETIKET_G), mode='bilinear', align_corners=False)
        p = F.softmax(ana, 1)[:, 1].cpu().numpy()
        for j in range(p.shape[0]):
            yield p[j]


@torch.no_grad()
def hiz_olc(model, boyut, cihaz, n=1000):
    """Saniyede islenen goruntu (tek goruntu, modelin girdi boyutunda, yari hassasiyetli)."""
    model.eval().to(cihaz)
    x = torch.randn(1, 3, boyut[1], boyut[0], device=cihaz)
    with torch.autocast(device_type=cihaz.type, enabled=cihaz.type == 'cuda'):
        for _ in range(20):
            model(x)
        if cihaz.type == 'cuda':
            torch.cuda.synchronize()
        t0 = time.time()
        for _ in range(n):
            model(x)
        if cihaz.type == 'cuda':
            torch.cuda.synchronize()
    return n / (time.time() - t0)
