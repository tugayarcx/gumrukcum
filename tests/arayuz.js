/* K4 arayüz kapısı: app'i gerçek tarayıcıda telefon ve masaüstü boyutunda açar, senaryoları yürütür.
 * Kullanım: node tests/arayuz.js [ekran görüntüsü klasörü]    (çıkış 0 = hepsi geçti)
 * Bakılanlar: konsolda hata yok · yazarak sorma akışı fişe varıyor · ekrandaki rakam çekirdeğin rakamı ·
 * süresi dolmuş veride uyarı çıkıyor ve "Doğrulandı" yazmıyor · tutarsız fiş gösterilmiyor · yatay taşma yok. */
const {chromium} = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const kok = path.join(__dirname, '..'), shot = process.argv[2];
const TUR = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json', '.png': 'image/png', '.webmanifest': 'application/manifest+json'};
const srv = http.createServer((q, r) => { const f = path.join(kok, decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(kok) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, {'content-type': TUR[path.extname(f)] || 'application/octet-stream'}); fs.createReadStream(f).pipe(r); });
const A = JSON.parse(fs.readFileSync(path.join(__dirname, 'altin-fisler.json'), 'utf8'));
const kaldi = []; let gecti = 0;
const bak = (ad, ok, mesaj) => { if (ok) gecti++; else kaldi.push(ad + ': ' + mesaj); };

async function ac(b, boyut, saat) {
  const ctx = await b.newContext({viewport: boyut, serviceWorkers: 'block', locale: 'tr-TR', timezoneId: 'Europe/Istanbul'});
  const pg = await ctx.newPage(), hata = [];
  if (saat) await pg.clock.install({time: new Date(saat)});
  pg.on('pageerror', e => hata.push(String(e))); pg.on('console', m => { if (m.type() === 'error') hata.push(m.text()); });
  await pg.goto(URL); await pg.waitForFunction("typeof ready!=='undefined' && ready===true", null, {timeout: 60000});
  return {ctx, pg, hata};
}
const tasma = pg => pg.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
let URL;

(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r)); URL = `http://127.0.0.1:${srv.address().port}/index.html`;
  const b = await chromium.launch();
  for (const [ad, boyut] of [['telefon', {width: 390, height: 844}], ['masaüstü', {width: 1280, height: 800}]]) {
    const {ctx, pg, hata} = await ac(b, boyut);
    bak(ad, await pg.evaluate("typeof find==='function' && typeof GC==='object' && !!META"), 'find(), çekirdek ya da kimlik kartı yüklenmedi');
    bak(ad, /\d\d\.\d\d\.\d{4}/.test(await pg.textContent('#ddate')), 'açılışta veri tarihi yazmıyor');
    /* Yazarak sor: ürün adı + ülke → (gerekirse seçim) → fiş */
    await pg.fill('#o', 'Çin'); await pg.fill('#q', 'yelken ceketi'); await pg.press('#q', 'Enter');
    for (let i = 0; i < 4 && await pg.getAttribute('body', 'data-step') === 'netlestir'; i++) { await pg.click('#cands button >> nth=0'); await pg.waitForTimeout(150); }
    bak(ad, await pg.getAttribute('body', 'data-step') === 'sonuc', 'yazarak sorunca fişe varılmadı');
    bak(ad, /^62/.test(await pg.textContent('#rcode')), 'yelken ceketi fasıl 62 dışında bir koda gitti: ' + await pg.textContent('#rcode'));
    bak(ad, (await pg.textContent('#rdate')).includes('Veri '), 'fişte veri tarihi yok');
    bak(ad, await tasma(pg) <= 0, 'fiş ekranında yatay taşma var');
    if (shot) await pg.screenshot({path: path.join(shot, `fis-${ad}.png`)});
    /* Ekran = çekirdek: altın fişlerin her biri için ekrandaki toplam ve çarpan, çekirdeğin aynı girdiyle verdiği rakam mı */
    const sonuc = await pg.evaluate(F => F.map(f => {
      org = f.mense ? origin(CDB.c.find(c => c.k === f.mense).n) : origin('Atlantis'); show([f.kod, f.ad, ''], '');
      const m = cur.mid, c = GC.fis(cur.r, org, {V: m.V, fr: m.fr, dest: m.dest}), T = id => document.getElementById(id).textContent;
      return {ad: f.ad, total: T('total'), mult: T('mult'), lines: T('lines'), beklenenT: fmt(c.tot), beklenenM: fmt(c.mult, 2), gv: fmt(c.gv), igv: fmt(c.igv),
        G: c.G, I: c.I, eksik: c.eksik, kirmizi: document.getElementById('receipt').classList.contains('gap')};
    }), A.fisler);
    for (const s of sonuc) {
      const f = A.fisler.find(x => x.ad === s.ad);
      bak(ad + ' · ' + s.ad, s.total.includes(s.beklenenT), `ekranda toplam "${s.total}", çekirdek ${s.beklenenT}`);
      bak(ad + ' · ' + s.ad, s.mult.includes(s.beklenenM), `ekranda çarpan "${s.mult}", çekirdek ${s.beklenenM}`);
      bak(ad + ' · ' + s.ad, s.G === f.bekle.G && s.I === f.bekle.I, `ekrandaki oranlar GV ${s.G} İGV ${s.I}, altın fiş ${f.bekle.G}/${f.bekle.I}`);
      bak(ad + ' · ' + s.ad, s.lines.includes(s.gv) && s.lines.includes(s.igv), 'fiş satırlarında GV/İGV tutarı çekirdekle aynı değil');
      bak(ad + ' · ' + s.ad, s.eksik === s.kirmizi && s.eksik === s.total.includes('en az'), 'eksik kalemli fiş "en az" ve kırmızı gösterilmiyor (ya da tam fiş kırmızı)');
    }
    /* Katmanlar açılıyor mu */
    for (const k of ['vergiler', 'sartlar', 'riskler', 'navlun', 'kaynaklar']) {
      const ok = await pg.evaluate(k => { openLayer(k); const t = document.body.innerText; closeLayer(); return t.length > 0 && layer === null; }, k);
      bak(ad, ok, k + ' katmanı açılıp kapanmadı');
    }
    bak(ad, (await pg.evaluate(() => { openLayer('kaynaklar'); const t = document.body.innerText; closeLayer(); return t; })).includes('Veri sürümü'), 'Kaynaklar katmanında veri sürümü yok');
    bak(ad, hata.length === 0, 'konsol hatası: ' + hata.slice(0, 3).join(' | '));
    await ctx.close();
  }
  /* Süresi dolmuş veri: saat 2 Ocak 2027'ye alınır */
  { const {ctx, pg, hata} = await ac(b, {width: 390, height: 844}, '2027-01-02T10:00:00+03:00');
    const s = await pg.evaluate(() => { org = origin('Çin'); show(['6210.20.00.00.00', 'Yelken ceketi', ''], ''); const T = id => document.getElementById(id).textContent;
      openLayer('vergiler'); const v = document.body.innerText; closeLayer(); return {plain: T('plain'), lines: T('lines'), warns: T('warns'), dd: T('ddate'), v, gecerli: VD.gecerli}; });
    bak('eski veri', s.gecerli === false, 'süresi dolan veri geçerli sayıldı');
    bak('eski veri', s.plain.includes('süresi') && s.plain.includes('2026'), 'fişte "süresi doldu" uyarısı yok');
    bak('eski veri', !s.lines.includes('Doğrulandı') && s.lines.includes('Eski veri'), 'fiş satırlarında hâlâ "Doğrulandı" yazıyor');
    bak('eski veri', !/GV[^\n]*\n[^\n]*Doğrulandı/.test(s.v) && s.v.includes('Eski veri'), 'Vergiler katmanında hâlâ "Doğrulandı" yazıyor');
    bak('eski veri', s.warns.includes('süresi doldu'), 'uyarı listesinde süre uyarısı yok');
    bak('eski veri', s.dd.includes('süresi doldu'), 'açılış ekranında süre uyarısı yok');
    bak('eski veri', hata.length === 0, 'konsol hatası: ' + hata.slice(0, 3).join(' | '));
    if (shot) { await pg.evaluate(() => document.getElementById('sonuc').scrollTop = 0); await pg.screenshot({path: path.join(shot, 'fis-eski-veri.png')}); }
    await ctx.close(); }
  /* Tutarsız fiş: çekirdeğin sonucu bozulur, app rakam göstermemeli */
  { const {ctx, pg} = await ac(b, {width: 390, height: 844});
    const s = await pg.evaluate(() => { const asil = GC.fis; GC.fis = (...a) => { const f = asil(...a); f.tot += 250; return f; };
      org = origin('Çin'); show(['6210.20.00.00.00', 'Yelken ceketi', ''], ''); const T = id => document.getElementById(id).textContent; return {plain: T('plain'), total: T('total'), mult: T('mult')}; });
    bak('tutarsız fiş', s.plain.includes('güvenilir değil') && !/\d/.test(s.total) && !/\d/.test(s.mult), 'tutarsız fişte rakam gösterildi: ' + JSON.stringify(s));
    await ctx.close(); }
  await b.close(); srv.close();
  console.log(`Arayüz kapısı: ${gecti} kontrol geçti, ${kaldi.length} kaldı.`);
  kaldi.forEach(k => console.log('  - ' + k));
  process.exit(kaldi.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
