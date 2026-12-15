# ORFD Drive kopyasini resmi torrentteki SHA-1 parca ozetleriyle dogrulama
# Colab'da 01_veri_dogrulama.ipynb icinden calistirilir; yerelde test icin de kullanilabilir.
import os, hashlib, bisect, shutil, csv
from concurrent.futures import ThreadPoolExecutor

RESMI_INFOHASH = 'ec5ccf4b8e49271ee3b63660383facf43063f2f2'  # academictorrents sayfasindaki deger
GEREKLI = ('image_data', 'gt_image')  # sadece kamera goruntusu ve etiket lazim


def bdecode(veri, i=0):
    """Torrent dosyasindaki bencode formatini cozer. 'info' sozlugunun ham baytlarini da saklar."""
    c = veri[i:i + 1]
    if c == b'i':
        j = veri.index(b'e', i)
        return int(veri[i + 1:j]), j + 1
    if c == b'l':
        i += 1
        liste = []
        while veri[i:i + 1] != b'e':
            d, i = bdecode(veri, i)
            liste.append(d)
        return liste, i + 1
    if c == b'd':
        i += 1
        sozluk = {}
        while veri[i:i + 1] != b'e':
            k, i = bdecode(veri, i)
            bas = i
            d, i = bdecode(veri, i)
            sozluk[k] = d
            if k == b'info':
                sozluk[b'info_ham'] = veri[bas:i]
        return sozluk, i + 1
    j = veri.index(b':', i)
    n = int(veri[i:j])
    return veri[j + 1:j + 1 + n], j + 1 + n


def torrent_oku(torrent_yolu):
    t, _ = bdecode(open(torrent_yolu, 'rb').read())
    infohash = hashlib.sha1(t[b'info_ham']).hexdigest()
    info = t[b'info']
    parca_boyu = info[b'piece length']
    ozetler = [info[b'pieces'][k:k + 20] for k in range(0, len(info[b'pieces']), 20)]
    dosyalar = []  # (yol, boyut, torrent icindeki baslangic)
    ofs = 0
    for f in info[b'files']:
        yol = '/'.join(p.decode() for p in f[b'path'])
        dosyalar.append((yol, f[b'length'], ofs))
        ofs += f[b'length']
    return infohash, parca_boyu, ozetler, dosyalar


def hedef_mi(yol):
    parcalar = yol.split('/')
    return len(parcalar) == 3 and parcalar[1] in GEREKLI


def liste_karsilastir(dosyalar, veri_kok):
    """Drive'daki dosyalari torrent listesiyle ad ve boyut olarak karsilastirir."""
    eksik, boyut_farkli = [], []
    torrent_hedef = {yol: boy for yol, boy, _ in dosyalar if hedef_mi(yol)}
    drive_hedef = {}
    for bolum in ('training', 'validation', 'testing'):
        for alt in GEREKLI:
            klasor = os.path.join(veri_kok, bolum, alt)
            if not os.path.isdir(klasor):
                continue
            for e in os.scandir(klasor):
                drive_hedef[f'{bolum}/{alt}/{e.name}'] = e.stat().st_size
    for yol, boy in torrent_hedef.items():
        if yol not in drive_hedef:
            eksik.append(yol)
        elif drive_hedef[yol] != boy:
            boyut_farkli.append(yol)
    fazla = [y for y in drive_hedef if y not in torrent_hedef]
    return torrent_hedef, eksik, boyut_farkli, fazla


def yerele_kopyala(yollar, veri_kok, yerel_kok, is_parcacigi=16):
    def kopyala(yol):
        hedef = os.path.join(yerel_kok, yol)
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        if not os.path.exists(hedef):
            shutil.copyfile(os.path.join(veri_kok, yol), hedef)
    with ThreadPoolExecutor(is_parcacigi) as ex:
        for k, _ in enumerate(ex.map(kopyala, yollar), 1):
            if k % 1000 == 0:
                print(f'  {k}/{len(yollar)} dosya kopyalandi')


def parcalari_dogrula(parca_boyu, ozetler, dosyalar, veri_kok, yerel_kok, kullanilabilir):
    """Hedef dosyalara degen her parcayi okuyup resmi SHA-1 ile karsilastirir.
    Hedef dosyalar yerel kopyadan, komsu dosyalar (lidar vb.) Drive'dan okunur.
    Donus: {yol: 'dogru' | 'hatali' | 'dogrulanamadi'}"""
    baslangiclar = [d[2] for d in dosyalar]
    durum = {}
    toplam = dosyalar[-1][2] + dosyalar[-1][1]
    for p, ozet in enumerate(ozetler):
        bas = p * parca_boyu
        son = min(bas + parca_boyu, toplam)
        k = bisect.bisect_right(baslangiclar, bas) - 1
        icindekiler = []
        while k < len(dosyalar) and dosyalar[k][2] < son:
            icindekiler.append(dosyalar[k])
            k += 1
        hedefler = [d[0] for d in icindekiler if d[0] in kullanilabilir]
        if not hedefler:
            continue
        h = hashlib.sha1()
        okunabildi = True
        for yol, boy, ofs in icindekiler:
            if boy == 0:
                continue
            a = max(bas, ofs) - ofs
            b = min(son, ofs + boy) - ofs
            dosya = os.path.join(yerel_kok if yol in kullanilabilir else veri_kok, yol)
            try:
                with open(dosya, 'rb') as f:
                    f.seek(a)
                    veri = f.read(b - a)
                if len(veri) != b - a:
                    okunabildi = False
                    break
                h.update(veri)
            except OSError:
                okunabildi = False
                break
        if not okunabildi:
            sonuc = 'dogrulanamadi'
        else:
            sonuc = 'dogru' if h.digest() == ozet else 'hatali'
        for yol in hedefler:
            onceki = durum.get(yol, 'dogru')
            # bir dosyanin tek parcasi bile hataliysa dosya hatali sayilir
            sira = {'dogru': 0, 'dogrulanamadi': 1, 'hatali': 2}
            durum[yol] = sonuc if sira[sonuc] > sira[onceki] else onceki
        if p % 50 == 0:
            print(f'  parca {p}/{len(ozetler)}')
    return durum


def paketlere_bol(dosyalar, kullanilabilir, paket_boyu=2000):
    """Hedef dosyalari torrentteki sirasiyla paketlere boler.
    Colab baglantisi koparsa sadece yarim kalan paket yeniden yapilir."""
    sirali = [d[0] for d in dosyalar if d[0] in kullanilabilir]
    return [sirali[i:i + paket_boyu] for i in range(0, len(sirali), paket_boyu)]


def paket_isle(no, paket, parca_boyu, ozetler, dosyalar, veri_kok, yerel_kok, cikti_kok):
    """Bir paketi kopyalar, dogrular, dogru dosyalari tar olarak Drive'a yazar.
    Paketin tar dosyasi Drive'da zaten varsa hicbir sey yapmaz."""
    tar_adi = f'orfd_paket_{no:02d}.tar'
    csv_adi = f'orfd_paket_{no:02d}.csv'
    if os.path.exists(os.path.join(cikti_kok, tar_adi)) and os.path.exists(os.path.join(cikti_kok, csv_adi)):
        print(f'paket {no:02d}: daha once yapilmis, atlandi')
        return None
    print(f'paket {no:02d}: {len(paket)} dosya ({paket[0]} ...)')
    kume = set(paket)
    yerele_kopyala(paket, veri_kok, yerel_kok)
    durum = parcalari_dogrula(parca_boyu, ozetler, dosyalar, veri_kok, yerel_kok, kume)
    dogru = [y for y in paket if durum.get(y) == 'dogru']
    liste = os.path.join(yerel_kok, 'liste.txt')
    with open(liste, 'w') as f:
        f.write('\n'.join(dogru))
    yerel_tar = os.path.join('/tmp' if os.path.isdir('/tmp') else yerel_kok, tar_adi)
    import tarfile
    with tarfile.open(yerel_tar, 'w') as tf:
        for y in dogru:
            tf.add(os.path.join(yerel_kok, y), arcname=y)
    shutil.copyfile(yerel_tar, os.path.join(cikti_kok, tar_adi))
    os.remove(yerel_tar)
    rapor_yaz(durum, [], [], os.path.join(cikti_kok, csv_adi))  # csv en son yazilir: varsa paket tamam demektir
    for y in paket:  # diski bosalt
        os.remove(os.path.join(yerel_kok, y))
    return durum


def rapor_yaz(durum, eksik, boyut_farkli, csv_yolu):
    with open(csv_yolu, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['dosya', 'durum'])
        for yol in sorted(durum):
            w.writerow([yol, durum[yol]])
        for yol in eksik:
            w.writerow([yol, 'drivede_yok'])
        for yol in boyut_farkli:
            w.writerow([yol, 'boyut_farkli'])
