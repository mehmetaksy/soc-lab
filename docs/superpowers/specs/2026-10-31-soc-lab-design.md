# SOC Lab — Saldır → Tespit Et → Müdahale Et (Tasarım)

- **Tarih:** 2026-10-31
- **Durum:** Taslak, kullanıcı onayı bekleniyor
- **Sahibi:** Mehmet İzzet Aksoy

## 1. Amaç ve bağlam

### Kullanıcının söyledikleri
- Bilgisayar mühendisliği son sınıf öğrencisi, siber güvenlikte kariyer hedefliyor.
- Mülakatlarda öne çıkaracak ve "bootcamp bitirmiş" seviyesinde geliştirecek bir proje istiyor.
- Proje öğretici ilerlemeli; sonunda her kararın **nedenini** anlatabilmeli.
- Hedef rol henüz net değil → Blue Team / SOC ağırlıklı, **purple team** (saldırı + savunma) yaklaşımı seçildi.
- Zaman: **4–6 hafta, ~10 saat/hafta** (toplam ~40–60 saat).
- Donanım: **Apple Silicon Mac, 16GB+ RAM**.
- SIEM tercihi: **Wazuh** (Türkiye'deki SOC/MSSP ilanlarında yaygın).

### Varsayımlar
- Tek derin proje, birden çok yüzeysel projeden değerlidir.
- Her şey yerelde, izole bir Docker ağında çalışır; dış hedeflere hiçbir saldırı yapılmaz.
- Mevcut `cybermcp` projesindeki (CVE lookup, IP geolocation, hash analizi) kod yeniden kullanılabilir.

### Başarı ölçütleri
1. `docker compose up` ile tüm lab tek komutla ayağa kalkar.
2. En az 3 senaryo (MVP, 4. hafta) / hedefte 4 senaryo için: saldırı script'i, Wazuh kuralı, Sigma kuralı, otomatik test, düzeltme commit'i ve olay raporu mevcuttur.
3. `make test-detections` tüm senaryolar için PASS verir.
4. README; mimari diyagram, hızlı başlangıç, senaryo tablosu ve demo GIF'i içerir.
5. Kullanıcı, mülakat paketindeki sorulara (bkz. §7) notlara bakmadan cevap verebilir.

## 2. Kapsam

### Kapsam içi
- Wazuh tek-node (Manager + Indexer + Dashboard) Docker üzerinde.
- Kurban container: zafiyetli Flask uygulaması + nginx + SSH + Suricata + Wazuh Agent.
- Saldırgan container: Kali Linux (nmap, hydra, sqlmap, curl).
- 4 saldırı senaryosu + 1 opsiyonel (Active Response).
- Özel Wazuh decoder/kuralları ve her senaryo için paralel Sigma kuralı.
- Tespitleri otomatik doğrulayan test altyapısı.
- `cybermcp` tabanlı Wazuh custom integration ile alarm zenginleştirme.
- Öğrenme günlüğü, karar kayıtları (ADR), olay raporları, mülakat paketi.

### Kapsam dışı (README'de "Gelecek çalışmalar" olarak listelenecek)
- Windows VM + Sysmon (ARM Mac'te maliyetli, süreye sığmaz).
- SOAR platformu, ticket sistemi entegrasyonu.
- Bulut dağıtımı.
- Sigma → Wazuh otomatik dönüştürücü (olgun araç yok; Sigma kuralları elle yazılır).

## 3. Mimari

```
┌──────────────── lab_net (izole Docker bridge, internal) ────────────────┐
│                                                                          │
│  [attacker: Kali] ──saldırı──► [victim]                                  │
│                                 - Flask app (gunicorn) arkasında nginx   │
│                                 - OpenSSH (zayıf parolalı lab kullanıcı) │
│                                 - Suricata (victim ağ namespace'inde)    │
│                                 - Wazuh Agent (log toplama + FIM)        │
│                                          │ 1514/tcp                      │
│                                          ▼                               │
│        [wazuh.manager] → [wazuh.indexer] → [wazuh.dashboard]             │
│               │                                                          │
│               └─ alarm → integrations/enricher (Python)                  │
│                          → IP/CVE zenginleştirme → Markdown olay raporu  │
└──────────────────────────────────────────────────────────────────────────┘
```

- Yalnızca Wazuh Dashboard (443) host'a açılır. Saldırgan ve kurban host ağına erişemez (`internal: true` ağ; enricher'ın dış API çağrıları için ayrı bir egress ağı kullanılır).
- Docker Desktop'a 10–12GB RAM ayrılır.

### Bileşenler ve sorumlulukları

| Bileşen | Sorumluluk | Arayüz / bağımlılık |
|---|---|---|
| `app/` | 2 kasıtlı zafiyet: SQLi'li login, kısıtsız dosya yükleme | HTTP (nginx üzerinden); SQLite |
| `victim` imajı | nginx, sshd, Suricata, Wazuh Agent'ı tek container'da çalıştırır | Logları Agent ile manager'a gönderir |
| `attacker` imajı | Saldırı araçları | `attacks/*.sh` script'lerini çalıştırır |
| Wazuh stack | Log ayrıştırma, kural eşleştirme, alarm, dashboard | Resmî `wazuh-docker` single-node |
| `rules/wazuh/` | Özel decoder ve kurallar (ID aralığı 100100–100199) | Manager'a volume ile bağlanır |
| `rules/sigma/` | Her senaryonun SIEM'den bağımsız karşılığı | `sigma check` ile söz dizimi doğrulanır |
| `integrations/enricher/` | Alarm JSON'unu alır, kaynak IP'yi zenginleştirir, rapor üretir | Wazuh `<integration>` mekanizması |
| `tests/` | Saldırıyı tetikler, Wazuh API'sinde beklenen kural ID'sini arar | `make test-detections` |

### Bilinen riskler
1. **ARM desteği:** Wazuh resmî imajlarının arm64 desteği 1. hafta ilk iş doğrulanacak; yoksa Docker Desktop Rosetta emülasyonu (`platform: linux/amd64`) kullanılacak.
2. **Kaynak:** Wazuh Indexer ~4GB heap ister; gerekirse heap 2GB'a düşürülür.
3. **Suricata + container ağı:** Suricata, trafiği görmek için victim'in ağ namespace'ini paylaşmalı (`network_mode: service:victim` veya aynı container). 2. hafta başında doğrulanacak.

## 4. Senaryolar ve tespitler

Her senaryo aynı döngüyü izler:
**Saldır → logu incele → Wazuh + Sigma kuralı yaz → testle doğrula → açığı kapat → olay raporu yaz.**

| # | Senaryo | ATT&CK | Araç | Log kaynağı | Tespit mantığı | Düzeltme |
|---|---|---|---|---|---|---|
| 1 | Keşif: port/servis taraması | T1046 | nmap | Suricata `eve.json` | Aynı kaynak IP'den kısa sürede çok sayıda Suricata scan alarmı → tek yüksek seviyeli korelasyon alarmı | Gereksiz servisleri kapat, yüzeyi daralt |
| 2 | SSH brute force → başarılı giriş | T1110.001 → T1078 | hydra | `auth.log` | Hazır brute force kuralı + **aynı IP'den N başarısız denemeyi izleyen başarılı giriş** korelasyonu | Parola girişini kapat, sadece anahtar |
| 3 | SQL injection ile login bypass | T1190 | sqlmap, elle | nginx access log | SQLi kalıpları + sqlmap User-Agent + kısa sürede yüksek 500 oranı | Parametreli sorgular |
| 4 | Web shell yükleme + komut çalıştırma | T1505.003, T1059.004 | curl | FIM + nginx log | Upload dizininde yeni çalıştırılabilir dosya (FIM) **ve** o dosyaya `cmd=` parametreli istek → kritik alarm | Uzantı allowlist'i, upload'ları webroot dışına taşı |
| 5 (opsiyonel) | Active Response | — | — | Senaryo 2 alarmı | Saldırgan IP'sini otomatik engelle | — |

### False-positive değerlendirmesi
Her kural için README/rapor içinde şu sorular cevaplanır: "Meşru bir kullanıcı bunu tetikler mi?", "Eşik neden bu değer?", "Saldırgan bu kuralı nasıl atlatır?"

### Senaryo başına çıktılar
`attacks/0N-*.sh`, `rules/wazuh/0N-*.xml`, `rules/sigma/0N-*.yml`, `tests/` içinde test, düzeltme commit'i, `reports/0N-*.md`.

## 5. Tespit testleri (detection-as-code)

`make test-detections`:
1. İlgili saldırı script'ini `attacker` container'ında çalıştırır.
2. Wazuh Indexer API'sini, son X saniyede beklenen `rule.id` için sorgular (alarmın oluşması için sınırlı yeniden deneme).
3. Senaryo başına PASS/FAIL yazar; herhangi biri FAIL ise sıfırdan farklı çıkış kodu döner.

Testler idempotent olmalıdır: her çalıştırma bir başlangıç zaman damgası alır ve yalnızca ondan sonraki alarmlara bakar.

## 6. Zenginleştirme (enricher)

- Wazuh `ossec.conf` içinde `<integration>` bloğu: belirli kural seviyesi/ID'ler için `custom-enricher` script'i çağrılır.
- Script, alarm JSON dosyasını okur; `data.srcip` için `cybermcp`'deki IP sorgu fonksiyonlarını, ilgili ise CVE sorgusunu kullanır.
- Çıktı: `reports/auto/<timestamp>-<rule_id>.md` (alarm özeti, ATT&CK tekniği, zenginleştirme sonucu, önerilen aksiyon).
- Lab IP'leri özel (RFC1918) aralıkta olduğu için geolokasyon "internal" döner; demo için yapılandırılabilir bir "simüle edilmiş dış IP" eşlemesi kullanılır ve README'de açıkça belirtilir.
- API hatası veya zaman aşımında rapor yine üretilir, zenginleştirme alanı "erişilemedi" olarak işaretlenir (alarm akışı asla bloklanmaz).

## 7. Zaman çizelgesi ve öğrenme yöntemi

| Hafta | İş | Öğrenilecek kavramlar |
|---|---|---|
| 1 | Compose, Wazuh single-node, Agent'lı victim; ilk SSH logu dashboard'da | SIEM pipeline (topla → ayrıştır → kural → alarm), log formatları, Docker ağları |
| 2 | Flask app + nginx + Suricata; **Senaryo 1** | TCP el sıkışması / SYN tarama, IDS imzaları, decoder'lar |
| 3 | **Senaryo 2**, Wazuh kural sözdizimi, Sigma giriş, test altyapısı | Frekans/korelasyon kuralları, eşik seçimi, detection-as-code |
| 4 | **Senaryo 3** + düzeltme → **MVP** (lab + 3 senaryo + testler + README) | OWASP Top 10, parametreli sorgular, web log analizi |
| 5 | **Senaryo 4** (FIM) + enricher | FIM, olay korelasyonu, Wazuh integration API'si |
| 6 | Raporlar, README, demo GIF, mülakat paketi; zaman kalırsa Senaryo 5 | Incident response raporlama, projeyi anlatma |

### Öğrenme yöntemi
- **Önce kavram, sonra kod:** her adım öncesi "ne / neden / sektörde nasıl" açıklaması.
- **Öğretici değeri yüksek kodu kullanıcı yazar** (kurallar, Flask zafiyetleri ve düzeltmeleri, testler); Claude ipucu verir ve review eder. **Boilerplate** (compose, config) Claude tarafından yazılır ve satır satır açıklanır.
- **Kontrol soruları:** her oturum sonunda 2–3 mülakat tarzı soru ve geri bildirim.
- **`LEARNING.md`:** haftalık "ne öğrendim / neden böyle yaptım / nerede takıldım" günlüğü.
- **`docs/decisions/`:** kısa ADR'ler (ör. "Neden Wazuh?", "Neden kendi zafiyetli uygulamamız?").

### Mülakat paketi (6. hafta)
- 2 dakikalık proje anlatımı.
- STAR formatında 4–5 hikâye.
- Olası 20 soru + cevap taslakları.

## 8. Repo yapısı

```
soc-lab/
├── README.md
├── Makefile
├── docker-compose.yml
├── app/
├── victim/                 # Dockerfile, nginx/sshd/suricata/agent config
├── attacker/               # Dockerfile
├── attacks/
├── rules/wazuh/
├── rules/sigma/
├── tests/
├── integrations/enricher/
├── reports/
├── docs/decisions/
├── docs/superpowers/specs/
└── LEARNING.md
```

## 9. Etik ve güvenlik notları
- Tüm saldırılar yalnızca izole lab ağındaki, kullanıcının kendi container'larına yapılır.
- Zafiyetli uygulama ve zayıf parolalı SSH host'a port açmaz.
- README'de "yalnızca eğitim amaçlı, izole ortamda çalıştırın" uyarısı bulunur.
