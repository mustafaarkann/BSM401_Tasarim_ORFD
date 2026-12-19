# Kitapcigin Markdown taslaklarini bolumun BSM401 sablonuna (BSM401_Sablon_201611.docx) aktarir.
# Sablonun kapagi, stilleri, sayfa bolumleri ve degerlendirme tutanagi korunur; geri kalan icerik
# sablonun kendi stilleriyle (Balk1, AltBaslkSau, AnaParagrafYaziStiliSau, ResimYazs ...) yeniden uretilir.
# Kullanim:  python docx_olustur.py   ->  BSM401_Tasarim_Kitapcigi.docx
# Sonra:     python word_guncelle.py  ->  icindekiler/listeler guncellenir ve PDF uretilir (Word gerekir)
import copy, csv, os, re, zipfile, json
from lxml import etree
from PIL import Image

KLASOR = os.path.dirname(os.path.abspath(__file__))
ANA = os.path.dirname(KLASOR)
SABLON = os.path.join(ANA, 'BSM401_Sablon_201611.docx')
CIKTI = os.path.join(KLASOR, 'BSM401_Tasarim_Kitapcigi.docx')
BOLUMLER = ['bolum1_giris.md', 'bolum2_tasarim.md', 'bolum3_yontem.md',
            'bolum4_sonuclar.md', 'bolum5_yonetim.md', 'bolum6_sonuc.md']

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
MC = 'http://schemas.openxmlformats.org/markup-compatibility/2006'
NS = {'w': W, 'r': R, 'mc': MC}
METIN_GENISLIGI = 11906 - 2 * 1843          # twip (14,5 cm)
EMU_TWIP = 635


def w(tag):
    return '{%s}%s' % (W, tag)


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


# ---------------- kaynaklar ----------------

# Sablondaki bicim: SOYAD, A., Baslik, Dergi, cilt:sayfa, yil.  Web kaynaklari: adres, Erişim Tarihi: gg.aa.yyyy
ONERI_KAYNAK = {
    1: 'ORMAN GENEL MÜDÜRLÜĞÜ, 2025 Yılı Kurumsal Mali Durum ve Beklentiler Raporu, Ankara, 2025. https://www.ogm.gov.tr/tr/e-kutuphanesitesi/KurumsalMaliDurumveBeklentilerRaporu/Kurumsal%20Mali%20Durum%20ve%20Beklentiler%20Raporu%202025.pdf, Erişim Tarihi: 17.11.2026.',
    2: 'ISLAM, F., NABI, M. M., BALL, J. E., Off-Road Detection Analysis for Autonomous Ground Vehicles: A Review, Sensors, 22(21):8463, 2022.',
    3: 'ZHONG, C., LI, B., WU, T., Off-Road Drivable Area Detection: A Learning-Based Approach Exploiting LiDAR Reflection Texture Information, Remote Sensing, 15(1):27, 2023.',
    4: 'MIN, C., vd., ORFD: A Dataset and Benchmark for Off-Road Freespace Detection, 2022 International Conference on Robotics and Automation (ICRA), 2532–2538, 2022.',
    5: 'WIGNESS, M., EUM, S., ROGERS, J. G., HAN, D., KWON, H., A RUGD Dataset for Autonomous Navigation and Visual Perception in Unstructured Outdoor Environments, 2019 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS), 5000–5007, 2019.',
    6: 'JIANG, P., OSTEEN, P., WIGNESS, M., SARIPALLI, S., RELLIS-3D Dataset: Data, Benchmarks and Analysis, 2021 IEEE International Conference on Robotics and Automation (ICRA), 1110–1116, 2021.',
    7: 'MORTIMER, P., HAGMANNS, R., GRANERO, M., LUETTEL, T., PETEREIT, J., WUENSCHE, H.-J., The GOOSE Dataset for Perception in Unstructured Environments, 2024 IEEE International Conference on Robotics and Automation (ICRA), 14838–14844, 2024.',
    8: 'SUN, T., vd., ROD: RGB-Only Fast and Efficient Off-Road Freespace Detection, 2025 IEEE International Conference on Robotics and Automation (ICRA), 9787–9793, 2025.',
    9: 'HWANG, J.-H., BAE, J., KIM, D.-W., LEE, Y., SEO, S.-W., From General Vision to Reliable Traversability Estimation: Adapting Vision Foundation Models for Unstructured Outdoor Environments, arXiv:2605.29565, 2026.',
    10: 'SAKARIDIS, C., DAI, D., VAN GOOL, L., ACDC: The Adverse Conditions Dataset with Correspondences for Semantic Driving Scene Understanding, 2021 IEEE/CVF International Conference on Computer Vision (ICCV), 10745–10755, 2021.',
    11: 'XU, J., XIONG, Z., BHATTACHARYYA, S. P., PIDNet: A Real-Time Semantic Segmentation Network Inspired by PID Controllers, 2023 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), 19529–19539, 2023.',
    12: 'SHARMA, S., vd., CaT: CAVS Traversability Dataset for Off-Road Autonomous Driving, IEEE Access, 10:24759–24768, 2022.',
    14: 'CHEN, L.-C., ZHU, Y., PAPANDREOU, G., SCHROFF, F., ADAM, H., Encoder-Decoder with Atrous Separable Convolution for Semantic Image Segmentation, Computer Vision – ECCV 2018, Lecture Notes in Computer Science, 11211:833–851, 2018.',
    15: 'LAKSHMINARAYANAN, B., PRITZEL, A., BLUNDELL, C., Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles, Advances in Neural Information Processing Systems, 30:6402–6413, 2017.',
    16: 'GEIFMAN, Y., EL-YANIV, R., Selective Classification for Deep Neural Networks, Advances in Neural Information Processing Systems, 30:4878–4887, 2017.',
    17: 'OQUAB, M., vd., DINOv2: Learning Robust Visual Features without Supervision, Transactions on Machine Learning Research, 2024. https://openreview.net/forum?id=a68SUt6zFt, Erişim Tarihi: 17.11.2026.',
    18: 'HENDRYCKS, D., vd., Scaling Out-of-Distribution Detection for Real-World Settings, Proceedings of the 39th International Conference on Machine Learning (ICML), Proceedings of Machine Learning Research, 162:8759–8773, 2022.',
}


def ek_kaynaklar():
    sonuc = {}
    for satir in open(os.path.join(KLASOR, 'kaynaklar_ek.md'), encoding='utf-8'):
        m = re.match(r'\[(\d+)\]\s+(.*)', satir.strip())
        if m:
            sonuc[int(m.group(1))] = m.group(2)
    return sonuc


KAYNAK = dict(ONERI_KAYNAK)
KAYNAK.update(ek_kaynaklar())


def atif_sirasi(metinler):
    sira = []
    for t in metinler:
        for m in re.finditer(r'\[(\d+)\](?:-\[(\d+)\])?', t):
            a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else a
            for k in range(a, b + 1):
                if k not in sira:
                    sira.append(k)
    return {eski: i + 1 for i, eski in enumerate(sira)}


def atiflari_degistir(t, harita):
    def degistir(m):            # [a] ya da [a]-[b] tek geciste (ayni sayi iki kez donusmesin)
        a = harita[int(m.group(1))]
        return f'[{a}]-[{harita[int(m.group(2))]}]' if m.group(2) else f'[{a}]'
    return re.sub(r'\[(\d+)\](?:-\[(\d+)\])?', degistir, t)


# ---------------- satir ici bicim ----------------

def satir_ici(metin, temel_rpr=''):
    """**kalin**, *italik*, `kod` -> w:r listesi (xml metni)"""
    metin = metin.replace('\\*', '\x00')
    parcalar = re.split(r'(\*\*.+?\*\*|`[^`]+`|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*]))', metin)
    xml = []
    for p in parcalar:
        if not p:
            continue
        rpr = temel_rpr
        if p.startswith('**') and p.endswith('**') and len(p) > 4:
            p, rpr = p[2:-2], rpr + '<w:b/><w:bCs/>'
        elif p.startswith('`') and p.endswith('`'):
            p, rpr = p[1:-1], rpr + '<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/><w:sz w:val="20"/>'
        elif p.startswith('*') and p.endswith('*') and len(p) > 2:
            p, rpr = p[1:-1], rpr + '<w:i/><w:iCs/>'
        p = p.replace('\x00', '*')
        xml.append(f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{esc(p)}</w:t></w:r>')
    return ''.join(xml)


def paragraf(metin='', stil='AnaParagrafYaziStiliSau', ppr_ek='', rpr=''):
    stil_xml = f'<w:pStyle w:val="{stil}"/>' if stil else ''
    return f'<w:p><w:pPr>{stil_xml}{ppr_ek}</w:pPr>{satir_ici(metin, rpr) if metin else ""}</w:p>'


def bos(stil='AnaParagrafYaziStiliSau'):
    return f'<w:p><w:pPr><w:pStyle w:val="{stil}"/></w:pPr></w:p>'


def sayfa_sonu():
    return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'


def alan(kod, sonuc):
    return (f'<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r><w:instrText xml:space="preserve"> {esc(kod)} </w:instrText></w:r>'
            f'<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            f'<w:r><w:t xml:space="preserve">{esc(sonuc)}</w:t></w:r>'
            f'<w:r><w:fldChar w:fldCharType="end"/></w:r>')


def baslik_yazisi(tur, bolum_no, sira, metin):
    """Şekil/Tablo başlığı: Word alanlarıyla numaralanır (listeler için)."""
    return ('<w:p><w:pPr><w:pStyle w:val="ResimYazs"/><w:keepNext w:val="' + ('1' if tur == 'Tablo' else '0') + '"/>'
            '<w:jc w:val="center"/></w:pPr>'
            f'<w:r><w:t xml:space="preserve">{tur} </w:t></w:r>'
            + alan('STYLEREF 1 \\s', str(bolum_no))
            + '<w:r><w:t>.</w:t></w:r>'
            + alan(f'SEQ {tur} \\* ARABIC \\s 1', str(sira))
            + '<w:r><w:t xml:space="preserve">. </w:t></w:r>'
            + satir_ici(metin) + '</w:p>')


# ---------------- denklemler (Word denklem nesnesi, OMML) ----------------

M = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
_MF = '<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr>'


def mr(t, duz=False):
    """denklem metni; duz=True ise italik olmayan (kisaltmalar, sayilar, isaretler)"""
    return (f'<m:r>{"<m:rPr><m:sty m:val=\"p\"/></m:rPr>" if duz else ""}{_MF}<m:t xml:space="preserve">{esc(t)}</m:t></m:r>')


def md_(t):
    return mr(t, True)


def kesir(pay, payda):
    return f'<m:f><m:num>{pay}</m:num><m:den>{payda}</m:den></m:f>'


def alt(taban, indis):
    return f'<m:sSub><m:e>{taban}</m:e><m:sub>{indis}</m:sub></m:sSub>'


def ust(taban, us):
    return f'<m:sSup><m:e>{taban}</m:e><m:sup>{us}</m:sup></m:sSup>'


def parantez(ic):
    return f'<m:d><m:e>{ic}</m:e></m:d>'


DENKLEMLER = {
    'lr': alt(mr('η'), mr('k')) + md_(' = ') + alt(mr('η'), md_('0')) + md_(' · ')
          + ust(parantez(md_('1 − ') + kesir(mr('k'), mr('K'))), md_('0,9')),
    'iou': md_('IoU = ') + kesir(md_('DP'), md_('DP + YP + YN')),
    'th': md_('TH = ') + kesir(md_('YP'), md_('DP + YP')),
    'duy': md_('Duyarlılık = ') + kesir(md_('DP'), md_('DP + YN')),
    'bao': md_('BAO = ') + kesir(mr('B'), mr('N')),
    'azalma': md_('Azalma = 1 − ') + kesir(alt(md_('TH'), md_('3')), alt(md_('TH'), md_('2'))),
    'hiz': alt(mr('h'), mr('t')) + md_(' = ') + kesir(md_('1'), kesir(md_('1'), alt(mr('h'), md_('1'))) + md_(' + ')
                                                    + kesir(md_('1'), alt(mr('h'), md_('2'))) + md_(' + ')
                                                    + kesir(md_('1'), alt(mr('h'), md_('3')))),
    'temkin': mr('t') + md_(' = 1 − 0,5 · ') + ust(md_('10'), md_('−') + mr('s')),
    'enerji': mr('E') + md_(' = ') + mr('P') + md_(' · ') + mr('T'),
}


def denklem(anahtar, bolum_no, sira):
    """ortada denklem, sagda kalin numara: (3.1)"""
    return (f'<w:p><w:pPr><w:pStyle w:val="AnaParagrafYaziStiliSau"/><w:keepLines/>'
            f'<w:tabs><w:tab w:val="center" w:pos="{METIN_GENISLIGI // 2}"/><w:tab w:val="right" w:pos="{METIN_GENISLIGI}"/></w:tabs>'
            f'<w:spacing w:before="60" w:after="60"/><w:ind w:left="0" w:firstLine="0"/><w:jc w:val="left"/></w:pPr>'
            f'<w:r><w:tab/></w:r><m:oMath>{DENKLEMLER[anahtar]}</m:oMath><w:r><w:tab/></w:r>'
            f'<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t>({bolum_no}.{sira})</w:t></w:r></w:p>')


# ---------------- kaynak tablosu (sablondaki gibi: kenarliksiz, 3 sutun; ilk sutun iki basamakli numaraya gore 720 twip) ----------------

def kaynak_tablosu(kaynaklar):
    rpr = '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
    def hucre(gen, jc, icerik):
        return (f'<w:tc><w:tcPr><w:tcW w:w="{gen}" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:spacing w:after="120" w:line="240" w:lineRule="auto"/>'
                f'<w:jc w:val="{jc}"/></w:pPr>{icerik}</w:p></w:tc>')
    xml = ['<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblInd w:w="108" w:type="dxa"/><w:tblBorders>'
           + ''.join(f'<w:{k} w:val="nil"/>' for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'))
           + '</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblLook w:val="01E0"/></w:tblPr>'
           '<w:tblGrid><w:gridCol w:w="720"/><w:gridCol w:w="239"/><w:gridCol w:w="7369"/></w:tblGrid>']
    for i, k in enumerate(kaynaklar, 1):
        xml.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>'
                   + hucre(720, 'right', f'<w:r>{rpr}<w:t>[{i}]</w:t></w:r>')
                   + hucre(239, 'left', '')
                   + hucre(7369, 'both', f'<w:r>{rpr}<w:t xml:space="preserve">{esc(k)}</w:t></w:r>') + '</w:tr>')
    xml.append('</w:tbl>')
    return ''.join(xml)


# ---------------- tablo ----------------

def sutun_genislikleri(satirlar, yazi):
    harf = 5.0 * yazi              # ortalama harf genisligi (twip); kalin basliklar icin pay birakir
    temiz = lambda h: re.sub(r'[*`]', '', h)
    n = len(satirlar[0])
    en_az = [max(max((len(k) for k in temiz(s[j]).split()), default=1) * harf + 220 for s in satirlar) for j in range(n)]
    ister = [max(len(temiz(s[j])) * harf + 220 for s in satirlar) for j in range(n)]
    if sum(ister) <= METIN_GENISLIGI:
        g = [x * METIN_GENISLIGI / sum(ister) for x in ister]
    elif sum(en_az) >= METIN_GENISLIGI:
        g = [x * METIN_GENISLIGI / sum(en_az) for x in en_az]
    else:
        kalan = METIN_GENISLIGI - sum(en_az)
        fazla = [i - a for i, a in zip(ister, en_az)]
        g = [a + kalan * f / sum(fazla) for a, f in zip(en_az, fazla)]
    g = [int(x) for x in g]
    g[g.index(max(g))] += METIN_GENISLIGI - sum(g)
    return g


def tablo(satirlar, kenarlik=True, yazi=20, baslik_satiri=True, stil=None, genislikler=None):
    n = max(len(s) for s in satirlar)
    satirlar = [s + [''] * (n - len(s)) for s in satirlar]
    if genislikler is None:
        # cok sutunlu tablolarda en uzun kelimeler sigmiyorsa (kelime bolunmesin diye) yaziyi kucult
        temiz = lambda h: re.sub(r'[*`]', '', h)
        while yazi > 16 and sum(max(max((len(k) for k in temiz(s[j]).split()), default=1) * 5.0 * yazi + 220 for s in satirlar)
                                for j in range(n)) > METIN_GENISLIGI:
            yazi -= 2
        genislikler = sutun_genislikleri(satirlar, yazi)
    kb = ('<w:tblBorders>' + ''.join(f'<w:{k} w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                                     for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV')) + '</w:tblBorders>') if kenarlik else \
         '<w:tblBorders>' + ''.join(f'<w:{k} w:val="nil"/>' for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV')) + '</w:tblBorders>'
    xml = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(genislikler)}" w:type="dxa"/><w:jc w:val="center"/>{kb}'
           '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar>'
           '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr><w:tblGrid>']
    xml += [f'<w:gridCol w:w="{g}"/>' for g in genislikler]
    xml.append('</w:tblGrid>')
    veri = satirlar[1:] if baslik_satiri else satirlar
    ortali = [baslik_satiri and kenarlik and all(len(re.sub(r'[*`]', '', s[j]).strip()) <= 12 for s in veri)
              for j in range(n)]
    for i, s in enumerate(satirlar):
        tr = '<w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if i == 0 and baslik_satiri else '') + '</w:trPr>'
        xml.append('<w:tr>' + tr)
        for j, h in enumerate(s):
            rpr = f'<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="{yazi}"/><w:szCs w:val="{yazi}"/>'
            if i == 0 and baslik_satiri:
                rpr += '<w:b/>'
            stil_xml = f'<w:pStyle w:val="{stil}"/>' if stil else ''
            # kisa tablolar sayfada bolunmesin; uzunlarda en azindan ilk iki satir birlikte kalsin
            kn = '<w:keepNext/>' if (i < len(satirlar) - 1 and len(satirlar) <= 16) or i < 2 else ''
            ppr = f'<w:pPr>{stil_xml}{kn}<w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/><w:jc w:val="{'center' if ortali[j] else 'left'}"/></w:pPr>'
            xml.append(f'<w:tc><w:tcPr><w:tcW w:w="{genislikler[j]}" w:type="dxa"/>'
                       + ('<w:shd w:val="clear" w:color="auto" w:fill="E7E6E6"/>' if i == 0 and baslik_satiri and kenarlik else '')
                       + f'<w:vAlign w:val="center"/></w:tcPr><w:p>{ppr}{satir_ici(h.strip(), rpr)}</w:p></w:tc>')
        xml.append('</w:tr>')
    xml.append('</w:tbl>')
    return ''.join(xml)


def tablo_satirlari(satirlar):
    sonuc = []
    for s in satirlar:
        h = s.strip().strip('|').split('|')
        if all(re.fullmatch(r'\s*:?-{2,}:?\s*', x) for x in h):
            continue
        sonuc.append([x.strip() for x in h])
    return sonuc


# ---------------- resim ----------------

class Resimler:
    def __init__(self):
        self.liste = []      # (rid, hedef_ad, kaynak_yol)
        self.sayac = 0

    def ekle(self, yol, en_fazla_yukseklik_cm=19.0):
        self.sayac += 1
        rid = f'rIdResim{self.sayac}'
        ad = f'kitapcik_{self.sayac}{os.path.splitext(yol)[1].lower()}'
        self.liste.append((rid, ad, yol))
        g, y = Image.open(yol).size
        gen_emu = METIN_GENISLIGI * EMU_TWIP
        yuk_emu = int(gen_emu * y / g)
        sinir = int(en_fazla_yukseklik_cm * 360000)
        if yuk_emu > sinir:
            gen_emu, yuk_emu = int(gen_emu * sinir / yuk_emu), sinir
        did = 1000 + self.sayac
        return ('<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="60" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing>'
                f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{gen_emu}" cy="{yuk_emu}"/>'
                f'<wp:docPr id="{did}" name="Resim {did}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
                '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
                f'<pic:nvPicPr><pic:cNvPr id="{did}" name="{ad}"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{gen_emu}" cy="{yuk_emu}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
                '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')


# ---------------- madde listeleri ----------------

class Listeler:
    MADDE_ID, SAYI_ID = 9001, 9002

    def __init__(self):
        self.numlar = []     # (numId, abstractId)
        self.sonraki = 900

    def yeni(self, sayili):
        self.sonraki += 1
        self.numlar.append((self.sonraki, self.SAYI_ID if sayili else self.MADDE_ID))
        return self.sonraki

    def abstract_xml(self):
        def lvl(i, fmt, metin, sol):
            return (f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{metin}"/><w:lvlJc w:val="left"/>'
                    f'<w:pPr><w:ind w:left="{sol}" w:hanging="360"/></w:pPr>'
                    + ('<w:rPr><w:rFonts w:ascii="Symbol" w:hAnsi="Symbol" w:hint="default"/></w:rPr>' if metin == '' else
                       '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:hint="default"/></w:rPr>') + '</w:lvl>')
        madde = (f'<w:abstractNum w:abstractNumId="{self.MADDE_ID}"><w:multiLevelType w:val="hybridMultilevel"/>'
                 + lvl(0, 'bullet', '', 720) + lvl(1, 'bullet', '–', 1080) + lvl(2, 'bullet', '–', 1440) + '</w:abstractNum>')
        sayi = (f'<w:abstractNum w:abstractNumId="{self.SAYI_ID}"><w:multiLevelType w:val="hybridMultilevel"/>'
                + lvl(0, 'decimal', '%1.', 720) + lvl(1, 'bullet', '–', 1080) + lvl(2, 'bullet', '–', 1440) + '</w:abstractNum>')
        return madde + sayi

    def num_xml(self):
        return ''.join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="{a}"/>'
                       f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>' for n, a in self.numlar)


def liste_paragrafi(metin, num_id, seviye):
    return (f'<w:p><w:pPr><w:pStyle w:val="AnaParagrafYaziStiliSau"/><w:numPr><w:ilvl w:val="{seviye}"/><w:numId w:val="{num_id}"/></w:numPr>'
            f'</w:pPr>{satir_ici(metin)}</w:p>')


# ---------------- markdown bolumu -> xml ----------------

def bolum_xml(md, bolum_no, resimler, listeler, harita):
    satirlar = atiflari_degistir(md, harita).splitlines()
    xml = []
    sekil_no = tablo_no = denklem_no = 0
    i = 0
    ilk_paragraf = False
    bekleyen_tablo_basligi = None
    while i < len(satirlar):
        s = satirlar[i]
        if not s.strip():
            i += 1
            continue
        if s.startswith('# '):
            baslik = re.sub(r'^#\s+BÖLÜM\s+\d+\.\s*', '', s).strip()
            xml.append(f'<w:p><w:pPr><w:pStyle w:val="Balk1"/><w:ind w:left="1418" w:hanging="1418"/></w:pPr>{satir_ici(baslik)}</w:p>')
            xml += [bos('BaslikBosluklari'), bos('BaslikBosluklari')]
            ilk_paragraf = True
            i += 1
            continue
        m = re.match(r'^(#{2,3})\s+(?:\d+(?:\.\d+)*\.\s+)?(.*)$', s)
        if m:
            stil = 'AltBaslkSau' if len(m.group(1)) == 2 else 'IkincilAltBaslikSau'
            if xml and not xml[-1].startswith('<w:p><w:pPr><w:pStyle w:val="BaslikBosluklari"/>'):
                pass
            xml.append(f'<w:p><w:pPr><w:pStyle w:val="{stil}"/></w:pPr>{satir_ici(m.group(2).strip())}</w:p>')
            xml.append(bos())
            i += 1
            continue
        m = re.match(r'^\{\{denklem:(\w+)\}\}$', s.strip())
        if m:
            denklem_no += 1
            xml.append(denklem(m.group(1), bolum_no, denklem_no))
            xml.append(bos())
            i += 1
            continue
        m = re.match(r'^!\[[^\]]*\]\(([^)]+)\)', s)
        if m:
            yol = os.path.normpath(os.path.join(KLASOR, m.group(1)))
            xml.append(resimler.ekle(yol))
            # hemen ardindaki "**Şekil x.y.** aciklama" satiri
            j = i + 1
            while j < len(satirlar) and not satirlar[j].strip():
                j += 1
            mm = re.match(r'^\*\*Şekil\s+\d+\.\d+\.\*\*\s*(.*)$', satirlar[j]) if j < len(satirlar) else None
            sekil_no += 1
            xml.append(baslik_yazisi('Şekil', bolum_no, sekil_no, mm.group(1) if mm else ''))
            xml.append(bos())
            i = j + 1 if mm else i + 1
            continue
        m = re.match(r'^\*\*Tablo\s+\d+\.\d+\.\*\*\s*(.*)$', s)
        if m:
            bekleyen_tablo_basligi = m.group(1)
            i += 1
            continue
        if s.lstrip().startswith('|'):
            blok = []
            while i < len(satirlar) and satirlar[i].lstrip().startswith('|'):
                blok.append(satirlar[i]); i += 1
            tablo_no += 1
            xml.append(baslik_yazisi('Tablo', bolum_no, tablo_no, bekleyen_tablo_basligi or ''))
            bekleyen_tablo_basligi = None
            xml.append(tablo(tablo_satirlari(blok)))
            xml.append(bos())
            continue
        lm = re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)$', s)
        if lm and not s.startswith('**'):
            # bir liste blogu
            sayili_mi = lm.group(2)[0].isdigit()
            num = listeler.yeni(sayili_mi)
            while i < len(satirlar):
                lm = re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)$', satirlar[i])
                if not lm:
                    break
                girinti = len(lm.group(1).replace('\t', '    '))
                seviye = 0 if girinti < 2 else (1 if girinti < 6 else 2)
                if seviye == 0 and (lm.group(2)[0].isdigit()) != sayili_mi:
                    break
                xml.append(liste_paragrafi(lm.group(3), num, seviye))
                i += 1
            xml.append(bos())
            continue
        # duz paragraf (ardisik satirlar birlesir)
        parca = [s.strip()]
        i += 1
        while i < len(satirlar) and satirlar[i].strip() and not re.match(r'^(#|\||!\[|\s*[-*]\s|\s*\d+\.\s|\*\*Tablo|\*\*Şekil)', satirlar[i]):
            parca.append(satirlar[i].strip()); i += 1
        metin = ' '.join(parca)
        stil = 'BolumIlkParagrafSau' if ilk_paragraf else 'AnaParagrafYaziStiliSau'
        ilk_paragraf = False
        xml.append(paragraf(metin, stil))
        xml.append(bos())
    return xml


# ---------------- on kisim ----------------

def on_kisim_oku():
    md = open(os.path.join(KLASOR, 'bolum0_on_kisim.md'), encoding='utf-8').read()
    parcalar = {}
    for blok in re.split(r'^## ', md, flags=re.M)[1:]:
        baslik, _, govde = blok.partition('\n')
        parcalar[baslik.strip()] = govde.strip()
    return parcalar


def paragraflar(govde):
    return [' '.join(p.split('\n')).strip() for p in re.split(r'\n\s*\n', govde) if p.strip()]


def ilk_sayfa_basligi(metin):
    return (f'<w:p><w:pPr><w:pStyle w:val="IlkSayfalarBasligiSau"/></w:pPr>'
            f'<w:r><w:rPr><w:b/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr><w:t>{esc(metin)}</w:t></w:r></w:p>')


def icindekiler_alani(kod):
    return (f'<w:p><w:pPr><w:pStyle w:val="AnaParagrafYaziStiliSau"/></w:pPr>'
            f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {esc(kod)} </w:instrText></w:r>'
            f'<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>(Word ile güncellenecek)</w:t></w:r>'
            f'<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')


# ---------------- sablon islemleri ----------------

def metin(e):
    return ''.join(e.itertext())


def talimat_kutularini_sil(e):
    """Sablondaki 'Burayi cikti almadan once siliniz' kutularini (metin kutusu iceren calismalar) siler."""
    for r in list(e.iter(w('r'))):
        if r.find('.//mc:AlternateContent', NS) is not None or r.find('.//w:drawing', NS) is not None or r.find('.//w:pict', NS) is not None:
            if r.getparent() is not None:
                r.getparent().remove(r)


def ilk_t_ye_yaz(p, yeni):
    ts = p.findall('.//w:t', NS)
    ts[0].text = yeni
    ts[0].set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    for t in ts[1:]:
        t.text = ''


KAPAK_BASLIK = ['BELİRSİZLİK TABANLI SÜRÜLEBİLİR ALAN',
                'TESPİTİ: ARAZİDE TEK KAMERANIN HAVA',
                'VE IŞIK KOŞULLARINA GÖRE ANALİZİ']


def kapak_doldur(cocuklar):
    for e in cocuklar:
        talimat_kutularini_sil(e)
        t = metin(e)
        if 'TASARIM BAŞLIĞI BURAYA' in t:
            runs = e.findall('w:r', NS)
            rpr = copy.deepcopy(runs[0].find('w:rPr', NS))
            for r in runs:
                e.remove(r)
            satirlar = KAPAK_BASLIK[:2]
            r = etree.SubElement(e, w('r')); r.append(rpr)
            for k, sat in enumerate(satirlar):
                if k:
                    etree.SubElement(r, w('br'))
                tt = etree.SubElement(r, w('t')); tt.text = sat
        elif 'GEREKİRSE ÜÇÜNCÜ SATIR' in t:
            ilk_t_ye_yaz(e, KAPAK_BASLIK[2])
        elif t.startswith('Öğrenci1 No'):
            ilk_t_ye_yaz(e, 'B231210089 - Mustafa ARKAN')
        elif t.startswith('Öğrenci2 No'):
            ilk_t_ye_yaz(e, 'B231210083 - Murat Haktan BALIM')
        elif t.startswith('Öğrenci3 No'):
            ilk_t_ye_yaz(e, '')
        elif 'Ad SOYAD' in t:
            for p in e.iter(w('p')):
                if 'Ad SOYAD' in metin(p):
                    ilk_t_ye_yaz(p, 'Doç. Dr. İsmail ÖZTEL')
        elif 'Güz Dönemi' in t:
            ilk_t_ye_yaz(e, '2026-2027 Güz Dönemi')
            for r in list(e.findall('w:r', NS)):
                if r.find('w:br', NS) is not None:
                    e.remove(r)


def tutanak_doldur(cocuklar):
    for e in cocuklar:
        talimat_kutularini_sil(e)
        m = metin(e).strip()
        if m.upper().startswith('DANIŞMAN') and 'MZA' not in m.upper() and e.tag == w('p'):
            r = copy.deepcopy(e.findall('w:r', NS)[-1])
            r.find('w:t', NS).text = ' Doç. Dr. İsmail ÖZTEL'
            r.find('w:t', NS).set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            e.append(r)
        if m.startswith('KONU') and e.tag == w('p'):
            r = copy.deepcopy(e.findall('w:r', NS)[-1])
            r.find('w:t', NS).text = ' Belirsizlik Tabanlı Sürülebilir Alan Tespiti: Arazide Tek Kameranın Hava ve Işık Koşullarına Göre Analizi'
            r.find('w:t', NS).set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            e.append(r)
        if m.startswith('ÖĞRENCİLER'):
            r = copy.deepcopy(e.findall('w:r', NS)[-1])
            r.find('w:t', NS).text = ' B231210089 / Mustafa ARKAN, B231210083 / Murat Haktan BALIM'
            r.find('w:t', NS).set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            e.append(r)


# ---------------- ana ----------------

def main():
    z = zipfile.ZipFile(SABLON)
    dosyalar = {n: z.read(n) for n in z.namelist()}
    belge = etree.fromstring(dosyalar['word/document.xml'])
    govde = belge.find('w:body', NS)
    cocuklar = list(govde)
    sectlar = [copy.deepcopy(s) for s in belge.iter(w('sectPr'))]

    # kapak: ilk sectPr'ye kadar
    kapak_son = next(i for i, e in enumerate(cocuklar) if e.find('.//w:sectPr', NS) is not None)
    kapak = cocuklar[:kapak_son + 1]
    kapak_doldur(kapak)
    # tutanak: sondan ikinci "BSM 401 BİLGİSAYAR MÜHENDİSLİĞİ TASARIMI" basligindan son sectPr'ye kadar
    bsm = [i for i, e in enumerate(cocuklar) if metin(e).strip() == 'BSM 401 BİLGİSAYAR MÜHENDİSLİĞİ TASARIMI']
    tutanak = cocuklar[bsm[-1]:-1]
    for e in tutanak:                   # once talimat kutulari (KONU satiri da bir kutu iceriyor)
        talimat_kutularini_sil(e)
    tutanak = [e for e in tutanak if 'Burayı çıktı almadan önce siliniz' not in metin(e) and 'Tutanağı:' not in metin(e)]
    tutanak_doldur(tutanak)

    for e in cocuklar:
        govde.remove(e)
    for e in kapak:
        govde.append(e)

    resimler, listeler = Resimler(), Listeler()
    on = on_kisim_oku()
    md_bolumler = [open(os.path.join(KLASOR, b), encoding='utf-8').read() for b in BOLUMLER]
    harita = atif_sirasi(md_bolumler)
    yeni = []

    # ---- on kisim (roma rakamli) ----
    yeni.append(ilk_sayfa_basligi('ÖNSÖZ'))
    yeni += [bos(), bos()]
    for p in paragraflar(on['ÖNSÖZ']):
        yeni += [paragraf(p), bos()]
    yeni.append(sayfa_sonu())
    yeni.append(ilk_sayfa_basligi('İÇİNDEKİLER'))
    yeni += [bos(), icindekiler_alani('TOC \\o "1-3" \\h \\z \\t "Ilk_Sayfalar_Basligi_Sau,9"'), sayfa_sonu()]
    yeni.append(ilk_sayfa_basligi('SİMGELER VE KISALTMALAR LİSTESİ'))
    yeni += [bos()]
    simge = tablo_satirlari([s for s in on['SİMGELER VE KISALTMALAR LİSTESİ'].splitlines() if s.startswith('|')])[1:]
    yeni.append(tablo([[a, ': ' + b] for a, b in simge], kenarlik=False, yazi=24, baslik_satiri=False,
                      stil='SimgelerYaziStili', genislikler=[1700, METIN_GENISLIGI - 1700]))
    yeni.append(sayfa_sonu())
    yeni.append(ilk_sayfa_basligi('ŞEKİLLER LİSTESİ'))
    yeni += [bos(), icindekiler_alani('TOC \\h \\z \\c "Şekil"'), sayfa_sonu()]
    yeni.append(ilk_sayfa_basligi('TABLOLAR LİSTESİ'))
    yeni += [bos(), icindekiler_alani('TOC \\h \\z \\c "Tablo"'), sayfa_sonu()]
    yeni.append(ilk_sayfa_basligi('ÖZET'))
    yeni += [bos('OzetYaziStiliSau')]
    oz = paragraflar(on['ÖZET'])
    ak = re.sub(r'^\*\*Anahtar kelimeler:\*\*\s*', '', oz[0])
    yeni.append('<w:p><w:pPr><w:pStyle w:val="AnahtarKelimelerYaziStili"/></w:pPr>'
                '<w:r><w:t xml:space="preserve">Anahtar kelimeler: </w:t></w:r>' + satir_ici(ak) + '</w:p>')
    yeni.append(bos('OzetYaziStiliSau'))
    for p in oz[1:]:
        yeni += [paragraf(p, 'OzetYaziStiliSau'), bos('OzetYaziStiliSau')]
    s1 = etree.tostring(sectlar[1]).decode()
    yeni.append(f'<w:p><w:pPr>{s1}</w:pPr></w:p>')

    # ---- bolumler (her biri ayri sayfa bolumu, ilki sayfa 1'den baslar) ----
    for k, md in enumerate(md_bolumler):
        yeni += bolum_xml(md, k + 1, resimler, listeler, harita)
        if k == len(md_bolumler) - 1:   # son bolum: kaynaklar ayni sayfa bolumunde, yeni sayfada
            yeni.append(sayfa_sonu())
            continue
        s = copy.deepcopy(sectlar[2] if k == 0 else sectlar[3])
        yeni.append(f'<w:p><w:pPr>{etree.tostring(s).decode()}</w:pPr></w:p>')

    # ---- kaynaklar ----
    yeni.append(ilk_sayfa_basligi('KAYNAKLAR'))
    yeni += [bos(), bos(), bos()]
    yeni.append(kaynak_tablosu([KAYNAK[eski] for eski, _ in sorted(harita.items(), key=lambda x: x[1])]))
    yeni.append(sayfa_sonu())

    # ---- ekler ----
    yeni.append(ilk_sayfa_basligi('EKLER'))
    yeni += [bos(), paragraf('**EK A: Sürüş kayıtları ve koşul etiketleri**', ppr_ek='<w:keepNext/>'), bos()]
    yeni.append(paragraf('Aşağıdaki tabloda zaman damgalarından çıkardığımız 29 sürüş kaydı ve her kayda verilen hava ve ışık etiketi verilmiştir (Bölüm 3.1.4 ve 3.2). Eğitim bölümündeki etiketler veri seti makalesindeki sayılara uyan çözümlerden biridir, kesin değildir. Aynı bilgiler kod deposunda `veri/kosul_etiketleri.csv` dosyasında bulunmaktadır.'))
    yeni.append(bos())
    ad = {'training': 'Eğitim', 'validation': 'Doğrulama', 'testing': 'Test', 'gunesli': 'Güneşli', 'yagmurlu': 'Yağmurlu',
          'sisli': 'Sisli', 'karli': 'Karlı', 'parlak': 'Parlak ışık', 'gunisigi': 'Gün ışığı',
          'alacakaranlik': 'Alacakaranlık', 'karanlik': 'Karanlık'}
    with open(os.path.join(ANA, 'veri', 'kosul_etiketleri.csv'), encoding='utf-8-sig') as f:
        satir = [[r['kayit'], ad[r['bolum']], r['kare'], ad[r['hava']], ad[r['isik']]] for r in csv.DictReader(f, delimiter=';')]
    yeni.append('<w:p><w:pPr><w:pStyle w:val="ResimYazs"/><w:keepNext/><w:jc w:val="center"/></w:pPr>'
                '<w:r><w:t xml:space="preserve">Tablo A.1. </w:t></w:r>' + satir_ici('Sürüş kayıtları ve koşul etiketleri') + '</w:p>')
    yeni.append(tablo([['Kayıt', 'Bölüm', 'Kare', 'Hava', 'Işık']] + satir, genislikler=[1300, 1700, 1100, 1900, METIN_GENISLIGI - 6000]))
    yeni += [bos(), paragraf('**EK B: Kod deposu**', ppr_ek='<w:keepNext/>'), paragraf('', ppr_ek='<w:keepNext/>'),
             paragraf('Çalışmanın bütün kodu, Colab not defterleri, koşul etiketleri, sonuç tabloları ve bu kitapçığın taslakları herkese açık olarak şu adrestedir:'),
             paragraf('https://github.com/mustafaarkann/BSM401_Tasarim_ORFD', ppr_ek='<w:jc w:val="left"/>'),
             sayfa_sonu()]

    # ---- ozgecmis ----
    yeni.append(ilk_sayfa_basligi('ÖZGEÇMİŞ'))
    yeni += [bos()]
    for p in paragraflar(on['ÖZGEÇMİŞ']):
        yeni += [paragraf(p, 'OzgecmisYaziStiliSau'), bos('OzgecmisYaziStiliSau')]
    yeni.append(sayfa_sonu())

    kok = ('<kok xmlns:w="%s" xmlns:r="%s" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
           'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" xmlns:m="%s">' % (W, R, M))
    parca = etree.fromstring(kok + ''.join(yeni) + '</kok>')
    for e in list(parca):
        govde.append(e)
    for e in tutanak:
        govde.append(e)
    govde.append(copy.deepcopy(sectlar[3]))

    # ---- toc 9 stili (on ve son sayfa basliklari icin, noktali sag sekme) ----
    st = dosyalar['word/styles.xml'].decode('utf-8')
    if 'w:styleId="T9"' not in st:
        st = st.replace('</w:styles>',
            '<w:style w:type="paragraph" w:styleId="T9"><w:name w:val="toc 9"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
            '<w:uiPriority w:val="39"/><w:unhideWhenUsed/><w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="8222"/></w:tabs>'
            '<w:spacing w:after="0" w:line="360" w:lineRule="auto"/><w:ind w:left="0"/><w:jc w:val="both"/></w:pPr>'
            '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="24"/></w:rPr></w:style></w:styles>')
        dosyalar['word/styles.xml'] = st.encode('utf-8')

    # ---- numaralandirma ----
    num = etree.fromstring(dosyalar['word/numbering.xml'])
    ilk_num = num.find('w:num', NS)
    for e in etree.fromstring(f'<k xmlns:w="{W}">{listeler.abstract_xml()}</k>'):
        ilk_num.addprevious(e)
    for e in etree.fromstring(f'<k xmlns:w="{W}">{listeler.num_xml()}</k>'):
        num.append(e)
    dosyalar['word/numbering.xml'] = etree.tostring(num, xml_declaration=True, encoding='UTF-8', standalone=True)

    # ---- resimler ve iliskiler ----
    rels = etree.fromstring(dosyalar['word/_rels/document.xml.rels'])
    PR = 'http://schemas.openxmlformats.org/package/2006/relationships'
    for rid, ad_, yol in resimler.liste:
        etree.SubElement(rels, '{%s}Relationship' % PR, Id=rid,
                         Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image', Target=f'media/{ad_}')
        dosyalar[f'word/media/{ad_}'] = open(yol, 'rb').read()
    dosyalar['word/_rels/document.xml.rels'] = etree.tostring(rels, xml_declaration=True, encoding='UTF-8', standalone=True)
    ct = dosyalar['[Content_Types].xml'].decode('utf-8')
    if 'Extension="png"' not in ct:
        ct = ct.replace('<Default ', '<Default Extension="png" ContentType="image/png"/><Default ', 1)
    dosyalar['[Content_Types].xml'] = ct.encode('utf-8')

    # belge basligi (dosya ozellikleri)
    if 'docProps/core.xml' in dosyalar:
        core = dosyalar['docProps/core.xml'].decode('utf-8')
        core = re.sub(r'<dc:title>.*?</dc:title>', '<dc:title>BSM401 Tasarım Kitapçığı</dc:title>', core)
        core = re.sub(r'<dc:creator>.*?</dc:creator>', '<dc:creator>Mustafa Arkan, Murat Haktan Balım</dc:creator>', core)
        dosyalar['docProps/core.xml'] = core.encode('utf-8')

    dosyalar['word/document.xml'] = etree.tostring(belge, xml_declaration=True, encoding='UTF-8', standalone=True)
    with zipfile.ZipFile(CIKTI, 'w', zipfile.ZIP_DEFLATED) as zc:
        for n, v in dosyalar.items():
            zc.writestr(n, v)
    print('yazildi:', CIKTI, '| resim', len(resimler.liste), '| kaynak', len(harita))
    print('atif haritasi (eski->yeni):', harita)


if __name__ == '__main__':
    main()
