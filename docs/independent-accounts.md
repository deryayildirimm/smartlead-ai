# Wix'ten bağımsız üyelik

Hesaplar, şifre özetleri, e-posta doğrulaması, oturumlar ve erişim izinleri Django / PostgreSQL'dedir.
Sayfaların HTML alanları elle yazıldı; Wix Forms veya Wix Members kullanılmaz.
Şifre doğrulama, parola saklama, CSRF ve oturum işlemleri Django'nun yerleşik araçlarını kullanır.

## Çalışan akış

1. `/uye-ol/`: ad, e-posta ve iki şifre alanı. Normal okuyucu oluşturulur; yönetici rolü istemciden alınmaz.
2. E-postadaki doğrulama bağlantısı bir onay sayfası açar. Onay düğmesi POST / CSRF ile adresi doğrular.
   E-posta tarayıcılarının GET isteği hesabı etkinleştirmez. Bağlantı bir saat geçerlidir ve tekrar kullanılamaz.
3. `/giris/`: doğrulanmış e-posta ve şifreyle giriş. Başarılı giriş `/okuma-paneli/` sayfasına gider.
4. Okuyucu kendi tür, süre, gün ve saat tercihlerini kaydeder. Başka bir kullanıcı kimliği göndererek hesap seçemez.
5. `/cikis/`: POST ile oturumu kapatır. `/sifremi-unuttum/` ve `/sifre-degistir/` parola yönetimidir.
6. `/admin/login/`: personel girişi. Normal okuyucu doğru şifreyle de yönetim paneline giremez.

Yeni hesap e-posta doğrulanana kadar okuyucu girişini kullanamaz. Mevcut personelin yönetim girişi korunur.
Eski lead listesi ve dış kimlik kayıtları otomatik doğrulanmaz, birleştirilmez veya üye yapılmaz.
Şifre sıfırlama mevcut oturumları geçersiz kılar; şifre değiştirme sadece kullanılan oturumu korur.
Yeni hesap, tercih kaydı ve e-posta doğrulaması düzenli pasaj gönderimini başlatmaz.

## Yerelde deneme

Backend README'sindeki kurulum ve PostgreSQL adımlarından sonra:

```bash
cd backend
python manage.py migrate
python manage.py runserver
```

`http://127.0.0.1:8000/uye-ol/` adresini aç. Geliştirmede e-postalar terminale yazılır;
terminaldeki doğrulama bağlantısıyla hesabı doğrula. Ardından giriş yapıp planı kaydet,
sayfayı yenile ve çıkış yap. Şifre yenileme bağlantısını da aynı şekilde terminalden açabilirsin.
Bu terminal çıktısını paylaşma: doğrulama / şifre yenileme bağlantıları geçici sırdır.

## Wix bağlantısı ve yayınlama

Üyelik ekranları ayrı bir HTTPS uygulama adresinde çalışır, örneğin `https://app.example.com`.
Bu adres bir yapılandırma örneğidir; henüz bir alan adı veya dağıtım oluşturulmadı.
Wix Studio'daki elle eklediğin **Giriş yap**, **Üye ol** ve **Okuma Planım** butonları sırasıyla
uygulamanın `/giris/`, `/uye-ol/` ve `/okuma-paneli/` yollarına yönlenir.

Giriş ekranı iframe içine alınmaz. Wix sayfasının görünürlüğü güvenlik sınırı değildir:
okuyucu verisi ve korunan sayfa Django'da denetlenir. Oturum çerezi uygulama adresinde kalır.
Wix tarayıcı koduna şifre, oturum belirteci veya yönetici anahtarı eklenmez; CORS açmak gerekmez.
Wix başlığında oturumdaki kullanıcının adını göstermek bu sürümün kapsamına girmez.

Üretim için mevcut Django/PostgreSQL ayarlarına ek olarak:

```dotenv
PUBLIC_BASE_URL=https://app.example.com
DJANGO_ALLOWED_HOSTS=app.example.com
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=YOUR_SMTP_USER
EMAIL_HOST_PASSWORD=YOUR_SMTP_PASSWORD
EMAIL_USE_TLS=true
DEFAULT_FROM_EMAIL=PassagePort <noreply@example.com>
```

Örnek değerleri gerçek sağlayıcı bilgileriyle değiştir. SMTP gönderen adresini sağlayıcıda doğrula.
Üretim ayarları, HTTPS uygulama adresi ve gerçek SMTP olmadan açılmaz.
Bağlantılarda istekten gelen Host başlığı yerine sabit `PUBLIC_BASE_URL` kullanılır.

```bash
python manage.py migrate
python manage.py collectstatic --noinput
DJANGO_SETTINGS_MODULE=passageport.settings.production python manage.py check --deploy
gunicorn passageport.wsgi:application
```

HTTPS ve `/static/` dosyalarını hosting / reverse proxy servis eder.
Uygulamanın socket adresini yalnızca proxy'ye aç. Reverse proxy arkasında `REMOTE_ADDR` tek proxy adresi
olabilir; istemci IP'sini uygulamaya yalnızca güvenilir altyapı aktarmalıdır. Uygulama rastgele
`X-Forwarded-For` başlıklarına güvenmez. E-posta başına 10, bağlantı adresi başına 30 POST / 15 dakika
sınırı PostgreSQL'de tüm worker'lar arasında ortaktır; her üyelik işleminin ayrı sayacı vardır.
Günlük `python manage.py cleanup_auth_attempts` ve `python manage.py clearsessions` çalıştır.
Hız sınırı tablosu e-posta ve bağlantı adresinin anahtarlı özetini saklar.

## Doğrulama sınırı

Otomatik testler kayıt, doğrulama, oturum, yetki ayrımı, CSRF, yönlendirme, şifre yenileme,
oturum iptali, hız sınırı ve okuma planı kaydını kapsar. Eşzamanlı işlemler PostgreSQL CI üzerinde sınanır.
Gerçek SMTP teslimatı, Wix butonları, mobil tarayıcı görünümü ve üretim dağıtımı ayrıca denenmelidir.
Personel MFA, canlı izleme ve yedekleme yayınlama hazırlığının parçalarıdır.

## Bundan sonraki sıra

| Aşama | Bitti sayılacağı nokta |
| --- | --- |
| 1. Üyeliği test ortamında aç | Gerçek e-posta ulaşır; iki farklı hesap birbirinin planına erişemez; Wix butonları çalışır. |
| 2. İlk okumayı göster | Hakları kontrol edilmiş gerçek bir pasaj tür ve süreye göre panelde açılır. |
| 3. E-posta teslimatı | Kullanıcı doğrulanmış adresine kendi planında teslimat alır; duraklatma ve abonelikten çıkış çalışır. |
| 4. Küçük pilot | 5–10 gönüllü okuyucu kayıt ve ilk okuma akışını tamamlar; sorunlar kaydedilip düzeltilir. |
| 5. Genişletme | Kullanım verisine göre chatbot, okuma geçmişi ve ardından puan / rozetler geliştirilir. |
