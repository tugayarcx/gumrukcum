"""K2 çapraz hesap: çekirdeğin (cekirdek.js + data.json) her kod × her ülke için ürettiği fişi,
veritabanı CSV'lerinden BAĞIMSIZ yazılmış bu başvuru hesabıyla karşılaştırır.

data.json'a hiç bakmaz (yalnız üretim tarihini okur): böylece hem gen.py'nin paketi doğru kurduğu,
hem de çekirdeğin doğru hesapladığı tek seferde sınanır.

Kullanım:  python3 tests/capraz.py [veri klasörü]
Çıkış kodu 0 = uyuşmazlık yok.
"""
import csv, json, re, subprocess, sys, tempfile, pathlib, collections

KOK = pathlib.Path(__file__).resolve().parent.parent
VERI = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/mnt/project-files/gumruk/veritabani/veri")
oku = lambda f: list(csv.DictReader(open(VERI / f, encoding="utf-8")))
duz = lambda s: s.replace(".", "").replace(" ", "")

# ---------- çekirdeğin dökümü ----------
dok = pathlib.Path(tempfile.mkdtemp()) / "dok.jsonl"
subprocess.run(["node", str(KOK / "tests" / "dok.js"), str(dok)], check=True)
satirlar = (json.loads(l) for l in open(dok, encoding="utf-8"))
bas = next(satirlar)
TARIH, ULKELER, GIRDI = bas["meta"]["uretim"], bas["ulkeler"], bas["girdi"]

def gecerli(x):
    """Süresi dolan önlem ve paylar pakete girmez; 'eskimis' hiçbir yerde kullanılmaz."""
    return x["dogrulama_durumu"] != "eskimis" and not (x.get("gecerlilik_bit") and x["gecerlilik_bit"] < TARIH)

# ---------- veritabanından başvuru verisi ----------
def yuzde(x):
    if x["birim"] != "%": return None
    try: return float(x["oran"])
    except ValueError: return None

genel = collections.defaultdict(dict)      # kod -> {'GV': oran, 'IGV': oran}
tercih = collections.defaultdict(dict)     # kod -> {(tur, sutun): oran}   yalnız koşulsuz yalın yüzdeler
emy = set()
otv, kdv_s = collections.defaultdict(list), collections.defaultdict(list)   # önek -> satırlar (dosya sırasıyla)
for x in oku("vergi_orani.csv"):
    t = x["vergi_turu"]
    if t in ("GV", "IGV", "EMY"):
        if x["kapsam"] != "kod" or x["dogrulama_durumu"] == "eskimis": continue
        if t == "EMY":
            if x["rejim_sutunu"] == "DIGER": emy.add(x["gtip"])
        elif x["rejim_sutunu"] == "DIGER": genel[x["gtip"]][t] = yuzde(x)
        elif yuzde(x) is not None and not x["kosul"]: tercih[x["gtip"]][(t, x["rejim_sutunu"])] = yuzde(x)
    elif t in ("OTV", "KDV") and gecerli(x):
        (otv if t == "OTV" else kdv_s)[duz(x["gtip"])].append(x)

sutunlar = collections.defaultdict(list)   # ülke -> [(sütun, hariç önekler)]
for x in oku("sutun_ulke.csv"):
    sutunlar[x["ulke_kodu"]].append((x["sutun_kodu"], [h for h in x["haric_onekler"].split(",") if h]))

sartlar = collections.defaultdict(list)    # önek -> satırlar
for x in oku("ozel_sart.csv"):
    if gecerli(x): sartlar[duz(x["gtip_onek"])].append(x)

paylar = collections.defaultdict(list)
for x in oku("ek_pay.csv"):
    if gecerli(x): paylar[duz(x["gtip_onek"])].append(x)

def onekler(d): return [d[:n] for n in range(1, len(d) + 1)]
def en_ozel(tablo, d):
    """Koda uyan en uzun önekteki satırlar."""
    for o in reversed(onekler(d)):
        if o in tablo: return tablo[o]
    return []
def haric_mi(x, d): return any(d.startswith(duz(h)) for h in (x.get("haric_onekler") or "").split(",") if h.strip())

DAMPING_YUZDE = re.compile(r":\s*%\s*(\d+(?:[.,]\d+)?)\s*\(CIF\)")
DILIM = re.compile(r"%:\s*(\d+(?:[.,]\d+)?)")
sayi = lambda s: float(s.replace(",", "."))

def koda_ozel(kod):
    """Menşeden bağımsız kalemler: ÖTV, ek paylar, KDV, EMY."""
    d = duz(kod)
    o_s = en_ozel(otv, d)
    vergili = [x for x in o_s if x["oran"] == "" or float(x["oran"]) != 0]
    otr, otmax, otgap = 0.0, False, False
    if len(vergili) == 1 and len(o_s) == 1 and vergili[0]["birim"] == "%":
        x = vergili[0]
        if x["oran"] != "": otr = float(x["oran"])
        else:   # dilimli: en yüksek dilim, yalnız bütün dilimler matraha göreyse
            dilimler = "|".join(x["kosul"].split("|")[1:]).split(";")
            v = [sayi(m.group(1)) for m in (DILIM.search(t) for t in dilimler) if m]
            if v and all(re.search("matrah|diğerleri", t, re.I) for t in dilimler): otr, otmax = max(v), True
            else: otgap = True
    elif vergili: otgap = True
    ek = []
    for tur in ("KULTUR_PAYI", "TRT_BANDROL"):
        aday = [x for o in onekler(d) for x in paylar.get(o, []) if (x["pay_turu"] == "KULTUR_PAYI") == (tur == "KULTUR_PAYI") and not haric_mi(x, d)]
        if aday:
            uz = max(len(duz(x["gtip_onek"])) for x in aday)
            ek.append(["k" if tur == "KULTUR_PAYI" else "t", float(next(x for x in aday if len(duz(x["gtip_onek"])) == uz)["oran"])])
    k = en_ozel(kdv_s, d)
    fasil = int(d[:2])
    kdv_oran = float(k[0]["oran"]) if k else (10.0 if 50 <= fasil <= 63 else 20.0)
    kdv_ok = bool(k) and k[0]["dogrulama_durumu"] == "dogrulandi"
    sart = [x for o in onekler(d) for x in sartlar.get(o, []) if not haric_mi(x, d)]
    return d, otr, otmax, otgap, ek, kdv_oran, kdv_ok, sart

def hesapla(kod, ulke, ozel):
    d, otr, otmax, otgap, ek, kdv_oran, kdv_ok, sart = ozel
    g, i = genel[kod]["GV"], genel[kod]["IGV"]
    G, I = g, i
    for sutun, haric in sutunlar.get(ulke, []):
        if any(d.startswith(h) for h in haric): continue
        a, b = tercih[kod].get(("GV", sutun)), tercih[kod].get(("IGV", sutun))
        if a is not None and a < G: G = a
        if b is not None and b < I: I = b
    uygulanan = collections.defaultdict(list)
    for x in sart:
        if x["mense"] in ("*", ulke) and x["durum"] == "uygulanir": uygulanan[x["sart_turu"]].append(x)
    dm = [DAMPING_YUZDE.search(x["ozet"]) for x in uygulanan.get("DAMPING", [])]
    dmr = max(sayi(m.group(1)) for m in dm) if dm and all(dm) else 0.0
    eksik = []
    if otgap: eksik.append("ÖTV")
    if dm and not dmr: eksik.append("damping")
    if uygulanan.get("KORUNMA"): eksik.append("korunma önlemi")
    if kod in emy: eksik.append("ek mali yükümlülük")
    V, fr, dest = GIRDI["V"], GIRDI["fr"], GIRDI["dest"]
    cif = V + fr
    gv, igv, dmp = cif * G / 100, cif * I / 100, cif * dmr / 100
    ek_t = 0.0
    for tur, oran in ek:
        ek_t += (cif if tur == "k" else cif + gv + igv + dmp + ek_t) * oran / 100
    otv_t = (cif + gv + igv + dmp + ek_t) * otr / 100
    tot = cif + gv + igv + dmp + ek_t + otv_t + dest
    return [G, I, G < g or I < i, dmr, otr, otmax, kdv_oran, kdv_ok, sorted(eksik), ek, sorted(uygulanan), tot, tot * kdv_oran / 100, []]

def ayni(a, b):
    if isinstance(a, float) or isinstance(b, float): return abs(a - b) <= 1e-5 * max(1.0, abs(a))
    if isinstance(a, list): return isinstance(b, list) and len(a) == len(b) and all(ayni(x, y) for x, y in zip(a, b))
    return a == b

ALAN = ["GV", "İGV", "tercihli", "damping", "ÖTV", "ÖTV en yüksek dilim", "KDV", "KDV doğrulandı", "eksik kalemler",
        "ek paylar", "uygulanan şartlar", "toplam", "KDV tutarı", "öz denetim"]
gtip = [x["gtip_kodu"] for x in oku("gtip.csv")]
hesaplanabilir = {k for k in gtip if genel[k].get("GV") is not None and genel[k].get("IGV") is not None}
n = fark = kod_n = 0; ornek = []; goren = set(); alan_say = collections.Counter()
for s in satirlar:
    kod = s["c"]; goren.add(kod)
    if s.get("yok"):
        if kod in hesaplanabilir: fark += 1; ornek.append(f"{kod}: veritabanında oran var, pakette yok")
        continue
    if kod not in hesaplanabilir:
        fark += 1; ornek.append(f"{kod}: pakette oran var, veritabanında yok"); continue
    kod_n += 1; ozel = koda_ozel(kod)
    for imza, ulkeler in s["g"]:
        for u in ulkeler:
            n += 1; bek = hesapla(kod, u, ozel)
            if not ayni(imza, bek):
                fark += 1
                for ad, x, y in zip(ALAN, imza, bek):
                    if not ayni(x, y):
                        alan_say[ad] += 1
                        if len(ornek) < 25: ornek.append(f"{kod} {u or '(tanımsız ülke)'} · {ad}: çekirdek {x} / başvuru {y}")
eksik_kod = set(gtip) - goren
if eksik_kod: fark += len(eksik_kod); ornek.append(f"{len(eksik_kod)} kod pakette hiç yok, ör. {sorted(eksik_kod)[:3]}")
print(f"Çapraz hesap: {len(gtip)} kodun {kod_n} tanesi hesaplanabilir, {len(ULKELER)} ülke, {n} fiş karşılaştırıldı (veri {TARIH}).")
print(f"Oranı yüzde olmadığı için fiş çıkmayan kod: {len(gtip) - kod_n}")
print(f"Uyuşmazlık: {fark}")
for k, v in alan_say.most_common(): print(f"  {k}: {v}")
for o in ornek: print("  -", o)
sys.exit(1 if fark else 0)
