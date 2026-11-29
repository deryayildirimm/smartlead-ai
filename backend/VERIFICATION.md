# Bağımsız üyelik doğrulaması — 29 Kasım 2026

- Python 3.12.14 ve Django 5.2.18 ile yerel kontroller çalıştırıldı.
- 74 test geçici SQLite ayarlarıyla geçti; uygulamanın PostgreSQL yapılandırması değiştirilmedi.
  Yerel ortam PostgreSQL için gereken socket işlemlerine izin vermediği için iki eşzamanlılık
  testi bu yerel çalıştırmaya dahil edilmedi. PostgreSQL 16 CI sonucu ayrıca gereklidir.
- `ruff check`, `ruff format --check`, Django sistem kontrolü ve migration farkı kontrolü geçti.
- Okuma panelindeki JavaScript için `node --check` ve `git diff --check` geçti.
- Örnek HTTPS / SMTP üretim ayarları yüklendi. `check --deploy`, sadece mevcut
  HSTS alt alan adı ve preload ayarları için iki uyarı verdi; bunlar alan adı altyapısına göre
  yayınlama sırasında kararlaştırılır. HTTP uygulama adresi ve konsola e-posta gönderen üretim
  yapılandırmaları beklenildiği gibi reddedildi.

## Kapsanan davranışlar

Kayıt normalizasyonu, şifre kuralları, kullanıcı / personel ayrımı, e-posta doğrulaması,
süresi dolmuş ve tekrar kullanılan bağlantılar, giriş / çıkış, harici yönlendirme reddi,
şifre sıfırlama / değiştirme, diğer oturumların iptali, CSRF, hız sınırının kalıcı saklanması
ve kendi okuma planını kaydetme test edildi.

Eski hesap, kitap kataloğu ve okuma ayarları testleri de yerel test çalışmasına dahil edildi.
PostgreSQL eşzamanlı ilk plan kaydı ve eşzamanlı hız sınırı testleri CI için depoda bulunur.

## Bekleyen kontroller

Gerçek SMTP teslimatı, HTTPS dağıtımı, Wix butonlarıyla geçiş ve mobil tarayıcı görünümü
bu ortamda doğrulanmadı. Canlı uygulama ve ana dal değiştirilmedi.

GitHub Actions çalışması görünmeden PostgreSQL testleri geçmiş kabul edilmemelidir.
