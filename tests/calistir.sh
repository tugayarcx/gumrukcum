#!/bin/sh
# Gümrükçüm kontrol kapıları. Hepsi geçmeden yayın yapılmaz.
#   sh tests/calistir.sh [veritabanı klasörü]      (varsayılan: /mnt/project-files/gumruk/veritabani)
# Veritabanı klasörü yoksa (ör. yalnız bu depo varsa) çapraz hesap ve arama ölçümü atlanır ve bu açıkça yazılır.
cd "$(dirname "$0")/.." || exit 1
VT="${1:-/mnt/project-files/gumruk/veritabani}"
kalan=0; atlanan=""
kapi() { echo; echo "== $1"; shift; "$@" || { kalan=$((kalan+1)); echo "   KALDI: $1"; }; }
echo "== K1 Veri: fark raporu (yayındaki pakete göre)"; python3 tests/fark.py; f=$?
[ $f -eq 2 ] && kalan=$((kalan+1)); [ $f -ne 0 ] && [ $f -ne 2 ] && atlanan="$atlanan fark-raporu"
kapi "K2 Hesap: altın fişler, öz denetim, veri yaşı, paket tutarlılığı" node tests/altin.js
if [ -d "$VT/veri" ]; then
  kapi "K2 Hesap: çapraz hesap (bütün kodlar × bütün ülkeler, veritabanına karşı)" python3 tests/capraz.py "$VT/veri"
  kapi "K3 Arama: günlük ürün adı → doğru kod" python3 "$VT/araclar/arama_olc.py" "$PWD" --kayitsiz
else atlanan="$atlanan çapraz-hesap arama-ölçümü"; fi
kapi "K4 Arayüz: tarayıcıda telefon ve masaüstü senaryoları" node tests/arayuz.js
kapi "K4 Arayüz: Claude içindeki sürüm aynı kaynaktan üretiliyor" python3 tools/claude-surumu.py "${TMPDIR:-/tmp}/gumrukcum-claude"
echo; [ -n "$atlanan" ] && echo "ATLANAN:$atlanan (veritabanı ya da git geçmişi yok)"
if [ $kalan -eq 0 ] && [ -z "$atlanan" ]; then echo "SONUÇ: bütün kapılar geçti. Yayından sonra: node tests/canli.js"; exit 0; fi
if [ $kalan -eq 0 ]; then echo "SONUÇ: çalışan kapılar geçti, ama atlanan var. Yayın için hepsi çalışmalı."; exit 3; fi
echo "SONUÇ: $kalan kapı kaldı. Yayınlama."; exit 1
