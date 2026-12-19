/* Çapraz hesap için çekirdeğin dökümü: her kod × her ülke için fişin imzası.
 * Kullanım: node tests/dok.js <çıktı.jsonl>     (capraz.py çağırır)
 * Aynı imzayı veren ülkeler tek satırda toplanır, dosya küçük kalır. */
const fs = require('fs'), path = require('path'), kok = path.join(__dirname, '..');
const GC = require(path.join(kok, 'cekirdek.js')), CDB = require(path.join(kok, 'ulkeler.js'));
const D = JSON.parse(fs.readFileSync(path.join(kok, 'data.json'), 'utf8'));
GC.kur(D.rules, CDB);
const ulkeler = [...new Set([...CDB.c.map(c => c.k), ...Object.values(CDB.x), ''])];
const G = {V: 10000, fr: 500, dest: 300};
const out = fs.createWriteStream(process.argv[2]);
out.write(JSON.stringify({meta: D.meta, ulkeler, girdi: G}) + '\n');
let n = 0;
for (const r of D.rows) {
  if (typeof r.g !== 'number' || typeof r.i !== 'number') { out.write(JSON.stringify({c: r.c, yok: 1}) + '\n'); continue; }
  const grup = {};
  for (const u of ulkeler) {
    const o = GC.mense(u), f = GC.fis(r, o, G), X = f.X;
    const imza = JSON.stringify([f.G, f.I, f.D.pref, X.dmr, X.otr, X.otMax, f.kdvOran, f.kdvOk, [...X.gaps].sort(),
      X.ek.map(e => [e[3], e[2]]), Object.keys(X.by).filter(k => X.on(k).length).sort(), +f.tot.toFixed(6), +f.kdv.toFixed(6),
      GC.denetle(f)]);
    (grup[imza] = grup[imza] || []).push(u); n++;
  }
  out.write(JSON.stringify({c: r.c, g: Object.entries(grup).map(([k, v]) => [JSON.parse(k), v])}) + '\n');
}
out.end(() => console.error(n + ' fiş döküldü'));
