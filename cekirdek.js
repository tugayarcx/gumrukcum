/* Gümrükçüm hesap çekirdeği.
 *
 * Fişteki bütün rakamlar burada üretilir. Ekrana dokunmaz: tarayıcıda da, testlerde de (node) aynı dosya çalışır.
 * Arayüz yalnızca buradan gelen sonucu gösterir; hesabı değiştirmek için bu dosyayı değiştir ve `tests/calistir.sh` çalıştır.
 *
 *   GC.kur(rules, CDB)              veri paketi yüklenince bir kez
 *   GC.mense('CN')                  → {code, cols}     (arayüz kendi origin() nesnesini verir, aynı alanlar yeter)
 *   GC.duty(row, mense)             → {g, i, pref, col}        uygulanacak GV ve İGV oranı
 *   GC.extras(row, mense)           → şartlar, ÖTV, ek paylar, damping, eksik kalemler (gaps)
 *   GC.kdv(row, X)                  → {oran, ok, tekstil}
 *   GC.tekstil(kod)                 → kod tekstil fasıllarında mı (kural veritabanından)
 *   GC.fis(row, mense, {V, fr, dest, tercihsiz})  → fişin bütün kalemleri (USD)
 *   GC.denetle(fis)                 → [] ise fiş tutarlı; değilse sorunların listesi (arayüz fişi göstermez)
 *   GC.veriDurumu(meta, bugun)      → verinin yaşı ve geçerliliği
 */
(function (kok) {
  'use strict';
  const digits = s => s.replace(/[.\s-]/g, '');
  let RULES = {s: [], z: [], o: [], k: [], a: [], p: [], px: [], h: {kdv: [], tekstil: []}}, CDB = {c: [], s: {}, x: {}};

  function kur(rules, cdb) { if (rules) RULES = rules; if (cdb) CDB = cdb; }

  /* ISO koduyla menşe. Listede yoksa tercihli sütunu olmayan ülke sayılır (Diğer Ülkeler). */
  function mense(kod) {
    const db = CDB.c.find(c => c.k === kod);
    return {code: kod || '', cols: db ? db.s : [], name: db ? db.n : kod, known: !!db};
  }

  /* Genel oran ve varsa menşe ispatıyla tercihli oran: ülkenin yararlandığı sütunların en düşüğü. */
  function duty(r, o) {
    const d = digits(r.c); let g = r.g, i = r.i, gc = null, ic = null;
    for (const [col, ex] of o.cols) {
      if (ex.some(h => d.startsWith(h))) continue;
      const p = r.p && r.p[col]; if (!p) continue;
      if (p[0] != null && p[0] < g) { g = p[0]; gc = col; }
      if (p[1] != null && p[1] < i) { i = p[1]; ic = col; }
    }
    return {g, i, pref: gc || ic ? true : false, col: CDB.s[gc || ic] || ''};
  }

  /* Özel şartlar (tür başına), ÖTV satırları, ek paylar ve KDV satırı.
   * Uygulanan satır varsa "uygulanmaz" satırları düşer; yoksa en özel önek kalır. */
  function extras(r, o) {
    const d = r.d || digits(r.c), by = {};
    const spec = a => { if (!a.length) return a; const mx = Math.max(...a.map(x => x[1] ? x[1].length : x[0].length)); return a.filter(x => (x[1] ? x[1].length : x[0].length) === mx); };
    for (const x of RULES.s) {
      if (!d.startsWith(x[1]) || (x[2] !== '*' && x[2] !== o.code) || x[6].some(h => d.startsWith(h))) continue;
      (by[x[0]] = by[x[0]] || []).push(x);
    }
    for (const k in by) { const on = by[k].filter(x => x[4] === 'uygulanir'), seen = {}; by[k] = (on.length ? on : spec(by[k])).filter(x => seen[x[3]] ? false : seen[x[3]] = 1); }
    const on = k => (by[k] || []).filter(x => x[4] === 'uygulanir');
    const pre = a => { const m = a.filter(x => d.startsWith(x[0])); if (!m.length) return m; const mx = Math.max(...m.map(x => x[0].length)); return m.filter(x => x[0].length === mx); };
    const ot = pre(RULES.o), kd = pre(RULES.k)[0] || null;
    const due = ot.filter(x => x[1] !== 0);
    /* ÖTV: tek ve yüzdeli satırsa fişe girer. Dilimliyse en yüksek dilim alınır (asla düşük gösterme). Maktu ya da çok satırlıysa eksik kalem. */
    let otr = 0, otMax = false, otGap = false;
    if (due.length === 1 && ot.length === 1 && due[0][2] === '%') {
      const x = due[0];
      if (x[1] != null) otr = x[1];
      else if (typeof x[5] === 'number') { otr = x[5]; otMax = true; }   /* dilimli: en yüksek dilimi paket üretilirken gen.py okur */
      else otGap = true;
    } else if (due.length) otGap = true;
    /* Ek paylar: tür başına (k kültür payı, t TRT bandrolü) en özel önek. */
    const ekA = RULES.p.filter(x => d.startsWith(x[0]) && !(x[6] || []).some(h => d.startsWith(h))),
      ek = ['k', 't'].map(t => { const a = ekA.filter(x => x[3] === t); if (!a.length) return null; const mx = Math.max(...a.map(x => x[0].length)); return a.find(x => x[0].length === mx); }).filter(Boolean),
      px = RULES.px.filter(x => d.startsWith(x[0])).map(x => x[1]);
    /* Damping: bütün satırlar CIF yüzdesiyse en yükseği fişe girer; biri bile maktuysa eksik kalem. */
    const dm = on('DAMPING').map(x => typeof x[7] === 'number' ? x[7] : null),   /* CIF yüzdesi: gen.py metinden okur, burada metin çözülmez */
      dmr = dm.length && dm.every(v => v != null) ? Math.max(...dm) : 0;
    const gaps = [];
    if (otGap) gaps.push('ÖTV');
    if (dm.length && !dmr) gaps.push('damping');
    if (on('KORUNMA').length) gaps.push('korunma önlemi');
    if (r.e) gaps.push('ek mali yükümlülük');
    px.forEach(t => gaps.push(t.replace(/ olabilir$/, '')));
    return {by, on, ot, due, otr, otMax, otGap, ek, px, gaps, dmr, kd};
  }

  /* Fasıl, veritabanındaki tekstil fasılları kuralına giriyor mu (veri/hesap_kurali.csv TEKSTIL_FASLI). */
  function tekstil(kod) { const ch = +kod.slice(0, 2); return ((RULES.h || {}).tekstil || []).some(a => ch >= a[0] && ch <= a[1]); }

  /* KDV: listede satırı varsa o ve "doğrulandı"; yoksa veritabanındaki varsayılan kural (en dar fasıl aralığı) ve "doğrulanmadı".
   * Kural da yoksa oran uydurulmaz: NaN döner, denetle() fişi göstertmez. */
  function kdv(r, X) {
    const ch = +r.c.slice(0, 2), v = ((RULES.h || {}).kdv || []).find(a => ch >= a[0] && ch <= a[1]);
    return {oran: X.kd ? X.kd[1] : v ? v[2] : NaN, ok: !!X.kd && !X.kd[4], tekstil: tekstil(r.c)};
  }

  /* Tek fiş. V mal bedeli, fr gümrük kıymetine eklenen navlun+sigorta, dest Türkiye'deki varış masrafı (USD).
   * Sıra: CIF → GV, İGV, yüzdeli damping → kültür payı (CIF) → TRT bandrolü (ÖTV hariç KDV matrahı) → ÖTV → varış masrafı.
   * tercihsiz: menşe belgesi yokmuş gibi genel oranla hesapla. */
  function fis(r, o, g) {
    const D = duty(r, o), X = extras(r, o), K = kdv(r, X), V = g.V, fr = g.fr, dest = g.dest;
    const G = g.tercihsiz ? r.g : D.g, I = g.tercihsiz ? r.i : D.i;
    const cif = V + fr, gv = cif * G / 100, igv = cif * I / 100, dmp = cif * X.dmr / 100;
    let ekT = 0;
    const ek = X.ek.map(x => { const a = (x[3] === 'k' ? cif : cif + gv + dmp + igv + ekT) * x[2] / 100; ekT += a; return a; });
    const otv = (cif + gv + dmp + igv + ekT) * X.otr / 100;
    const tot = cif + gv + igv + dmp + ekT + otv + dest, kdvT = tot * K.oran / 100;
    return {V, fr, cif, gv, igv, dmp, ek, ekT, otv, dest, tot, mult: tot / V, kdv: kdvT, multK: (tot + kdvT) / V,
      G, I, kdvOran: K.oran, kdvOk: K.ok, D, X, eksik: X.gaps.length > 0};
  }

  /* Fişin kendi içinde tutarlı olup olmadığına bakar. Boş liste = tutarlı. */
  function denetle(f) {
    const s = [], say = ['V', 'fr', 'cif', 'gv', 'igv', 'dmp', 'ekT', 'otv', 'dest', 'tot', 'mult', 'kdv', 'multK'];
    for (const k of say) if (typeof f[k] !== 'number' || !isFinite(f[k])) s.push(k + ' sayı değil');
    if (s.length) return s;
    for (const k of say) if (f[k] < 0) s.push(k + ' eksi');
    f.ek.forEach((a, i) => { if (!isFinite(a) || a < 0) s.push('ek pay ' + i + ' geçersiz'); });
    const top = f.V + f.fr + f.gv + f.igv + f.dmp + f.ek.reduce((a, b) => a + b, 0) + f.otv + f.dest;
    if (Math.abs(top - f.tot) > 1e-6 * Math.max(1, f.tot)) s.push('kalemlerin toplamı genel toplamı vermiyor');
    if (f.tot < f.V) s.push('toplam mal bedelinden küçük');
    if (f.multK < f.mult) s.push('KDV dahil çarpan KDV hariç çarpandan küçük');
    if (f.G < 0 || f.I < 0 || f.G > 500 || f.I > 500) s.push('oran makul aralıkta değil');
    return s;
  }

  /* Veri paketinin yaşı. meta yoksa (eski paket) tarih bilinmiyor sayılır.
   * gecerli: geçerlilik bitişi geçmemiş. kalan: bitişe kalan gün. yas: üretimden bugüne gün. */
  function veriDurumu(meta, bugun) {
    if (!meta || !meta.gecerlilik_bit) return {var: false, gecerli: true, kalan: null, yas: null, bayat: false};
    const gun = t => Math.floor(Date.parse(t + 'T00:00:00Z') / 86400000),
      b = bugun instanceof Date ? Math.floor((bugun.getTime() - bugun.getTimezoneOffset() * 60000) / 86400000) : gun(bugun);
    const kalan = gun(meta.gecerlilik_bit) - b, yas = meta.uretim ? b - gun(meta.uretim) : null;
    return {var: true, gecerli: kalan >= 0, kalan, yas, bayat: yas != null && yas > 45, bitis: meta.gecerlilik_bit, yil: meta.tarife_yili};
  }

  const GC = {kur, mense, duty, extras, kdv, tekstil, fis, denetle, veriDurumu, digits};
  kok.GC = GC;
  if (typeof module !== 'undefined') module.exports = GC;
})(typeof window !== 'undefined' ? window : globalThis);
