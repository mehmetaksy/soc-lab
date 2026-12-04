# Öğrenme Günlüğü

## Task 1: Wazuh stack'i

### ARM uyumluluğu (🤖, 2026-12-04)
- `docker manifest inspect` ile `wazuh-manager`, `wazuh-indexer`, `wazuh-dashboard` ve `wazuh-agent` `4.14.11` imajlarına baktım: hepsi `amd64` + `arm64` yayınlıyor. Apple Silicon'da emülasyon (`platform: linux/amd64`) gerekmiyor.
- `ubuntu:24.04`, `kalilinux/kali-rolling`, `alpine:3.20` de `arm64` destekliyor.
- Sürüm `.env` içinde `WAZUH_VERSION=4.14.11` olarak sabitlendi.

### Olay: Disk doldu (🤖, 2026-12-04)
- **Ne oldu:** İlk açılışta Wazuh Manager'ın *Vulnerability Detection* modülü tüm CVE veritabanını indirip açtı. 6 dakikada 20+ GB yazdı; host diskinde 2,5 GB kaldı.
- **Zincirleme etki:** Disk dolunca macOS, iCloud ile senkronize Masaüstündeki dosyaları "yalnızca bulutta" (dataless) hale getirdi. Docker bu dosyaları okuyamadı (`Input/output error`, `Resource deadlock avoided`); Indexer sertifikalarını okuyamayıp çöktü.
- **Kök neden nasıl bulundu:** Hata mesajı → `ls -lO` ile dosya bayrakları → `compressed,dataless`.
- **Düzeltme:** Vulnerability Detection kapatıldı (`wazuh/config/wazuh_cluster/wazuh_manager.conf`), dosyalar yerele indirildi.
- **Ders:** Bir SIEM bileşenini açmadan önce disk/RAM maliyetini öğren. Kaynak izleme (`docker system df`) kurulumun parçası olmalı.

### Ağ izolasyonu (🤖, 2026-12-04)
- `internal: true` ağdaki container internete çıkamıyor, **ama Docker bu container'ların portlarını host'a da açamıyor**. Deneyle doğrulandı.
- Masquerade'i kapatmak Docker Desktop'ta işe yaramadı (NAT, Docker'ın sanal makinesinde yapılıyor). Bunu da test yakaladı.
- Çözüm: Indexer ve Dashboard yalnızca internal ağda; host'a açılan iki port küçük bir `gateway` (socat) container'ı üzerinden iletiliyor.
- Kısıt artık testle korunuyor: `test_lab_services_have_no_internet`.

## Task 2: Victim, agent ve ilk alarm

### Agent kaydı: "Duplicate agent name" (🤖, 2026-12-04)
- Victim container'ı yeniden oluşturulunca agent aynı adla ("victim") tekrar kayıt olmak istiyor; manager eski kayıt hâlâ bağlı göründüğü için reddediyor.
- Çözüm: manager'da `<auth><force>` ile `disconnected_time enabled="no"`: aynı isimli yeni kayıt, eskisinin durumuna bakmadan onun yerine geçer. Lab için uygun; üretimde ele geçirilmiş bir makinenin başka bir agent'ın yerine geçmesine izin vereceği için dikkatli kullanılır.

### Tek dosya bind mount tuzağı (🤖)
- Docker'da tek bir dosyayı mount edip host'ta `sed -i` gibi dosyayı *yeniden yazan* bir araçla düzenlersen, container eski dosyayı görmeye devam eder (mount eski inode'a bağlı).
- Wazuh manager config'i yalnızca container ilk oluşturulurken kopyalıyor. Config değişince: `docker compose up -d --force-recreate wazuh.manager`.

### Agent'ın ilk açılışta yeniden yüklenmesi: yarış durumu (🤖)
- İlk kayıttan sonra agent, manager'dan paylaşılan config'i (`merged.mg`) alıp kendini yeniden yüklüyor; log okuyucu `auth.log`'u **sondan** açıyor. Bu arada yazılan satırlar hiç gönderilmiyor.
- Belirti: Test, sadece lab yeni kurulduğunda başarısız oluyordu (flaky).
- Çözüm: `victim/agent-ready.sh`: "`merged.mg` var ve log okuyucu ondan sonra başladı" koşulu. `make up` bunu bekliyor.
- Ders: SIEM'de "agent bağlandı" ≠ "loglar toplanıyor". Tespit testleri hazır olma koşulunu açıkça beklemeli.

## Task 3: Zafiyetli Flask uygulaması

### İki zafiyet, tek bayrak (🤖, 2026-12-05)
- **SQL injection (A03):** Zafiyetli modda login sorgusu f-string ile kuruluyor; `admin' --` parola kontrolünü yorum satırına çeviriyor. Hardened modda `?` placeholder'lı parametreli sorgu kullanılıyor — sürücü SQL'i ve veriyi ayrı gönderdiği için girdi sorgunun yapısını değiştiremiyor.
- **Kontrolsüz dosya yükleme + web shell (A04):** Zafiyetli modda uygulama her uzantıyı kabul ediyor, nginx de `/uploads/` altındaki `.php` dosyalarını php-fpm'e iletiyor (kasıtlı yanlış yapılandırma). İkisi birleşince yüklenen bir PHP dosyası çalışıyor. Hardened modda allowlist (`png,jpg,jpeg,gif,pdf`) + nginx `^~ /uploads/` ile php hiç çalıştırılmıyor.
- **Neden blacklist değil allowlist:** Blacklist eksik kalır (`.phtml`, `.php5`, `shell.png.php`, büyük harf `.PHP`). Allowlist yalnızca bilinen-iyi uzantılara izin verir; `test_hardened_allowlist_resists_tricks` bu varyantları kontrol ediyor.
- **Doğrulama (silah kurmadan):** Web shell yerine yalnızca sabit metin yazan zararsız bir PHP dosyasıyla nginx davranışı kanıtlandı — zafiyetli mod çalıştırdı, hardened mod ham sundu.

### Tek bind mount + yeniden yazan editör (tekrar)
- `app/` artık imaja COPY ile giriyor (bind mount değil). Build context repo köküne alındı; `.dockerignore` testleri ve sertifikaları imaj dışında tutuyor.
