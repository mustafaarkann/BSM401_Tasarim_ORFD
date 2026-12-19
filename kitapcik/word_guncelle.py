# docx_olustur.py'nin urettigi belgeyi Word ile acar: butun alanlari (sekil/tablo numaralari),
# icindekiler, sekiller ve tablolar listesini gunceller, kaydeder ve PDF olarak disa aktarir.
# Kullanim: python word_guncelle.py
import os, sys
import win32com.client as win32

KLASOR = os.path.dirname(os.path.abspath(__file__))
DOCX = os.path.join(KLASOR, 'BSM401_Tasarim_Kitapcigi.docx')
PDF = os.path.join(KLASOR, 'BSM401_Tasarim_Kitapcigi.pdf')

word = win32.DispatchEx('Word.Application')
word.Visible = False
word.DisplayAlerts = 0
try:
    doc = word.Documents.Open(DOCX, ReadOnly=False, AddToRecentFiles=False)
    for _ in range(2):                       # sayfa numaralari degisebildigi icin iki tur
        doc.Fields.Update()
        for i in range(1, doc.TablesOfContents.Count + 1):
            doc.TablesOfContents(i).Update()
        for i in range(1, doc.TablesOfFigures.Count + 1):
            doc.TablesOfFigures(i).Update()
        doc.Repaginate()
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
