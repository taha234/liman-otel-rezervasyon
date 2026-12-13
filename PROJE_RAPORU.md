# Mini Otel Rezervasyon Sistemi

Python Programlama  •  Aralık 2026

Taha Demir  •  Halil Şahin  •  Omar Huseynzade

### Özet

Bir oda farklı tarihlerde farklı müşterilere verilebilir. Bu nedenle oda uygunluğu, her aramada tarih aralığı ve kişi sayısı birlikte değerlendirilerek belirlenir. Çalışmada bu kuralı hem Tkinter hem Flask üzerinden uygulayan küçük ölçekli bir otel sistemi geliştirildi.

Uygulama, onay öncesinde ücreti açıklar, eş zamanlı talepleri sırayla değerlendirir ve iptal geçmişini saklar. Deneylerde aynı oda ve tarih için yapılan sekiz eş zamanlı isteğin yalnızca biri kaydedildi.

### Okuma planı

1–3   Problem, gereksinimler ve yazılım mimarisi
4       Altı karar sürecinin akış şemaları
5–6   Hesaplama kuralları ve dosya yapısı
7       Masaüstü ve web ekranlarında kullanım
8–10 Hata yönetimi, test bulguları ve değerlendirme

## 1  Amaç ve kapsam

### Problem tanımı

Resepsiyon görevlisi aynı odaya iki farklı talep aldığında hangi gecelerin dolu olduğunu bilmelidir. Yalnızca o anki doluluk bilgisiyle gelecek hafta için güvenilir yanıt verilemez. İptal edilen bir talebin oda satışını engellemesi veya gelirde görünmesi de yanlış kararlara yol açar.

Projenin amacı küçük bir otelin oda envanterini, müşteri iletişim bilgilerini ve tarihli rezervasyonlarını tek kaynaktan yönetmektir. Müşteri seçim yapmadan önce seçenekleri karşılaştırabilir. Yönetici seçtiği gün otelde kimin kaldığını görebilir ve fiyatları güncelleyebilir.

### Kullanıcılar ve sınırlar

|Rol|Erişim yolu|Yetki sınırı|
|---|---|---|
|Müşteri|Ana ekrandan müşteri paneli|Odaları inceler, rezervasyon yapar, numarayla sorgular ve iptal eder.|
|Yönetici|Ayrı kullanıcı adı ve şifre denetimi|Envanteri, kayıtları ve müşteri listesini yönetir. Gelir ve doluluk verilerini inceler.|

### Başarı ölçütleri

Aynı oda için kesişen iki aktif konaklama oluşmamalıdır. Çıkış gününde yeni giriş kabul edilmeli ve iptal edilen tarihler yeniden satılabilmelidir. Kayıtlar yerel uygulama kapatılıp açıldığında korunmalıdır. İşlem başarısızsa kullanıcıya düzeltilebilecek neden bildirilmelidir.

Çalışma ders projesi ölçeğindedir. Tahsilat, fatura, yasal kimlik bildirimi ve çok şubeli envanter kapsam dışındadır. Gelir göstergesi aktif rezervasyonların sözleşme tutarını ifade eder.

## 2  Gereksinim analizi

### 2.1  Müşteri işlemleri

|İhtiyaç|Uygulama davranışı|Kabul ölçütü|
|---|---|---|
|Oda seçmek|Numara, tip, kapasite ve gecelik fiyat listelenir.|Seçilen satırın numarası forma geçer.|
|Uygunluk aramak|İki tarih, kişi sayısı ve isteğe bağlı tip alınır.|Kapasitesi düşük veya dolu oda elenir.|
|Konaklama satın almak|Ad, soyad ve telefon denetlenir. Süre ve tutar gösterilir.|Onaydan önce dosyaya yazılmaz. Sonunda tekil kod üretilir.|
|Kaydı izlemek|Numarayla ayrıntılar getirilir.|İptal onayı durumu değiştirir ve oda yeniden uygundur.|

### 2.2  Yönetici işlemleri

|İhtiyaç|Gerçekleştirme|Denetim|
|---|---|---|
|Yetki ayrımı|Ayrı giriş ve çıkış işlemi|Yanlış parola paneli açmaz.|
|Envanter|Oda ekleme, düzenleme, silme|Tekil numara ve aktif kayıt koruması|
|Rezervasyon|Listeleme, ayrıntı, ekleme, düzenleme ve iptal|Düzenlemede diğer kayıtlar yeniden taranır.|
|Müşteri geçmişi|Kod, ad, telefon veya oda ile arama|İptal geçmişi de bulunabilir.|
|Günlük plan|Dolu ve boş odalar ile konaklayanların listesi|Tarih değişince oran yeniden hesaplanır.|
|Gelir|Toplam, aktif ve iptal sayıları ile parasal toplam|İptal bedeli gelirden çıkarılır.|

### 2.3  İşlevsel olmayan gereksinimler

Türkçe geri bildirim, yeniden kullanılabilir işlevler, okunabilir UTF-8 dosyaları ve aynı süreçte eş zamanlı erişim hedeflendi. Mikrofon ve ağ isteğe bağlıdır. Elle giriş her durumda sunulur.

## 3  Teknoloji ve katmanlar

|Bileşen|Sorumluluk|Seçim nedeni|
|---|---|---|
|Python ve dataclasses|Room, Customer, Reservation|Alanları açıkça tanımlamak ve kayıtları karşılaştırabilmek|
|Tkinter ve ttkbootstrap|Frame, Notebook, Treeview, Entry, Combobox ve ileti kutuları|Tek pencerede gezinme ve tutarlı tablo görünümü|
|Flask ve Jinja|HTTP uçları, oturum ve HTML üretimi|İkinci arayüzün aynı kuralları çağırabilmesi|
|datetime ve secrets|Tarih farkı ve kod seçimi|Ay sonu hesaplarını ve rastgele seçimi standart araçlara bırakmak|
|JSON, pathlib ve RLock|Dosyalar, geçici yazım ve kilit|Küçük veri kümesini sunucu kurmadan saklamak|
|sounddevice, wave ve requests|Mikrofon kaydı ve ses çözümleme|Masaüstü ve web için ortak sunucu isteği|
|python-dotenv|Yerel ayarları ortamdan okumak|Anahtarı kaynak koddan ayırmak|

### Çağrı zinciri

main.py içindeki main, Flask uygulamasının service nesnesini HotelWindow kurucusuna verir. Flask yerel adreste ayrı iş parçacığında çalışır. Tkinter olay döngüsü ana iş parçacığında kalır. Bir panelde yazılan kayıt diğer panelde bir sonraki sorgu veya yenilemede okunur.

HotelService girdi doğrulama, rezervasyon, iptal ve istatistik kurallarını toplar. DataManager dosya yolu, okuma ve kaydetmeyi üstlenir. Servis Tkinter bileşenlerini veya HTTP yanıtlarını tanımaz. Bu sayede testler arayüz açmadan aynı kuralları çalıştırabilir.

### Geliştirme sırası

Önce veri alanları ve çakışma koşulu belirlendi. Ardından dosya katmanı ile iki arayüz bağlandı. Son aşamada sınır değerleri, eş zamanlı kayıt, ekran geçişleri ve Türkçe ad araması sınandı.

## 4.1  Genel akış

![Rol seçimi iki ayrı işlem yoluna ayrılır.](assets/flows/general.png)

*Şekil 1. Rol seçimi iki ayrı işlem yoluna ayrılır.*

### Kararların gerekçesi

Şema bir kullanım çevrimini gösterir. Program açık kaldığı sürece ana ekrandan yeni seçim yapılabilir. Eksik başlangıç dosyaları oluşturulur. Hatalı biçimdeki dosyalar otomatik olarak örneklerle değiştirilmez.

## 4.2  Uygun oda arama

![Arama önce geçersiz girdileri ayırır, ardından adayları daraltır.](assets/flows/search.png)

*Şekil 2. Arama önce geçersiz girdileri ayırır, ardından adayları daraltır.*

### Kararların gerekçesi

rooms işlevi dolu oda numaralarını bir kümede toplar. Tek geçişte kapasiteyi ve tip tercihini denetler. Örneğin üç kişilik bir grup için iki kişilik oda boş olsa da listelenmez. Tarihsiz listeleme yalnızca envanteri gösterir.

## 4.3  Rezervasyon oluşturma

![Ön izleme ve son onay ayrı adımlardır.](assets/flows/booking.png)

*Şekil 3. Ön izleme ve son onay ayrı adımlardır.*

### Kararların gerekçesi

Ön izleme sırasında oda tutulmaz. İki kişi aynı özeti görebilir. Son onayda fiyat veya müsaitlik değişmişse yazma durdurulur. Mevcut kaydı düzenlerken aynı numara korunur ve ücret geçerli oda tarifesine göre yeniden hesaplanır.

## 4.4  Tarih çakışması

![Tek bir eski kayıtla karşılaştırmanın karar ağacı.](assets/flows/overlap.png)

*Şekil 4. Tek bir eski kayıtla karşılaştırmanın karar ağacı.*

### Kararların gerekçesi

Bu karşılaştırma her aktif kayıt için uygulanır. Tarihlerin eşit olduğu sınırda karşılaştırmalardan biri yanlış olur. İki şart birlikte sağlandığında oda numarası dolu odalar kümesine girer. Güncellemede düzenlenen kaydın kendisi kapsam dışı bırakılır.

## 4.5  İptal işlemi

![İptal işlemi geçmişi korur.](assets/flows/cancel.png)

*Şekil 5. İptal işlemi geçmişi korur.*

### Kararların gerekçesi

İptal Edildi durumundaki kayıt listede kalır. Sonraki uygunluk sorgusu ve gelir hesabı bu kaydı dışarıda bırakır. Bu yöntem, aynı iptal için gelirin iki kez azaltılması riskini önler.

## 4.6  Yönetici girişi

![Yalnızca doğrulanan kullanıcı yönetim işlemlerine geçer.](assets/flows/login.png)

*Şekil 6. Yalnızca doğrulanan kullanıcı yönetim işlemlerine geçer.*

### Kararların gerekçesi

Masaüstünde yönetici işareti ana sayfada temizlenir. Web tarafında yönetim yolları her istekte oturum üzerinden denetlenir. Çıkış işlemi oturum verilerini temizler. Formlar için oturuma özgü istek belirteci kullanılır.

## 5  Algoritmalar ve hesaplamalar

### 5.1  Yarı açık tarih aralığı

Giriş gecesi fiyata dahildir. Çıkış günü yeni müşteriye verilebilir. Bu nedenle konaklamayı [giriş, çıkış) biçiminde ele aldık. İki aralık ayrıysa biri diğerinin başladığı anda veya daha önce biter. Bu iki ayrılık olasılığı da gerçekleşmiyorsa ortak gece vardır.

```
start1 < end2 and end1 > start2
```

|Mevcut konaklama|Yeni talep|Sonuç ve gerekçe|
|---|---|---|
|10–15 Kasım|12–17 Kasım|Ret. 12, 13 ve 14 Kasım geceleri ortaktır.|
|10–15 Kasım|15–18 Kasım|Kabul. İlk müşteri 15 Kasım’da çıkar.|
|10–15 Kasım|8–10 Kasım|Kabul. Yeni çıkış eski girişe eşittir.|
|10–15 Kasım|9–16 Kasım|Ret. Yeni aralık eskisini kapsar.|
|10–15 Kasım, iptal|10–15 Kasım|Başka engel yoksa kabul.|

### 5.2  Kapasite, süre ve ücret

İstenen kişi sayısı sıfırdan büyük ve oda kapasitesine eşit veya daha küçük olmalıdır. Tarih nesnelerinin farkındaki gün sayısı gece sayısını verir. İki kişilik 201 numaralı oda için 10–15 Kasım arasındaki beş gece, gecelik 1.850 TL üzerinden 9.250 TL tutar. Ücret oda başınadır. Kişi sayısı fiyatı çarpmaz.

### 5.3  Doluluk ve gelir

Seçilen gün girişe eşit veya daha geç ve çıkıştan önceyse oda doludur. Örnek veride 13 Aralık 2026 için 3 / 12 × 100 = %25 bulunur. Oda sayısı sıfırsa oran sıfırdır. Tekil müşteriler aktif kayıtlardaki telefonlara göre sayılır. Aynı telefonu kullanan iki kişi bu metrikte birleşebilir.

Aktif durum iptal edilmemiş kaydı ifade eder. Toplam gelir, geçmiş ve gelecekteki aktif kayıtların tutarlarının toplamıdır. Doluluk göstergesi ise yalnızca seçilen gün içindir.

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

```
[{"number": 101, "kind": "Tek Kişilik", "capacity": 1, 
  "price": 1250}]
```

```
[{"code": "REZ-2026-0001", 
  "customer": {"first": "Ece", "last": "Kaya", "phone": "05000000000"}, 
  "number": 101, "kind": "Tek Kişilik", "start": "2026-12-11", 
  "end": "2026-12-14", "guests": 1, "price": 1250, "nights": 3, 
  "total": 3750, "status": "Aktif"}]
```

### 6.3  Yazma güvenliği

Kurulumda eksik dosyalar örneklerle hazırlanır. Boş liste geçerli bir dosyadır. Her işlemde RLock kilidi altında güncel dosyalar okunur. Yazım tamamlanınca geçici dosya hedefin yerini alır. Bu koruma aynı Python süreci içindeki iş parçacıkları için geçerlidir. Oda fiyatı değişince geçmiş rezervasyonların kaydedilmiş fiyatı korunur.

## 7.1  Ana ekran

![Müşteri ve yönetici yolları burada ayrılır. Web düğmesi aynı otelin tarayıcı arayüzünü açar.](assets/screenshots/home.png)

*Şekil 7. Müşteri ve yönetici yolları burada ayrılır. Web düğmesi aynı otelin tarayıcı arayüzünü açar.*

### Kullanım

Ana ekran ilk açılışta ve oturum kapatıldığında gösterilir. Müşteri paneline giriş için parola istenmez. Yönetim ekranına erişim ayrı bir oturum açma adımı gerektirir.

### İşlem sonucu ve denetim

Ana ekrana dönüldüğünde yönetici yetkisi sıfırlanır. Önceki Frame kaldırıldığı için açıkta ikinci bir yönetim ekranı kalmaz.

## 7.2  Müşteri paneli

![Oda tablosu ve müşteri formu aynı ekrandadır. Alt bölümde numarayla sorgulama yapılır.](assets/screenshots/customer.png)

*Şekil 8. Oda tablosu ve müşteri formu aynı ekrandadır. Alt bölümde numarayla sorgulama yapılır.*

### Kullanım

Tarihleri ve kişi sayısını yazıp Uygun oda ara düğmesine basın. Listeden bir oda seçin. Seçilen numara forma geçer. Listele düğmesi tip seçimini koruyarak tarih filtresini kaldırır.

### İşlem sonucu ve denetim

Ad ve soyadı elle veya mikrofonla doldurun. Telefonu yazın. Örnekte iki kişi için 202 numaralı oda seçilmiştir. Tüm odalar görünürken de rezervasyon öncesinde kapasite ve tarih kontrolü yapılır.

## 7.3  Rezervasyon onayı

![Özet ekranı giriş ve çıkışı, oda tipini, kişi sayısını, gecelik fiyatı ve toplam bedeli gösterir.](assets/screenshots/confirmation.png)

*Şekil 9. Özet ekranı giriş ve çıkışı, oda tipini, kişi sayısını, gecelik fiyatı ve toplam bedeli gösterir.*

### Kullanım

13–15 Aralık aralığı iki gecedir. Gecelik 1.850 TL olan 202 numaralı odanın toplamı 3.700 TL olur. Kullanıcı geri dönerek formu düzeltebilir.

### İşlem sonucu ve denetim

Onayla düğmesi kayıt sırasında uygunluğu yeniden denetler. Başarılı işlem sonunda gösterilen kod sorgulama ve iptal için saklanmalıdır. Örnek ekran kayıt öncesinde alındı.

## 7.4  Yönetici girişi

![Personel adı ve maskelenmiş şifre alanları müşteri işlemlerinden ayrıdır.](assets/screenshots/login.png)

*Şekil 10. Personel adı ve maskelenmiş şifre alanları müşteri işlemlerinden ayrıdır.*

### Kullanım

Yerel gösterimde kullanıcı adı admin ve şifre admin123 olarak tanımlıdır. Bilgiler doğrulanmadan Notebook oluşturulmaz. Başarısız girişte kullanıcı aynı ekranda kalır.

### İşlem sonucu ve denetim

Bu ortak hesap sınıf içi gösterim içindir. İnternete açık kurulumda ADMIN_PASSWORD ortam değişkeni zorunlu tutulur.

## 7.5  Günlük özet

![Yönetici tarih seçerek dolu ve boş oda sayılarını, oranı ve konaklayanları görebilir.](assets/screenshots/dashboard.png)

*Şekil 11. Yönetici tarih seçerek dolu ve boş oda sayılarını, oranı ve konaklayanları görebilir.*

### Kullanım

13 Aralık için 101, 201 ve 301 numaralı odalarda sırasıyla Ece Kaya, Deniz Akın ve İpek Aras kalır. Kalan dokuz oda boştur. Sağdaki Yenile düğmesi yeni tarihle sorguyu tekrarlar.

### İşlem sonucu ve denetim

Örneğin 14 Aralık’ta 101 numaralı odanın ilk konaklaması bitmiştir. Doluluk hesaplanırken o gün bu müşteriye ayrılmaz.

## 7.6  Oda yönetimi

![Oda listesi, kapasite ve fiyat girişleriyle ekleme, güncelleme ve silme düğmelerini birleştirir.](assets/screenshots/rooms.png)

*Şekil 12. Oda listesi, kapasite ve fiyat girişleriyle ekleme, güncelleme ve silme düğmelerini birleştirir.*

### Kullanım

Tablodan oda seçildiğinde form mevcut değerleri alır. Yeni oda için kullanılmayan bir numara girilir. Güncellemede oda numarası sabit kalır.

### İşlem sonucu ve denetim

Örneğin iki kişilik rezervasyon bulunan odanın kapasitesi bire indirilemez. Fiyat güncellemesi kaydedilince müşteri panelinde yeni aramayla görünür.

## 7.7  Rezervasyon yönetimi

![Kayıtlar müşteri, iletişim, tarih, kişi, tutar ve durum bilgileriyle listelenir.](assets/screenshots/bookings.png)

*Şekil 13. Kayıtlar müşteri, iletişim, tarih, kişi, tutar ve durum bilgileriyle listelenir.*

### Kullanım

Bir satır seçildiğinde bilgiler alt forma aktarılır. Yeni kayıt ayrı bir numara üretir. Güncelle seçilen numarayı koruyarak yeni oda ve tarihleri tekrar denetler.

### İşlem sonucu ve denetim

Ayrıntı ve iptal düğmesi durum bilgisini açar. Aktif kayıtta iptal onayı istenir. İptal kaydı geçmişte kalır ve tekrar düzenlenemez.

## 7.8  Müşteri araması

![Yönetici ad, telefon, rezervasyon kodu veya oda numarasının bir bölümünü arayabilir.](assets/screenshots/customers.png)

*Şekil 14. Yönetici ad, telefon, rezervasyon kodu veya oda numarasının bir bölümünü arayabilir.*

### Kullanım

Müşteri görünümü her konaklamayı ayrı satırda tutar. Aynı telefonla yapılan eski ve yeni rezervasyonlar tek aramada incelenebilir. Alan boş bırakılırsa bütün kayıtlar döner.

### İşlem sonucu ve denetim

Arama için harfler sadeleştirilir. Örneğin ISIL yazılarak Işıl bulunabilir. Ekranda ve dosyada özgün Türkçe yazım korunur.

## 7.9  Gelir ve istatistik

![Üst kartlar genel sayıları, tablo ise gelire katkı veren kayıtları gösterir.](assets/screenshots/revenue.png)

*Şekil 15. Üst kartlar genel sayıları, tablo ise gelire katkı veren kayıtları gösterir.*

### Kullanım

Beş örnek kaydın tutarları 3.750, 5.550, 7.950, 11.700 ve 3.750 TL’dir. Toplam 32.700 TL olur. Bu değerler kayıtlardan hesaplanır.

### İşlem sonucu ve denetim

İlk kayıt iptal edilirse toplam kayıt sayısı beş kalır, aktif sayı dörde iner ve gelir 28.950 TL olur. İptal tutarı toplamdan yalnızca bir kez düşer.

## 7.10  Web ve sesli giriş

![Flask müşteri ekranında uygun odalar ve Türkçe sesli ad girişi birlikte gösterilir.](assets/screenshots/web.png)

*Şekil 16. Flask müşteri ekranında uygun odalar ve Türkçe sesli ad girişi birlikte gösterilir.*

### Kullanım

Mikrofon düğmesi ad ve soyadı doldurur. Son sözcük soyad kabul edilir. Birleşik soyadları kullanıcı elle düzeltebilir. Anahtar yoksa destekleyen tarayıcıda tr-TR ile Web Speech API başlar.

### İşlem sonucu ve denetim

Anahtar varsa tarayıcı beş saniyelik kaydı /api/transcribe yoluna gönderir. Sunucu ses sağlayıcısını çağırır. Anahtarsız masaüstü, .env dosyasının nasıl düzenleneceğini açıklar.

## 8  Hata yönetimi ve güvenlik

|Girdi veya olay|Denetim|Kullanıcının gördüğü sonuç|
|---|---|---|
|30 Şubat, eksik tarih|day takvimi doğrular.|Doğru tarih biçimi istenir.|
|Çıkış ≤ giriş|stay gece farkını hesaplar.|Çıkışın daha sonra olması istenir.|
|Eksi sayı veya metin|positive aralık ve rakamları sınar.|Pozitif tam sayı istenir.|
|Boş ad, harfli telefon|customer alanları denetler.|Hatalı alanın kuralı gösterilir.|
|Olmayan oda veya kod|find kaydı arar.|Bulunamadı uyarısı verilir.|
|Aşırı kişi sayısı|Kapasite karşılaştırılır.|Talep reddedilir.|
|Çakışma veya fiyat farkı|Son onayda dosya okunur.|Kayıt yazılmaz ve neden bildirilir.|
|Yinelenen oda|Numara listede aranır.|Ekleme engellenir.|
|Aktif oda silme|Bağlı rezervasyonlar taranır.|Oda korunur.|
|Yanlış yönetici bilgisi|authenticate sınaması|Giriş reddedilir.|
|Mikrofon izni yok|Cihaz veya tarayıcı hatası yakalanır.|Elle giriş kullanılabilir.|

### Ses ve kişisel veriler

VOICE_API_KEY yalnızca sunucuda veya yerel Python sürecinde okunur. HTML ve JavaScript anahtarı içermez. Sunucu HTTPS üzerinden seçili modele Türkçe ses gönderir. Mikrofon kullanılırken ses sağlayıcı veya tarayıcının konuşma hizmeti tarafından işlenebilir.

Yerel .env sürüm takibinden çıkarılmıştır. Paylaşımda yalnızca örnek ayar dosyası kullanılmalıdır. JSON içeriği düz metindir. Gösterimlerde kurgusal kayıtlar kullanılmalıdır. Dört haneli kodla sorgulama, gerçek müşteri verileri için tek başına yeterli kimlik doğrulaması sağlamaz.

## 9  Testler ve bulgular

Python 3.12 ile python -m unittest -v komutu çalıştırıldı. Her test geçici dizinde 12 oda ile 5 örnek kaydı doğruladı. Senaryolar için rezervasyon listesi temizlendi. Son koşuda 13 testin tamamı geçti.

|Senaryo|Beklenen|Gerçekleşen|
|---|---|---|
|Çakışma ve sınırlar|10–15 ile 12–17 kesişir. 15–18 uygundur.|Beş çakışma reddedildi. İki bitişik talep kabul edildi.|
|Ön izleme ve fiyat|5 × 1.850 = 9.250 TL|Tutar doğru. Fiyat değişince eski onay reddedildi.|
|Kapasite ve arama|İki kişilik odaya üç kişi giremez.|Ret alındı, dolu oda elendi.|
|Bozuk girdiler|Yazım engellenir.|Geçersiz ad, telefon, sayı, tarih ve numaralar reddedildi.|
|Kalıcılık ve arama|Yeniden açılan kayıt eşittir.|Kod biçimi ve ISIL araması doğrulandı.|
|Oda işlemleri|Yeni fiyat uygulanır. Aktif oda korunur.|4.800 TL okundu. Yinelenen oda, silme ve kapasite düşürme reddedildi.|
|Güncelleme|Kendi kaydı engel olmaz.|Çakışma ve kapasite reddedildi. İki gece 3.700 TL oldu.|
|İptal ve doluluk|Oda açılır ve gelir sıfırlanır.|%8,3 doluluk sıfırlandı. Yeni kayıt oluşturuldu.|
|Eş zamanlılık|Aynı oda için tek kabul|Sekiz istekten biri yazıldı.|
|Yetkisiz yönetim|Yanlış şifre reddedilir.|Panel girişe yönlendirdi.|
|Web rezervasyonu|Ön izleme, kayıt ve iptal|Serviste durum değişimi görüldü.|
|Anahtarsız ses|Türkçe tarayıcı yolu seçilir.|İki ayarda da dış istek yapılmadı.|
|Ses yanıtı|Metin ayrıştırılır, anahtar gizlenir.|Taklit yanıt doğru okundu. Anahtar HTML içinde yoktu.|

İlk çalıştırmada ISIL araması başarısız oldu. Unicode ayrıştırması ve noktasız ı dönüşümü eklendikten sonra aynı test geçti. Ek canlı denemede Gemini, yapay sesle oluşturulan WAV ve WebM kayıtlarından Mehmet Yılmaz adını doğru çıkardı. Fiziksel mikrofon denenmedi.

## 10  Sonuç ve değerlendirme

### Elde edilen sonuç

Proje, tarihli oda satışını iki arayüzden yürüten bir uygulamaya dönüştü. Müşteri fiyatı onaylamadan görebiliyor. Yönetici ise günün oda planı ile tüm dönem gelirini ayrı inceleyebiliyor. Tkinter üzerinde arama, oluşturma, yönetici girişi, güncelleme ve çıkış akışları çalıştırıldı. Chromium üzerinde arama ve onay özeti denendi. 390 piksel genişlikte iki panelin de sayfa genişliği ölçüldü.

### Karşılaşılan sorunlar

En önemli risk iki kullanıcının aynı boş odayı seçmesiydi. Arama sonucu ile kayıt anı ayrıldı. Dosya kilidi altında son kontrol ve yazım birlikte gerçekleştirildi. İkinci sorun iptal geçmişinin korunmasıydı. Durum alanı ve aktif kayıt filtresi ile raporlar ve uygunluk hesabı aynı kurala bağlandı.

### Çalıştırma ve dağıtım

```
python -m pip install -r requirements.txt
python main.py
```

Python 3.10 veya üzeri ve Tk gereklidir. Linux sistemlerde python3-tk ve ses kaydı için libportaudio2 gerekebilir. Yerel web adresi http://127.0.0.1:5000 olarak ayarlanmıştır. Dosyalar proje dizininde kalır.

Vercel için api/index.py Flask uygulamasını dışa aktarır. Ortam ayarlarına ADMIN_PASSWORD ve rastgele güçlü bir SESSION_SECRET girilir. Ses için VOICE_API_KEY, VOICE_API_URL ve VOICE_MODEL tanımlanabilir. Varsayılan model whisper-1 değeridir. Sunucusuz örnekler /tmp/otel içinde geçici ve birbirinden bağımsız veri tutar. Canlı dağıtım gerçekleştirilmedi.

### Sınırlılıklar ve sonraki adımlar

Kalıcı çok kullanıcılı dağıtımda işlem destekli ortak veritabanı, kişisel hesaplar ve ikinci doğrulama adımı gerekir. Dört haneli kod alanı 10.000 olasılıkla sınırlıdır. Gelecekte daha uzun erişim anahtarı, tamamlandı durumu, ödeme takibi ve aylık gelir grafikleri eklenebilir.
