# Iki kisinin bagimsiz kosul etiketlerini karsilastirir ve ORFD makalesindeki
# (Tablo 1) kosul basina goruntu sayilariyla tutarli kesin etiketi bulur.
import csv, sys, itertools
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

# ORFD makalesi Tablo 1 (Min vd., 2022) - bolum basina kosul goruntu sayilari
MAKALE = {
    'training':   {'hava': {'gunesli': 3803, 'yagmurlu': 2434, 'sisli': 1136, 'karli': 1025},
                   'isik': {'parlak': 1019, 'gunisigi': 4254, 'alacakaranlik': 927, 'karanlik': 2198}, 'toplam': 8398},
    'validation': {'hava': {'gunesli': 356, 'yagmurlu': 302, 'sisli': 0, 'karli': 587},
                   'isik': {'parlak': 0, 'gunisigi': 356, 'alacakaranlik': 302, 'karanlik': 587}, 'toplam': 1245},
    'testing':    {'hava': {'gunesli': 1071, 'yagmurlu': 405, 'sisli': 720, 'karli': 359},
                   'isik': {'parlak': 361, 'gunisigi': 710, 'alacakaranlik': 359, 'karanlik': 1125}, 'toplam': 2555},
}


def oku(yol):
    metin = open(yol, encoding='utf-8-sig').read()
    ayrac = ';' if metin.splitlines()[0].count(';') > metin.splitlines()[0].count(',') else ','
    return {r['kayit']: r for r in csv.DictReader(metin.splitlines(), delimiter=ayrac)}


def kappa(a, b):
    """Cohen kappa: iki etiketleyicinin rastlantinin otesindeki uyumu"""
    kat = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(k) / n) * (b.count(k) / n) for k in kat)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def makaleye_uydur(kayitlar, alan, e1, e2, yasak=()):
    """Her kayda bir kosul atar: her kosulun toplam karesi makaledekini gecmez ve en fazla
    (makale toplami - bizim toplam) kadar eksik kalir. Amac: etiketleyicilerle en az anlasmazlik."""
    bolum = kayitlar[0]['bolum']
    kosullar = list(MAKALE[bolum][alan])
    hedef = MAKALE[bolum][alan]
    bosluk = MAKALE[bolum]['toplam'] - sum(int(k['kare']) for k in kayitlar)
    S, K = len(kayitlar), len(kosullar)
    maliyet = np.zeros(S * K)
    for i, k in enumerate(kayitlar):
        for j, c in enumerate(kosullar):
            maliyet[i * K + j] = (e1[k['kayit']][alan] != c) + (e2[k['kayit']][alan] != c)
    A, lo, hi = [], [], []
    for i in range(S):  # her kayda tek kosul
        r = np.zeros(S * K); r[i * K:(i + 1) * K] = 1; A.append(r); lo.append(1); hi.append(1)
    for j, c in enumerate(kosullar):  # kosul toplamlari makaleye uysun
        r = np.zeros(S * K)
        for i, k in enumerate(kayitlar):
            r[i * K + j] = int(k['kare'])
        A.append(r); lo.append(hedef[c] - bosluk); hi.append(hedef[c])
    for cozum in yasak:  # daha once bulunan cozumu disla
        r = np.zeros(S * K)
        for i, k in enumerate(kayitlar):
            r[i * K + kosullar.index(cozum[k['kayit']])] = 1
        A.append(r); lo.append(-np.inf); hi.append(S - 1)
    sonuc = milp(maliyet, constraints=LinearConstraint(np.array(A), lo, hi),
                 integrality=np.ones(S * K), bounds=Bounds(0, 1))
    if not sonuc.success:
        return None, None
    x = sonuc.x.reshape(S, K).round().astype(int)
    return {k['kayit']: kosullar[int(x[i].argmax())] for i, k in enumerate(kayitlar)}, sonuc.fun


def tam_eslesme(kayitlar, alan, e1, e2, kare_kaybi=5):
    """Kucuk bolumler icin butun atamalari dener. Kabul kurali: her kosulda bizdeki kare sayisi
    makaledekini gecmez; eksik kalan kareler ya birkac karelik kayiptir (<= kare_kaybi) ya da
    yayimlanan veride olmayan tek bir kayittir (>= 300 kare). Adaylar etiketleyicilere uzakligina gore siralanir."""
    bolum = kayitlar[0]['bolum']
    hedef = MAKALE[bolum][alan]
    adlar = [k['kayit'] for k in kayitlar]
    kareler = [int(k['kare']) for k in kayitlar]
    eksik_toplam = MAKALE[bolum]['toplam'] - sum(kareler)
    adaylar = []
    for atama in itertools.product(hedef, repeat=len(adlar)):
        top = dict.fromkeys(hedef, 0)
        for c, n in zip(atama, kareler):
            top[c] += n
        eksik = {c: hedef[c] - top[c] for c in hedef}
        if any(v < 0 for v in eksik.values()):
            continue
        buyuk = sum(v >= 300 for v in eksik.values())
        if not all(v <= kare_kaybi or v >= 300 for v in eksik.values()):
            continue
        if buyuk != (1 if eksik_toplam >= 300 else 0):
            continue
        maliyet = sum((e1[n][alan] != c) + (e2[n][alan] != c) for n, c in zip(adlar, atama))
        adaylar.append((maliyet, dict(zip(adlar, atama)), {c: v for c, v in eksik.items() if v}))
    return sorted(adaylar, key=lambda x: x[0])


if __name__ == '__main__':
    e1, e2 = oku(sys.argv[1]), oku(sys.argv[2])  # mustafa, murat
    kayitlar = list(e1.values())
    print('=== Iki etiketleyicinin uyumu ===')
    for alan in ('hava', 'isik'):
        a = [e1[k][alan] for k in e1]; b = [e2[k][alan] for k in e1]
        ayni = sum(x == y for x, y in zip(a, b))
        print(f'{alan}: {ayni}/{len(a)} ayni (%{100 * ayni / len(a):.0f}), Cohen kappa = {kappa(a, b):.2f}')
    print()
    kesin = {k: {} for k in e1}
    kaynak = {}
    for bolum in ('validation', 'testing'):
        kb = [k for k in kayitlar if k['bolum'] == bolum]
        for alan in ('hava', 'isik'):
            adaylar = tam_eslesme(kb, alan, e1, e2)
            print(f'--- {bolum} {alan}: makaleye uyan {len(adaylar)} aday')
            for m, coz, ek in adaylar:
                print(f'    maliyet {m}: {coz}  eksik kalan: {ek}')
            secilen = adaylar[0][1]
            for k in kb:
                kesin[k['kayit']][alan] = secilen[k['kayit']]
                kaynak[k['kayit']] = 'makale_tablo1_tek_cozum' if len(adaylar) == 1 else 'makale_tablo1_ve_gorsel_kontrol'
    for bolum in ('training',):
        kb = [k for k in kayitlar if k['bolum'] == bolum]
        for alan in ('hava', 'isik'):
            c1, m1 = makaleye_uydur(kb, alan, e1, e2)
            c2, m2 = makaleye_uydur(kb, alan, e1, e2, yasak=[c1])
            print(f'--- {bolum} {alan}: en iyi cozum maliyeti {m1:.0f}, ikinci en iyi {m2 if m2 is None else round(m2)}')
            if c2:
                fark = [k for k in c1 if c1[k] != c2[k]]
                print('    ikinci cozumle farkli kayitlar:', {k: (c1[k], c2[k]) for k in fark})
            for k in c1:
                kesin[k][alan] = c1[k]
                kaynak[k] = 'makaleye_en_uygun_kesin_degil'
    print()
    print(f"{'kayit':7s} {'kare':>4s}  {'mustafa':22s} {'murat':22s} {'makaleye uygun':22s}")
    for k in kayitlar:
        n = k['kayit']
        f = lambda e: f"{e[n]['hava']}/{e[n]['isik']}"
        isaret = '' if (e1[n]['hava'], e1[n]['isik']) == (kesin[n]['hava'], kesin[n]['isik']) == (e2[n]['hava'], e2[n]['isik']) else '  <-'
        print(f"{n:7s} {k['kare']:>4s}  {f(e1):22s} {f(e2):22s} {kesin[n]['hava'] + '/' + kesin[n]['isik']:22s}{isaret}")
    if len(sys.argv) > 3:
        with open(sys.argv[3], 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f, delimiter=';')
            w.writerow(['kayit', 'bolum', 'kare', 'hava', 'isik', 'kaynak', 'mustafa_hava', 'mustafa_isik', 'murat_hava', 'murat_isik'])
            for k in kayitlar:
                n = k['kayit']
                w.writerow([n, k['bolum'], k['kare'], kesin[n]['hava'], kesin[n]['isik'], kaynak[n],
                            e1[n]['hava'], e1[n]['isik'], e2[n]['hava'], e2[n]['isik']])
        print('yazildi:', sys.argv[3])
