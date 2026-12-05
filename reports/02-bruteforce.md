# Olay Raporu 02 — SSH Brute Force ve Başarılı Giriş

## Özet
Saldırgan (`attacker`, Kali), kurbanın SSH servisine bir parola listesiyle brute
force uyguladı (`hydra`, 30 satırlık liste, doğru parola 25. satırda). hydra ilk
isabette durdu: çok sayıda başarısızlığın ardından **başarılı bir giriş**. Wazuh
korelasyon kuralı **100120** bunu tek olayda yakaladı. MITRE ATT&CK:
**T1110.001 (Password Guessing)** ve **T1078 (Valid Accounts)**.

## Zaman çizelgesi (UTC)
| Adım | Olay |
|---|---|
| t0 | `attacks/02-bruteforce.sh` çalıştırıldı (`hydra -t 1`, sıralı) |
| t0 + ~sn | Her yanlış parola `Failed password` satırı → 5760 → özel 100122 |
| t0 + ~sn | 8. başarısızlıkta aynı kaynaktan brute force: kural 100123 (seviye 10) |
| t0 + ~sn | 25. deneme doğru: `Accepted password` → built-in 40112'nin çocuğu olarak 100120 (seviye 12) |

## Tespit
- **Kural:** `rules/wazuh/9902-bruteforce.xml`, ID **100120**.
- **Zincir:**
  1. `100122` — her SSH başarısızlığı (5760'ın çocuğu), `srcip` taşır.
  2. `100123` — aynı kaynaktan (`same_source_ip`) **120 saniyede 8** başarısızlık = brute force.
  3. `100120` — built-in `40112` (aynı kaynaktan başarısızlık-sonrası-başarı) tetiklendiğinde,
     aynı kaynak 100123'ü de tetiklemişse (`if_matched_sid` + `same_source_ip`).
- **Eşik gerekçesi:** `docs/decisions/0002-esik-secimi.md`. Kısaca: built-in 40112
  tek bir başarısızlıkta bile tetiklenir (meşru yazım hatasını yakalar). Brute-force
  seviyesine çıkarmak için 8 başarısızlık şartı eklendi; 2 yanlış + 1 doğru yapan
  meşru kullanıcı eşiğin altında kalır ve alarm üretmez.

## False-positive değerlendirmesi
- Parolasını birkaç kez yanlış girip sonra doğru giren kullanıcı: 8 denemenin
  altında kaldığı için 100120'yi tetiklemez (test: `test_scenario_02_typo_no_alert`).
- Otomatik servis hesapları art arda başarısız olup sonra bağlanabilir; bu kaynaklar
  için allowlist (CDB list) düşünülmeli.

## Atlatma yolları
- **Yavaş/dağıtık deneme:** Denemeleri 120 sn penceresine yayarak ya da çok sayıda
  farklı IP kullanarak (`same_source_ip` kaynak başına saydığı için) eşik aşılabilir.
  Azaltma: pencereyi büyütmek, kaynak yerine hedef-kullanıcı başına korelasyon eklemek.
- **Tek denemede doğru parola:** Brute force izi bırakmaz; bu kuralın kapsamı dışı.

## Önlem
- **Parola kimlik doğrulamasını kapatmak** (yalnızca anahtar). Hardened modda uygulandı:
  `HARDENED=1` → `PasswordAuthentication no` (test: `test_bruteforce_fails_when_hardened`).
- Fail2ban benzeri otomatik engelleme; Wazuh active response ile IP null-route (Task 9).
