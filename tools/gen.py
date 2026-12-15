import csv,json,collections,os
V='/mnt/project-files/gumruk/veritabani/veri/'
rd=lambda f:list(csv.DictReader(open(V+f,encoding='utf-8')))
g=rd('gtip.csv')
rates=collections.defaultdict(lambda: collections.defaultdict(dict))
for x in rd('vergi_orani.csv'):
    if x['kapsam']=='kod': rates[x['gtip']][x['vergi_turu']][x['rejim_sutunu']]=x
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
S=[]
for x in rd('ozel_sart.csv'):
    if x['dogrulama_durumu']=='eskimis' or (x['gecerlilik_bit'] and x['gecerlilik_bit']<today): continue
    S.append([x['sart_turu'],x['gtip_onek'].replace('.',''),x['mense'],z(x['ozet']),x['durum'],
              0 if x['dogrulama_durumu']=='dogrulandi' else 1,[h for h in x['haric_onekler'].split(',') if h]])
O=[];K=[]
# GİB ÖTV listelerindeki eski (2022 öncesi) GTİP'lerin 2026 TGTC karşılıkları. Kaynak: HS 2022 değişikliği (8517.12 → 8517.13/14, 8525.80 → 8525.81-89, 8701.20 → 8701.21-29).
# Veritabanı thread'i bunu kaynağında düzeltince bu tablo boşaltılabilir.
ESKI={'851712000011':['851713000019'],'851712000012':['851714000012'],'851712000019':['851714000019'],
      '852580':['85258'],'870120':['87012']}
# Ek paylar (vergi dışı yasal kesintiler). Şimdilik yalnızca cep telefonu; ikincil kaynaktan, teyit bekliyor.
# [önek, ad, oran %, matrah: 'cif' ya da 'cif+onceki', açıklama, durum(0 doğrulandı/1 teyit)]
P=[['851713000019','Kültür ve Turizm Bakanlığı payı',1.2,'cif','Cep telefonlarında ithal bedelinin %1,2\'si (10701 sayılı CBK, 3 Ocak 2026\'dan beri).',1],
   ['851714','Kültür ve Turizm Bakanlığı payı',1.2,'cif','Cep telefonlarında ithal bedelinin %1,2\'si (10701 sayılı CBK, 3 Ocak 2026\'dan beri).',1],
   ['851713000019','TRT bandrolü',12,'cif+onceki','3093 sayılı Kanun: cep telefonlarında %12, ithal bedeli ile kültür payının toplamı üzerinden.',1],
   ['851714','TRT bandrolü',12,'cif+onceki','3093 sayılı Kanun: cep telefonlarında %12, ithal bedeli ile kültür payının toplamı üzerinden.',1]]
# Ek payı olabileceği bilinen ama oranı işlenmemiş ürünler: fişte "eksik" uyarısı çıkar
PX=[['8471','TRT bandrolü olabilir'],['8528','TRT bandrolü olabilir'],['8519','TRT bandrolü olabilir'],['8521','TRT bandrolü olabilir'],['8525','TRT bandrolü olabilir'],['8527','TRT bandrolü olabilir'],['851762','TRT bandrolü olabilir'],['851713000011','TRT bandrolü ve ÖTV olabilir']]
for x in rd('vergi_orani.csv'):
    if x['vergi_turu'] not in('OTV','KDV') or x['dogrulama_durumu']=='eskimis' or (x['gecerlilik_bit'] and x['gecerlilik_bit']<today): continue
    row=[x['gtip'].replace('.',''),float(x['oran']) if x['oran']!='' else None,x['birim'],x['kosul'],0 if x['dogrulama_durumu']=='dogrulandi' else 1]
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
rules=json.dumps({'s':S,'z':Z,'o':O,'k':K,'a':A,'p':P,'px':PX},ensure_ascii=False,separators=(',',':'))
with open('data.json','w',encoding='utf-8') as f:
    f.write('{"rows":[\n'+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in out)+'\n],\n"rules":'+rules+'}')
cols=collections.defaultdict(list)
for x in rd('sutun_ulke.csv'):
    cols[x['ulke_kodu']].append([x['sutun_kodu'],[h for h in x['haric_onekler'].split(',') if h]])
sut={x['sutun_kodu']:x['ad'] for x in rd('sutun.csv')}
C=[{'k':x['ulke_kodu'],'n':x['ulke_adi'],'s':cols.get(x['ulke_kodu'],[])} for x in rd('ulke_grubu.csv')]
XC={'Brezilya':'BR','Hindistan':'IN','Japonya':'JP','Rusya':'RU','Tayland':'TH','Tayvan':'TW','ABD':'US','Vietnam':'VN'}  # sütunu olmayan ama önlemlerde geçen ülkeler
json.dump({'c':C,'s':sut,'x':XC},open('countries.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print(len(out),os.path.getsize('data.json'),os.path.getsize('countries.json'))
print(', '.join(x['n'] for x in C))
print([x for x in C if x['k'] in('BD','VN','DE','CN','US')])
