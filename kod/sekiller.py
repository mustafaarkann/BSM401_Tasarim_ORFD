# Kitapcik sekilleri: risk-kapsama egrisi, tehlikeli hata (iki/uc bolgeli) ve IoU karsilastirmasi.
#   python sekiller.py <sonuclar klasoru>     (once analiz.py calistirilmis olmali)
# Cikti: <sonuclar>/sekiller/*.png (300 dpi)
import os, sys, csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker
import degerlendirme as D
from analiz import egitimleri_bul, MODEL_ADI

# varsayilan dogrulanmis kategorik palet (ilk uc yer), metin ve izgara renkleri
RENK = {'pidnet_s': '#257de0', 'deeplabv3p': '#f47230', 'rod': '#00b894', 'topluluk': '#f2a600'}
ISARET = {'pidnet_s': 'o', 'deeplabv3p': 's', 'rod': '^', 'topluluk': 'D'}
CIZGI = {'pidnet_s': '-', 'deeplabv3p': '--', 'rod': ':', 'topluluk': '-.'}
METIN, METIN2, IZGARA = '#191919', '#666666', '#e6e6e6'
IKI, UC = '#9c9c9c', '#257de0'      # iki bolgeli (gri) / uc bolgeli (mavi)

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': METIN2,
                     'axes.labelcolor': METIN, 'xtick.color': METIN2, 'ytick.color': METIN2,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
                     'grid.color': IZGARA, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
                     'legend.frameon': False})
BOLUM = {'testing': 'Test', 'validation': 'Doğrulama'}
MODEL_SIRA = []          # main() tablolarda hangi modeller varsa onlarla doldurur


def oku(yol):
    return list(csv.DictReader(open(yol, encoding='utf-8'), delimiter=';'))


def virgul(v, _):
    """Eksen sayilarini Turkce yazar: 0.5 -> 0,5"""
    return f'{v:g}'.replace('.', ',')


def kaydet(fig, yol):
    for ax in fig.axes:         # sayisal eksenlerde ondalik ayirici virgul olsun
        for eksen in (ax.xaxis, ax.yaxis):
            if isinstance(eksen.get_major_formatter(), matplotlib.ticker.ScalarFormatter):
                eksen.set_major_formatter(matplotlib.ticker.FuncFormatter(virgul))
    fig.savefig(yol, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('yazildi:', yol)


def risk_kapsama_sekli(kok, cikti):
    duzey = np.round(np.arange(0.0, 0.2001, 0.005), 4)
    fig, eksenler = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=False)
    for ax, bolum in zip(eksenler, ('testing', 'validation')):
        for m in MODEL_SIRA:
            egriler = []
            for model, tohum, k in egitimleri_bul(kok):
                if model != m:
                    continue
                _, kareler = D.sayimlari_yukle(f'{k}/sayimlar_{bolum}.npz')
                rk = D.risk_kapsama(D.topla(kareler), tuple(duzey))
                egriler.append([100 * r['tehlikeli_hata'] for r in rk])
            y = np.mean(egriler, axis=0)
            ax.plot(100 * duzey, y, CIZGI[m], color=RENK[m], lw=2, marker=ISARET[m], ms=4, markevery=4,
                    label=f'{MODEL_ADI[m]} ({len(egriler)} eğitim)')
        ax.axvline(10, color=METIN2, lw=0.8, ls=(0, (2, 2)))
        ax.text(10.3, 0.5, 'hedef sınır %10', color=METIN2, fontsize=7.5, transform=ax.get_xaxis_transform())
        ax.set_title(BOLUM[bolum], color=METIN, fontsize=10, loc='left')
        ax.set_xlabel('Belirsiz sayılan alan (%)')
        ax.set_xlim(0, 20)
        ax.set_ylim(bottom=0)
    eksenler[0].set_ylabel('Tehlikeli hata (%)')
    h, l = eksenler[0].get_legend_handles_labels()
    fig.legend(h, l, loc='lower center', ncol=len(h), fontsize=7.5, columnspacing=1.2, handlelength=2.6, bbox_to_anchor=(0.5, -0.14))
    kaydet(fig, f'{cikti}/sekil_risk_kapsama.png')


def tehlikeli_hata_sekli(ort, cikti):
    fig, eksenler = plt.subplots(1, 2, figsize=(7.2, 3.0))
    for ax, bolum in zip(eksenler, ('test', 'dogrulama')):
        satir = {r['model']: r for r in ort if r['bolum'] == bolum}
        x = np.arange(len(MODEL_SIRA))
        g = 0.36
        for j, (anahtar, renk, ad) in enumerate((('tehlikeli_hata', IKI, 'Belirsiz bölge yok'),
                                                  ('tehlikeli_hata_3', UC, 'Belirsiz bölge var'))):
            deg = np.array([float(satir[MODEL_ADI[m]][anahtar]) for m in MODEL_SIRA])
            alt = np.array([float(satir[MODEL_ADI[m]][anahtar + '_alt']) for m in MODEL_SIRA])
            ust = np.array([float(satir[MODEL_ADI[m]][anahtar + '_ust']) for m in MODEL_SIRA])
            xs = x + (j - 0.5) * (g + 0.02)
            ax.bar(xs, deg, g, color=renk, label=ad, edgecolor='white', linewidth=1)
            ax.errorbar(xs, deg, yerr=[deg - alt, ust - deg], fmt='none', ecolor=METIN, elinewidth=0.9, capsize=2.5)
            for xi, d, u in zip(xs, deg, ust):
                ax.text(xi, u + 0.15, f'{d:.2f}'.replace('.', ','), ha='center', va='bottom', fontsize=7, color=METIN)
        ax.set_xticks(x, [MODEL_ADI[m] for m in MODEL_SIRA], fontsize=7.5)
        ax.set_title('Test' if bolum == 'test' else 'Doğrulama', color=METIN, fontsize=10, loc='left')
        ax.grid(axis='x', visible=False)
        ax.set_ylim(0, max(float(satir[MODEL_ADI[m]]['tehlikeli_hata_ust']) for m in MODEL_SIRA) * 1.18)
    eksenler[0].set_ylabel('Tehlikeli hata (%)')
    h, l = eksenler[0].get_legend_handles_labels()
    fig.legend(h, l, loc='lower center', ncol=2, fontsize=8, bbox_to_anchor=(0.5, -0.09))
    kaydet(fig, f'{cikti}/sekil_tehlikeli_hata.png')


def iou_sekli(ort, egitimler, cikti):
    fig, eksenler = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=True, gridspec_kw={'wspace': 0.12})
    for ax, bolum in zip(eksenler, ('test', 'dogrulama')):
        satir = {r['model']: r for r in ort if r['bolum'] == bolum}
        for i, m in enumerate(MODEL_SIRA):
            r = satir[MODEL_ADI[m]]
            d, a, u = float(r['iou']), float(r['iou_alt']), float(r['iou_ust'])
            ax.plot([a, u], [i, i], color=RENK[m], lw=2, solid_capstyle='round')
            ax.plot(d, i, ISARET[m], color=RENK[m], ms=8, mec='white', mew=1.5)
            ax.text(u + 0.4, i, f'{d:.1f}'.replace('.', ','), va='center', fontsize=8, color=METIN)
            for e in egitimler:     # tek tek egitimler (tohumlar): kucuk acik isaret
                if e['model'] == MODEL_ADI[m] and e['bolum'] == bolum:
                    ax.plot(float(e['iou']), i, ISARET[m], mfc='white', mec=RENK[m], ms=4.5, mew=1)
        ax.set_yticks(range(len(MODEL_SIRA)), [MODEL_ADI[m] for m in MODEL_SIRA])
        if ax is eksenler[0]:   # y ekseni ortak: bir kez ters cevirmek yeterli (ilk model en ustte)
            ax.invert_yaxis()
        ax.set_xlabel('IoU (%)')
        ax.set_title('Test' if bolum == 'test' else 'Doğrulama', color=METIN, fontsize=10, loc='left')
        ax.grid(axis='y', visible=False)
        lo = min(float(satir[MODEL_ADI[m]]['iou_alt']) for m in MODEL_SIRA)
        hi = max(float(satir[MODEL_ADI[m]]['iou_ust']) for m in MODEL_SIRA)
        ax.set_xlim(np.floor(lo) - 2, np.ceil(hi) + 3)
    if 'dogrulama' in {r['bolum'] for r in ort}:
        eksenler[1].axvline(75, color=METIN2, lw=0.8, ls=(0, (2, 2)))
        eksenler[1].text(75.3, 1.5, 'H1 hedefi: %75', color=METIN2, fontsize=7.5)
    kaydet(fig, f'{cikti}/sekil_iou.png')


def main(kok):
    cikti = os.path.join(kok, 'sekiller')
    os.makedirs(cikti, exist_ok=True)
    ort = oku(f'{kok}/tablolar/model_ortalamalari.csv')
    egitimler = oku(f'{kok}/tablolar/egitim_sonuclari.csv')
    MODEL_SIRA[:] = [m for m in MODEL_ADI if MODEL_ADI[m] in {r['model'] for r in ort}]
    risk_kapsama_sekli(kok, cikti)
    tehlikeli_hata_sekli(ort, cikti)
    iou_sekli(ort, egitimler, cikti)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '../sonuclar')
