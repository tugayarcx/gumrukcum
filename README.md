# Gümrükçüm

Bir ürünü Türkiye'ye getirmenin fabrika fiyatının kaç katına geleceğini tek soruda söyleyen uygulama. Ürün adını ya da GTİP kodunu ve menşe ülkeyi yazarsın; gümrük vergisi, ilave gümrük vergisi, yaklaşık navlun ve varış masraflarıyla bir "fiş" çıkar.

Yaklaşık hesaptır. Beyandan önce gümrük müşavirine doğrulatılmalıdır.

## Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `index.html` | Uygulamanın tamamı (arayüz ve mantık, tek dosya) |
| `data.json` | 15.812 GTİP kodu: tanım, Diğer Ülkeler GV ve İGV oranı, farklı olan ülke sütunları |
| `manifest.webmanifest`, `icons/`, `sw.js` | Telefona uygulama olarak kurulabilmesi ve çevrimdışı açılması için |
| `tools/gen.py` | `data.json` ve ülke listesini veritabanı CSV'lerinden yeniden üretir |

## Veriyi güncellemek

Kaynak veri, resmi Ticaret Bakanlığı dosyalarından kurulan ayrı bir veritabanıdır (`veritabani/veri/*.csv`). `tools/gen.py` içindeki `V` yolunu o klasöre çevirip çalıştırınca `data.json` ve `countries.json` oluşur. `countries.json` içeriği `index.html` içindeki `CDB` sabitine yapıştırılır.

## Telefona kurmak

Yayın adresini telefonda aç. iPhone'da Safari'de Paylaş, "Ana Ekrana Ekle". Android'de Chrome menüsünden "Uygulamayı yükle" ya da "Ana ekrana ekle".
