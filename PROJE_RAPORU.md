# Mini Otel Rezervasyon Sistemi

Python Programlama  •  Aralık 2026  •  Grup 3

|Ad Soyad|Öğrenci numarası|
|---|---|
|Taha Demir|171425018|
|Halil Şahin|170425002|
|Omar Huseynzade|170425906|

### Özet

Bir oda farklı tarihlerde farklı müşterilere verilebilir. Bu nedenle oda uygunluğu, her aramada tarih aralığı ve kişi sayısı birlikte değerlendirilerek belirlenir. Çalışmada bu kuralı iki arayüzden uygulayan küçük ölçekli bir otel sistemi geliştirildi: müşteriler Flask ile çalışan web sitesini, otel personeli Tkinter ile yazılmış masaüstü yönetici panelini kullanır.

Uygulama, onay öncesinde ücreti açıklar, eş zamanlı talepleri sırayla değerlendirir ve iptal geçmişini saklar. Yönetici paneli doluluk takvimi, resepsiyon listesi, müşteri listesi, gelir grafikleri ve Excel'e aktarma sunar. Deneylerde aynı oda ve tarih için yapılan sekiz eş zamanlı isteğin yalnızca biri kaydedildi. 15 otomatik testin tamamı geçti.

### Okuma planı

1–3   Problem, gereksinimler ve yazılım mimarisi
4       Karar süreçlerinin akış şemaları
5–6   Hesaplama kuralları, raporlar ve dosya yapısı
7       Masaüstü yönetici paneli ve web sitesinde kullanım
8–10 Hata yönetimi, test bulguları ve değerlendirme

## 1  Amaç ve kapsam

### Problem tanımı

Resepsiyon görevlisi aynı odaya iki farklı talep aldığında hangi gecelerin dolu olduğunu bilmelidir. Yalnızca o anki doluluk bilgisiyle gelecek hafta için güvenilir yanıt verilemez. İptal edilen bir talebin oda satışını engellemesi veya gelirde görünmesi de yanlış kararlara yol açar.

Projenin amacı Kapadokya'daki beş odalı küçük bir otelin oda envanterini, müşteri iletişim bilgilerini ve tarihli rezervasyonlarını tek kaynaktan yönetmektir. Müşteri seçim yapmadan önce seçenekleri ve toplam ücreti görebilir. Yönetici seçtiği gün otelde kimin kaldığını, önümüzdeki iki haftanın doluluğunu ve gelirin dağılımını görebilir.

### Kullanıcılar ve sınırlar

|Rol|Erişim yolu|Yetki sınırı|
|---|---|---|
|Müşteri|Web sitesi (tarayıcı)|Odaları inceler, uygun oda arar, rezervasyon yapar, numarayla sorgular ve iptal eder.|
|Yönetici (personel)|Masaüstü uygulaması veya web sitesindeki yönetici girişi; kullanıcı adı ve şifre gerekir|Envanteri, kayıtları ve müşteri listesini yönetir. Takvim, doluluk ve gelir raporlarını inceler.|

Masaüstü uygulaması personel içindir ve doğrudan yönetici girişiyle açılır. İlk sürümdeki masaüstü müşteri paneli, müşteri işlemleri web sitesinde eksiksiz sunulduğu için kaldırıldı. İki arayüz aynı servis nesnesini paylaştığından web sitesinden yapılan bir rezervasyon masaüstünde hemen görünür.

### Başarı ölçütleri

Aynı oda için kesişen iki aktif konaklama oluşmamalıdır. Çıkış gününde yeni giriş kabul edilmeli ve iptal edilen tarihler yeniden satılabilmelidir. Kayıtlar uygulama kapatılıp açıldığında korunmalıdır. İşlem başarısızsa kullanıcıya düzeltilebilecek neden bildirilmeli, program kapanmamalıdır.

Çalışma ders projesi ölçeğindedir. Tahsilat, fatura, yasal kimlik bildirimi ve çok şubeli envanter kapsam dışındadır. Gelir göstergesi aktif rezervasyonların sözleşme tutarını ifade eder.

## 2  Gereksinim analizi

### 2.1  Müşteri işlemleri (web sitesi)

|İhtiyaç|Uygulama davranışı|Kabul ölçütü|
|---|---|---|
|Odaları incelemek|Her oda için ad, tip, kapasite, gecelik fiyat, açıklama ve üç fotoğraf gösterilir.|Oda kartına tıklayınca oda sayfası açılır.|
|Uygunluk aramak|İki tarih, kişi sayısı ve isteğe bağlı tip alınır.|Kapasitesi düşük veya dolu oda elenir; kartlarda toplam fiyat görünür.|
|Konaklama satın almak|Ad, soyad ve telefon denetlenir. Süre ve tutar özetlenir.|Onaydan önce dosyaya yazılmaz. Sonunda tekil kod üretilir.|
|Kaydı izlemek|Numarayla ayrıntılar getirilir.|İptal onayı durumu değiştirir ve oda yeniden uygundur.|

### 2.2  Yönetici işlemleri (masaüstü)

|İhtiyaç|Gerçekleştirme|Denetim|
|---|---|---|
|Yetki ayrımı|Uygulama giriş ekranıyla açılır; çıkış yapılınca giriş ekranına döner.|Giriş yapılmadan hiçbir yönetim sayfası açılmaz.|
|Genel bakış|Bugün boş ve dolu oda, doluluk oranı, bugün giriş ve çıkış sayıları, oda kartları|Karta tıklayınca o oda için rezervasyon formu açılır.|
|Günlük plan|Seçilen günün oda durumu ve resepsiyon listesi (girişler ve çıkışlar)|Tarih değişince oran ve listeler yeniden hesaplanır.|
|Doluluk takvimi|5 oda × 14 gece çizelgesi; hafta sonu ve bugün işaretli|Dolu çubuk rezervasyonu, boş hücre yeni rezervasyonu açar.|
|Rezervasyon|Listeleme, arama, durum filtresi, sıralama, ekleme, düzenleme ve iptal|Düzenlemede diğer kayıtlar yeniden taranır.|
|Müşteri listesi|Aynı telefon numarası tek müşteri sayılır; rezervasyon sayısı, gece ve harcama gösterilir.|İptal edilen kayıtlar harcamaya katılmaz.|
|Envanter|Oda ekleme, düzenleme, silme|Tekil numara ve aktif kayıt koruması|
|Gelir|Özet kartlar, aylık gelir ve oda tipine göre gelir grafikleri|İptal bedeli gelirden çıkarılır.|
|Dışa aktarma|Rezervasyon ve müşteri tabloları CSV dosyasına yazılır.|Dosya Excel'de Türkçe karakterleri bozmadan açılır.|

### 2.3  İşlevsel olmayan gereksinimler

Türkçe geri bildirim, yeniden kullanılabilir işlevler, okunabilir UTF-8 dosyaları ve aynı süreçte eş zamanlı erişim hedeflendi. Masaüstü arayüzü pencere boyutuna göre ölçeklenir ve açık / koyu tema sunar. Mikrofon ve ağ isteğe bağlıdır. Elle giriş her durumda sunulur.

### 2.4  Gereksinimleri karşılayan fonksiyonlar

Her gereksinim, hotel_service.py içindeki bir veya birkaç fonksiyonla karşılanır. Arayüzler bu fonksiyonları çağırır; aynı kural iki kez yazılmaz.

|Gereksinim|Fonksiyon|Arayüzdeki karşılığı|
|---|---|---|
|Uygun oda arama|rooms, occupied, overlaps|Web ana sayfası, masaüstü Yeni Rezervasyon|
|Gece sayısı ve ücret|stay, reserve (gece × fiyat)|Özet ekranı|
|Rezervasyon oluşturma|reserve (önce preview=True, sonra onay)|web_app.book, HotelWindow.confirm|
|Rezervasyon sorgulama|get, find|Web "Rezervasyonum", masaüstü Rezervasyonlar|
|Rezervasyon iptali|cancel|Web ayrıntı sayfası, masaüstü İptal et|
|Rezervasyon güncelleme|reserve (code ile)|Masaüstü Güncelle|
|Rezervasyon ve müşteri arama|search, normalized|Rezervasyonlar ve Müşteriler arama kutusu|
|Oda yönetimi|save_room, delete_room|Oda Yönetimi|
|Müşteri görüntüleme|customer_list|Müşteriler|
|Özet bilgi ve doluluk|stats, movements, calendar|Genel Bakış, Günlük Özet, Doluluk Takvimi|
|Gelir ve istatistik|stats, revenue_report|Gelir ve İstatistik|
|Yönetici girişi|authenticate|Personel girişi, web /login|
|Veri kalıcılığı|DataManager.read, save, transaction|Tüm işlemler|
|Girdi doğrulama|positive, day, customer, stay|Tüm formlar|

## 3  Teknoloji ve katmanlar

|Bileşen|Sorumluluk|Seçim nedeni|
|---|---|---|
|Python ve dataclasses|Room, Customer, Reservation|Alanları açıkça tanımlamak ve kayıtları karşılaştırabilmek|
|Tkinter ve ttkbootstrap|Frame, Treeview, Entry, Combobox, DateEntry ve ileti kutuları|Tek pencerede gezinme, tutarlı tablo görünümü ve iki tema|
|Tkinter Canvas|Doluluk takvimi ve sütun grafikleri|Ek kütüphane kurmadan çizim yapmak|
|Flask ve Jinja|HTTP uçları, oturum ve HTML üretimi|İkinci arayüzün aynı kuralları çağırabilmesi|
|datetime ve secrets|Tarih farkı ve kod seçimi|Ay sonu hesaplarını ve rastgele seçimi standart araçlara bırakmak|
|JSON, pathlib ve RLock|Dosyalar, geçici yazım ve kilit|Küçük veri kümesini sunucu kurmadan saklamak|
|csv ve filedialog|Tabloları Excel'e aktarmak|Standart kütüphane ile yaygın bir biçimde dışa aktarım|
|sounddevice, wave ve requests|Mikrofon kaydı ve ses çözümleme|Masaüstü ve web için ortak sunucu isteği|
|python-dotenv|Yerel ayarları ortamdan okumak|Anahtarı kaynak koddan ayırmak|

### Çağrı zinciri

main.py içindeki main, Flask uygulamasının service nesnesini HotelWindow kurucusuna verir. Flask yerel adreste ayrı iş parçacığında çalışır. Tkinter olay döngüsü ana iş parçacığında kalır. Bir arayüzde yazılan kayıt diğer arayüzde bir sonraki sorgu veya yenilemede okunur.

HotelService girdi doğrulama, rezervasyon, iptal, istatistik ve rapor kurallarını toplar. DataManager dosya yolu, okuma ve kaydetmeyi üstlenir. Servis Tkinter bileşenlerini veya HTTP yanıtlarını tanımaz. Takvim, müşteri listesi ve gelir raporu da serviste hesaplanır; arayüz yalnızca çizer. Bu sayede testler arayüz açmadan aynı kuralları çalıştırabilir.

### Geliştirme sırası

Önce veri alanları ve çakışma koşulu belirlendi. Ardından dosya katmanı ile iki arayüz bağlandı. Sonra sınır değerleri, eş zamanlı kayıt, ekran geçişleri ve Türkçe ad araması sınandı. Son aşamada masaüstü uygulaması personel paneline dönüştürüldü; doluluk takvimi, resepsiyon listesi, müşteri listesi, gelir grafikleri, tablo sıralama ve Excel'e aktarma eklendi.

### Dosyalar ve sorumlulukları

|Dosya|İçerik|
|---|---|
|main.py|Programın başlangıcı. Flask sunucusunu ayrı iş parçacığında başlatır, yönetici penceresini açar.|
|models.py|Room, Customer ve Reservation sınıfları; oda tipleri ve durum sabitleri|
|data_manager.py|DataManager sınıfı: JSON okuma ve yazma, kilit, ilk örnek veriler|
|hotel_service.py|HotelService sınıfı ve doğrulama fonksiyonları: projenin bütün iş kuralları|
|desktop_gui/app.py|HotelWindow sınıfı: Tkinter yönetici paneli; tablo, grafik ve dışa aktarma yardımcıları|
|web_app.py|Flask yolları, oturum ve form güvenliği|
|room_catalog.py|Oda adları, açıklamaları ve fotoğraf listesi|
|voice_service.py|Mikrofon kaydı ve konuşmayı metne çevirme|
|test_hotel.py|15 otomatik test|
|templates/, static/|Web sayfalarının HTML şablonları, stil dosyası ve görseller|

### Nesne yönelimli tasarım

Üç veri sınıfı (Room, Customer, Reservation) ortak Record üst sınıfından kalıtım alır. to_dict nesneyi sözlüğe, from_dict sözlüğü nesneye çevirir; böylece her sınıf JSON'a aynı yolla yazılır. Reservation, içindeki müşteri sözlüğünü Customer nesnesine çevirmek için from_dict yöntemini yeniden tanımlar (override). Customer sınıfındaki name özelliği (@property) ad ve soyadı birleştirir.

Sınıflar @dataclass(frozen=True) ile tanımlandı: bir kayıt oluşturulduktan sonra alanları değiştirilemez. İptal veya güncelleme, dataclasses.replace ile yeni bir nesne üretir ve listede eskisinin yerine koyar. Böylece bir kaydın yanlışlıkla arayüzde değiştirilip dosyaya yazılmaması önlenir.

HotelService, verilere doğrudan dokunmaz; içinde tuttuğu DataManager nesnesini kullanır (bileşim). Testlerde geçici klasörlü bir DataManager verilerek gerçek veriler etkilenmeden aynı kurallar sınanır. HotelWindow, ttkbootstrap'in Window sınıfından kalıtım alır; her sayfa bu sınıfın bir yöntemidir (home, daily, calendar, booking, bookings, customers, rooms, revenue).

### Veri yapıları ve tercih nedenleri

|Yapı|Nerede|Neden seçildi|
|---|---|---|
|Liste|Odalar ve rezervasyonlar (read çıktısı)|Sıralıdır, JSON dizisine birebir karşılık gelir; index ile kayıt yerinde değiştirilir.|
|Küme (set)|occupied sonucu, kullanılmış kodlar, tekil müşteri sayısı|"Bu oda dolu mu?" sorusu tek adımda yanıtlanır, aynı değer iki kez girmez.|
|Sözlük|stats içindeki present, customer_list gruplaması, revenue_report toplamları, JSON satırları|Anahtara göre gruplamak ve toplamak için en doğal yapı|
|Demet (tuple)|Oda tipleri (types)|Değişmemesi gereken sabit liste|
|İç içe liste|calendar ızgarası|Satır oda, sütun gece; arayüz doğrudan ızgara olarak çizer.|
|Queue|Sesli giriş sonucu|Arka plandaki iş parçacığından arayüze güvenli veri aktarımı|

### Temel fonksiyonlar

|Fonksiyon|Görevi|
|---|---|
|authenticate|Kullanıcı adı ve şifreyi denetler.|
|positive, day, customer|Sayı, tarih, ad ve telefon doğrulaması; hatada ValueError fırlatır.|
|stay|Gece sayısını tarihlerden hesaplar, kişi sayısını denetler.|
|overlaps|İki tarih aralığının ortak gecesi olup olmadığını söyler.|
|occupied|Verilen tarihlerde dolu olan oda numaralarını küme olarak döndürür.|
|find|Oda numarasına veya rezervasyon koduna göre kaydı bulur.|
|rooms|Tarih, kişi ve tipe göre uygun odaları listeler.|
|save_room, delete_room|Oda ekler, günceller, siler.|
|reserve|Rezervasyonun ön izlemesini, oluşturulmasını ve güncellenmesini yapar.|
|get, cancel, search|Sorgulama, iptal ve arama|
|stats, movements, calendar, customer_list, revenue_report|Yönetici raporları|
|DataManager.read, save, transaction|Dosya okuma, güvenli yazma ve kilit|
|HotelWindow.show|Sayfa geçişi ve yetki denetimi|

## 4.1  Genel akış

![Müşteri web sitesini, personel masaüstü yönetici panelini kullanır.](assets/flows/general.png)

*Şekil 1. Müşteri web sitesini, personel masaüstü yönetici panelini kullanır.*

### Kararların gerekçesi

Eksik başlangıç dosyaları örnek verilerle oluşturulur. Hatalı biçimdeki dosyalar otomatik olarak örneklerle değiştirilmez; kullanıcı uyarılır. Masaüstünde yanlış şifre girildiğinde kullanıcı giriş ekranında kalır. Çıkış yapan yönetici yeniden giriş ekranına döner.

### Adım adım

1. python main.py çalıştırılır; .env dosyası yoksa örnek ayar dosyasından oluşturulur.
2. DataManager data/ klasörünü hazırlar. rooms.json ve reservations.json yoksa örnek verilerle yazılır, varsa okunur. Dosya bozuksa "Başlatma hatası" kutusu çıkar ve program açılmaz.
3. Flask sunucusu 127.0.0.1:5000 adresinde ayrı iş parçacığında başlar. Bağlantı noktası doluysa uyarı verilir, masaüstü yine açılır.
4. Tarayıcıda müşteri web sitesi, ekranda personel giriş penceresi açılır.
5. Müşteri web sitesinde arar, rezervasyon yapar, sorgular veya iptal eder. Personel giriş yaptıktan sonra yönetim sayfalarına geçer.
6. Pencere kapatılınca program biter; bütün kayıtlar dosyalarda kalır.

## 4.2  Uygun oda arama

![Arama önce geçersiz girdileri ayırır, ardından adayları daraltır.](assets/flows/search.png)

*Şekil 2. Arama önce geçersiz girdileri ayırır, ardından adayları daraltır.*

### Kararların gerekçesi

rooms işlevi dolu oda numaralarını bir kümede toplar. Tek geçişte kapasiteyi ve tip tercihini denetler. Örneğin üç kişilik bir grup için iki kişilik oda boş olsa da listelenmez. Tarihsiz listeleme yalnızca envanteri gösterir.

### Adım adım

1. Girdi: giriş tarihi, çıkış tarihi, kişi sayısı ve isteğe bağlı oda tipi.
2. day tarihleri doğrular; hatalıysa "Geçerli bir tarih girin" mesajı verilir.
3. stay gece sayısını hesaplar. Gece sayısı sıfır veya eksiyse "Çıkış tarihi girişten sonra olmalı", kişi sayısı geçersizse "pozitif tam sayı" hatası verilir.
4. occupied, aktif kayıtlar arasında bu tarihlerle çakışanların oda numaralarını bir kümeye toplar.
5. Her oda için üç koşul denetlenir: tip uyuyor mu, kapasite yeterli mi, oda dolu kümesinde değil mi.
6. Üç koşulu sağlayan odalar, gece sayısı ve toplam fiyatla birlikte listelenir.

## 4.3  Rezervasyon oluşturma

![Ön izleme ve son onay ayrı adımlardır.](assets/flows/booking.png)

*Şekil 3. Ön izleme ve son onay ayrı adımlardır.*

### Kararların gerekçesi

Ön izleme sırasında oda tutulmaz. İki kişi aynı özeti görebilir. Son onayda fiyat veya müsaitlik değişmişse yazma durdurulur. Mevcut kaydı düzenlerken aynı numara korunur ve ücret geçerli oda tarifesine göre yeniden hesaplanır.

### Adım adım

1. Girdi: oda numarası, tarihler, kişi sayısı, ad, soyad ve telefon.
2. customer ad, soyad ve telefonu; stay tarihleri ve kişi sayısını doğrular.
3. Kilit alınır ve dosyalar yeniden okunur; oda numarası bulunamazsa hata verilir.
4. Sırayla kapasite, tarih çakışması ve (onay adımında) fiyat denetlenir.
5. Ön izlemede (preview=True) yalnızca özet döndürülür; dosyaya hiçbir şey yazılmaz.
6. Onayda kullanılmamış bir REZ-2026-XXXX kodu seçilir, toplam = gece × gecelik fiyat hesaplanır, kayıt listeye eklenip dosyaya yazılır.
7. Rezervasyon numarası kullanıcıya gösterilir.

## 4.4  Tarih çakışması

![Tek bir eski kayıtla karşılaştırmanın karar ağacı.](assets/flows/overlap.png)

*Şekil 4. Tek bir eski kayıtla karşılaştırmanın karar ağacı.*

### Kararların gerekçesi

Bu karşılaştırma her aktif kayıt için uygulanır. Tarihlerin eşit olduğu sınırda karşılaştırmalardan biri yanlış olur. İki şart birlikte sağlandığında oda numarası dolu odalar kümesine girer. Güncellemede düzenlenen kaydın kendisi kapsam dışı bırakılır.

### Adım adım

1. Girdi: yeni talebin giriş ve çıkış tarihleri ile karşılaştırılacak eski kayıt.
2. Eski kayıt iptal edilmişse veya güncellenen kaydın kendisiyse atlanır.
3. Yeni giriş eski çıkıştan önce mi? Hayırsa çakışma yoktur.
4. Yeni çıkış eski girişten sonra mı? Hayırsa çakışma yoktur.
5. İki soru da evetse odanın numarası dolu odalar kümesine eklenir ve talep reddedilir.

## 4.5  İptal işlemi

![İptal işlemi geçmişi korur.](assets/flows/cancel.png)

*Şekil 5. İptal işlemi geçmişi korur.*

### Kararların gerekçesi

İptal Edildi durumundaki kayıt listede kalır. Sonraki uygunluk sorgusu, takvim ve gelir hesabı bu kaydı dışarıda bırakır. Bu yöntem, aynı iptal için gelirin iki kez azaltılması riskini önler.

### Adım adım

1. Rezervasyon numarası alınır, find ile aranır; yoksa "bulunamadı" mesajı verilir.
2. Kayıt zaten iptal edilmişse "Rezervasyon zaten iptal edilmiş" mesajı verilir.
3. Kullanıcıdan onay istenir (masaüstünde evet / hayır kutusu).
4. replace ile durumu "İptal Edildi" olan yeni nesne üretilir, listede eskisinin yerine konur ve dosyaya yazılır.
5. Oda o tarihlerde yeniden aramalarda görünür; tutar gelirden düşer.

## 4.6  Yönetici girişi

![Yalnızca doğrulanan kullanıcı yönetim işlemlerine geçer.](assets/flows/login.png)

*Şekil 6. Yalnızca doğrulanan kullanıcı yönetim işlemlerine geçer.*

### Kararların gerekçesi

Masaüstünde her sayfa geçişinde yetki denetlenir; giriş yapılmamışsa yalnızca giriş sayfası açılabilir. Web tarafında yönetim yolları her istekte oturum üzerinden denetlenir. Çıkış işlemi oturum verilerini temizler. Formlar için oturuma özgü istek belirteci kullanılır.

### Adım adım

1. Kullanıcı adı ve şifre alınır (masaüstünde Enter tuşu da girişi başlatır).
2. authenticate kullanıcı adının admin, şifrenin ADMIN_PASSWORD değeri (yerelde admin) olup olmadığını denetler.
3. Bilgiler yanlışsa "Kullanıcı adı veya şifre hatalı." mesajı verilir ve giriş ekranında kalınır.
4. Doğruysa masaüstünde admin bayrağı açılır ve Genel Bakış gösterilir; web tarafında oturuma yönetici işareti yazılır.
5. Çıkış yap düğmesi yetkiyi sıfırlar ve giriş ekranına döner.

## 5  Algoritmalar ve hesaplamalar

### 5.1  Yarı açık tarih aralığı

Giriş gecesi fiyata dahildir. Çıkış günü yeni müşteriye verilebilir. Bu nedenle konaklamayı [giriş, çıkış) biçiminde ele aldık. İki aralık ayrıysa biri diğerinin başladığı anda veya daha önce biter. Bu iki ayrılık olasılığı da gerçekleşmiyorsa ortak gece vardır.

```
start1 < end2 and end1 > start2
```

|Mevcut konaklama|Yeni talep|Sonuç ve gerekçe|
|---|---|---|
|10–15 Kasım|12–17 Kasım|Ret. 12, 13 ve 14 Kasım geceleri ortaktır.|
|10–15 Kasım|15–18 Kasım|Kabul. İlk müşteri 15 Kasım'da çıkar.|
|10–15 Kasım|8–10 Kasım|Kabul. Yeni çıkış eski girişe eşittir.|
|10–15 Kasım|9–16 Kasım|Ret. Yeni aralık eskisini kapsar.|
|10–15 Kasım, iptal|10–15 Kasım|Başka engel yoksa kabul.|

### 5.2  Kapasite, süre ve ücret

İstenen kişi sayısı sıfırdan büyük ve oda kapasitesine eşit veya daha küçük olmalıdır. Tarih nesnelerinin farkındaki gün sayısı gece sayısını verir. İki kişilik 201 numaralı Kaya Kemer Odası için 10–15 Kasım arasındaki beş gece, gecelik 4.200 TL üzerinden 21.000 TL tutar. Ücret oda başınadır. Kişi sayısı fiyatı çarpmaz.

### 5.3  Doluluk ve gelir

Seçilen gün girişe eşit veya daha geç ve çıkıştan önceyse oda doludur. Örnek veride 14 Aralık 2026 için 101, 102 ve 202 numaralı odalar doludur: 3 / 5 × 100 = %60. Oda sayısı sıfırsa oran sıfırdır. Tekil müşteriler aktif kayıtlardaki telefonlara göre sayılır.

Aktif durum iptal edilmemiş kaydı ifade eder. Toplam gelir, geçmiş ve gelecekteki aktif kayıtların tutarlarının toplamıdır. Doluluk göstergesi ise yalnızca seçilen gün içindir.

### 5.4  Raporlar

Yönetici panelindeki raporların tamamı HotelService içinde hesaplanır ve testlerle doğrulanır.

|Rapor|Hesaplama|Kullanılan yapı|
|---|---|---|
|Resepsiyon listesi (movements)|Girişi seçilen güne eşit olanlar girenler, çıkışı eşit olanlar çıkanlardır.|Liste üreteci|
|Doluluk takvimi (calendar)|Her oda ve her gece için o gece kalan aktif rezervasyon bulunur; yoksa boş hücre.|İç içe liste, next()|
|Müşteri listesi (customer_list)|Kayıtlar telefon numarasına göre gruplanır; harcama ve gece yalnızca aktif kayıtlardan toplanır.|Sözlük, setdefault|
|Gelir raporu (revenue_report)|Aya ve oda tipine göre gelir, ortalama konaklama ve en çok kazandıran oda|Sözlük, max()|

Takvimde aynı rezervasyonun ardışık geceleri tek bir çubuk olarak çizilir. Grafiklerde sütun yüksekliği, değerin en büyük değere oranıyla belirlenir. Tablo sıralamasında tutarlar sayıya çevrilir; böylece metin sıralamasındaki "9 > 10" hatası oluşmaz.

### 5.5  Rezervasyon algoritması adım adım

Uygunluk, kapasite, süre ve ücret kontrolleri tek bir fonksiyonda (reserve) ve belirli bir sırayla yapılır:

```
reserve(oda_no, giriş, çıkış, kişi, ad, soyad, telefon):
    müşteri    = customer(ad, soyad, telefon)   # ad ve telefon kuralları
    gece, kişi = stay(giriş, çıkış, kişi)       # çıkış > giriş, kişi > 0
    kilit altında güncel dosyaları oku:
        oda = find(odalar, oda_no)              # yoksa hata
        kişi > oda.kapasite        -> "Kişi sayısı oda kapasitesini aşıyor."
        oda_no in occupied(...)    -> "Oda bu tarihlerde dolu."
        expected != oda.fiyat      -> "Fiyat değişti."
        kod    = kullanılmamış REZ-2026-XXXX
        toplam = gece × oda.fiyat
        ön izleme değilse: listeye ekle, dosyaya yaz
```

Önce ucuz kontroller (yazım hataları) yapılır, ardından dosyadaki güncel durumla ilgili kontroller gelir. Bu ikinci grup kilit altında yapılır: kontrol ile yazma arasında başka bir istek araya giremez. Gecelik fiyat ve toplam tutar rezervasyonun içine kaydedilir; oda fiyatı sonradan değişse de eski rezervasyonun tutarı değişmez. Kod, secrets modülüyle kullanılmamış numaralar arasından rastgele seçilir; böylece sıradaki kod tahmin edilemez.

## 6  Nesneler ve JSON şeması

### 6.1  Veri modeli

Record sınıfının to_dict yöntemi alanları sözlüğe çevirir. from_dict sınıf yöntemi bu sözlükten nesne oluşturur. Reservation, iç içe müşteri sözlüğünü Customer nesnesine dönüştürmek için bu yöntemi özelleştirir. Değişmez veri sınıfları sayesinde iptal işlemi yeni bir nesne üretir.

|Dosya veya alan|Tür|İçerik|
|---|---|---|
|data/rooms.json|Room listesi|Birincil numara, tip, kapasite ve tam TL fiyatı|
|data/reservations.json|Reservation listesi|Kod, müşteri, oda, tarihler, tutar ve durum|
|customer|İç içe sözlük|Ad, soyad ve baştaki sıfırı koruyan telefon metni|
|present|Bellekte sözlük|Oda numarası ile o tarihteki müşteri adını eşler.|

### 6.2  Dosyalardan ilk kayıtlar

Örnek envanter beş kaya odasından oluşur: 101 Tek Kişilik (1 kişi, 2.400 TL), 102 Çift Kişilik (2 kişi, 3.600 TL), 201 Çift Kişilik (2 kişi, 4.200 TL), 202 Aile (4 kişi, 5.800 TL) ve 301 Suit (3 kişi, 8.500 TL).

```
[{"number": 101, "kind": "Tek Kişilik", "capacity": 1, 
  "price": 2400}]
```

```
[{"code": "REZ-2026-0001", 
  "customer": {"first": "Ece", "last": "Kaya", "phone": "05000000000"}, 
  "number": 101, "kind": "Tek Kişilik", "start": "2026-12-12", 
  "end": "2026-12-15", "guests": 1, "price": 2400, "nights": 3, 
  "total": 7200, "status": "Aktif"}]
```

### 6.3  Yazma güvenliği

Kurulumda eksik dosyalar örneklerle hazırlanır. Boş liste geçerli bir dosyadır. Her işlemde RLock kilidi altında güncel dosyalar okunur. Yazım tamamlanınca geçici dosya hedefin yerini alır. Bu koruma aynı Python süreci içindeki iş parçacıkları için geçerlidir. Oda fiyatı değişince geçmiş rezervasyonların kaydedilmiş fiyatı korunur.

### 6.4  İşlemlerden sonra dosyaların güncellenmesi

|İşlem|Fonksiyon|Dosyadaki değişiklik|
|---|---|---|
|Program açılışı|DataManager, read|Dosya yoksa örnekle oluşturulur; varsa okunup nesnelere çevrilir.|
|Yeni rezervasyon|reserve|reservations.json dosyasına yeni satır eklenir.|
|Rezervasyon güncelleme|reserve (code ile)|İlgili satır yerinde değiştirilir, kod aynı kalır.|
|İptal|cancel|Satır silinmez; status alanı "İptal Edildi" olur.|
|Oda ekleme / güncelleme|save_room|rooms.json dosyasına satır eklenir veya satır değişir.|
|Oda silme|delete_room|rooms.json dosyasından satır çıkarılır.|
|Excel'e aktarma|export|Kullanıcının seçtiği CSV dosyası yazılır; JSON dosyaları değişmez.|

Her işlem dosyaları yeniden okuyarak başladığı için bir arayüzde yapılan değişiklik diğer arayüzde bir sonraki işlemde görülür. Dosyalar ensure_ascii=False ve iki boşluk girintiyle yazılır; Türkçe karakterler okunur kalır ve dosya elle de incelenebilir.

## 7  Grafik kullanıcı arayüzü

Masaüstü yönetici paneli Tkinter ve onun üzerine tema katmanı ekleyen ttkbootstrap ile yazıldı. Arayüzde kullanılan Tkinter bileşenleri şunlardır:

|Bileşen|Kullanıldığı yer|
|---|---|
|Frame|Kenar menüsü, kartlar ve form satırları; her sayfa bir çerçeve içinde çizilir.|
|Label|Sayfa başlıkları, özet kartlarındaki sayılar, rezervasyon özeti|
|Entry|Ad, soyad, telefon, oda numarası, kişi sayısı, kapasite, fiyat ve arama kutuları|
|DateEntry|Giriş, çıkış ve gün seçimi; tıklayınca takvim açılır.|
|Combobox|Oda tipi ve rezervasyon durumu seçimi (yalnızca listeden seçilir)|
|Button|Ara, Özeti gör, Onayla, Oda ekle, Güncelle, Sil, İptal et, Excel'e aktar|
|Treeview ve Scrollbar|Oda, rezervasyon, müşteri ve resepsiyon tabloları|
|Canvas|Doluluk takvimi ile aylık ve oda tipine göre gelir grafikleri|
|messagebox|Hata (showerror), bilgi (showinfo) ve onay (askyesno) kutuları|
|filedialog|Excel'e aktarılacak CSV dosyasının yerini seçmek|

Program tek pencereyle çalışır; her işlem için yeni pencere açılmaz. show yöntemi mevcut sayfa çerçevesini kaldırır, kenar menüsünü yeniden kurar ve istenen sayfanın yöntemini çağırır. Aynı yöntem yetkiyi de denetler: giriş yapılmamışsa izin verilen sayfa kümesinde yalnızca giriş sayfası bulunur. Renkler tek bir sözlükten okunur; koyu tema düğmesi bu sözlüğü değiştirip sayfayı yeniden çizer. Yazı ve boşluklar ekran çözünürlüğüne göre ölçeklenir.

## 7.1  Personel girişi

![Masaüstü uygulaması doğrudan personel girişiyle açılır.](assets/screenshots/login.png)

*Şekil 7. Masaüstü uygulaması doğrudan personel girişiyle açılır.*

### Kullanım

Yerel gösterimde kullanıcı adı admin ve şifre admin olarak tanımlıdır. Enter tuşu da girişi başlatır. Başarısız girişte kullanıcı aynı ekranda kalır ve hata kutusu gösterilir.

### İşlem sonucu ve denetim

Bu ortak hesap sınıf içi gösterim içindir. İnternete açık kurulumda ADMIN_PASSWORD ortam değişkeni zorunlu tutulur. Çıkış yap düğmesi yetkiyi sıfırlar ve giriş ekranına döner.

## 7.2  Genel bakış

![Bugünün doluluk kartları ve beş kaya odası.](assets/screenshots/home.png)

*Şekil 8. Bugünün doluluk kartları ve beş kaya odası.*

### Kullanım

Üstteki kartlar bugün boş ve dolu oda sayısını, doluluk oranını, bugün giriş ve çıkış yapacak misafir sayısını gösterir. Her oda kartında bugün dolu mu boş mu olduğu yazar.

### İşlem sonucu ve denetim

Bir oda kartına tıklandığında o oda seçili olarak Yeni Rezervasyon formu açılır.

## 7.3  Günlük özet

![Seçilen günün oda durumu ve resepsiyon listesi.](assets/screenshots/daily.png)

*Şekil 9. Seçilen günün oda durumu ve resepsiyon listesi.*

### Kullanım

Tarih seçilip Göster düğmesine basılır; Bugün düğmesi tarihi bugüne alır. Solda odaların durumu ve konaklayanlar, sağda o gün giriş ve çıkış yapacak misafirler listelenir.

### İşlem sonucu ve denetim

Örnek veride 14 Aralık'ta 5 odanın 3'ü doludur (%60) ve bir giriş vardır. Resepsiyon listesinde bir satıra çift tıklandığında o rezervasyon Rezervasyonlar sayfasında açılır.

## 7.4  Doluluk takvimi

![Beş oda ve on dört gecelik doluluk çizelgesi.](assets/screenshots/calendar.png)

*Şekil 10. Beş oda ve on dört gecelik doluluk çizelgesi.*

### Kullanım

Satırlar odaları, sütunlar geceleri gösterir. Her rezervasyon müşteri adını taşıyan bir çubuktur. Hafta sonu sütunları renklidir, bugün dikey bir çizgiyle işaretlenir. Önceki ve sonraki hafta düğmeleri aralığı yedi gün kaydırır.

### İşlem sonucu ve denetim

Dolu çubuğa tıklandığında o rezervasyon açılır. Boş hücreye tıklandığında o oda ve o gece doldurulmuş yeni rezervasyon formu açılır. İptal edilen kayıtlar takvimde görünmez.

## 7.5  Yeni rezervasyon ve onay

![Tarih ve kişi sayısına göre uygun odalar ile misafir bilgileri.](assets/screenshots/booking.png)

*Şekil 11. Tarih ve kişi sayısına göre uygun odalar ile misafir bilgileri.*

![Özet ekranı giriş ve çıkışı, oda tipini, kişi sayısını ve toplam bedeli gösterir.](assets/screenshots/confirmation.png)

*Şekil 12. Özet ekranı giriş ve çıkışı, oda tipini, kişi sayısını ve toplam bedeli gösterir.*

### Kullanım

Tarihleri ve kişi sayısını girip Uygun odaları ara düğmesine basın. Listeden bir oda seçildiğinde numarası forma geçer. Ad ve soyad elle veya mikrofonla doldurulur. Özeti gör düğmesi kaydetmeden ücreti hesaplar.

### İşlem sonucu ve denetim

Örnekte 201 numaralı odada 24–27 Aralık arası üç gece × 4.200 TL = 12.600 TL hesaplanmıştır. Onayla düğmesi kayıt sırasında uygunluğu ve fiyatı yeniden denetler.

## 7.6  Rezervasyonlar

![Arama, durum filtresi, sıralama ve Excel'e aktarma.](assets/screenshots/bookings.png)

*Şekil 13. Arama, durum filtresi, sıralama ve Excel'e aktarma.*

### Kullanım

Ad, telefon, oda veya kodla arama yapılır; Enter tuşu da aramayı başlatır. Durum kutusu Aktif veya İptal Edildi kayıtlarını süzer. Sütun başlığına tıklandığında tablo o sütuna göre sıralanır, ikinci tıklama sırayı ters çevirir. Alt satırda kayıt sayısı ve aktiflerin toplamı yazar.

### İşlem sonucu ve denetim

Bir satır seçildiğinde bilgiler alt forma aktarılır. Güncelle seçilen numarayı koruyarak oda ve tarihleri tekrar denetler. İptal edilen satırlar soluk gösterilir ve tekrar düzenlenemez. Excel'e aktar düğmesi tabloyu, Türkçe karakterleri koruyan bir CSV dosyasına kaydeder.

## 7.7  Müşteriler

![Telefon numarasına göre gruplanmış müşteri listesi.](assets/screenshots/customers.png)

*Şekil 14. Telefon numarasına göre gruplanmış müşteri listesi.*

### Kullanım

Her müşteri için rezervasyon sayısı, aktif rezervasyon, toplam gece, harcama ve son konaklama tarihi gösterilir. En çok harcayan müşteri en üsttedir. Alt satırda tekrar gelen müşteri sayısı yazar.

### İşlem sonucu ve denetim

Arama için harfler sadeleştirilir; örneğin ISIL yazılarak Işıl bulunabilir. Bir müşteriye çift tıklandığında o müşterinin tüm rezervasyonları açılır.

## 7.8  Oda yönetimi

![Oda listesi, kapasite ve fiyat girişleriyle ekleme, güncelleme ve silme.](assets/screenshots/rooms.png)

*Şekil 15. Oda listesi, kapasite ve fiyat girişleriyle ekleme, güncelleme ve silme.*

### Kullanım

Tablodan oda seçildiğinde form mevcut değerleri alır. Yeni oda için kullanılmayan bir numara girilir. Güncellemede oda numarası sabit kalır.

### İşlem sonucu ve denetim

İki kişilik rezervasyon bulunan odanın kapasitesi bire indirilemez. Aktif rezervasyonu olan oda silinemez. Fiyat güncellemesi yeni aramalarda görünür; eski rezervasyonların fiyatı değişmez.

## 7.9  Gelir ve istatistik

![Özet kartlar, aylık gelir ve oda tipine göre gelir grafikleri.](assets/screenshots/revenue.png)

*Şekil 16. Özet kartlar, aylık gelir ve oda tipine göre gelir grafikleri.*

### Kullanım

Beş örnek kaydın tutarları 7.200, 17.400, 10.800, 25.500 ve 12.600 TL'dir. Toplam 73.500 TL olur. Ortalama konaklama 3 gecedir, en çok kazandıran oda 301 numaralı süittir. Grafikler Tkinter Canvas üzerine çizilir.

### İşlem sonucu ve denetim

İlk kayıt iptal edilirse aktif sayı dörde iner ve gelir 66.300 TL olur. İptal tutarı toplamdan ve grafiklerden yalnızca bir kez düşer.

## 7.10  Web sitesi ve sesli giriş

![Müşterinin kullandığı web sitesi: tarih ve kişi sayısıyla oda arama.](assets/screenshots/web.png)

*Şekil 17. Müşterinin kullandığı web sitesi: tarih ve kişi sayısıyla oda arama.*

![Oda sayfası: fotoğraf galerisi, açıklama ve rezervasyon formu.](assets/screenshots/web_room.png)

*Şekil 18. Oda sayfası: fotoğraf galerisi, açıklama ve rezervasyon formu.*

### Kullanım

Müşteri tarih ve kişi sayısını seçip uygun odaları listeler. Oda sayfasında fotoğraflar, olanaklar, konum ve rezervasyon formu yer alır. Mikrofon düğmesi ad ve soyadı doldurur; son sözcük soyad kabul edilir.

### İşlem sonucu ve denetim

Hata olduğunda ayrı bir hata sayfası açılmaz; uyarı aynı sayfanın üstünde gösterilir ve yazılanlar silinmez. Ses anahtarı varsa kayıt /api/transcribe yoluna gönderilir; yoksa destekleyen tarayıcıda tr-TR ile Web Speech API kullanılır.

## 8  Hata yönetimi ve güvenlik

|Girdi veya olay|Denetleyen|Kullanıcının gördüğü mesaj|
|---|---|---|
|30 Şubat, 2026-13-40 gibi tarih|day|Geçerli bir tarih girin (YYYY-AA-GG).|
|Çıkış tarihi girişle aynı veya önce|stay|Çıkış tarihi girişten sonra olmalı.|
|Kişi, kapasite veya fiyat yerine metin, 0 ya da eksi değer|positive|… pozitif tam sayı olmalı (en çok 9 hane).|
|Rakamlı ad, boş soyad|customer|Ad ve soyadı harflerle girin (en çok 60 karakter).|
|Eksik veya harfli telefon|customer|Telefon 10–15 rakam içermeli.|
|Olmayan oda veya rezervasyon numarası|find|Oda veya rezervasyon bulunamadı.|
|Kapasiteden fazla kişi|reserve|Kişi sayısı oda kapasitesini aşıyor.|
|Dolu tarihlere rezervasyon|reserve, occupied|Oda bu tarihlerde dolu.|
|Özet gösterildikten sonra fiyatın değişmesi|reserve (expected)|Fiyat değişti. Özeti yeniden inceleyin.|
|İptal edilmiş kaydı düzenlemek|reserve|İptal edilen kayıt değiştirilemez.|
|İptal edilmiş kaydı yeniden iptal etmek|cancel|Rezervasyon zaten iptal edilmiş.|
|Var olan numarayla oda eklemek|save_room|Bu oda numarası zaten kayıtlı.|
|Aktif rezervasyonu olan odayı silmek|delete_room|Aktif rezervasyonu bulunan oda silinemez.|
|Kapasiteyi mevcut kaydın kişi sayısının altına indirmek|save_room|Kapasite mevcut rezervasyon için yetersiz.|
|Tablodan satır seçmeden işlem yapmak|selected, rooms|Önce tablodan bir satır seçin. / İşlem yapılacak odayı seçin.|
|Yanlış yönetici bilgisi|authenticate|Kullanıcı adı veya şifre hatalı.|
|Boş tabloyu dışa aktarmak|export|Dışa aktarılacak kayıt yok.|
|Bozuk JSON dosyası|DataManager.read|Veri dosyası bozuk. Yedeği kontrol edin.|
|Süresi dolmuş web formu|protect (CSRF)|Oturum süresi doldu. Sayfayı yenileyin.|
|Mikrofon izni veya ses anahtarı yok|voice_service|Elle giriş kullanılır; web'de tarayıcının ses tanımasına geçilir.|

Hatalar tek bir yerde üretilir: kurallar HotelService içinde ValueError fırlatır ve mesaj, kullanıcının anlayacağı Türkçe cümledir. Arayüzler bu mesajı yalnızca gösterir.

Masaüstünde tüm hatalar tek bir noktada (report_callback_exception) yakalanır ve "İşlem yapılamadı" başlıklı ileti kutusunda gösterilir; beklenmeyen hatalarda genel bir mesaj verilir ve program hiçbir hatada kapanmaz. Web tarafında failure işleyicisi ayrı bir hata sayfası açmaz: uyarı aynı sayfanın üstünde gösterilir ve şifre dışında yazılan bilgiler formda korunur.

### Ses ve kişisel veriler

VOICE_API_KEY yalnızca sunucuda veya yerel Python sürecinde okunur. HTML ve JavaScript anahtarı içermez. Sunucu HTTPS üzerinden seçili modele Türkçe ses gönderir. Mikrofon kullanılırken ses, sağlayıcı veya tarayıcının konuşma hizmeti tarafından işlenebilir.

Yerel .env sürüm takibinden çıkarılmıştır. Paylaşımda yalnızca örnek ayar dosyası kullanılmalıdır. JSON içeriği düz metindir. Gösterimlerde kurgusal kayıtlar kullanılmalıdır. Dört haneli kodla sorgulama, gerçek müşteri verileri için tek başına yeterli kimlik doğrulaması sağlamaz.

## 9  Testler ve bulgular

python -m unittest -v komutu çalıştırıldı. Her test geçici dizinde 5 oda ile 5 örnek kaydı doğruladı; senaryolar için rezervasyon listesi temizlendi. Son koşuda 15 testin tamamı geçti. Testler her gönderimde GitHub Actions ile de çalışır.

|Senaryo|Beklenen|Gerçekleşen|
|---|---|---|
|Çakışma ve sınırlar|10–15 ile 12–17 kesişir. 15–18 uygundur.|Beş çakışma reddedildi. İki bitişik talep kabul edildi.|
|Ön izleme ve fiyat|5 × 4.200 = 21.000 TL|Tutar doğru. Fiyat değişince eski onay reddedildi.|
|Kapasite ve arama|İki kişilik odaya üç kişi giremez.|Ret alındı, dolu oda elendi.|
|Bozuk girdiler|Yazım engellenir.|Geçersiz ad, telefon, sayı, tarih ve numaralar reddedildi.|
|Kalıcılık ve arama|Yeniden açılan kayıt eşittir.|Kod biçimi ve ISIL araması doğrulandı.|
|Oda işlemleri|Yeni fiyat uygulanır. Aktif oda korunur.|4.800 TL okundu. Yinelenen oda, silme ve kapasite düşürme reddedildi.|
|Güncelleme|Kendi kaydı engel olmaz.|Çakışma ve kapasite reddedildi. İki gece 8.400 TL oldu.|
|İptal ve doluluk|Oda açılır ve gelir sıfırlanır.|%20 doluluk sıfırlandı. Yeni kayıt oluşturuldu.|
|Raporlar|Giriş/çıkış, takvim, müşteri grupları ve aylık gelir doğru hesaplanır.|Aynı telefon tek müşteri sayıldı; iptal aylık gelirden düştü.|
|Eş zamanlılık|Aynı oda için tek kabul|Sekiz istekten biri yazıldı.|
|Yetkisiz yönetim|Yanlış şifre reddedilir.|Panel girişe yönlendirdi.|
|Web rezervasyonu|Ön izleme, kayıt ve iptal|Serviste durum değişimi görüldü.|
|Satır içi hata|Kullanıcı aynı sayfada kalır.|Uyarı gösterildi, yazılan ad korundu.|
|Anahtarsız ses|Türkçe tarayıcı yolu seçilir.|İki ayarda da dış istek yapılmadı.|
|Ses yanıtı|Metin ayrıştırılır, anahtar gizlenir.|Taklit yanıt doğru okundu. Anahtar HTML içinde yoktu.|

İlk çalıştırmada ISIL araması başarısız oldu. Unicode ayrıştırması ve noktasız ı dönüşümü eklendikten sonra aynı test geçti. Masaüstü ekranlarının tamamı örnek verilerle açılıp görsel olarak kontrol edildi; takvimden rezervasyona, müşteri listesinden rezervasyonlara geçiş ve koyu tema hatasız çalıştı.

## 10  Sonuç ve değerlendirme

### Elde edilen sonuç

Proje, tarihli oda satışını iki arayüzden yürüten bir uygulamaya dönüştü. Müşteri web sitesinde fiyatı onaylamadan görebiliyor. Personel masaüstü panelinde günün planını, önümüzdeki iki haftanın doluluğunu, müşteri geçmişini ve gelirin aylara ve oda tiplerine dağılımını inceleyebiliyor; tabloları Excel'e aktarabiliyor.

### Karşılaşılan sorunlar

En önemli risk iki kullanıcının aynı boş odayı seçmesiydi. Arama sonucu ile kayıt anı ayrıldı. Dosya kilidi altında son kontrol ve yazım birlikte gerçekleştirildi. İkinci sorun iptal geçmişinin korunmasıydı. Durum alanı ve aktif kayıt filtresi ile raporlar, takvim ve uygunluk hesabı aynı kurala bağlandı. Üçüncü olarak tablolarda tutarların metin gibi sıralanması sorunu, tutarları sayıya çeviren bir sıralama anahtarıyla çözüldü.

Dördüncü sorun arayüzün donmasıydı. Web sunucusu ve beş saniyelik ses kaydı ana iş parçacığında çalışsaydı Tkinter penceresi yanıt vermezdi. Sunucu ve ses kaydı ayrı iş parçacıklarına alındı; ses sonucu Queue ile aktarılıp after yöntemiyle 150 ms aralıklarla okunuyor. Beşinci sorun Türkçe aramaydı: "ISIL" araması "Işıl" adını bulamıyordu. Metin küçük harfe çevrilip ı harfi i yapıldıktan ve aksanlar ayrıştırılıp atıldıktan sonra arama harf farkından etkilenmez oldu.

### Çalıştırma ve dağıtım

```
python -m pip install -r requirements.txt
python main.py
```

Python 3.10 veya üzeri ve Tk gereklidir. Linux sistemlerde python3-tk ve ses kaydı için libportaudio2 gerekebilir. Yerel web adresi http://127.0.0.1:5000 olarak ayarlanmıştır. Dosyalar proje dizininde kalır.

Vercel için api/index.py Flask uygulamasını dışa aktarır. Ortam ayarlarına ADMIN_PASSWORD ve rastgele güçlü bir SESSION_SECRET girilir. Ses için VOICE_API_KEY, VOICE_API_URL ve VOICE_MODEL tanımlanabilir. Sunucusuz örnekler /tmp/otel içinde geçici ve birbirinden bağımsız veri tutar.

### Sınırlılıklar ve sonraki adımlar

Kalıcı çok kullanıcılı dağıtımda işlem destekli ortak veritabanı, kişisel hesaplar ve ikinci doğrulama adımı gerekir. Dört haneli kod alanı 10.000 olasılıkla sınırlıdır. Gelecekte daha uzun erişim anahtarı, tamamlandı durumu ve ödeme takibi eklenebilir.

### Değerlendirme ölçütlerinin karşılanması

|Ölçüt|Projede karşılığı|Rapordaki bölüm|
|---|---|---|
|OOP ve kod organizasyonu|Record kalıtımı, frozen veri sınıfları, HotelService, DataManager, HotelWindow; dosyalara ayrılmış katmanlar|3|
|Müşteri işlemleri ve rezervasyon|Web sitesinde arama, ön izleme, onay, sorgulama ve iptal|2.1, 4.2–4.5, 7.10|
|Yönetici paneli|Giriş, genel bakış, günlük özet, takvim, rezervasyon, müşteri, oda ve gelir sayfaları|2.2, 7|
|Rezervasyon algoritması ve tarih çakışması|overlaps, occupied ve reserve; yarı açık aralık kuralı|4.4, 5.1, 5.5|
|Tkinter arayüzü|Frame, Treeview, Combobox, DateEntry, Canvas, messagebox; tek pencerede sayfa geçişi|7|
|Dosya işlemleri|İki JSON dosyası, kilitli okuma, geçici dosyayla güvenli yazma|6|
|Hata kontrolleri|Her hatalı girdi için Türkçe mesaj, program kapanmaz|8|
|Test|15 otomatik test, GitHub Actions|9|
