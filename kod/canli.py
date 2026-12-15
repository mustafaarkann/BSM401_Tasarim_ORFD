# Canli deneme sayfasi (Colab'da Gradio): herhangi bir fotograf -> modelin uc bolgeli ciktisi.
#   Yesil = surulebilir, sari = belirsiz, kirmizi = tehlikeli hata (sadece ORFD karesinde, cunku etiket lazim).
#   "Temkin" kaydiricisi ust esigi degistirir: 0 = belirsiz bolge yok (esik 0.5), arttikca esik 1'e yaklasir.
import os, json, glob, random, hashlib, shutil, subprocess, tempfile, time
import numpy as np, cv2, torch
import calistir as C, egitim as E, veri as V

MODEL_SECENEK = {'DeepLabV3+': 'deeplabv3p', 'ROD': 'rod', 'PIDNet-S': 'pidnet_s',
                 'Topluluk (üç modelin ortalaması)': 'topluluk'}
YESIL, SARI, KIRMIZI = (0, 200, 0), (255, 210, 0), (230, 0, 0)
_modeller, _son = {}, {}


def model_al(ad):
    if ad not in _modeller:
        _modeller[ad] = C.degerlendirme_modeli(ad, 0, torch.device(C.CIHAZ))
    return _modeller[ad]


def esik_oku(ad):
    return json.load(open(f'{C.cikti_klasoru(ad, 0)}/ozet.json'))['esik']


def temkin_esik(s):        # kaydirici -> esik: 0 -> 0.5, 1 -> 0.95, 2 -> 0.995, 3 -> 0.9995
    return 1 - 0.5 * 10 ** (-s)


def esik_temkin(esik):
    return float(np.log10(0.5 / (1 - esik)))


@torch.no_grad()
def olasilik(ad, rgb, sakla=True):
    """Fotografin her pikseli icin surulebilir olasiligi (fotografin kendi boyutunda). Son sonuc saklanir:
    kaydirici oynatilinca model yeniden calismaz (video karelerinde saklanmaz)."""
    anahtar = (ad, hashlib.md5(rgb.tobytes()).hexdigest()) if sakla else None
    if anahtar in _son:
        return _son[anahtar]
    uyeler = [m for m, _ in C.TOPLULUK] if ad == 'topluluk' else [ad]
    ps = []
    for m in uyeler:
        model, tanim = model_al(m)
        g = cv2.resize(rgb, tanim.boyut, interpolation=cv2.INTER_AREA)
        ps.append(next(E.olasilik_haritalari(model, tanim, [g], torch.device(C.CIHAZ))))
    p = cv2.resize(np.mean(ps, axis=0).astype(np.float32), (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_LINEAR)
    if sakla:
        _son.clear()
        _son[anahtar] = p
    return p


def ciz(rgb, p, esik, etiket=None):
    def boya(img, maske, renk, a):
        img[maske] = (img[maske] * (1 - a) + np.array(renk) * a).astype(np.uint8)

    yol2, kesin = p > 0.5, p >= esik
    belirsiz = yol2 & ~kesin
    out = rgb.copy()
    if etiket is None:
        boya(out, kesin, YESIL, 0.45)
    else:
        boya(out, kesin & etiket, YESIL, 0.45)
        boya(out, kesin & ~etiket, KIRMIZI, 0.7)
    boya(out, belirsiz, SARI, 0.6)
    n = p.size
    yazi = (f'**Eşik:** {esik:.4f}  \n**Sürülebilir (yeşil):** görüntünün %{100 * kesin.sum() / n:.1f}'
            f'  \n**Belirsiz (sarı):** görüntünün %{100 * belirsiz.sum() / n:.1f}')
    if etiket is not None:
        h2 = np.count_nonzero(yol2 & ~etiket) / max(np.count_nonzero(yol2), 1)
        h3 = np.count_nonzero(kesin & ~etiket) / max(np.count_nonzero(kesin), 1)
        yazi += (f'  \n**Tehlikeli hata (kırmızı):** belirsiz bölge olmasa %{100 * h2:.2f}, '
                 f'bu eşikle %{100 * h3:.2f}')
    else:
        yazi = yazi.replace('.', ',')
        yazi += '  \n*Kendi fotoğrafında gerçek etiket olmadığı için kırmızı (hata) gösterilemiyor.*'
        return out, yazi
    return out, yazi.replace('.', ',')


def video_isle(yol, ad, esik, ilerleme=None, en_cok_sn=60, en_genislik=960):
    """Videonun her karesini boyar, tarayicida oynayan bir mp4 (H.264) dondurur. Uzun videonun ilk en_cok_sn saniyesi."""
    v = cv2.VideoCapture(yol)
    fps = v.get(cv2.CAP_PROP_FPS) or 25
    toplam = int(min(v.get(cv2.CAP_PROP_FRAME_COUNT) or 1e9, fps * en_cok_sn))
    klasor = tempfile.mkdtemp()
    ham, cikti = f'{klasor}/ham.mp4', f'{klasor}/sonuc.mp4'
    yazici, n, sure, sari = None, 0, 0.0, 0.0
    while n < toplam:
        ok, kare = v.read()
        if not ok:
            break
        h, w = kare.shape[:2]
        if w > en_genislik:
            kare = cv2.resize(kare, (en_genislik, round(h * en_genislik / w / 2) * 2), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
        t = time.time()
        p = olasilik(ad, rgb, sakla=False)
        sure += time.time() - t
        out, _ = ciz(rgb, p, esik)
        sari += ((p > 0.5) & (p < esik)).mean()
        if yazici is None:
            yazici = cv2.VideoWriter(ham, cv2.VideoWriter_fourcc(*'mp4v'), fps, (out.shape[1], out.shape[0]))
        yazici.write(cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
        n += 1
        if ilerleme and n % 10 == 0:
            ilerleme(n / toplam, desc=f'{n}/{toplam} kare')
    v.release()
    if yazici is None:
        return None, 'Video okunamadı.'
    yazici.release()
    if shutil.which('ffmpeg'):     # tarayici mp4v oynatamaz, H.264'e cevrilir
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', ham, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', cikti], check=True)
    else:
        cikti = ham
    yazi = (f'**{n} kare** işlendi (videonun ilk {en_cok_sn} saniyesine kadar)  \n'
            f'**Modelin hızı:** saniyede {n / max(sure, 1e-9):.1f} kare (orijinal video saniyede {fps:.0f} kare)  \n'
            f'**Ortalama belirsiz (sarı) alan:** görüntünün %{100 * sari / n:.1f}  \n**Eşik:** {esik:.4f}')
    return cikti, yazi.replace('.', ',')


def test_kareleri():
    satirlar = [s for s in __import__('csv').DictReader(open(f'{C.CALISMA}/kayitlar.csv')) if s['bolum'] == 'testing']
    return [s['dosya'] for s in satirlar if os.path.exists(V.goruntu_yolu(C.VERI, 'testing', s['dosya']))]


def uygulama():
    import gradio as gr
    kareler = test_kareleri()

    def calistir(foto, model_gorunen, temkin, orfd_dosya):
        if foto is None:
            return None, 'Bir fotoğraf yükle ya da **Rastgele ORFD test karesi** düğmesine bas.'
        ad = MODEL_SECENEK[model_gorunen]
        p = olasilik(ad, foto)
        etiket = None
        if orfd_dosya:
            etiket = V.etiket_oku(V.etiket_yolu(C.VERI, 'testing', orfd_dosya)).astype(bool)
            if etiket.shape != p.shape:
                etiket = None
        return ciz(foto, p, temkin_esik(temkin), etiket)

    def rastgele():
        d = random.choice(kareler)
        return cv2.cvtColor(cv2.imread(V.goruntu_yolu(C.VERI, 'testing', d)), cv2.COLOR_BGR2RGB), d

    with gr.Blocks(title='Sürülebilir alan - canlı deneme') as sayfa:
        gr.Markdown('## Sürülebilir alan tespiti: canlı deneme\nYeşil = sürülebilir, sarı = belirsiz '
                    '(araç burada yavaşlar ya da durur), kırmızı = tehlikeli hata (yol değil ama yol denmiş).')
        orfd = gr.State(None)
        with gr.Tab('Fotoğraf'):
            with gr.Row():
                with gr.Column():
                    foto = gr.Image(type='numpy', label='Fotoğraf (sürükle-bırak ya da tıkla)')
                    rast = gr.Button('Rastgele ORFD test karesi' if kareler else 'ORFD verisi açılmamış', interactive=bool(kareler))
                with gr.Column():
                    sonuc = gr.Image(type='numpy', label='Modelin çıktısı')
                    bilgi = gr.Markdown()
        with gr.Tab('Video'):
            with gr.Row():
                with gr.Column():
                    video = gr.Video(label='Video (en çok ilk 60 saniyesi işlenir)', sources=['upload'])
                    isle = gr.Button('Videoyu işle', variant='primary')
                with gr.Column():
                    video_sonuc = gr.Video(label='Modelin çıktısı')
                    video_bilgi = gr.Markdown()
        with gr.Row():
            model = gr.Dropdown(list(MODEL_SECENEK), value='DeepLabV3+', label='Model')
            temkin = gr.Slider(0, 3, value=round(esik_temkin(esik_oku('deeplabv3p')), 2), step=0.05,
                               label='Temkin (0 = belirsiz bölge yok; arttıkça sarı alan büyür)')
            varsayilan = gr.Button("Modelin kendi eşiği (doğrulamada seçilen)")
        girdiler = [foto, model, temkin, orfd]

        def video_calistir(yol, model_gorunen, temkin, ilerleme=gr.Progress()):
            if not yol:
                return None, 'Önce bir video yükle.'
            return video_isle(yol, MODEL_SECENEK[model_gorunen], temkin_esik(temkin), ilerleme)

        isle.click(video_calistir, [video, model, temkin], [video_sonuc, video_bilgi])

        foto.upload(lambda: None, outputs=orfd).then(calistir, girdiler, [sonuc, bilgi])
        rast.click(rastgele, outputs=[foto, orfd]).then(calistir, girdiler, [sonuc, bilgi])
        temkin.release(calistir, girdiler, [sonuc, bilgi])
        model.change(lambda m: round(esik_temkin(esik_oku(MODEL_SECENEK[m])), 2), model, temkin).then(calistir, girdiler, [sonuc, bilgi])
        varsayilan.click(lambda m: round(esik_temkin(esik_oku(MODEL_SECENEK[m])), 2), model, temkin).then(calistir, girdiler, [sonuc, bilgi])
    return sayfa


if __name__ == '__main__':
    uygulama().launch()
