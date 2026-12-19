# Gümrükçüm

Bir ürünü Türkiye'ye getirmenin fabrika fiyatının kaç katına geleceğini tek soruda söyleyen uygulama. Ürün adını ya da GTİP kodunu ve menşe ülkeyi yazarsın; gümrük vergisi, ilave gümrük vergisi, yaklaşık navlun ve varış masraflarıyla bir "fiş" çıkar.

Yaklaşık hesaptır. Beyandan önce gümrük müşavirine doğrulatılmalıdır.

## Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `index.html` | Arayüz. Yalnızca gösterir; fişteki rakamları kendisi hesaplamaz |
| `cekirdek.js` | Hesap çekirdeği: oranlar, şartlar, fişin bütün kalemleri, fişin öz denetimi ve veri yaşı. Ekrana dokunmaz, testler de aynı dosyayı çalıştırır |
| `data.json` | Veri paketi: 15.812 GTİP kodu, oranlar, şartlar ve paketin kimlik kartı (`meta`: sürüm, üretim tarihi, geçerlilik bitişi, kaynak dosya tarihleri) |
| `ulkeler.js` | Ülke → tercihli oran sütunu eşlemesi |
| `manifest.webmanifest`, `icons/`, `sw.js` | Telefona uygulama olarak kurulabilmesi ve çevrimdışı açılması için |
| `tools/gen.py` | `data.json` ve `ulkeler.js` dosyalarını veritabanı CSV'lerinden üretir |
| `tests/` | Kontrol kapıları (aşağıda) |

## Kontrol kapıları

Kural: kanıtı olmayan rakam ve sürüm yayına çıkmaz. Hepsi tek komutla çalışır:

```
sh tests/calistir.sh [veritabanı klasörü]
```

| Kapı | Dosya | Neyi sınar |
|---|---|---|
| K1 Veri | `tests/fark.py`, `tests/altin.js` | Yeni paket yayındakine göre ne kadar değişti; pakette eksi ya da aşırı oran, çift kod var mı |
| K2 Hesap | `tests/altin.js`, `tests/altin-fisler.json` | Altın fişler: oranı resmi dosyadan elle okunmuş, tutarı elle hesaplanmış örnek fişler. Çekirdek hepsini kuruşu kuruşuna vermek zorunda |
| K2 Hesap | `tests/capraz.py`, `tests/dok.js` | Çapraz hesap: bütün kodlar × bütün ülkeler, veritabanı CSV'lerinden bağımsız yazılmış ikinci bir hesapla karşılaştırılır |
| K3 Arama | veritabanındaki `arama_olc.py --kayitsiz` | Günlük ürün adı doğru koda gidiyor mu (ilk üçte en az %99, öncekinden düşük değil) |
| K4 Arayüz | `tests/arayuz.js` | Gerçek tarayıcıda telefon ve masaüstü: yazarak sorma, ekrandaki rakam ile çekirdeğin rakamı, süresi dolmuş veri uyarısı, tutarsız fişin gösterilmemesi, taşma, konsol hatası |
| K4 Arayüz | `tools/claude-surumu.py` | Claude içinde açılan sürüm aynı kaynaktan üretilebiliyor mu (beklenen satırlar yerinde değilse üretmez) |
| K5 Yayın sonrası | `tests/canli.js` | Canlı adresteki dosyalar depodakiyle bayt bayt aynı mı, sayfa telefonda açılıyor mu, canlı sayfa altın fişleri doğru veriyor mu |

Çapraz hesap ve arama ölçümü veritabanı klasörünü ister; yoksa atlanır ve betik bunu açıkça yazar.

Bulunan her hata bir teste dönüşür: düzeltme, hatayı yakalayan altın fiş ya da kontrol eklenmeden tamamlanmış sayılmaz.

App çalışırken de kendini denetler: veri paketinin geçerlilik bitişi geçmişse oranları "Doğrulandı" diye göstermez ve fişe uyarı yazar; bir fişin kalemleri toplamı vermiyorsa rakam göstermez.

## Yayın

Tek kaynak bu depodur; iki hedef vardır.

```
sh tests/calistir.sh                    # bütün kapılar geçmeli
python3 tools/claude-surumu.py          # Claude içindeki sürüm: cikti/claude/
node tests/canli.js                     # ana dala girdikten birkaç dakika sonra: canlı adres kontrolü
```

Telefon sürümü ana daldan kendiliğinden yayınlanır. Arayüz ya da veri değişen her sürümde `sw.js` içindeki önbellek adı artırılır. `tests/canli.js` çıkış kodu: 0 geçti, 1 kaldı, 3 adrese ulaşılamadı.

## Navlun

Fiş ve çarpan yalnızca resmi vergileri sayar. Navlun, kullanıcı kendi teklifini girdiğinde fişe girer; o zaman vergiler navlun dahil yeniden hesaplanır. Piyasa verisinden türetilen navlun tahmini fişe karışmaz, yalnızca Navlun katmanında "kaba tahmin" olarak durur.

## Veriyi güncellemek

Kaynak veri, resmi Ticaret Bakanlığı ve Gelir İdaresi dosyalarından kurulan ayrı bir veritabanıdır (`veritabani/veri/*.csv`).

```
python3 tools/gen.py [veri klasörü]     # data.json ve ulkeler.js
sh tests/calistir.sh                    # bütün kapılar
```

Altın fişler bir tarife yılına bağlıdır. Yeni yılın dosyaları yüklenince `tests/altin.js` bunu fark eder ve fişlerin yeni resmi dosyalardan yeniden doğrulanmasını ister.

## Telefona kurmak

Yayın adresini telefonda aç. iPhone'da Safari'de Paylaş, "Ana Ekrana Ekle". Android'de Chrome menüsünden "Uygulamayı yükle" ya da "Ana ekrana ekle".
