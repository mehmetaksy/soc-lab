# SOC Lab — Wazuh ile Purple-Team Tespit Laboratuvarı

İzole bir Docker ağında kurulu, tek-node bir [Wazuh](https://wazuh.com) SIEM yığını
ve kasıtlı olarak zafiyetli bir kurban host. Her saldırı senaryosu gerçekten
çalıştırılır, Wazuh'ta özel bir korelasyon kuralıyla tespit edilir ve bir testle
(attack → detection) kanıtlanır. Aynı lab `HARDENED=1` ile sertleştirilmiş modda
çalıştırılabilir; o modda saldırılar başarısız olur.

> ⚠️ **Etik ve kapsam uyarısı.** Bu lab yalnızca eğitim amaçlıdır ve **izole bir lab
> ağında** (`lab_net`, `internal: true`) çalışacak şekilde tasarlanmıştır. İçindeki
> zafiyetli uygulama ve zayıf kimlik bilgileri bilerek güvensizdir. Bu bileşenleri
> internete veya herhangi bir üretim ağına **açmayın**. `.env` içindeki parolalar
> sahte lab test değerleridir.

## Mimari

```
                        127.0.0.1:9200 / :443
                                │
                        ┌───────▼────────┐   publish_net (bridge)
                        │    gateway     │   — yalnızca gateway + port publish
                        │  (socat relay) │
                        └───────┬────────┘
   lab_net (internal: true) ────┼───────────────────────────────────────
     │            │             │              │            │
┌────▼────┐ ┌─────▼─────┐ ┌─────▼─────┐  ┌─────▼────┐ ┌─────▼──────┐
│ victim  │ │wazuh.     │ │wazuh.     │  │ attacker │ │ workstation│
│ (agent, │ │manager    │ │indexer +  │  │ (Kali)   │ │ (temiz     │
│ nginx,  │─▶│(SIEM,     │▶│dashboard) │  │          │ │  kullanıcı)│
│ Flask,  │ │ kurallar) │ │           │  └──────────┘ └────────────┘
│ Suricata│ └─────┬─────┘ └───────────┘
└─────────┘       │ egress_net (bridge) — yalnızca manager (tehdit istihbaratı)
```

- **lab_net** `internal: true`: dışarı çıkış yok. Indexer ve dashboard yalnızca burada.
- **gateway**: internal ağın portlarını publish edemediği için `socat` ile
  `127.0.0.1:9200` (indexer) ve `127.0.0.1:443` (dashboard) içeri yönlendirir.
- **egress_net**: yalnızca `wazuh.manager` internete çıkar (tehdit istihbaratı zenginleştirme).

## Hızlı başlangıç

Gereksinim: Docker Desktop (Apple Silicon/arm64), ~10 GB boş disk, Python 3.13.

```bash
cp .env.example .env          # lab test kimlik bilgileri
make up                       # sertifikaları üret, yığını başlat, sağlık bekle
# Dashboard: https://127.0.0.1  (kendinden imzalı sertifika; admin / .env'deki parola)

python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
make test-pipeline            # boru hattı testleri
make test-detections          # saldırı → tespit testleri

make up-hardened              # aynı lab, tüm düzeltmeler açık
make test-hardening           # saldırıların başarısız olduğunu doğrula

make down                     # durdur
```

## Senaryolar

| # | Senaryo | Saldırı | Tespit (Wazuh) | MITRE |
|---|---------|---------|----------------|-------|
| 1 | Ağ keşfi | `nmap -sS -sV` | 100110 — tek kaynaktan çok sayıda Suricata alarmı | T1046 |
| 2 | SSH brute force + başarılı giriş | `hydra` | 100120 — brute force sonrası aynı kaynaktan başarılı giriş | T1110.001, T1078 |
| 3 | SQL injection | `sqlmap` | 100130/100131 — sqlmap User-Agent ve istek patlaması | T1190 |

Her senaryonun kuralı `rules/wazuh/`, paralel Sigma kuralı `rules/sigma/`, olay raporu
`reports/` altında. Tespitler `tests/test_detections.py` ile kanıtlanır; sertleştirilmiş
modda saldırıların başarısız olduğu `tests/test_hardening.py` ile doğrulanır.

## Dizin yapısı

```
victim/        kurban imajı (SSH, nginx + Flask app, php-fpm, Suricata, Wazuh agent)
app/           kasıtlı zafiyetli Flask uygulaması (SQLi + dosya yükleme) ve birim testleri
attacker/      Kali tabanlı saldırgan; workstation/ temiz kullanıcı host'u
attacks/       senaryo saldırı script'leri
rules/wazuh/   özel Wazuh korelasyon kuralları (99xx, built-in'lerden sonra yüklenir)
rules/sigma/   platformdan bağımsız paralel Sigma kuralları
reports/       her senaryo için olay raporu
tests/         attack→detection ve hardening testleri; pipeline testleri
docs/          plan, tasarım kararları (ADR)
```

## Neden bu proje?

Siber güvenlikte "bir aracı kurdum" demek kolay; zor olan, bir saldırının gerçekten
nasıl bir iz bıraktığını ve o izi güvenilir biçimde nasıl alarma çevireceğini
göstermek. Bu lab, mavi takım tarafının (tespit mühendisliği) ve kırmızı takım
tarafının (saldırıyı çalıştırma) aynı tekrarlanabilir ortamda buluştuğu bir purple-team
çalışması. Benim için amacı üç katmanlı:

1. **Her tespiti kanıtlamak.** Bir kural "çalışıyor" demek yetmez; her senaryoda önce
   saldırıyı çalıştırıp alarmın gerçekten üretildiğini bir testle gösteriyorum
   (TDD mantığı, SOC'a uyarlanmış). Kuralın atlatma yolları ve false-positive'leri
   olay raporunda açıkça yazılı.
2. **Neden'i anlamak.** Her senaryonun bir kavram bölümü ve bir olay raporu var: SYN
   taraması nasıl iz bırakır, brute-force korelasyonu neden tek tek alarmlardan daha
   değerlidir, log tabanlı tespitin sınırı (POST body loglanmaz) nedir.
3. **Hem kırmak hem düzeltmek.** Aynı kod tabanı hem zafiyetli hem sertleştirilmiş
   modda çalışır; saldırının önce başarılı sonra başarısız olduğunu görmek, düzeltmenin
   neden işe yaradığını somutlaştırıyor.

## Lisans / atıf

`wazuh/` altındaki yapılandırmalar [wazuh/wazuh-docker](https://github.com/wazuh/wazuh-docker)
v4.14.11 (GPLv2) temel alınarak uyarlanmıştır. Depoda ayrı bir LICENSE dosyası yoktur.
