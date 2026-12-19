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

ONERI_KAYNAK = {
    1: 'Orman Genel Müdürlüğü, "2025 Yılı Kurumsal Mali Durum ve Beklentiler Raporu," Ankara, Türkiye, 2025. [Çevrim içi]. Erişim adresi: https://www.ogm.gov.tr/tr/e-kutuphanesitesi/KurumsalMaliDurumveBeklentilerRaporu/Kurumsal%20Mali%20Durum%20ve%20Beklentiler%20Raporu%202025.pdf (erişim tarihi: 17 Kasım 2026).',
    2: 'F. Islam, M. M. Nabi, and J. E. Ball, "Off-Road Detection Analysis for Autonomous Ground Vehicles: A Review," Sensors, vol. 22, no. 21, Art. no. 8463, 2022, doi: 10.3390/s22218463.',
    3: 'C. Zhong, B. Li, and T. Wu, "Off-Road Drivable Area Detection: A Learning-Based Approach Exploiting LiDAR Reflection Texture Information," Remote Sensing, vol. 15, no. 1, Art. no. 27, 2023, doi: 10.3390/rs15010027.',
    4: 'C. Min et al., "ORFD: A Dataset and Benchmark for Off-Road Freespace Detection," in 2022 International Conference on Robotics and Automation (ICRA), 2022, pp. 2532-2538, doi: 10.1109/ICRA46639.2022.9812139.',
    5: 'M. Wigness, S. Eum, J. G. Rogers, D. Han, and H. Kwon, "A RUGD Dataset for Autonomous Navigation and Visual Perception in Unstructured Outdoor Environments," in 2019 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS), 2019, pp. 5000-5007, doi: 10.1109/IROS40897.2019.8968283.',
    6: 'P. Jiang, P. Osteen, M. Wigness, and S. Saripalli, "RELLIS-3D Dataset: Data, Benchmarks and Analysis," in 2021 IEEE International Conference on Robotics and Automation (ICRA), 2021, pp. 1110-1116, doi: 10.1109/ICRA48506.2021.9561251.',
    7: 'P. Mortimer, R. Hagmanns, M. Granero, T. Luettel, J. Petereit, and H.-J. Wuensche, "The GOOSE Dataset for Perception in Unstructured Environments," in 2024 IEEE International Conference on Robotics and Automation (ICRA), 2024, pp. 14838-14844, doi: 10.1109/ICRA57147.2024.10611298.',
    8: 'T. Sun et al., "ROD: RGB-Only Fast and Efficient Off-Road Freespace Detection," in 2025 IEEE International Conference on Robotics and Automation (ICRA), 2025, pp. 9787-9793, doi: 10.1109/ICRA55743.2025.11127491.',
    9: 'J.-H. Hwang, J. Bae, D.-W. Kim, Y. Lee, and S.-W. Seo, "From General Vision to Reliable Traversability Estimation: Adapting Vision Foundation Models for Unstructured Outdoor Environments," arXiv:2605.29565, 2026, doi: 10.48550/arXiv.2605.29565.',
    10: 'C. Sakaridis, D. Dai, and L. Van Gool, "ACDC: The Adverse Conditions Dataset with Correspondences for Semantic Driving Scene Understanding," in 2021 IEEE/CVF International Conference on Computer Vision (ICCV), 2021, pp. 10745-10755, doi: 10.1109/ICCV48922.2021.01059.',
    11: 'J. Xu, Z. Xiong, and S. P. Bhattacharyya, "PIDNet: A Real-Time Semantic Segmentation Network Inspired by PID Controllers," in 2023 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), 2023, pp. 19529-19539, doi: 10.1109/CVPR52729.2023.01871.',
    12: 'S. Sharma et al., "CaT: CAVS Traversability Dataset for Off-Road Autonomous Driving," IEEE Access, vol. 10, pp. 24759-24768, 2022, doi: 10.1109/ACCESS.2022.3154419.',
    14: 'L.-C. Chen, Y. Zhu, G. Papandreou, F. Schroff, and H. Adam, "Encoder-Decoder with Atrous Separable Convolution for Semantic Image Segmentation," in Computer Vision - ECCV 2018, ser. Lecture Notes in Computer Science, vol. 11211, 2018, pp. 833-851, doi: 10.1007/978-3-030-01234-2_49.',
    15: 'B. Lakshminarayanan, A. Pritzel, and C. Blundell, "Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles," in Advances in Neural Information Processing Systems (NIPS 2017), vol. 30, 2017, pp. 6402-6413. [Çevrim içi]. Erişim adresi: https://proceedings.neurips.cc/paper_files/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html (erişim tarihi: 20 Kasım 2026).',
    16: 'Y. Geifman and R. El-Yaniv, "Selective Classification for Deep Neural Networks," in Advances in Neural Information Processing Systems (NIPS 2017), vol. 30, 2017, pp. 4878-4887. [Çevrim içi]. Erişim adresi: https://proceedings.neurips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html (erişim tarihi: 20 Kasım 2026).',
    17: 'M. Oquab et al., "DINOv2: Learning Robust Visual Features without Supervision," Transactions on Machine Learning Research, 2024. [Çevrim içi]. Erişim adresi: https://openreview.net/forum?id=a68SUt6zFt (erişim tarihi: 17 Kasım 2026).',
    18: 'D. Hendrycks et al., "Scaling Out-of-Distribution Detection for Real-World Settings," in Proceedings of the 39th International Conference on Machine Learning (ICML), ser. Proceedings of Machine Learning Research, vol. 162, 2022, pp. 8759-8773. [Çevrim içi]. Erişim adresi: https://proceedings.mlr.press/v162/hendrycks22a.html (erişim tarihi: 20 Kasım 2026).',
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
    def aralik(m):
        a = harita[int(m.group(1))]; b = harita[int(m.group(2))]
        return f'[{a}]-[{b}]'
    t = re.sub(r'\[(\d+)\]-\[(\d+)\]', aralik, t)
    return re.sub(r'\[(\d+)\]', lambda m: f'[{harita[int(m.group(1))]}]', t)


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
            f'<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">{tur} </w:t></w:r>'
            + alan('STYLEREF 1 \\s', str(bolum_no)).replace('<w:r>', '<w:r><w:rPr><w:b/></w:rPr>')
            + '<w:r><w:rPr><w:b/></w:rPr><w:t>.</w:t></w:r>'
            + alan(f'SEQ {tur} \\* ARABIC \\s 1', str(sira)).replace('<w:r>', '<w:r><w:rPr><w:b/></w:rPr>')
            + '<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">. </w:t></w:r>'
            + satir_ici(metin) + '</w:p>')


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
        genislikler = sutun_genislikleri(satirlar, yazi)
    kb = ('<w:tblBorders>' + ''.join(f'<w:{k} w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                                     for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV')) + '</w:tblBorders>') if kenarlik else \
         '<w:tblBorders>' + ''.join(f'<w:{k} w:val="nil"/>' for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV')) + '</w:tblBorders>'
    xml = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(genislikler)}" w:type="dxa"/><w:jc w:val="center"/>{kb}'
           '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar>'
           '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr><w:tblGrid>']
    xml += [f'<w:gridCol w:w="{g}"/>' for g in genislikler]
    xml.append('</w:tblGrid>')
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
            ppr = f'<w:pPr>{stil_xml}{kn}<w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>'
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
    sekil_no = tablo_no = 0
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
            xml.append(f'<w:p><w:pPr><w:pStyle w:val="Balk1"/></w:pPr>{satir_ici(baslik)}</w:p>')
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
                '<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Anahtar kelimeler: </w:t></w:r>' + satir_ici(ak) + '</w:p>')
    yeni.append(bos('OzetYaziStiliSau'))
    for p in oz[1:]:
        yeni += [paragraf(p, 'OzetYaziStiliSau'), bos('OzetYaziStiliSau')]
    s1 = etree.tostring(sectlar[1]).decode()
    yeni.append(f'<w:p><w:pPr>{s1}</w:pPr></w:p>')

    # ---- bolumler (her biri ayri sayfa bolumu, ilki sayfa 1'den baslar) ----
    for k, md in enumerate(md_bolumler):
        yeni += bolum_xml(md, k + 1, resimler, listeler, harita)
        s = copy.deepcopy(sectlar[2] if k == 0 else sectlar[3])
        yeni.append(f'<w:p><w:pPr>{etree.tostring(s).decode()}</w:pPr></w:p>')

    # ---- kaynaklar ----
    yeni.append(ilk_sayfa_basligi('KAYNAKLAR'))
    yeni += [bos()]
    for eski, yeni_no in sorted(harita.items(), key=lambda x: x[1]):
        yeni.append('<w:p><w:pPr><w:pStyle w:val="AnaParagrafYaziStiliSau"/><w:tabs><w:tab w:val="left" w:pos="567"/></w:tabs>'
                    '<w:spacing w:after="120" w:line="240" w:lineRule="auto"/><w:ind w:left="567" w:hanging="567"/><w:jc w:val="left"/></w:pPr>'
                    f'<w:r><w:t xml:space="preserve">[{yeni_no}]</w:t></w:r><w:r><w:tab/></w:r>'
                    f'<w:r><w:t xml:space="preserve">{esc(KAYNAK[eski])}</w:t></w:r></w:p>')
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
                '<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Tablo A.1. </w:t></w:r>' + satir_ici('Sürüş kayıtları ve koşul etiketleri') + '</w:p>')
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
           'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">' % (W, R))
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
