# ADR 0002 — Brute-force korelasyonunda eşik seçimi

- **Durum:** Kabul edildi (2026-12-05)
- **Bağlam:** Senaryo 2, kural 100120.

## Karar
"Başarılı giriş sonrası brute force" tespitinde eşik **aynı kaynaktan 120 saniyede
8 başarısız giriş** olarak belirlendi (built-in 40112 desenine bir frequency şartı
eklenerek, özel kural 100123 üzerinden).

## Gerekçe
- **Neden built-in 40112 yetmez:** 40112 tek bir başarısızlık + başarı (aynı kaynak)
  ile tetiklenir. Meşru bir kullanıcının 1-2 yazım hatası bunu tetikler → yüksek
  false-positive. Senaryo gereği meşru yazım hatası alarm üretmemeli.
- **Neden 8:** OpenSSH'in `MaxAuthTries` varsayılanı 6; sıradan bir kullanıcı tek
  oturumda 6'dan fazla denemez. 8, meşru hatanın (≤ birkaç deneme) belirgin şekilde
  üstünde, gerçek bir sözlük saldırısının (onlarca-yüzlerce) çok altındadır.
- **False negative dengesi:** Saldırgan denemeleri yavaşlatır ya da IP değiştirirse
  eşik aşılabilir (raporun "Atlatma yolları" bölümü). Eşiği düşürmek false-positive'i
  artırır; 8 pratik bir orta nokta.
- **Pencere (120 sn):** Otomatik araçlar (hydra vb.) saniyeler içinde onlarca deneme
  yapar; 120 sn hem hızlı hem orta hızlı saldırıları yakalar, meşru oturum tekrarını
  yakalamaz.

## Sonuçlar
- `test_scenario_02_bruteforce_success` ve `test_scenario_02_typo_no_alert` bu eşiği
  doğrular. Eşik değişirse iki test de gözden geçirilmeli.
