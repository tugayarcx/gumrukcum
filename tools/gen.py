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
with open('data.json','w',encoding='utf-8') as f:
    f.write('[\n'+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in out)+'\n]')
cols=collections.defaultdict(list)
for x in rd('sutun_ulke.csv'):
    cols[x['ulke_kodu']].append([x['sutun_kodu'],[h for h in x['haric_onekler'].split(',') if h]])
sut={x['sutun_kodu']:x['ad'] for x in rd('sutun.csv')}
C=[{'k':x['ulke_kodu'],'n':x['ulke_adi'],'s':cols.get(x['ulke_kodu'],[])} for x in rd('ulke_grubu.csv')]
json.dump({'c':C,'s':sut},open('countries.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print(len(out),os.path.getsize('data.json'),os.path.getsize('countries.json'))
print(', '.join(x['n'] for x in C))
print([x for x in C if x['k'] in('BD','VN','DE','CN','US')])
