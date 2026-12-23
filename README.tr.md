# Internship Agent

MVP: Python + OpenAI API + Brave Search API + n8n + SQLite + iCloud IMAP/SMTP + Docker. Türkiye saatine göre 7/24 çalışmak üzere tasarlandı. Gerçek iş ilanları ve iCloud hesabıyla uçtan uca bağlantı testi bu paket hazırlanırken yapılmadı. Yerel dry-run testleri mevcut.

## Mimari

- `scan`: her dakika çalıştırılır; public ATS kaynaklarını varsayılan 5 dakikada bir, Brave arama sorgularını 5 dakikada bir (sırayla) kontrol eder. İşlenmemiş adaylar SQLite kuyruğundan alınır. Çakışan scan tetiklemeleri atlanır. Arama API limitlerine göre aralıkları artır.
- `digest`: Türkiye saatiyle her saat başı çalışır. Saat sınırından önce tamamlanan ve henüz raporlanmayan yeni sonuçları tek e-postada toplar. Saat başında bitmemiş analiz bir sonraki rapora kalır. Boş rapor gönderilmez. Sunucu kapalıysa plan aksar; sonraki çalışmada henüz raporlanmamış işler toplanabilir.
- iCloud: başvuru mesajı IMAP `APPEND` ile yalnızca Drafts klasörüne kaydedilir. SMTP kodunun tek alıcısı `OWNER_EMAIL ile belirlenen hesap` olan saatlik onay raporudur. Şirketlere mail gönderen endpoint veya otomatik LinkedIn mesajı yoktur.
- OpenAI: CV PDF metnini okur, iletişim bilgilerini mümkün olduğunca ayıklar, uygunluğu yapılandırılmış skorla değerlendirir, şirkete özel metinler oluşturur. Skor işe alınma olasılığı değildir. Varsayılan eşik 75. AI kararı kesin kabul sayılmaz.
- CV ve cover letter gerçek PDF ekleridir. iCloud üzerinde kaydedilen MIME ekleri mümkün olduğunda tekrar okunup doğrulanır. Belirsiz IMAP/SMTP hatasında otomatik kör tekrar yapılmaz; `draft_unknown` veya `unknown_check_manually` durumunu kontrol et.

## Hızlı başlangıç (Mac / Linux)

1. Docker Engine/Desktop ve Compose kurulu olmalı.
2. Bu klasöre gir. CV'ni `data/cv.pdf` adıyla koy (güncel CV). CV'yi git'e koyma.
3. `cp .env.example .env` çalıştır. `.env` dosyasında:
   - `OPENAI_API_KEY`: kendi API anahtarın, API ücretlendirmesi ChatGPT aboneliğinden ayrıdır.
   - `BRAVE_API_KEY`: halka açık web araması (LinkedIn postları, Erasmus siteleri, HR profesyonel profilleri) için. Yoksa sadece ATS ve manuel girdiler çalışır.
   - `OWNER_EMAIL`, `ICLOUD_EMAIL`, `APPROVAL_EMAIL`: kendi aynı iCloud adresinle doldur; `CANDIDATE_NAME`: adın.
   - `ICLOUD_APP_PASSWORD`: Apple hesabında **ayrı bir uygulamaya özel parola** üret. Normal Apple ID parolanı kullanma. ChatGPT'ye daha önce bağladığın iCloud erişimi bu bağımsız Docker uygulamasına otomatik devrolmaz. Parolaları sohbet, GitHub veya n8n workflow dosyasında paylaşma.
   - `AGENT_TOKEN`: `openssl rand -hex 32` ile üret.
   - İlk testte `LIVE_MAIL=false`, `INTERNAL_SCHEDULER=true` bırak. Dry-run gerçek mail göndermez, `data/outbox/` altında `.eml`, `data/digests/` altında metin raporu üretir. Canlıya geçerken dry-run kayıtları yeni ilanlarla karışmasın: konteynerleri durdur, `agent.sqlite3` ve varsa `-wal`/`-shm` dosyalarını ayrı bir yedek dizine taşı, dry-run çıktılarını arşivle, sonra `LIVE_MAIL=true` yap. Önce test çıktısını denetle.
4. `docker compose up -d --build`
5. `curl http://localhost:8000/health` ile CV ve arama ayarını kontrol et. `docker compose logs -f agent` ile hataları izle.
6. İstersen manuel bir dry-run başlat: `curl -X POST -H 'X-Agent-Token: <AGENT_TOKEN>' http://localhost:8000/scan`. Saatlik raporun doğal saat sınırında oluşmasını bekle; test etmek için `/digest` aynı şekilde çağrılabilir, ancak bu endpoint yalnızca önceki saat sınırından önce tamamlananları raporlar.

## n8n'i zamanlayıcı olarak kullanmak

n8n http://localhost:5678 üzerinden açılır. İlk kullanıcı hesabını oluştur. `n8n/scan.json` ve `n8n/digest.json` dosyalarını ayrı workflow olarak import et. HTTP Request düğümündeki `REPLACE_WITH_AGENT_TOKEN` değerini kendi token'ınla değiştir (tercihen n8n header-auth credential olarak sakla); workflow timezone `Europe/Istanbul`. Workflow'ları publish/activate et. `.env` içinde `INTERNAL_SCHEDULER=false` yapıp `docker compose up -d --force-recreate agent` çalıştır. İki scheduler'ı aynı anda çalıştırma. n8n kullanılmıyorsa dahili Python scheduler yeterli. Her dakika API'leri sorgulamak yerine kaynak bazlı aralıklar geçerlidir. `n8n` JSON importu gerçek n8n instance'ında test edilmedi.

## Kaynaklar ve doğrulama

`config/sources.json`: ATS board slug örnekleri (canlı erişimleri doğrulanmadı; gerçek şirket kariyer sayfalarından doğru slug'ları ekle), halka açık arama sorguları ve kişisel kariyer tercihleri. LinkedIn hesabına otomatik giriş, scraping, CAPTCHA atlatma veya otomatik mesaj yoktur. Arama motorunun indekslediği gönderiler bütün LinkedIn akışını temsil etmez.

- Greenhouse/Lever yayınlanan ilan API'leri doğrudan veri sağlar; diğer portallar ve LinkedIn gönderileri Brave arama sonuçlarından aday olarak bulunur. Bir arama snippet'i ilanın aktifliğini veya şirket/kişinin kimliğini doğrulamaz. Bu adaylar `lead` olarak raporlanır, başvuru metni önerilir ancak iCloud başvuru taslağı oluşturulmaz. Aktiflik ve koşullar doğrulanırsa `data/verified_leads.json` dosyasına ekle. Uzaktan çalışma izni veya Erasmus uygunluğu belirsizse de `lead` olarak kalır.
- HR profilleri için arama sonucu linkleri, varsa ilan içindeki işe alım kanıtı ve kişiye özel iletişim önerileri raporlanır; arama sonucundaki rol/şirket eşleşmesi insan tarafından teyit edilmelidir. Şirketlerin açık başvuru fırsatları için arama sorguları eklenebilir; ilk sürüm kapsamlı şirket kataloğu oluşturmaz.
- Doğrulanmış ilan açıklamasında açıkça başvuru için yayımlanmış rol e-postası varsa adresi kullanır; aksi halde alıcı boş. Manuel doğrulanmış iş adresleri `verified_leads.json` ile eklenebilir. Kişisel e-posta tahmini yoktur.
- Aynı URL SQLite'da, kendi oluşturduğu mesaj kimliği de IMAP Drafts/Sent içinde kontrol edilir. Farklı URL'de yayımlanan aynı ilan veya elle gönderilmiş eski farklı konulu mail için kapsamlı semantik dedup yoktur; kullanıcı son kontrolü yapmalıdır.

## Canlı çalıştırmadan önce

- `.env` içinde doğru API anahtarları, ayrı iCloud parolası, gerçek CV, `LIVE_MAIL=false` ile test.
- Varsayılan API/model ve board slug'ları örnektir; hesabında erişilen modeli seç. `MAX_ANALYSES_PER_DAY=120` ve `MAX_ANALYSES_PER_SCAN=8` maliyet/rate limit üst sınırıdır, sınırsız arama değildir. Ücretlendirmeyi API sağlayıcı panellerinden kontrol et. Sorgu sıklığı ve board sayısını ihtiyacına göre belirle.
- Canlıya geçtikten sonra ilk gerçek taslağı Mail uygulamasında açıp alıcı, konu, iki PDF eki ve metni kontrol et; yalnızca kendin gönder. Saatlik raporun kendi iCloud hesabına ulaştığını doğrula. `/status` endpoint'inde `draft_unknown`, `unknown_check_manually`, `preparing` gibi durumları kontrol et; gerçek iletim doğrulanmadan yeniden gönderme. Yerel `.txt` raporlar başarısız bildirimlerde saklanır. Uygun ilan bulunmazsa mail gelmez; servis sağlığı ve hata kayıtları ayrı takip edilmelidir.
- 7/24 için sürekli açık VPS veya ev sunucusu gerekir. SSH ile bağlanıp Docker Compose komutlarını çalıştır. VPS üzerinde 5678/8000 dışarı açılmaz (compose localhost bind); n8n arayüzü için SSH tunnel kullan (`ssh -L 5678:127.0.0.1:5678 user@server`). CV, DB, .env ve n8n volume için şifreli yedek; sağlayıcı erişim politikalarını kontrol et. Bu paket sunucu kiralamaz veya deploy etmez. Maliyet, erişim ve uptime sunucuna bağlıdır.

## Test

`python -m pip install -r requirements.txt` ardından `python -m unittest discover -s tests -v`.
Testler gerçek internet/AI/iCloud çağrısı yapmadan PDF/MIME, dedup, saat sınırı, mail alıcı güvenliği ve unverified lead kontrolünü test eder.

## Referanslar
- OpenAI structured outputs: https://developers.openai.com/api/docs/guides/structured-outputs
- Apple iCloud Mail IMAP/SMTP: https://support.apple.com/en-gb/102525
- Lever postings API: https://github.com/lever/postings-api
- Greenhouse board API: https://developers.greenhouse.io/job-board.html
- Brave Web Search: https://api-dashboard.search.brave.com/documentation/services/web-search
- n8n Docker: https://docs.n8n.io/hosting/installation/docker/
- n8n schedule: https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger/
