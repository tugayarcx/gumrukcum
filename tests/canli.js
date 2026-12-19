// K5 Yayın sonrası: canlı adres gerçekten depodaki sürümü mü veriyor, telefonda açılıyor mu?
//   node tests/canli.js [adres]      (varsayılan: https://tugayarcx.github.io/gumrukcum/)
// Yayından birkaç dakika sonra çalıştırılır. Çıkış: 0 geçti, 1 kaldı, 3 adrese ulaşılamadı (kontrol yapılamadı).
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const KOK = path.join(__dirname, '..');
const ADRES = (process.argv[2] || 'https://tugayarcx.github.io/gumrukcum/').replace(/\/?$/, '/');
const DOSYA = ['index.html', 'cekirdek.js', 'ulkeler.js', 'data.json', 'sw.js', 'manifest.webmanifest'];
const oz = b => crypto.createHash('sha256').update(b).digest('hex').slice(0, 12);
let gecen = 0, kalan = 0;
const bak = (ok, ad, ek) => { ok ? gecen++ : kalan++; console.log((ok ? '  ✓ ' : '  ✗ ') + ad + (ek ? '  ' + ek : '')); };

(async () => {
  const { chromium, devices } = require('playwright');
  const b = await chromium.launch();
  const c = await b.newContext({ ...devices['iPhone 13'], serviceWorkers: 'block' });
  const taze = '?k5=' + Date.now();
  const p = await c.newPage(), hata = [];
  p.on('console', m => { if (m.type() === 'error') hata.push(m.text()); });
  p.on('pageerror', e => hata.push(String(e)));
  // Dosyalar sayfanın içinden istenir: tarayıcının ağ ayarı (vekil sunucu dahil) neyse o kullanılır.
  const al = f => p.evaluate(async u => { const r = await fetch(u, { cache: 'no-store' }); if (!r.ok) return { durum: r.status };
    const b = new Uint8Array(await r.arrayBuffer()); let t = ''; for (let i = 0; i < b.length; i += 32768) t += String.fromCharCode.apply(null, b.subarray(i, i + 32768)); return { veri: btoa(t) }; }, ADRES + f + taze);
  try {
    const r = await p.goto(ADRES + taze, { timeout: 30000 });
    if (!r || !r.ok()) throw new Error('durum ' + (r ? r.status() : 'yok'));
  } catch (e) {
    console.log('ULAŞILAMADI: ' + ADRES + ' (' + String(e.message).split('\n')[0] + '). Kontrol yapılamadı.');
    await b.close(); process.exit(3);
  }
  console.log('Canlı adres: ' + ADRES);
  const hazir = await p.waitForFunction('typeof ready!=="undefined"&&ready===true', null, { timeout: 30000 }).then(() => true, () => false);
  for (const f of DOSYA) {
    const yerel = fs.readFileSync(path.join(KOK, f));
    const r = await al(f).catch(e => ({ durum: String(e).slice(0, 60) }));
    const uzak = r.veri != null ? Buffer.from(r.veri, 'base64') : null;
    bak(!!uzak && uzak.equals(yerel), f + ' depodakiyle aynı', uzak ? oz(uzak) + (uzak.equals(yerel) ? '' : ' ≠ ' + oz(yerel)) : 'durum ' + r.durum);
  }
  const meta = JSON.parse(fs.readFileSync(path.join(KOK, 'data.json'), 'utf8')).meta;
  const altin = JSON.parse(fs.readFileSync(path.join(__dirname, 'altin-fisler.json'), 'utf8'));
  bak(hazir, 'sayfa telefonda açılıyor ve veri yükleniyor');
  if (hazir) {
    const s = await p.evaluate(({ a, girdi }) => {
      const cikti = { surum: META && META.surum, ara: (find('telefon')[0] || [])[0], fis: [] };
      for (const x of a) {
        const row = BY[x.kod];
        cikti.fis.push(row ? GC.fis(row, GC.mense(x.mense), girdi).tot : null);
      }
      return cikti;
    }, { a: altin.fisler.map(x => ({ kod: x.kod, mense: x.mense })), girdi: altin.girdi }).catch(e => ({ hata: String(e) }));
    if (s.hata) bak(false, 'canlı sayfada hesap çalışıyor', s.hata);
    else {
      bak(s.surum === meta.surum, 'veri sürümü ' + meta.surum, 'canlı: ' + s.surum);
      bak(s.ara === '8517.13.00.00.19', 'arama çalışıyor: "telefon" ilk sırada akıllı telefon', 'canlı: ' + s.ara);
      altin.fisler.forEach((x, i) => bak(s.fis[i] != null && Math.abs(s.fis[i] - x.bekle.tot) <= 0.005,
        'altın fiş: ' + x.ad, 'canlı ' + s.fis[i] + ' / beklenen ' + x.bekle.tot));
    }
  }
  bak(hata.length === 0, 'tarayıcı hatası yok', hata.slice(0, 3).join(' | '));
  await b.close();
  console.log(`\n${gecen} kontrol geçti, ${kalan} kaldı.`);
  process.exit(kalan ? 1 : 0);
})().catch(e => { console.log('KALDI: ' + e.message); process.exit(1); });
