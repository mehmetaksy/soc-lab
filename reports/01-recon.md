# Olay Raporu 01 — Ağ Keşfi (Port/Servis Taraması)

## Özet
Saldırgan (`attacker`, Kali) kurban üzerinde bir SYN + servis taraması çalıştırdı
(`nmap -sS -sV -T4 victim`). Suricata çok sayıda IDS imzasını tetikledi; Wazuh
korelasyon kuralı **100110** bunları tek kaynaktan gelen bir tarama olarak
birleştirdi. MITRE ATT&CK: **T1046 (Network Service Discovery)**.

## Zaman çizelgesi (UTC)
| Adım | Olay |
|---|---|
| t0 | `attacks/01-recon.sh` çalıştırıldı (nmap SYN + servis taraması) |
| t0 + ~sn | Suricata `eve.json`'a ET Open imza alarmları yazdı (ör. "ET SCAN ...") |
| t0 + ~sn | Wazuh agent alarmları manager'a iletti; her biri 86601 → 100111 zinciriyle eşleşti |
| t0 + <2 dk | 100111 alarmları eşiği geçince kural **100110** (seviye 10) tetiklendi |

## Tespit
- **Kural:** `rules/wazuh/9901-recon.xml`, ID **100110**.
- **Mantık:** Temel kural 100111 (Suricata alarmı, 86601'in çocuğu) → korelasyon
  kuralı 100110, aynı `src_ip`'ten (`same_field`) **120 saniyede 6** alarm.
- **Eşik gerekçesi:** Tek tek IDS alarmları gürültülüdür ve tek başına eyleme
  değmez. Bir servis taraması saniyeler içinde onlarca imza tetikler, bu yüzden
  "6/120sn" meşru tek tük alarmların üstünde kalır ama gerçek taramanın çok
  altındadır. Sigma karşılığı (`rules/sigma/01-recon.yml`) aynı eşiği event_count
  korelasyonuyla ifade eder.

## False-positive değerlendirmesi
- Yetkili zafiyet taraması (ör. planlı Nessus/OpenVAS) aynı deseni üretir.
  Azaltma: tarayıcı IP'lerini bir allowlist (CDB list) ile hariç tutmak.
- Yük dengeleyici veya keşif araçları çok sayıda bağlantı açabilir; ortamın
  temel (baseline) davranışına göre eşik ayarlanmalı.

## Atlatma yolları
- **Yavaş tarama:** `nmap -T1` veya `--scan-delay` ile alarmları 120 sn penceresine
  yaymak eşiğin altında kalabilir. Azaltma: pencereyi büyütmek ya da düşük-ve-yavaş
  için ayrı, daha uzun zamanlı bir kural eklemek.
- **Parçalı/az portlu tarama:** Daha az imza tetikler. Azaltma: Suricata imza
  kapsamını genişletmek.

## Önlem
- Saldırı yüzeyini küçültmek: yalnızca gereken portları açık tutmak.
- Ağ segmentasyonu ve tarama tespitinde otomatik yanıt (Task 9, opsiyonel).
