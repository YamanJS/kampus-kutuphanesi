# Kampüs Kütüphanesi Ödünç ve Rezervasyon Sistemi

KTÜ IST4017 Web Programlama (2026–2027 Güz) dönem projesi — **Proje 1**.

Üyelerin katalogda arama/filtreleme yapıp nüsha durumlarını görebildiği, ödünçteki kitaplar için rezervasyon yapabildiği; kütüphanecinin kitap/nüsha yönetimi, 14 günlük ödünç verme, iade alma ve gecikme takibi yaptığı uçtan uca web uygulamasıdır.

## Teknoloji Yığını

- **Ön yüz (`istemci/`):** React 19, TypeScript, Vite, `react-router`, düz CSS (Flexbox/Grid)
- **Arka uç (`sunucu/`):** Python 3.12+ (3.13 ile doğrulandı), FastAPI, Pydantic 2 (camelCase JSON), SQLAlchemy 2 (`Mapped`, `select()`), SQLite
- **Kimlik doğrulama:** `bcrypt`, `PyJWT`, OAuth2 password akışı, `pydantic-settings`
- **Test:** `pytest` + FastAPI `TestClient`, `npx tsc --noEmit`

## Kurulum

### 1. Arka uç (`sunucu/`)

```powershell
cd sunucu
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
Copy-Item .env.example .env
```

`.env` dosyasındaki `SECRET_KEY` alanını güçlü ve rastgele bir değerle değiştirin:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

### 2. Ön yüz (`istemci/`)

```powershell
cd istemci
npm install
```

## Çalıştırma

### Tohum Verisini Yükleme

```powershell
cd sunucu
.\.venv\Scripts\python.exe -m app.tohum
```

### Deneme Hesapları

| Rol | Kullanıcı Adı | Şifre |
|---|---|---|
| Kütüphaneci | `kutuphaneci` | `kutuphane123` |
| Üye | `ali` | `uye12345` |
| Üye | `ayse` | `uye12345` |

> Tohum verisi; 15 kitap, nüshalar, `ali` hesabında 1 aktif ödünç ve 1 gecikmiş ödünç (`Tasarım Örüntüleri` — tek nüshası ödünçte olduğu için `ayse` ile hemen rezervasyon denenebilir) içerir.

### Sunucu ve İstemciyi Başlatma

```powershell
# Terminal 1 — API (http://127.0.0.1:8000, Swagger: /docs)
cd sunucu
.\.venv\Scripts\uvicorn.exe app.main:app --reload

# Terminal 2 — Ön yüz (http://localhost:5173)
cd istemci
npm run dev
```

## Testler ve Derleme Doğrulaması

```powershell
# Arka uç testleri (26 pytest testi: temel akış, rezervasyon kuyruğu, nüsha/üye yönetimi, yetki, E3 güvenlik, E4 Türkçe arama, E5 süre uzatma)
cd sunucu
.\.venv\Scripts\pytest.exe -v

# Ön yüz tip denetimi ve üretim derlemesi
cd istemci
npx tsc --noEmit
npm run build
```

## Uç Nokta Özeti

| Metot | Yol | Erişim | Açıklama |
|---|---|---|---|
| `POST` | `/auth/kayit` | Herkes | Yeni üye kaydı (`rol='uye'`) |
| `POST` | `/auth/token` | Herkes | OAuth2 form-encoded giriş (hız sınırlı: 5 deneme / 60 sn) |
| `GET` | `/auth/ben` | Giriş gerekli | Mevcut kullanıcı bilgisi (`sifreOzeti` dönmez) |
| `GET` | `/kitaplar/kategoriler` | Herkes | Benzersiz kategori listesi |
| `GET` | `/kitaplar` | Herkes | `?kategori=`, `?q=` (E4), `?sayfa=`, `?boyut=`; `X-Toplam-Kayit` başlığı |
| `GET` | `/kitaplar/{kitap_id}` | Herkes | Kitap detayı ve nüsha durumları |
| `POST` / `PUT` / `DELETE` | `/kitaplar`, `/kitaplar/{kitap_id}` | Kütüphaneci | Katalog yönetimi (aktif ödünç varsa silme `409`) |
| `POST` | `/kitaplar/{kitap_id}/nushalar` | Kütüphaneci | Nüsha ekle (`201`) |
| `GET` | `/nushalar` | Kütüphaneci | Nüshaları (`?kitapId=`, `?durum=`) listeler |
| `GET` | `/nushalar/sonraki-barkod` | Kütüphaneci | Çakışmayan bir sonraki barkodu önerir |
| `PATCH` | `/nushalar/{nusha_id}` | Kütüphaneci | Nüsha durumu (`rafta` / `kayip`) veya barkod güncelleme |
| `DELETE` | `/nushalar/{nusha_id}` | Kütüphaneci | Ödünç geçmişi olmayan nüshayı siler (`204` / `409`) |
| `GET` | `/kullanicilar` | Kütüphaneci | Kayıtlı üyeleri ödünç ve rezervasyon özetleriyle listeler (`?rol=`, `?q=`) |
| `GET` | `/oduncler/benim` | Üye / Kütüphaneci | Kendi ödünç geçmişi |
| `GET` | `/oduncler?gecikmis=true` | Kütüphaneci | Tüm veya gecikmiş ödünçler |
| `POST` | `/oduncler` | Kütüphaneci | 14 günlük ödünç ver (kısmi UNIQUE + max 3 limit + rezervasyon önceliği, `409`) |
| `POST` | `/oduncler/{odunc_id}/iade` | Kütüphaneci | İade al; kayıt korunur, nüsha `rafta`'ya döner, sıradaki rezervasyon `hazir` olur |
| `POST` | `/oduncler/{odunc_id}/uzat` | Sahibi / Kütüphaneci | Rezervasyonu olmayan aktif ödüncü bir kez 7 gün uzatır (E5, `200` / `403` / `409`) |
| `GET` | `/rezervasyonlar` | Kütüphaneci | Tüm veya aktif (`?aktif=true`) rezervasyon kuyruğu |
| `GET` | `/rezervasyonlar/benim` | Giriş gerekli | Kendi rezervasyonları |
| `POST` | `/rezervasyonlar` | Giriş gerekli | Rafta nüsha yoksa rezerve et (`409` çakışma) |
| `DELETE` | `/rezervasyonlar/{rez_id}` | Sahibi | Rezervasyon iptali (`204`; başkasınınki `403`) |

## Ek Özellikler (Ek Puan)

- **E3 — Güvenlik Sertleştirme:**
  - `POST /auth/token` için sabit pencere hız sınırlayıcı (`app/hiz_siniri.py`; sınırı aşınca `429` + `Retry-After`)
  - 6 güvenlik başlığı middleware'i (`app/guvenlik_basliklari.py`: CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, HSTS)
  - İstek gövdesi boyut sınırı (`app/govde_siniri.py`; `413`)
  - Arama ve kategori parametrelerinde uzunluk sınırı (`?q=` maks. 100, `?kategori=` maks. 80 karakter; aşımında `422`)
  - Yapılandırılmış JSON günlükleme + `X-Request-Id` (`app/gunluk.py`) ve traceback sızdırmayan genel `500` işleyici (`app/hata_isleyici.py`)
  - Doğrulama: `pytest tests/test_guvenlik.py`
- **E4 — Metin Araması:**
  - `GET /kitaplar?q=<terim>` ile başlık ve yazarda SQL `LIKE` (`.contains(..., autoescape=True)`) araması, kategori filtresi ve sayfalamayla birlikte çalışır.
  - Ön yüzde URL (`useSearchParams`) ile senkronizedir.
  - Doğrulama: `pytest tests/test_kutuphane.py -k arama` veya `/` sayfasındaki arama kutusu.
- **E5 — Süre Uzatma:**
  - `POST /oduncler/{odunc_id}/uzat` ile rezervasyonu bulunmayan, gecikmemiş aktif bir ödünç yalnızca bir kez 7 gün uzatılabilir (`uzatildi=True`).
  - Hem üye (`Hesabım` → `Ödünçlerim`) hem kütüphaneci (`Kütüphaneci Paneli` → `Ödünç & İade`) tarafından kullanılabilir; başka üyenin ödüncünü uzatma `403`, ikinci uzatma veya rezervasyonlu kitapta uzatma `409` döner.
  - Doğrulama: `pytest tests/test_kutuphane.py -k uzat`

## Bilinen Eksikler

- Hız sınırlayıcı tek süreçte bellek içi sözlük kullanır (çoklu süreçli üretimde Redis gibi paylaşılan bir depo gerekir).
- E-posta/WebSocket bildirimi kapsam dışıdır; iade edilen kitabın sıradaki rezervasyonu veritabanında `hazir` durumuna geçer ve üye `Hesabım` sayfasında görür.
- Şema göçü için Alembic kullanılmaz; model değişikliğinde geliştirme ortamındaki `.db` dosyasının silinip yeniden oluşturulması gerekir.
