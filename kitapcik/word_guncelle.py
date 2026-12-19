# docx_olustur.py'nin urettigi belgeyi Word ile acar: butun alanlari (sekil/tablo numaralari),
# icindekiler, sekiller ve tablolar listesini gunceller, kaydeder ve PDF olarak disa aktarir.
# Kullanim: python word_guncelle.py
import os, sys, re
import win32com.client as win32

KLASOR = os.path.dirname(os.path.abspath(__file__))
DOCX = os.path.join(KLASOR, 'BSM401_Tasarim_Kitapcigi.docx')
PDF = os.path.join(KLASOR, 'BSM401_Tasarim_Kitapcigi.pdf')

word = win32.DispatchEx('Word.Application')
word.Visible = False
word.DisplayAlerts = 0
SAYFA = 3            # wdActiveEndPageNumber (belgenin basindan fiziksel sayfa)


def guncelle(doc, tur=2):
    for _ in range(tur):                     # sayfa numaralari degisebildigi icin iki tur
        doc.Fields.Update()
        for i in range(1, doc.TablesOfContents.Count + 1):
            doc.TablesOfContents(i).Update()
        for i in range(1, doc.TablesOfFigures.Count + 1):
            doc.TablesOfFigures(i).Update()
        doc.Repaginate()


YAZI = re.compile(r'^(Şekil|Tablo) [0-9A-Z]+\.[0-9]+\. ')     # "Tablo 4.3. ..." (metindeki "Tablo 3.2'de" degil)


def yazi_mi(p):
    return bool(YAZI.match(p.Range.Text)) and p.Style.NameLocal.lower() in ('resim yazısı', 'caption')


def yazilari_bicimle(doc):
    """Tek satiri gecen sekil/tablo yazilari: iki yana yasli, ikinci satir aciklamanin hizasindan (asili girinti)."""
    n = 0
    for p in doc.Paragraphs:
        if not yazi_mi(p) or p.Range.ComputeStatistics(1) < 2:      # 1 = wdStatisticLines
            continue
        bul = p.Range.Duplicate
        bul.Find.ClearFormatting()
        if not bul.Find.Execute('. '):                  # etiketin sonu: "Tablo 4.3. "
            continue
        p.Format.Alignment = 3                          # iki yana yasli
        p.Format.LeftIndent = 0
        p.Format.FirstLineIndent = 0
        x = doc.Range(bul.End, bul.End).Information(7)  # aciklamanin ilk harfinin yatay konumu (pt)
        p.Format.LeftIndent = x
        p.Format.FirstLineIndent = -x
        n += 1
    print('iki satirli yazi:', n)


def onceki_paragraf(doc, tablo):
    return doc.Range(tablo.Range.Start - 1, tablo.Range.Start - 1).Paragraphs(1)


def devami_ekle(doc):
    """Sayfa sonunda bolunen tablolari ikiye ayirir; ikinci parcanin ustune 'Tablo x.y. ... (Devamı)' yazar."""
    eklenen = 0
    while True:
        doc.Repaginate()
        bulundu = False
        for tablo in doc.Tables:
            yazi = onceki_paragraf(doc, tablo)
            if not yazi_mi(yazi) or not yazi.Range.Text.startswith('Tablo '):
                continue
            ilk = tablo.Rows(1).Range.Information(SAYFA)
            k = next((i for i in range(2, tablo.Rows.Count + 1) if tablo.Rows(i).Range.Information(SAYFA) != ilk), None)
            if k is None:
                continue
            if k <= 2:                       # ilk sayfada yalnizca baslik satiri kaliyor: tabloyu bütün olarak tasi
                yazi.Format.PageBreakBefore = True
                bulundu = True
                break
            ad = ''.join(c for c in yazi.Range.Text if c >= ' ').strip()
            ad = ad.replace(' (Devamı)', '')
            yeni = tablo.Split(k)
            ara = onceki_paragraf(doc, yeni)
            ara.Style = yazi.Style
            ara.Range.InsertBefore(ad + ' (Devamı)')
            ara.Format = yazi.Format
            ara.Format.PageBreakBefore = True
            ara.Format.KeepWithNext = True
            # baslik satirini yeni parcaya kopyala
            yeni.Rows.Add(yeni.Rows(1))
            for j in range(1, tablo.Rows(1).Cells.Count + 1):
                kaynak = tablo.Cell(1, j).Range
                kaynak.MoveEnd(1, -1)
                hedef = yeni.Cell(1, j).Range
                hedef.MoveEnd(1, -1)
                hedef.FormattedText = kaynak.FormattedText
                yeni.Cell(1, j).Shading.BackgroundPatternColor = tablo.Cell(1, j).Shading.BackgroundPatternColor
                yeni.Cell(1, j).Range.ParagraphFormat.Alignment = tablo.Cell(1, j).Range.ParagraphFormat.Alignment
            yeni.Rows(1).HeadingFormat = True
            eklenen += 1
            print('Devamı:', ad[:60])
            bulundu = True
            break
        if not bulundu:
            break
    return eklenen


try:
    doc = word.Documents.Open(DOCX, ReadOnly=False, AddToRecentFiles=False)
    guncelle(doc)
    yazilari_bicimle(doc)
    if devami_ekle(doc):
        guncelle(doc)
    # icindekiler: yazi tipi Times New Roman; numarasiz satirlarda (ONSOZ, KAYNAKLAR ...) yalnizca noktali sag sekme
    for i in range(1, doc.TablesOfContents.Count + 1):
        aralik = doc.TablesOfContents(i).Range
        aralik.Font.Name = 'Times New Roman'
        for p in aralik.Paragraphs:
            metin = p.Range.Text.strip()
            if p.OutlineLevel and not metin.startswith('BÖLÜM') and not metin[:1].isdigit():
                p.TabStops.ClearAll()
                p.TabStops.Add(411.1, 2, 1)       # 8222 twip, sag hizali, noktali
    for i in range(1, doc.TablesOfFigures.Count + 1):
        doc.TablesOfFigures(i).Range.Font.Name = 'Times New Roman'
    print('sayfa sayisi:', doc.ComputeStatistics(2, True))
    doc.Save()
    doc.ExportAsFixedFormat(PDF, 17)          # 17 = wdExportFormatPDF
    doc.Close(False)
    print('PDF:', PDF)
finally:
    word.Quit()
