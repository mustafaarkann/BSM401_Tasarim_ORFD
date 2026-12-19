# Kitapcik Bolum 2 semalari: blok sema, veri akis semasi, UML modul (sinif) diyagrami, UML etkinlik diyagrami.
# Calistirma: python semalar.py  -> kitapcik/sekiller/*.png
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Circle

CIKTI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sekiller')
os.makedirs(CIKTI, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8})
METIN, CIZGI = '#191919', '#444444'
DOLGU = {'girdi': '#e8f1fc', 'islem': '#ffffff', 'veri': '#fdf3e7', 'cikti': '#e6f6f1', 'karar': '#fff8e1'}


def tuval(g, y):
    fig, ax = plt.subplots(figsize=(g, y))
    ax.set_xlim(0, g * 10); ax.set_ylim(0, y * 10); ax.axis('off')
    return fig, ax


def kutu(ax, x, y, w, h, yazi, tur='islem', kalin=False, boyut=8, kose=0.8):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f'round,pad=0,rounding_size={kose}',
                                fc=DOLGU[tur], ec=CIZGI, lw=0.9))
    ax.text(x, y, yazi, ha='center', va='center', fontsize=boyut, color=METIN, weight='bold' if kalin else 'normal',
            linespacing=1.25)


def veri_deposu(ax, x, y, w, h, yazi, boyut=7.5):     # DFD veri deposu: ust ve alt cizgi
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='square,pad=0', fc=DOLGU['veri'], ec='none'))
    ax.plot([x - w / 2, x + w / 2], [y + h / 2, y + h / 2], color=CIZGI, lw=0.9)
    ax.plot([x - w / 2, x + w / 2], [y - h / 2, y - h / 2], color=CIZGI, lw=0.9)
    ax.text(x, y, yazi, ha='center', va='center', fontsize=boyut, color=METIN, linespacing=1.2)


def ok(ax, x1, y1, x2, y2, yazi=None, dx=0, dy=1.2, boyut=6.8, kesik=False):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='-|>', color=CIZGI, lw=0.9, mutation_scale=9, ls='--' if kesik else '-'))
    if yazi:
        ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, yazi, ha='center', va='center', fontsize=boyut,
                color='#555555', style='italic')


def kaydet(fig, ad):
    fig.savefig(os.path.join(CIKTI, ad), dpi=300, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('yazildi:', ad)


def blok_sema():
    fig, ax = tuval(16, 4.6)
    y = 36
    kutu(ax, 12, y, 18, 10, 'Kamera\ngörüntüsü\n(1280×720 RGB)', 'girdi', True)
    kutu(ax, 39, y, 21, 10, 'Ön işleme\n(küçültme,\nnormalizasyon)')
    kutu(ax, 68, y, 25, 14, 'Bölütleme modeli\nPIDNet-S / DeepLabV3+ /\nROD / Topluluk', kalin=True)
    kutu(ax, 98, y, 22, 10, 'Olasılık haritası\np (her piksel için\nsürülebilir olasılığı)')
    kutu(ax, 129, y, 26, 16, 'Üç bölgeli karar\np ≤ 0,5 → sürülemez\n0,5 < p < t → belirsiz\np ≥ t → sürülebilir', 'karar')
    kutu(ax, 129, 10, 26, 10, 'Görselleştirme / araç\n(yeşil, sarı, kırmızı;\nyavaşla ya da dur)', 'cikti')
    ok(ax, 21, y, 28.5, y); ok(ax, 49.5, y, 55.5, y); ok(ax, 80.5, y, 87, y); ok(ax, 109, y, 116, y)
    ok(ax, 129, y - 8, 129, 15)
    kutu(ax, 98, 10, 22, 10, 'Doğrulama bölümü\n(1.245 kare)', 'veri')
    ok(ax, 109, 10, 120, 28, 'üst eşik t\n(belirsiz ≤ %10)', dx=-9, dy=3)
    kutu(ax, 68, 10, 25, 10, 'Eğitilmiş ağırlıklar\n(en_iyi.pt)', 'veri')
    ok(ax, 68, 15, 68, 29)
    kaydet(fig, 'sekil_blok_sema.png')


def veri_akisi():
    fig, ax = tuval(16, 9.2)
    # ust satir: veri hazirligi
    veri_deposu(ax, 14, 82, 22, 8, 'ORFD (Drive)\n12 tar paketi')
    kutu(ax, 44, 82, 24, 10, '1. Doğrulama\ndogrulama.py\n(SHA-1, torrent)')
    kutu(ax, 76, 82, 24, 10, '2. Açma ve kayıtlara\nayırma, veri.py\n(60 sn boşluk)')
    veri_deposu(ax, 108, 82, 24, 8, 'kayitlar.csv\n(29 kayıt)')
    kutu(ax, 140, 82, 26, 10, '3. Koşul etiketleri\netiket_birlestir.py\n(iki kişi, kappa)')
    ok(ax, 25, 82, 32, 82); ok(ax, 56, 82, 64, 82)
    ok(ax, 88, 82, 96, 82); ok(ax, 120, 82, 127, 82)
    veri_deposu(ax, 140, 62, 26, 8, 'kosul_etiketleri.csv')
    ok(ax, 140, 77, 140, 66)
    # orta satir: egitim
    kutu(ax, 44, 56, 26, 12, '4. Eğitim\ncalistir.py egit\nmodeller.py, egitim.py\n(epok epok, devam eder)')
    veri_deposu(ax, 14, 56, 22, 8, 'eğitim bölümü\n(8.392 kare)')
    ok(ax, 25, 56, 31, 56)
    veri_deposu(ax, 78, 56, 24, 8, 'en_iyi.pt\n(model ağırlıkları)')
    ok(ax, 57, 56, 66, 56)
    ok(ax, 70, 77, 52, 62.3, 'kare listesi', dx=5, dy=1.5)
    # alt satir: degerlendirme
    kutu(ax, 78, 34, 26, 12, '5. Değerlendirme\ncalistir.py parca\n(150 karelik parçalar,\nolasılık histogramı)')
    ok(ax, 78, 52, 78, 40)
    veri_deposu(ax, 14, 34, 22, 8, 'doğrulama + test\n(1.245 + 2.193 kare)')
    ok(ax, 25, 34, 65, 34)
    kutu(ax, 112, 34, 26, 12, '6. Rapor\ncalistir.py rapor\n(eşik seçimi, ölçütler,\nkoşul tabloları, hız)')
    ok(ax, 91, 34, 99, 34, 'sayımlar', dy=2.4)
    ok(ax, 140, 58, 118, 40.5, 'koşullar', dx=6, dy=1)
    veri_deposu(ax, 146, 34, 22, 8, 'ozet.json\nsayimlar_*.npz')
    ok(ax, 125, 34, 135, 34)
    # en alt: analiz ve gosterim
    kutu(ax, 146, 12, 24, 10, '7. Analiz\nanaliz.py, bootstrap.py\n(blok önyükleme)')
    ok(ax, 146, 30, 146, 17)
    kutu(ax, 112, 12, 24, 10, '8. Grafikler\nsekiller.py')
    ok(ax, 134, 12, 124, 12, 'tablolar (csv)', dy=2.4)
    kutu(ax, 44, 12, 26, 10, '9. Gösterim\ncalistir.py demo, canli.py\n(video, web sayfası)', 'cikti')
    ok(ax, 66, 52, 50, 17.5, kesik=True)
    ok(ax, 112, 7, 112, 3)
    ax.text(112, 1.5, 'kitapçıktaki şekiller', ha='center', va='center', fontsize=6.8, color='#555555', style='italic')
    kaydet(fig, 'sekil_veri_akisi.png')


def sinif(ax, x, y, w, ad, ozellikler, islemler, boyut=6.5):
    sh = 1.9
    h = 3.2 + sh * (len(ozellikler) + len(islemler)) + 1.6
    ust = y
    ax.add_patch(FancyBboxPatch((x, ust - h), w, h, boxstyle='square,pad=0', fc='white', ec=CIZGI, lw=0.9))
    ax.add_patch(FancyBboxPatch((x, ust - 3.2), w, 3.2, boxstyle='square,pad=0', fc=DOLGU['girdi'], ec=CIZGI, lw=0.9))
    ax.text(x + w / 2, ust - 1.6, ad, ha='center', va='center', fontsize=7, weight='bold', color=METIN)
    yy = ust - 3.2 - 1.2
    for o in ozellikler:
        ax.text(x + 0.8, yy, o, va='center', fontsize=boyut, color=METIN); yy -= sh
    ax.plot([x, x + w], [yy + 0.9, yy + 0.9], color=CIZGI, lw=0.6)
    yy -= 0.4
    for i in islemler:
        ax.text(x + 0.8, yy, i, va='center', fontsize=boyut, color=METIN); yy -= sh
    return x, ust - h, w, h


def bag(ax, x1, y1, x2, y2, yazi=None, dx=0, dy=1.0):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=CIZGI, lw=0.8, ls='--', mutation_scale=8))
    if yazi:
        ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, yazi, fontsize=6, color='#555555', style='italic', ha='center')


def kenar(r1, r2):
    """iki kutu (x, alt, w, h) arasinda, birbirine bakan kenarlarin ortasindan cizgi uclari"""
    (x1, y1, w1, h1), (x2, y2, w2, h2) = r1, r2
    c1, c2 = (x1 + w1 / 2, y1 + h1 / 2), (x2 + w2 / 2, y2 + h2 / 2)
    if x2 >= x1 + w1 or x1 >= x2 + w2:       # yan yana
        a = (x1 + w1, c1[1]) if c2[0] > c1[0] else (x1, c1[1])
        b = (x2, c2[1]) if c2[0] > c1[0] else (x2 + w2, c2[1])
    else:                                     # ust uste
        a = (c1[0], y1) if c2[1] < c1[1] else (c1[0], y1 + h1)
        b = (c2[0], y2 + h2) if c2[1] < c1[1] else (c2[0], y2)
    return a, b


def bagla(ax, r1, r2, yazi=None, dx=0, dy=1.2):
    (xa, ya), (xb, yb) = kenar(r1, r2)
    bag(ax, xa, ya, xb, yb, yazi, dx, dy)


def uml_moduller():
    fig, ax = tuval(16, 10.5)
    cal = sinif(ax, 60, 103, 40, '«modül» calistir', ['CALISMA, VERI, CIHAZ', 'TOPLULUK'],
                ['+ egit(model, tohum)', '+ parca(model, tohum, bölüm, baş, son)', '+ rapor(model, tohum)',
                 '+ demo(model, tohum, kayıt, kare)', '+ olasiliklar(model, tohum, ...)'])
    ver = sinif(ax, 2, 103, 36, '«modül» veri', ['BOLUMLER', 'KAYIT_ARALIGI_MS = 60000'],
                ['+ paketleri_ac(klasör, hedef)', '+ kayitlara_ayir(veri_kök)', '+ etiket_oku(yol)'])
    egi = sinif(ax, 122, 103, 36, '«modül» egitim', ['ORT, STD (ImageNet)'],
                ['+ olasilik_haritalari(model, ...)', '+ hiz_olc(model, boyut, cihaz)', '+ normalize(img)'])
    ev = sinif(ax, 122, 76, 36, 'EgitimVerisi', ['- görüntüler, etiketler', '- veri çoğaltma'],
               ['+ __getitem__(i)', '+ __len__()'])
    dg = sinif(ax, 122, 51, 36, 'DiskGoruntuleri', ['- veri_kök, bölüm, boyut'], ['+ __getitem__(i)'])
    mod = sinif(ax, 60, 64, 40, '«modül» modeller', ['MODELLER: {pidnet_s, deeplabv3p, rod}'],
                ['+ model_kur(ad, egitim_icin)', '+ agirlik_yukle(model, tanim, yol)', '+ ohem_ce(), pidnet_kaybi()'])
    tan = sinif(ax, 60, 37, 40, 'Tanim', ['+ boyut, epok, yığın', '+ öğrenme oranı'], ['+ ana_cikti(cikti)', '+ kaydedilen(model)'])
    rod = sinif(ax, 2, 37, 30, 'ROD «nn.Module»', ['- dondurulmuş gövde', '  (EfficientSAM)', '- çıktı ağı'], ['+ forward(x)'])
    dgr = sinif(ax, 2, 76, 36, '«modül» degerlendirme', ['KUTU = 500 (0,001 genişlik)'],
                ['+ kare_say(olasılık, etiket)', '+ olcutler(toplam, üst_eşik)', '+ esik_sec(t, en_fazla_belirsiz)',
                 '+ risk_kapsama(toplam)', '+ kosul_tablosu(...)'])
    bs = sinif(ax, 122, 24, 36, '«modül» bootstrap', [], ['+ blok_uzunlugu(x, kayıt)', '+ ornekler(kayıt, L, tekrar)',
                                                       '+ aralik(değerler, güven)'])
    an = sinif(ax, 98, 13, 20, '«modül» analiz', [], ['+ main(kök)'])
    ax.text(108, an[1] - 1.8, '(degerlendirme ve bootstrap\'ı kullanır)', fontsize=5.8, color='#555555', style='italic', ha='center')
    ca = sinif(ax, 66, 13, 28, '«modül» canli', [], ['+ uygulama()', '+ video_isle(...)'])
    bagla(ax, cal, ver, 'kullanır'); bagla(ax, cal, egi, 'kullanır'); bagla(ax, cal, mod, 'kullanır', dx=6, dy=0)
    bag(ax, 60, cal[1], 38, dgr[1] + dgr[3] - 3, 'kullanır', dx=-3, dy=1.5)
    bagla(ax, egi, ev); bagla(ax, ev, dg)
    bagla(ax, mod, tan, 'tanım verir', dx=8, dy=0); bag(ax, 60, mod[1] + 4, 32, rod[1] + rod[3] - 2, 'kurar', dx=-2, dy=2)
    bag(ax, an[0] + an[2], an[1] + an[3] / 2, 122, bs[1] + 3)
    bag(ax, ca[0] + ca[2] / 2, ca[1] + ca[3], ca[0] + ca[2] / 2, tan[1], 'calistir ve modelleri kullanır', dx=13, dy=0)
    kaydet(fig, 'sekil_uml_moduller.png')


def uml_etkinlik():
    fig, ax = tuval(10, 13.5)
    x = 45
    ax.add_patch(Circle((x, 130), 1.6, color=METIN))
    adim = [(120, 'Görüntüyü oku, modelin\ngirdi boyutuna küçült'),
            (108, 'Modeli çalıştır, softmax ile\nolasılık haritası p hesapla'),
            (96, "p'yi 1280×720'ye büyüt")]
    ok(ax, x, 128.4, x, 123.5)
    for yy, t in adim:
        kutu(ax, x, yy, 34, 7, t, kose=2.5)
    ok(ax, x, 116.5, x, 111.5); ok(ax, x, 104.5, x, 99.5)

    def eskenar(yy, t):
        ax.add_patch(Polygon([[x, yy + 5], [x + 13, yy], [x, yy - 5], [x - 13, yy]], fc=DOLGU['karar'], ec=CIZGI, lw=0.9))
        ax.text(x, yy, t, ha='center', va='center', fontsize=7.5)
    ok(ax, x, 92.5, x, 87)
    eskenar(82, 'p > 0,5 ?')
    kutu(ax, 76, 82, 18, 6, 'sürülemez', 'islem', kose=2.5)
    ok(ax, x + 13, 82, 67, 82, '[hayır]', dy=1.8)
    ok(ax, x, 77, x, 71, '[evet]', dx=4, dy=0)
    eskenar(66, 'p ≥ t ?')
    kutu(ax, 76, 66, 18, 6, 'belirsiz', 'karar', kose=2.5)
    ok(ax, x + 13, 66, 67, 66, '[hayır]', dy=1.8)
    ok(ax, x, 61, x, 55.5, '[evet]', dx=4, dy=0)
    kutu(ax, x, 52, 20, 6, 'sürülebilir', 'cikti', kose=2.5)
    ok(ax, x, 49, x, 44)
    kutu(ax, x, 39, 40, 9, 'Etiketle karşılaştır: DP, YP, YN, DN\nve p değerlerini 500 kutulu\nhistograma ekle (kare_say)', kose=2.5)
    for yy in (82, 66):                      # yan kutulardan saga cik, asagi in, karsilastirma kutusuna gir
        ax.plot([85, 92, 92], [yy, yy, 40], color=CIZGI, lw=0.9)
    ok(ax, 92, 40, 65.5, 40)
    ok(ax, x, 34.5, x, 29.5)
    eskenar(24.5, 'Başka kare\nvar mı?')
    ax.plot([x - 13, 18, 18], [24.5, 24.5, 120], color=CIZGI, lw=0.9)
    ok(ax, 18, 120, 27.5, 120)
    ax.text(15.5, 70, '[evet]', fontsize=6.8, color='#555555', style='italic', rotation=90, va='center')
    ok(ax, x, 19.5, x, 14, '[hayır]', dx=5, dy=0)
    kutu(ax, x, 10, 34, 6, 'Parça sayımlarını kaydet (.npz)', kose=2.5)
    ok(ax, x, 7, x, 3.6)
    ax.add_patch(Circle((x, 2), 1.6, fc='white', ec=METIN, lw=1)); ax.add_patch(Circle((x, 2), 0.9, color=METIN))
    kaydet(fig, 'sekil_uml_etkinlik.png')


if __name__ == '__main__':
    blok_sema(); veri_akisi(); uml_moduller(); uml_etkinlik()
