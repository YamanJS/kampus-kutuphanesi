"""Güvenlik sertleştirme testleri (E3)."""


def test_guvenlik_basliklari_eklenir(client):
    cevap = client.get("/")
    assert cevap.status_code == 200
    assert "Content-Security-Policy" in cevap.headers
    assert cevap.headers["X-Content-Type-Options"] == "nosniff"
    assert cevap.headers["X-Frame-Options"] == "DENY"
    assert cevap.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "Permissions-Policy" in cevap.headers
    assert "Strict-Transport-Security" in cevap.headers
    assert "X-Request-Id" in cevap.headers


def test_giris_hiz_siniri_429(client, kullanicilar):
    for _ in range(5):
        cevap = client.post(
            "/auth/token",
            data={"username": "uye1", "password": "yanlis"},
        )
        assert cevap.status_code == 401

    sinir = client.post(
        "/auth/token",
        data={"username": "uye1", "password": "yanlis"},
    )
    assert sinir.status_code == 429
    assert "Retry-After" in sinir.headers


def test_arama_uzunluk_siniri_422(client):
    cevap = client.get("/kitaplar", params={"q": "a" * 101})
    assert cevap.status_code == 422


def test_buyuk_istek_govdesi_413(client):
    cevap = client.post(
        "/auth/kayit",
        content="x",
        headers={
            "Content-Type": "application/json",
            "Content-Length": "2000000",
        },
    )
    assert cevap.status_code == 413
