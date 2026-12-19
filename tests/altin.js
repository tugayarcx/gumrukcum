/* K2 altın fişler + çekirdeğin öz denetim ve veri yaşı testleri.  Kullanım: node tests/altin.js   (çıkış 0 = hepsi geçti) */
const fs = require('fs'), path = require('path'), kok = path.join(__dirname, '..');
const GC = require(path.join(kok, 'cekirdek.js')), CDB = require(path.join(kok, 'ulkeler.js'));
const D = JSON.parse(fs.readFileSync(path.join(kok, 'data.json'), 'utf8'));
const A = JSON.parse(fs.readFileSync(path.join(__dirname, 'altin-fisler.json'), 'utf8'));
GC.kur(D.rules, CDB);
const BY = {}; D.rows.forEach(r => BY[r.c] = r);
let gecti = 0; const kaldi = [];
const yakin = (a, b) => Math.abs(a - b) <= 0.005;
function bak(ad, kosul, mesaj) { if (kosul) gecti++; else kaldi.push(ad + ': ' + mesaj); }

if (!D.meta) kaldi.push('data.json içinde kimlik kartı (meta) yok');
else if (D.meta.tarife_yili !== A.tarife_yili) kaldi.push(`Altın fişler ${A.tarife_yili} tarifesi için; veri ${D.meta.tarife_yili}. Fişleri yeni resmi dosyalardan yeniden doğrula.`);

for (const f of A.fisler) {
  const r = BY[f.kod];
  if (!r) { kaldi.push(f.ad + ': kod veride yok'); continue; }
  const o = GC.mense(f.mense), s = GC.fis(r, o, A.girdi), b = f.bekle;
  const gercek = {G: s.G, I: s.I, kdvOran: s.kdvOran, kdvOk: s.kdvOk, tercihli: s.D.pref, dmr: s.X.dmr, otr: s.X.otr, otMax: s.X.otMax,
    gv: s.gv, igv: s.igv, dmp: s.dmp, otv: s.otv, tot: s.tot, mult: s.mult, kdv: s.kdv, multK: s.multK};
  for (const k in b) {
    if (k === 'eksik') bak(f.ad, JSON.stringify([...s.X.gaps].sort()) === JSON.stringify([...b.eksik].sort()), `eksik kalemler ${JSON.stringify(s.X.gaps)}, beklenen ${JSON.stringify(b.eksik)}`);
    else if (k === 'sart') { const u = Object.keys(s.X.by).filter(t => s.X.on(t).length); bak(f.ad, b.sart.every(t => u.includes(t)), `uygulanan şartlar ${JSON.stringify(u)}, beklenen ${JSON.stringify(b.sart)}`); }
    else if (k === 'ek') bak(f.ad, s.ek.length === b.ek.length && s.ek.every((x, i) => yakin(x, b.ek[i])), `ek paylar ${JSON.stringify(s.ek)}, beklenen ${JSON.stringify(b.ek)}`);
    else if (k === 'tercihsiz_tot') { const t = GC.fis(r, o, Object.assign({tercihsiz: true}, A.girdi)).tot; bak(f.ad, yakin(t, b[k]), `belgesiz toplam ${t}, beklenen ${b[k]}`); }
    else if (typeof b[k] === 'number') bak(f.ad, yakin(gercek[k], b[k]), `${k} ${gercek[k]}, beklenen ${b[k]}`);
    else bak(f.ad, gercek[k] === b[k], `${k} ${gercek[k]}, beklenen ${b[k]}`);
  }
  const d = GC.denetle(s); bak(f.ad, d.length === 0, 'öz denetim: ' + d.join(', '));
}

/* Öz denetim bozuk fişi yakalıyor mu */
{ const s = GC.fis(BY['6210.20.00.00.00'], GC.mense('CN'), A.girdi);
  bak('öz denetim', GC.denetle(Object.assign({}, s, {tot: s.tot + 1})).length > 0, 'yanlış toplamı yakalamadı');
  bak('öz denetim', GC.denetle(Object.assign({}, s, {gv: NaN})).length > 0, 'sayı olmayan kalemi yakalamadı');
  bak('öz denetim', GC.denetle(Object.assign({}, s, {igv: -5, tot: s.tot - s.igv - 5})).length > 0, 'eksi kalemi yakalamadı');
  bak('öz denetim', GC.denetle(Object.assign({}, s, {tot: 9000, mult: 0.9, multK: 0.99, gv: 0, igv: 0, fr: 0, dest: 0, V: 10000})).length > 0, 'mal bedelinden küçük toplamı yakalamadı'); }

/* Genel kurallar veriden geliyor mu: kural silinirse oran uydurulmaz, fiş gösterilmez */
{ const r = BY['6210.20.00.00.00'], y = BY['8450.19.00.00.11'];
  bak('genel kurallar', D.rules.h && D.rules.h.kdv.length >= 2 && D.rules.h.tekstil.length >= 1, 'pakette KDV varsayılanı ya da tekstil fasılları yok');
  bak('genel kurallar', GC.tekstil('6210.20.00.00.00') && !GC.tekstil('8517.13.00.00.19'), 'tekstil fasılları yanlış');
  bak('genel kurallar', D.rules.s.filter(x => x[0] === 'DAMPING' && x[4] === 'uygulanir').every(x => x.length === 8), 'uygulanan damping satırında okunmuş oran alanı yok');
  GC.kur(Object.assign({}, D.rules, {h: {kdv: [], tekstil: []}}), CDB);
  const s = GC.fis(y, GC.mense('CN'), A.girdi);
  bak('genel kurallar', GC.denetle(s).length > 0, 'KDV kuralı yokken fiş yine de tutarlı sayıldı');
  GC.kur(D.rules, CDB); }

/* Veri yaşı: geçerlilik bitişi günü hâlâ geçerli, ertesi gün değil */
{ const m = {gecerlilik_bit: '2026-12-31', uretim: '2026-12-18', tarife_yili: 2026};
  bak('veri yaşı', GC.veriDurumu(m, '2026-12-31').gecerli === true && GC.veriDurumu(m, '2026-12-31').kalan === 0, 'son gün geçerli sayılmadı');
  bak('veri yaşı', GC.veriDurumu(m, '2027-01-01').gecerli === false, 'süresi dolan veri geçerli sayıldı');
  bak('veri yaşı', GC.veriDurumu(m, new Date(2027, 0, 1, 0, 30)).gecerli === false, 'yılbaşı gece yarısından sonra (yerel saat) hâlâ geçerli sayıldı');
  bak('veri yaşı', GC.veriDurumu(m, new Date(2026, 11, 31, 23, 30)).gecerli === true, '31 Aralık gecesi (yerel saat) geçersiz sayıldı');
  bak('veri yaşı', GC.veriDurumu(m, '2027-02-15').bayat === true && GC.veriDurumu(m, '2026-12-20').bayat === false, '45 günden eski veri işaretlenmedi');
  bak('veri yaşı', GC.veriDurumu(null, '2027-01-01').var === false, 'kimlik kartı olmayan paket ayırt edilmedi'); }

/* Paketin kendi tutarlılığı (K1'in app tarafı) */
if (D.meta) {
  bak('paket', D.meta.sayi.kod === D.rows.length, `kimlik kartındaki kod sayısı ${D.meta.sayi.kod}, pakette ${D.rows.length}`);
  bak('paket', D.rows.every(r => r.g == null || (r.g >= 0 && r.g <= 500)) && D.rows.every(r => r.i == null || (r.i >= 0 && r.i <= 500)), 'genel oranlarda eksi ya da aşırı değer var');
  bak('paket', D.rows.every(r => !r.p || Object.values(r.p).every(p => p.every(v => v == null || (v >= 0 && v <= 500)))), 'tercihli oranlarda eksi ya da aşırı değer var');
  bak('paket', new Set(D.rows.map(r => r.c)).size === D.rows.length, 'aynı kod iki kez var');
}
console.log(`Altın fişler ve çekirdek testleri: ${gecti} kontrol geçti, ${kaldi.length} kaldı (${A.fisler.length} fiş, veri ${D.meta ? D.meta.surum : 'kimliksiz'}).`);
kaldi.forEach(k => console.log('  - ' + k));
process.exit(kaldi.length ? 1 : 0);
