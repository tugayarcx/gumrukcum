"""K1 fark raporu: yeni veri paketini (data.json) yayındaki paketle karşılaştırır.

Kullanım:  python3 tests/fark.py [eski data.json]     (verilmezse git'teki origin/main sürümü)
Kaç kod eklendi/çıktı, kaç kodda genel GV ya da İGV değişti, kaç şart/ÖTV/ek pay satırı değişti.
Kodların %2'sinden fazlasında oran değiştiyse çıkış kodu 2: beklenen bir yıl sonu güncellemesi değilse yayınlama, önce bak.
"""
import json, subprocess, sys, pathlib
KOK = pathlib.Path(__file__).resolve().parent.parent
yeni = json.load(open(KOK / "data.json", encoding="utf-8"))
if len(sys.argv) > 1: eski = json.load(open(sys.argv[1], encoding="utf-8"))
else: eski = json.loads(subprocess.run(["git", "-C", str(KOK), "show", "origin/main:data.json"], check=True, capture_output=True).stdout)
E0, Y0 = {r["c"]: r for r in eski["rows"]}, {r["c"]: r for r in yeni["rows"]}
eklenen, cikan = sorted(set(Y0) - set(E0)), sorted(set(E0) - set(Y0))
oran = [c for c in Y0 if c in E0 and (Y0[c].get("g"), Y0[c].get("i")) != (E0[c].get("g"), E0[c].get("i"))]
tercih = [c for c in Y0 if c in E0 and Y0[c].get("p") != E0[c].get("p")]
def kume(d, k):
    z = d["rules"].get("z", [])
    satir = lambda x: (x[:3] + [z[x[3]]] + x[4:]) if k == "s" else x   # şart metni dizinle tutulur: metne çevir ki sıra değişince fark çıkmasın
    return {json.dumps(satir(x), ensure_ascii=False, sort_keys=True) for x in d["rules"].get(k, [])}
print(f"Eski paket: {eski.get('meta', {}).get('surum', 'kimliksiz')}   Yeni paket: {yeni.get('meta', {}).get('surum', 'kimliksiz')}")
print(f"Kod: {len(E0)} → {len(Y0)}  (eklenen {len(eklenen)}, çıkan {len(cikan)})")
print(f"Genel GV/İGV oranı değişen kod: {len(oran)}" + (f"  ör. " + ", ".join(f"{c} GV {E0[c].get('g')}→{Y0[c].get('g')} İGV {E0[c].get('i')}→{Y0[c].get('i')}" for c in oran[:5]) if oran else ""))
print(f"Tercihli sütun oranı değişen kod: {len(tercih)}" + (f"  ör. {', '.join(tercih[:5])}" if tercih else ""))
for k, ad in (("s", "Özel şart"), ("o", "ÖTV"), ("k", "KDV"), ("p", "Ek pay"), ("a", "Arama sözlüğü")):
    a, b = kume(eski, k), kume(yeni, k)
    print(f"{ad} satırı: {len(a)} → {len(b)}  (eklenen {len(b - a)}, çıkan {len(a - b)})")
buyuk = len(oran) + len(eklenen) + len(cikan) > 0.02 * max(1, len(E0))
if buyuk: print("DİKKAT: kodların %2'sinden fazlası değişti. Yıl sonu güncellemesi değilse yayınlamadan önce incele.")
sys.exit(2 if buyuk else 0)
