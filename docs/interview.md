# Mülakat Paketi — SOC Lab

> Not: Bu dosya Claude tarafından, projedeki gerçek kararlara ve `LEARNING.md`'ye
> dayanılarak hazırlanmıştır. Mülakatta kendi cümlelerinle anlat; ezber okuma.

## 2 dakikalık proje anlatımı

"İzole bir Docker ağında tek-node bir Wazuh SIEM kurdum ve bunun etrafında bir
purple-team tespit laboratuvarı inşa ettim. Dört saldırı senaryosunu — ağ keşfi,
SSH brute force, SQL injection ve web shell — gerçekten çalıştırıyorum, her birini
Wazuh'ta yazdığım özel korelasyon kurallarıyla tespit ediyorum ve her tespiti
'önce saldırıyı çalıştır, alarmın üretildiğini bir testle kanıtla' mantığıyla
otomatik testlere bağladım. Aynı kod tabanı `HARDENED=1` ile sertleştirilmiş modda
da çalışıyor; o modda saldırıların başarısız olduğunu ayrı testlerle doğruluyorum,
yani hem açığı hem düzeltmeyi gösteriyorum. Üstüne, yüksek önemli alarmları kaynak
IP tehdit istihbaratıyla zenginleştiren, fail-open çalışan bir Wazuh integration'ı
ekledim. En çok öğrendiğim şey, bir kuralın `wazuh-logtest`'te çalışmasının onu
canlı daemon'da çalıştığı anlamına gelmediği oldu — korelasyonu her zaman gerçek
alarm akışında doğrulamak gerekiyor."

## STAR hikâyeleri

### 1. Eşik seçimi (brute-force korelasyonu)
- **Durum:** "Brute force sonrası başarılı giriş" kuralı yazıyordum. Wazuh'un hazır
  40112 kuralı tek bir başarısız girişte bile tetikleniyordu.
- **Görev:** Meşru bir kullanıcının 1-2 yazım hatasını alarm üretmeden, gerçek bir
  sözlük saldırısını ise güvenilir biçimde yakalamak.
- **Aksiyon:** 40112 desenine aynı kaynaktan 8 başarısızlık şartı ekledim (OpenSSH'in
  `MaxAuthTries` varsayılanı 6; sıradan kullanıcı bunu aşmaz). Gerekçeyi ve
  false-positive/negative dengesini bir ADR'ye (`docs/decisions/0002-esik-secimi.md`)
  yazdım ve iki testle sabitledim: biri saldırıyı yakalar, biri yazım hatasının
  alarm üretmediğini doğrular.
- **Sonuç:** Eşik artık belgeli ve test korumalı; değişirse testler uyarıyor.

### 2. ARM ve Suricata sorunlarını çözmek
- **Durum:** Apple Silicon (arm64) üzerinde Suricata daemon modunda başlamıyor, ilk
  `make up` ise diski dolduruyordu.
- **Görev:** Lab'ı sınırlı donanımda kararlı çalıştırmak.
- **Aksiyon:** Suricata'nın daemon modunun dosya log çıktısı gerektirdiğini hata
  mesajından çözüp config'e ekledim; hugepages/NUMA uyarılarının zararsız olduğunu
  doğruladım. Diski dolduran şeyin Wazuh Vulnerability Detection'ın 20+ GB'lık CVE
  feed'i olduğunu bulup kapattım. Her tanıyı `LEARNING.md`'ye yazdım.
- **Sonuç:** Yığın ~10 GB RAM ve ~23 GB boş diskle kararlı çalışıyor.

### 3. Fail-open kararı (enricher)
- **Durum:** Alarmları dış bir tehdit-istihbarat API'siyle zenginleştiren bir
  integration yazıyordum.
- **Görev:** Zenginleştirme eklerken SIEM'in çekirdek işini — alarm üretimini —
  asla riske atmamak ve gizliliği korumak.
- **Aksiyon:** Integration'ı fail-open tasarladım: ağ çağrısı başarısız olsa bile
  süreç 0 döner ve 'erişilemedi' etiketli bir rapor yine yazılır. Gizlilik için
  özel/iç IP'leri dış API'ye hiç göndermedim; yalnızca public IP'ler sorgulanıyor.
- **Sonuç:** Zenginleştirme analistin triage'ını hızlandırıyor ama bir API kesintisi
  alarm akışını durduramıyor; kişisel veri dışarı çıkmıyor.

### 4. Düzeltme ile tespiti birlikte test etmek
- **Durum:** Her senaryo için hem bir açık hem de onun düzeltmesi vardı.
- **Görev:** 'Düzelttim' demenin ötesine geçip düzeltmenin gerçekten işe yaradığını
  kanıtlamak.
- **Aksiyon:** `HARDENED` bayrağıyla aynı lab'ı iki modda çalıştırdım. Zafiyetli modda
  saldırının başarılı olup alarmın üretildiğini, hardened modda ise saldırının
  başarısız olduğunu ayrı test paketleriyle doğruladım (ör. web shell hardened modda
  404 döner, `uid=` çıktısı yok).
- **Sonuç:** Her açık için çalışan bir sömürü ve onu kapatan, test edilmiş bir düzeltme.

### 5. logtest ≠ canlı daemon (en teknik ders)
- **Durum:** Korelasyon kuralım `wazuh-logtest`'te tetikleniyor ama çalışan daemon'da
  hiç tetiklenmiyordu.
- **Görev:** Farkı bulmak.
- **Aksiyon:** Bileşenleri tek tek izole ederek daemon'ın `if_sid` + `if_matched_sid` +
  `same_source_ip` üçlüsünü korele etmediğini, ama built-in 40112'nin kullandığı
  `if_group`/`if_matched_group` + `same_source_ip` desenini doğru işlediğini buldum.
  Kuralı bu desene taşıdım.
- **Sonuç:** Kural canlıda çalışıyor; dersi 'korelasyonu her zaman gerçek alarm
  akışında doğrula' olarak kaydettim.

## Sık sorulabilecek sorular (kısa notlar)

- **Decoder vs rule:** Decoder logu alanlara ayırır (srcip, url, status); rule bu
  alanlara göre karar verir ve alarm seviyesi/korelasyonu belirler.
- **Neden indexer en çok RAM kullanır:** OpenSearch tabanlı; JVM heap + indeksleme.
- **POST ile SQLi olsaydı:** Access log POST body'yi loglamaz; yalnızca `POST /login 200`
  görünürdü. Kapatmak için uygulama seviyesi loglama veya WAF.
- **FIM tek başına neden yetmez:** Meşru dağıtım da dosya ekler; yükleme→kullanım
  korelasyonu (100142) bağlamı verir.
- **Rate limit'e takılırsan:** Enrichment'ı yalnızca yüksek-seviye alarmlara sınırla
  (level 12), sonuçları önbelleğe al, gerekirse kendi istihbarat önbelleğini tut.
