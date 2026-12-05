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

## Task 4: Suricata ve Senaryo 1 (keşif)

### En büyük tuzak: Wazuh kural dosyası yükleme sırası (🤖/🐞, 2026-12-05)
- **Belirti:** Özel kuralım 100110, built-in Suricata kuralı 86601'e (`if_matched_sid`/`if_sid`) referans verince "Signature ID '86601' was not found" uyarısıyla yok sayıldı. Oysa 86601 çalışma zamanında tetikleniyordu (logtest doğruladı).
- **Kök neden:** Wazuh kural dosyalarını **dosya adına göre** yüklüyor. Dosyam `01-recon.xml`, built-in `0475-suricata_rules.xml`'den önce ("01" < "0475") yükleniyordu; o an 86601 henüz tanımlı değildi. `if_sid`/`if_matched_sid` yalnızca daha önce yüklenmiş kurallara referans verebilir.
- **Çözüm:** Dosyayı `9901-recon.xml` olarak adlandırdım (built-in'ler 0999'a kadar; 99xx hepsinden sonra yükleniyor). Gelecek senaryolar: 9902, 9903, 9904.
- **Ders:** Built-in bir kurala zincirlenen özel Wazuh kuralları, o built-in'den sonra yüklenecek bir dosya adıyla konmalı.

### Korelasyon kuralı tasarımı
- Tek Suricata alarmı eyleme değmez; `frequency`/`timeframe` ile aynı `src_ip`'ten (`same_field`) gelen alarmlar birleştirilerek "tarama" tespiti yapıldı (kural 100110, T1046).
- Temel kural 100111, 86601'in çocuğu; korelasyon kuralı kendi SID'ime (100111) referans veriyor.

### Suricata daemon modu + log (🐞)
- `suricata -D` yalnızca console log ile başlamıyor ("no logging compatible with daemon mode"). Çözüm: suricata.yaml'a `file` log çıktısı eklemek.
- hugepages hataları ARM/Docker'da zararsız; Suricata yine de paketleri işliyor.

### sigma check ve MITRE verisi (🐞)
- `sigma check` MITRE ATT&CK verisini HTTPS ile indiriyor; macOS Python'da sistem CA paketi yok → `CERTIFICATE_VERIFY_FAILED`. Çözüm: `SSL_CERT_FILE`'ı certifi paketine yönlendirmek (Makefile `lint-sigma`).
- Eski `count() by` agregasyon sözdizimi kaldırılmış; modern Sigma `correlation` (event_count) kullanılıyor.

## Task 5: SSH brute force ve başarılı giriş (en çok ders çıkan görev)

### Canlı daemon ≠ wazuh-logtest korelasyonda (🐞, en kritik)
- **Belirti:** `if_sid 5715` + `if_matched_sid 5763` + `same_source_ip` kuralı `wazuh-logtest`'te tetikleniyor ama çalışan daemon'da HİÇ tetiklenmiyor.
- **Kök neden:** Çalışan analysisd, `if_sid` + `if_matched_sid` + `same_source_ip` üçlüsünü doğru korele etmiyor. `if_sid`'siz saf frequency korelasyonu (`if_matched_sid` + `same_source_ip`) VE `if_group`/`if_matched_group` + `same_source_ip` ise çalışıyor (built-in 40112 bunu kullanıyor). logtest basitleştirilmiş motorla çalıştığı için farkı gizliyor.
- **Ders:** Korelasyon kurallarını her zaman çalışan daemon'da (alerts.json) doğrula, yalnızca logtest'e güvenme.

### Built-in 40112'yi yeniden keşfetmek
- Başarısızlık-sonrası-başarı (aynı kaynak) tespiti Wazuh'ta zaten var: **40112** (`if_group authentication_success` + `if_matched_group authentication_failures` + `same_source_ip`). Ama eşiksiz — tek başarısızlıkta tetiklenir, meşru yazım hatasını yakalar.
- Çözüm: 40112'nin çocuğu + kendi brute-force kuralım 100123'e (`same_source_ip` ile 8 başarısızlık) `if_matched_sid` + `same_source_ip`. Böylece yalnızca gerçek brute force sonrası başarı yakalanır.
- Başarı olayı, aynı kaynaktan önceki başarısızlıklar varsa temel 5715 yerine composite (40112/100120) kuralını tetikler. Bu yüzden "temiz giriş" testi (`test_ssh_login_is_ingested`) saldırgandan değil, temiz bir host'tan (workstation) çalıştırılmalı.

### frequency semantiği
- `if_group`/`if_matched_group` korelasyon kuralında `frequency`, EŞLEŞEN grubun sayısı değil, KURALIN KENDİSİNİN kaç kez tetiklendiğidir. Başarı tek olduğundan `frequency=8` kuralı hiç tetiklemez. Eşik için ayrı bir frequency kuralı (100123) gerekti.

### Diğer
- **rsyslog** tekrarlı satırları "message repeated N times" olarak birleştiriyor; `$RepeatedMsgReduction off` ile her deneme ayrı loglanıyor (brute-force hacmi gizlenmesin).
- **hydra -t 1** (sıralı): paralel (`-t 4`) tarama, başarı olayının başarısızlıklardan önce işlenmesine yol açıp korelasyonu bozabiliyor.
- **Başarısız SSH girişi** bu Wazuh sürümünde 5716 değil **5760**; brute force **5763**.
- **Sigma:** korelasyon `type: temporal_ordered`; taktik etiketi `attack.credential-access` (alt çizgi değil tire).

## Task 6: SQL injection (sqlmap) → MVP

### sqlmap 401'de duruyor (🐞)
- **Belirti:** `/login` baseline isteği 401 (geçersiz kimlik) dönünce sqlmap "not authorized (401)" deyip HİÇ payload göndermeden duruyor; access log'a tek satır düşüyor.
- **Çözüm:** `sqlmap ... --ignore-code 401`. Sonra 847 istek gönderdi; 100130 (737) ve 100131 (106) tetiklendi.

### Web access log tespitinin sınırı
- Wazuh web-accesslog decoder'ı yalnızca method, URL, status, srcip çıkarır; **User-Agent'ı decode etmez** → UA'yı `<match>sqlmap</match>` ile yakaladım (parent 31100'ün çocuğu).
- **POST body loglanmaz.** sqlmap GET kullandığı için payload URL'de görünür; gerçek bir form POST injection'ı access log'da yalnızca `POST /login 200` olur. Bu yüzden tespit imza değil davranış (UA + hacim) tabanlı — rapor ve ❓ bunu vurguluyor.

### GET parametreli login
- sqlmap'in GET taraması için `/login` GET query parametrelerini de işliyor (app/app.py); `test_login_get_params_processed` + `test_login_get_sqli_bypass_when_vulnerable` eklendi.

### Sigma
- `logsource: category: webserver`; alanlar `c-useragent`, `c-ip`; taktik etiketi `attack.initial-access` (tire).

## Task 7: Web shell ve FIM

### Kural alan sözdizimi (🐞)
- `<field name="file">` OS_Regex alternation `(php|phtml)` desteklemez → "Syntax error on tag 'file'". Çözüm: `type="pcre2"`.
- `url` STATİK bir alan; `<field name="url" type="pcre2">` → "Field 'url' is static". Çözüm: `<regex type="pcre2">` ile tam loga eşlemek.

### FIM reprodüksiyonu
- Realtime FIM: yeni dosya → 554, değişen → 550, aynı içerik → alarm yok. Testler tekrar çalıştığından sabit ad (shell.php) ikinci koşuda 550 veriyordu. Çözüm: saldırı scriptleri **benzersiz dosya adı** (`shell-$$-$RANDOM.php`) kullanıyor → her koşuda 554.
- FIM olaylarında `srcip` yok → web shell yükleme (100140) ile kullanım (100141) korelasyonu `same_source_ip` ile değil, olay sırasıyla (`if_sid 100141` + `if_matched_sid 100140`, same-source yok — canlıda çalışan desen).

### Çift sinyal korelasyonu
- Yalnızca FIM ya da yalnızca web log tek başına zayıf; yükleme→kullanım korelasyonu (100142, seviye 14) yüksek güvenli sinyal. Meşru .png yüklemesi 554'ü tetikler ama uzantı şartı nedeniyle 100140'ı tetiklemez.

## Task 8: cybermcp tabanlı alarm zenginleştirme (enricher)

### Wazuh integration mekanizması
- Seviye >= `<level>` alarmlar için Wazuh, `/var/ossec/integrations/custom-<name>` scriptini alarm JSON dosyası (argv[1]) ile çağırır. `<integration>` bloğu ossec.conf'a eklenir; integratord "Enabling integration for: 'custom-enricher'" loglar.
- Script dosyaları bind-mount ile `/var/ossec/integrations/`'e kondu; manager'da `/usr/bin/python3` (3.9) var.
- `intel.py` cybermcp'den taşındı ama `requests` yerine **stdlib urllib** kullanıldı (manager container'ına ek paket gerekmesin).

### Fail-open ve gizlilik
- `main()` her durumda 0 döner ve hata olsa bile rapor yazar ("erişilemedi") — alarm akışı asla bloklanmaz.
- **Gizlilik:** Özel/iç IP'ler (`ipaddress.is_private`) dış API'ye HİÇ gönderilmez ("internal"). Yalnızca public IP'ler sorgulanır; lab'da bu yalnızca sim_ips.json'daki simüle Tor çıkış IP'sidir (185.220.101.1). Kullanıcının gerçek IP'si veya kişisel verisi dışarı çıkmaz. Bu, CLAUDE.md gizlilik kuralıyla uyumlu.
- Lab container IP subnet'i (`172.18`–`172.24`) her tam recreate'te değişir; sim_ips.json birkaç olası attacker IP'sini içerir.

### Entegrasyon testi
- `wait_for_file` (tests/lab.py) mtime tabanlı; `reports/auto/<ts>-<rule_id>.md` dosyasını bekler. Brute force 100120 üretince enricher raporu yazılıyor.
