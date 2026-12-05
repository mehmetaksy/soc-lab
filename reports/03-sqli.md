# Olay Raporu 03 — SQL Injection (sqlmap)

## Özet
Saldırgan (`attacker`, Kali), web uygulamasının `/login` uç noktasına `sqlmap`
ile otomatik SQL injection taraması yaptı (`--level 2`, GET parametreleri). Tarama
yüzlerce istek üretti; Wazuh kuralları **100130** (sqlmap User-Agent) ve **100131**
(tek kaynaktan sqlmap istek patlaması) tetiklendi. MITRE ATT&CK: **T1190
(Exploit Public-Facing Application)**.

## Zaman çizelgesi (UTC)
| Adım | Olay |
|---|---|
| t0 | `attacks/03-sqli.sh` çalıştırıldı (`sqlmap --ignore-code 401`) |
| t0 + ~sn | nginx access log'a sqlmap User-Agent'lı yüzlerce GET isteği düştü |
| t0 + ~sn | Her istek 100130 (seviye 8) tetikledi |
| t0 + <2 dk | Aynı kaynaktan 8+ istek: kural 100131 (seviye 12) |

## Tespit
- **Kurallar:** `rules/wazuh/9903-sqli.xml`, ID **100130** ve **100131**.
- **Mantık:** Web access log, Wazuh'un web-accesslog decoder'ıyla ayrıştırılır
  (parent 31100). 100130 = 31100'ün çocuğu + `<match>sqlmap</match>` (User-Agent).
  100131 = aynı kaynaktan (`same_source_ip`) 120 saniyede 8 adet 100130.
- **Neden User-Agent'a bakıyoruz:** sqlmap varsayılan User-Agent'ını gizlemez.
  Asıl SQLi payload'ları POST body'de olsaydı access log'da görünmezdi (aşağıya bk.).

## Log tabanlı tespitin sınırı (önemli)
- nginx access log yalnızca **istek satırını** (method, URL, status, User-Agent)
  loglar; **POST body loglanmaz**. Bu senaryoda sqlmap GET kullandığı için payload'lar
  URL'de görünür, ama gerçek bir form POST'u ile yapılan injection access log'da
  yalnızca `POST /login 200` olarak görünür — payload görünmez.
- Bu yüzden payload imzası yerine davranış (sqlmap UA + istek hacmi) tespit edildi.
  Daha sağlam tespit: uygulama seviyesi loglama (sorgu hataları, şüpheli girdi) veya
  bir WAF (ModSecurity) erişim loglarının Wazuh'a beslenmesi.

## False-positive değerlendirmesi
- Yetkili güvenlik taraması (pentest) aynı deseni üretir; tarayıcı IP'leri allowlist'e
  alınmalı.
- User-Agent kolayca değiştirilebilir (`--random-agent`); bu durumda 100130 kaçar,
  ama istek hacmi/4xx patlaması gibi davranışsal kurallar yine yakalayabilir.

## Atlatma yolları
- `sqlmap --random-agent` veya elle yapılan tek payload: 100130'u atlatır. Azaltma:
  URL'deki SQLi imzalarına dayalı built-in kurallar (31103-31106) ve uygulama logu.
- POST tabanlı injection: access log'da görünmez (yukarıya bk.).

## Önlem
- **Parametreli sorgular** (prepared statements). Hardened modda uygulandı:
  `HARDENED=1` → `db.check_login` `?` placeholder kullanır; `admin' --` bypass'ı 401
  döner (test: `test_sqli_bypass_fails_when_hardened`).
- Girdi doğrulama, en az yetki ilkesi, WAF.
