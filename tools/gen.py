"""Veritabanı CSV'lerinden app'in veri paketini üretir: data.json (rows, rules, meta) ve ulkeler.js.

Kullanım:  python3 tools/gen.py [veri klasörü]      (çıktı: bulunduğun klasöre)
meta, paketin kimlik kartıdır: sürüm, üretim tarihi, geçerlilik bitişi, kaynak dosya tarihleri, kayıt sayıları.
App bunu okuyup verinin yaşını kendisi denetler (cekirdek.js veriDurumu).
"""
import csv,json,collections,os,sys,hashlib,re
V=(sys.argv[1].rstrip('/')+'/') if len(sys.argv)>1 else '/mnt/project-files/gumruk/veritabani/veri/'
rd=lambda f:list(csv.DictReader(open(V+f,encoding='utf-8')))
g=rd('gtip.csv')
rates=collections.defaultdict(lambda: collections.defaultdict(dict))
for x in rd('vergi_orani.csv'):
    if x['kapsam']=='kod' and x['dogrulama_durumu']!='eskimis': rates[x['gtip']][x['vergi_turu']][x['rejim_sutunu']]=x   # yıllık oranlar tarihle düşmez: yaşını app denetler (meta.gecerlilik_bit)
def num(x):
    try: return float(x['oran']) if x['birim']=='%' else None
    except: return None
out=[]
for r in g:
    c=r['gtip_kodu']; d=rates.get(c,{}); rec={'c':c,'t':r['tanim']}
    p={}
    for k,key in (('GV','g'),('IGV','i')):
        cols=d.get(k,{})
        if 'DIGER' in cols:
            x=cols['DIGER']; rec[key]=num(x)
            if x['kosul']: rec[key+'k']=x['kosul']
            if x['dogrulama_durumu']!='dogrulandi': rec[key+'s']=1
        for col,x in cols.items():
            if col=='DIGER': continue
            n=num(x)
            if n is None or x['kosul']: continue   # yalnız yalın yüzde oranlar
            p.setdefault(col,[None,None])[0 if k=='GV' else 1]=n
    if p: rec['p']=p
    e=d.get('EMY',{}).get('DIGER')
    if e: rec['e']=[e['oran'],e['birim'],e['kosul']]
    out.append(rec)
# Özel şartlar (damping, korunma, TAREKS, ihtisas gümrüğü...), ÖTV ve KDV: kod öneki + menşe ile eşlenir
import datetime
today=datetime.date.today().isoformat()
Z=[];zi={}
def z(t):
    if t not in zi: zi[t]=len(Z);Z.append(t)
    return zi[t]
S=[];DSAY=collections.Counter()
for x in rd('ozel_sart.csv'):
    if x['dogrulama_durumu']=='eskimis' or (x['gecerlilik_bit'] and x['gecerlilik_bit']<today): continue
    row=[x['sart_turu'],x['gtip_onek'].replace('.',''),x['mense'],z(x['ozet']),x['durum'],
              0 if x['dogrulama_durumu']=='dogrulandi' else 1,[h for h in x['haric_onekler'].split(',') if h]]
    if x['sart_turu']=='DAMPING' and x['durum']=='uygulanir':
        # Fişe girebilen damping: CIF yüzdesi. Metinden burada (paket üretilirken) okunur, app metin çözmez. Okunamayan (maktu vb.) None kalır → fişte eksik kalem.
        m=re.search(r':\s*%\s*([\d.,]+)\s*\(CIF\)',x['ozet']); row.append(float(m.group(1).replace(',','.')) if m else None)
        DSAY['yuzdeli' if m else 'maktu']+=1
    S.append(row)
O=[];K=[]
ESKI={}   # eski ÖTV kodları artık veritabanında (otv_yukle.py ESKI_YENI) eşleniyor
# Ek paylar (TRT bandrolü, kültür payı): veri/ek_pay.csv. Matrah: k = gümrük kıymeti, t = KDV matrahı ÖTV hariç (CIF+GV+İGV+önceki paylar)
P=[]
if os.path.exists(V+'ek_pay.csv'):
    for x in rd('ek_pay.csv'):
        if x['dogrulama_durumu']=='eskimis' or (x.get('gecerlilik_bit') and x['gecerlilik_bit']<today): continue
        kind='k' if x['pay_turu']=='KULTUR_PAYI' else 't'
        P.append([x['gtip_onek'].replace('.',''),'Kültür ve Turizm Bakanlığı payı' if kind=='k' else 'TRT bandrolü',float(x['oran']),kind,
                  (x['ad']+'. ' if x['ad'] else '')+(x['kosul']+' ' if x['kosul'] else '')+('Matrah gümrük kıymeti.' if kind=='k' else 'Matrah, ÖTV hariç KDV matrahı.'),0 if x['dogrulama_durumu']=='dogrulandi' else 1,
                  [h.replace('.','') for h in x['haric_onekler'].split(',') if h.strip()]])
    P.sort(key=lambda x:x[3]!='k')   # kültür payı önce: TRT matrahına girer
PX=[]
for x in rd('vergi_orani.csv'):
    if x['vergi_turu'] not in('OTV','KDV') or x['dogrulama_durumu']=='eskimis' or (x['gecerlilik_bit'] and x['gecerlilik_bit']<today): continue
    row=[x['gtip'].replace('.',''),float(x['oran']) if x['oran']!='' else None,x['birim'],x['kosul'],0 if x['dogrulama_durumu']=='dogrulandi' else 1]
    if x['vergi_turu']=='OTV' and row[1] is None and row[2]=='%':
        # Dilimli ÖTV: bütün dilimler matraha göre yüzdeyse en yüksek dilim (asla düşük gösterme). Değilse None → fişte eksik kalem.
        segs='|'.join(x['kosul'].split('|')[1:]).split(';')
        v=[float(m.group(1).replace(',','.')) for m in (re.search(r'%:\s*([\d.,]+)',t) for t in segs) if m]
        row.append(max(v) if v and all(re.search(r'matrah|diğerleri',t,re.I) for t in segs) else None)
    if x['vergi_turu']=='OTV' and row[0] in ESKI:   # GİB listesi eski GTİP yazıyor: güncel karşılığına bağla, teyit bekliyor işaretle
        for yeni in ESKI[row[0]]: O.append([yeni]+row[1:4]+[1])
        continue
    (O if x['vergi_turu']=='OTV' else K).append(row)
# Günlük ürün adı → GTİP önekleri (arama sözlüğü). Dosyayı "GTİP arama botu" günceller; yoksa sözlük boş kalır.
A=[]
if os.path.exists(V+'urun_esleme.csv'):
    kodlar=[r['gtip_kodu'].replace('.','') for r in g]
    for x in rd('urun_esleme.csv'):
        if x.get('dogrulama_durumu')=='eskimis' or not x['ad'].strip(): continue
        pre=[p.strip() for p in x['gtip_onekleri'].split('|') if p.strip()]
        pre=[p for p in pre if any(k.startswith(p.replace('.','')) for k in kodlar)]   # veritabanında karşılığı olmayan önek atılır
        if not pre: continue
        hint=dict(h.split('=',1) for h in (x.get('secim_ipuclari') or '').split('|') if '=' in h)
        A.append([x['ad'].strip(),[e.strip() for e in x['es_anlamlilar'].split('|') if e.strip()],pre,{k.strip().replace('.',''):v.strip() for k,v in hint.items()}])
# Yaklaşık navlun modeli (veritabani/navlun.json, "navlun.py json" üretir). App navlunHesapla() ile okur.
NJ=V.replace('veri/','')+'navlun.json'
NV=json.load(open(NJ,encoding='utf-8')) if os.path.exists(NJ) else None
# Genel hesap kuralları (veri/hesap_kurali.csv): KDV varsayılanı ve tekstil fasılları. En dar fasıl aralığı önce gelir.
H={'kdv':[],'tekstil':[]}
for x in rd('hesap_kurali.csv'):
    if x['dogrulama_durumu']=='eskimis': continue
    ar=[int(x['fasil_bas']) if x['fasil_bas'] else 0,int(x['fasil_bit']) if x['fasil_bit'] else 99]
    if x['kural']=='KDV_VARSAYILAN': H['kdv'].append(ar+[float(x['deger'])])
    elif x['kural']=='TEKSTIL_FASLI': H['tekstil'].append(ar)
H['kdv'].sort(key=lambda a:a[1]-a[0])
if not any(a[0]==0 and a[1]==99 for a in H['kdv']): sys.exit('hesap_kurali.csv: bütün fasıllar için KDV_VARSAYILAN satırı yok, paket üretilmedi')
rules=json.dumps({'s':S,'z':Z,'o':O,'k':K,'a':A,'p':P,'px':PX,'h':H,'n':NV},ensure_ascii=False,separators=(',',':'))
rows_txt=',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in out)
# Kimlik kartı: app verinin yaşını ve geçerliliğini buradan okur. Geçerlilik bitişi = GV/İGV satırlarının en erken bitişi.
vo=[x for x in rd('vergi_orani.csv') if x['vergi_turu'] in('GV','IGV') and x['kapsam']=='kod']
kay={x['kaynak_id']:x for x in rd('kaynak.csv')}
kul=collections.Counter(x['kaynak_id'] for f in('vergi_orani.csv','ozel_sart.csv','ek_pay.csv','hesap_kurali.csv') if os.path.exists(V+f) for x in rd(f)
                        if x['dogrulama_durumu']!='eskimis' and not(x.get('gecerlilik_bit') and x['gecerlilik_bit']<today))
ozet=hashlib.sha256((rows_txt+rules).encode('utf-8')).hexdigest()
meta={'surum':today.replace('-','.')+'-'+ozet[:7],'uretim':today,'ozet':ozet,
      'tarife_yili':int(min(x['gecerlilik_bas'] for x in vo if x['gecerlilik_bas'])[:4]),
      'gecerlilik_bit':min(x['gecerlilik_bit'] for x in vo if x['gecerlilik_bit']),
      'son_dogrulama':max(x['son_dogrulama'] for x in vo),
      'kaynak':[{'id':k,'ad':kay[k]['ad'],'tarih':kay[k]['son_degisiklik'] or kay[k]['yayim_tarihi'],'kayit':n} for k,n in sorted(kul.items()) if k in kay],
      'sayi':{'kod':len(out),'sart':len(S),'otv':len(O),'kdv':len(K),'ek_pay':len(P),'sozluk':len(A),'damping_yuzdeli':DSAY['yuzdeli'],'damping_maktu':DSAY['maktu']}}
with open('data.json','w',encoding='utf-8') as f:
    f.write('{"meta":'+json.dumps(meta,ensure_ascii=False,separators=(',',':'))+',\n"rows":[\n'+rows_txt+'\n],\n"rules":'+rules+'}')
cols=collections.defaultdict(list)
for x in rd('sutun_ulke.csv'):
    cols[x['ulke_kodu']].append([x['sutun_kodu'],[h for h in x['haric_onekler'].split(',') if h]])
sut={x['sutun_kodu']:x['ad'] for x in rd('sutun.csv')}
C=[{'k':x['ulke_kodu'],'n':x['ulke_adi'],'s':cols.get(x['ulke_kodu'],[])} for x in rd('ulke_grubu.csv')]
XC={'Brezilya':'BR','Hindistan':'IN','Japonya':'JP','Rusya':'RU','Tayland':'TH','Tayvan':'TW','ABD':'US','Vietnam':'VN','Hong Kong':'HK','Kanada':'CA','Avustralya':'AU','Meksika':'MX','Arjantin':'AR','Ukrayna':'UA','Azerbaycan':'AZ','Kazakistan':'KZ','Güney Afrika':'ZA','Yeni Zelanda':'NZ'}  # sütunu olmayan ama önlemlerde geçen ülkeler
cdb=json.dumps({'c':C,'s':sut,'x':XC},ensure_ascii=False,separators=(',',':'))
# Ülke → tercihli sütun eşlemesi. App ve testler aynı dosyayı yükler (elle yapıştırma yok).
open('ulkeler.js','w',encoding='utf-8').write('/* gen.py üretir, elle düzenleme. */\nvar CDB='+cdb+';\nif(typeof module!=="undefined")module.exports=CDB;\n')
if os.path.exists('countries.json'): open('countries.json','w',encoding='utf-8').write(cdb)   # eski düzenle uyum
print(len(out),os.path.getsize('data.json'),os.path.getsize('ulkeler.js'),meta['surum'],'geçerlilik',meta['gecerlilik_bit'])
print(', '.join(x['n'] for x in C))
print([x for x in C if x['k'] in('BD','VN','DE','CN','US')])
