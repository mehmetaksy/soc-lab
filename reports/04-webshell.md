# Olay Raporu 04 — Web Shell Yükleme ve Kullanımı

## Özet
Saldırgan, zafiyetli web uygulamasının yükleme açığını (kontrolsüz dosya yükleme +
nginx'in `/uploads/` altındaki `.php`'yi çalıştırması) kullanarak bir PHP web shell
yükledi ve üzerinden komut çalıştırdı (`?cmd=id` → `uid=33(www-data)`). İki sinyal
birleştirildi: dosya bütünlüğü (FIM) ve web erişim logu. Wazuh **100142** (web shell
onaylandı) tetiklendi. MITRE ATT&CK: **T1505.003 (Web Shell)**, **T1059.004 (Unix Shell)**.

## Zaman çizelgesi (UTC)
| Adım | Olay |
|---|---|
| t0 | SQLi ile login bypass (`admin' --`) → oturum |
| t0 + ~sn | `shell.php` yüklendi → FIM realtime: 554 → **100140** (seviye 10) |
| t0 + ~sn | `GET /uploads/shell-*.php?cmd=id` → **100141** (seviye 10) |
| t0 + ~sn | 100140 ardından 100141 → **100142** (seviye 14) |

## Tespit
- **Kurallar:** `rules/wazuh/9904-webshell.xml`, ID **100140**, **100141**, **100142**.
- **100140 (FIM):** `/srv/app/uploads` realtime izleniyor (`victim/conf/ossec.conf`
  `<syscheck realtime="yes">`). Yeni/değişen dosyanın yolu çalıştırılabilir uzantıya
  (`php|phtml|php5|py|sh|pl`) uyarsa tetiklenir (554/550 üzerine, pcre2 `file` alanı).
- **100141 (web log):** `/uploads/...php?...cmd=` deseni (web parent 31100 + pcre2 regex).
- **100142 (korelasyon):** 100141 (kullanım) + daha önce 100140 (yükleme) = onaylı web
  shell. FIM olaylarında `srcip` olmadığından korelasyon kaynak eşlemesiyle değil
  **olay sırasıyla** yapılır (`if_matched_sid`, same_source_ip yok).

## Neden tek sinyal yetmez
- **Yalnızca FIM:** meşru bir dağıtım da uploads'a dosya ekleyebilir; tek başına
  kullanım bağlamını göstermez. Ayrıca FIM, dosya çalıştırılmadan önce de tetiklenir.
- **Yalnızca web log:** `?cmd=` deseni WAF'siz ortamda gürültülü olabilir ve dosyanın
  gerçekten yüklenmiş bir shell olduğunu kanıtlamaz.
- İkisinin korelasyonu (yükleme → kullanım) yüksek güvenli, düşük false-positive bir sinyal verir.

## False-positive değerlendirmesi
- `test_scenario_04_image_upload_no_alert`: meşru `.png` yüklemesi FIM 554'ü tetikler
  ama 100140'ı (çalıştırılabilir uzantı şartı) tetiklemez → 100142 oluşmaz.
- cmd= parametresi meşru bir uygulamada kullanılıyorsa 100141 gürültü yapabilir; URL
  deseni uploads yoluyla sınırlandırıldı.

## Atlatma yolları
- **`.png` adıyla PHP yükleyip çalıştırmak:** Dosya `.png` uzantılı olursa 100140'ın
  uzantı regex'i kaçar; ancak hardened nginx `/uploads/` altında hiçbir şeyi çalıştırmaz,
  bu yüzden kod çalışmaz. Çift uzantı (`shell.php.png` / `shell.png.php`) için allowlist
  ve içerik (MIME) doğrulaması gerekir.
- **cmd= yerine farklı parametre adı:** 100141 kaçar; FIM 100140 yine yakalar, ama
  korelasyon (100142) oluşmaz. Azaltma: parametre-agnostik davranışsal kurallar.

## Önlem
- **Uzantı allowlist'i + uploads'ta çalıştırmayı kapatmak.** Hardened modda uygulandı:
  app allowlist `.php`'yi reddeder VE nginx `/uploads/` altında php çalıştırmaz
  (test: `test_webshell_fails_when_hardened` → 404, `uid=` yok).
- Yüklenen dosyaları web kökü dışında, çalıştırılamaz bir depoda tutmak; içerik doğrulama.
