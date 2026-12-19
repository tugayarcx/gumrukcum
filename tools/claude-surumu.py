#!/usr/bin/env python3
"""Depodaki app'ten Claude içinde açılan sürümü üretir (tek kaynaktan ikinci hedef).

    python3 tools/claude-surumu.py [çıktı klasörü]      (varsayılan: cikti/claude)

Telefon sürümünden farkı yalnız şudur: ana ekrana ekleme satırları ve çevrimdışı
önbellek kaydı çıkar (orada çalışmaz), sayfa tanıtım satırı eklenir. Hesap, veri ve
arayüz aynıdır. Beklenen satırlardan biri bulunamazsa hiçbir şey yazmaz.
"""
import os, re, shutil, sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIKTI = sys.argv[1] if len(sys.argv) > 1 else os.path.join(KOK, 'cikti', 'claude')

GORUNUM = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
CIKAR = [
    r'<meta name="theme-color"[^>]*>\n',
    r'<meta name="description"[^>]*>\n',
    r'<link rel="manifest"[^>]*>\n',
    r'<link rel="icon"[^>]*>\n',
    r'<link rel="apple-touch-icon"[^>]*>\n',
    r'<meta name="apple-mobile-web-app-capable"[^>]*>\n',
    r'<meta name="mobile-web-app-capable"[^>]*>\n',
    r'<meta name="apple-mobile-web-app-status-bar-style"[^>]*>\n',
    r'<meta name="apple-mobile-web-app-title"[^>]*>\n',
    r"if\('serviceWorker' in navigator\)[^\n]*\n",
]
TANITIM = ('<meta name="claude:search" content="Gümrükçüm, ithalat maliyetini tek soruyla söyleyen uygulama. '
           'Ürün adını ya da GTİP kodunu yazarsın, fabrika fiyatının kaç katına geleceğini tek sayı ve kısa bir fiş olarak görürsün. '
           'Vergiler, şartlar, riskler, navlun ve kaynaklar dokununca açılan katmanlarda durur. '
           'Lacivert açılış ekranı, altta üç öğeli yüzen menü. Gümrük vergisi hesaplayıcı, varış maliyeti hesaplama.">\n')


def uret():
    s = open(os.path.join(KOK, 'index.html'), encoding='utf-8').read()
    eksik = []
    if s.count(GORUNUM) != 1:
        eksik.append('viewport satırı')
    s = s.replace(GORUNUM, '<meta name="viewport" content="width=device-width, initial-scale=1">')
    for d in CIKAR:
        s, n = re.subn(d, '', s)
        if n != 1:
            eksik.append(d)
    s, n = re.subn(r'(<title>[^<]*</title>\n)', lambda m: m.group(1) + TANITIM, s, count=1)
    if n != 1:
        eksik.append('<title> satırı')
    for iz in ('serviceWorker', 'manifest.webmanifest', 'icons/'):
        if iz in s:
            eksik.append('kalan iz: ' + iz)
    if eksik:
        sys.exit('ÜRETİLMEDİ, index.html beklenen yapıda değil: ' + '; '.join(eksik))
    os.makedirs(CIKTI, exist_ok=True)
    open(os.path.join(CIKTI, 'index.html'), 'w', encoding='utf-8').write(s)
    for f in ('cekirdek.js', 'ulkeler.js', 'data.json'):
        shutil.copyfile(os.path.join(KOK, f), os.path.join(CIKTI, f))
    print('Claude sürümü hazır:', CIKTI, '(index.html, cekirdek.js, ulkeler.js, data.json)')


if __name__ == '__main__':
    uret()
