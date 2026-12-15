# Uc model: PIDNet-S (hafif), DeepLabV3+ (klasik), ROD (dondurulmus on egitimli govde + hafif cikti agi).
# Her model icin: girdi boyutu, kurulum, kayip fonksiyonu, optimizasyon ayarlari.
import os, sys
import torch
import torch.nn as nn
import torch.nn.functional as F

IGNORE = 255

# Colab'daki yollar (calistir.py gerekirse degistirir)
_C = os.environ.get('CALISMA', '/content/drive/MyDrive/BSM401_Tasarim')
YOLLAR = {
    'pidnet_repo': os.environ.get('PIDNET_REPO', '/content/PIDNet'),
    'pidnet_onegitim': f'{_C}/onegitim/PIDNet_S_ImageNet.pth.tar',
    'rod_repo': os.environ.get('ROD_REPO', '/content/offroad_roadseg'),
    'efficientsam_agirlik': f'{_C}/onegitim/efficient_sam_vits.pt',
}


# ---------------- kayip fonksiyonlari ----------------

def ohem_ce(logit, hedef, esik=0.9, en_az=131072):
    """Zor ornek madenciligi (PIDNet): modelin dogru sinifa verdigi olasilik esikten dusuk olan
    pikseller (en az en_az piksel) uzerinden ortalama alinir."""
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
    log_p = sinir_logit.permute(0, 2, 3, 1).reshape(1, -1)
    hedef = sinir_hedef.view(1, -1)
    poz, neg = hedef == 1, hedef == 0
    agirlik = torch.zeros_like(log_p)
    toplam = poz.sum() + neg.sum()
    agirlik[poz] = neg.sum().float() / toplam
    agirlik[neg] = poz.sum().float() / toplam
    return F.binary_cross_entropy_with_logits(log_p, hedef, agirlik, reduction='mean')


def pidnet_kaybi(ciktilar, etiket, sinir):
    """0.4*CE(P dali) + OHEM-CE(ana) + 20*agirlikli BCE(sinir) + OHEM-CE(ana, sinir olasiligi > 0.8)"""
    h, w = etiket.shape[-2:]
    p, ana, d = [F.interpolate(c.float(), (h, w), mode='bilinear', align_corners=False) for c in ciktilar]
    k_p = F.cross_entropy(p, etiket, ignore_index=IGNORE)
    k_ana = ohem_ce(ana, etiket)
    k_sinir = 20.0 * agirlikli_bce(d, sinir)
    sinir_etiket = torch.where(torch.sigmoid(d[:, 0]) > 0.8, etiket, torch.full_like(etiket, IGNORE))
    k_bas = ohem_ce(ana, sinir_etiket)
    return 0.4 * k_p + k_ana + k_sinir + k_bas


def ce_kaybi(cikti, etiket, sinir=None):
    """Duz capraz entropi; cikti etiket boyutuna buyutulur."""
    cikti = F.interpolate(cikti.float(), etiket.shape[-2:], mode='bilinear', align_corners=False)
    return F.cross_entropy(cikti, etiket, ignore_index=IGNORE)


def poly(opt, lr, adim, toplam):
    for g in opt.param_groups:
        g['lr'] = lr * (1 - adim / toplam) ** 0.9


# ---------------- ROD ----------------

class ROD(nn.Module):
    """[8]'deki yaklasim: EfficientSAM ViT-S kodlayicisi (25M parametre) dondurulur; yalnizca
    [8]'in acik kaynak kodundaki cikti agi (SAMAggregatorNeck + SegHead) egitilir.
    Girdi 1280x720 -> 1024x576'ya kucultulur ve [8]'deki gibi 1024x1024'e sifirla doldurulur.
    Cikti 256x256'dir; doldurulan kisim kesilir (144x256)."""
    KARE = 1024

    def __init__(self, repo, agirlik):
        super().__init__()
        if repo not in sys.path:
            sys.path.insert(0, repo)
        from efficient_sam.efficient_sam import build_efficient_sam
        from seg_decoder import SegHead
        sam = build_efficient_sam(encoder_patch_embed_dim=384, encoder_num_heads=6, checkpoint=agirlik)
        self.kodlayici = sam.image_encoder
        for p in self.kodlayici.parameters():
            p.requires_grad = False
        self.kafa = SegHead()

    def train(self, mode=True):
        super().train(mode)
        self.kodlayici.eval()          # dondurulmus govde hep degerlendirme kipinde
        return self

    def forward(self, x):
        h, w = x.shape[-2:]
        x = F.pad(x, (0, self.KARE - w, 0, self.KARE - h))
        with torch.no_grad():
            emb, ara = self.kodlayici(x)
        y = self.kafa((emb, ara))
        s = y.shape[-1] / self.KARE
        return y[:, :, :round(h * s), :round(w * s)]


# ---------------- model tanimlari ----------------

class Tanim:
    def __init__(self, ad, boyut, epok, yigin, lr, dogrulama_araligi, kur, optimizer, kayip, ana_cikti,
                 kaydedilen=lambda m: m):
        self.ad, self.boyut, self.epok, self.yigin, self.lr = ad, boyut, epok, yigin, lr
        self.dogrulama_araligi = dogrulama_araligi
        self.kur, self.optimizer, self.kayip, self.ana_cikti = kur, optimizer, kayip, ana_cikti
        self.kaydedilen = kaydedilen    # diske yazilacak (egitilen) kisim


def _pidnet(egitim_icin):
    if YOLLAR['pidnet_repo'] not in sys.path:
        sys.path.insert(0, YOLLAR['pidnet_repo'])
    from models.pidnet import PIDNet
    model = PIDNet(m=2, n=3, num_classes=2, planes=32, ppm_planes=96, head_planes=128, augment=True)
    if egitim_icin:
        durum = torch.load(YOLLAR['pidnet_onegitim'], map_location='cpu')
        durum = durum.get('state_dict', durum)
        durum = {k[7:] if k.startswith('module.') else k: v for k, v in durum.items()}
        md = model.state_dict()
        uyan = {k: v for k, v in durum.items() if k in md and v.shape == md[k].shape}
        md.update(uyan)
        model.load_state_dict(md)
        print(f'ImageNet on egitimi: {len(uyan)}/{len(md)} katman yuklendi')
    return model


def _deeplab(egitim_icin):
    import segmentation_models_pytorch as smp
    # [8]'de ORFD icin bildirilen DeepLabV3+ sonucu MobileNet govdeliydi; karsilastirilabilsin diye ayni govde
    return smp.DeepLabV3Plus(encoder_name='mobilenet_v2', encoder_weights='imagenet' if egitim_icin else None,
                             classes=2)


def _rod(egitim_icin):
    return ROD(YOLLAR['rod_repo'], YOLLAR['efficientsam_agirlik'])


MODELLER = {
    # PIDNet resmi ayarlari: SGD, lr 0.01, momentum 0.9, agirlik azaltma 5e-4, poly
    'pidnet_s': Tanim('pidnet_s', (640, 352), epok=30, yigin=8, lr=0.01, dogrulama_araligi=5, kur=_pidnet,
                      optimizer=lambda m, lr: torch.optim.SGD(m.parameters(), lr=lr, momentum=0.9, weight_decay=5e-4),
                      kayip=pidnet_kaybi, ana_cikti=lambda c: c[1] if isinstance(c, (list, tuple)) else c),
    # DeepLabV3+: duz capraz entropi, ayni SGD ayarlari
    'deeplabv3p': Tanim('deeplabv3p', (640, 352), epok=30, yigin=8, lr=0.01, dogrulama_araligi=5, kur=_deeplab,
                        optimizer=lambda m, lr: torch.optim.SGD(m.parameters(), lr=lr, momentum=0.9, weight_decay=5e-4),
                        kayip=ce_kaybi, ana_cikti=lambda c: c),
    # ROD makalesindeki ayarlar: AdamW (varsayilan parametreler), lr 1e-3, poly 0.9, yigin 8, capraz entropi
    'rod': Tanim('rod', (1024, 576), epok=12, yigin=8, lr=1e-3, dogrulama_araligi=3, kur=_rod,
                 optimizer=lambda m, lr: torch.optim.AdamW(m.kafa.parameters(), lr=lr),
                 kayip=ce_kaybi, ana_cikti=lambda c: c, kaydedilen=lambda m: m.kafa),
}


def model_kur(ad, egitim_icin=True):
    return MODELLER[ad].kur(egitim_icin)


def agirlik_yukle(model, tanim, yol):
    tanim.kaydedilen(model).load_state_dict(torch.load(yol, map_location='cpu'))
    return model
