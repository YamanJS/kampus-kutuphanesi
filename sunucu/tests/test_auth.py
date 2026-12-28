"""Kimlik doğrulama testleri."""


def test_kayit_ol_ve_giris_yap(client):
    kayit = client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "yeniuye",
            "eposta": "yeni@ktu.edu.tr",
            "sifre": "guclusifre123",
        },
    )
    assert kayit.status_code == 201
    veri = kayit.json()
    assert veri["kullaniciAdi"] == "yeniuye"
    assert veri["rol"] == "uye"
    assert "sifreOzeti" not in veri
    assert "sifre" not in veri

    token = client.post(
        "/auth/token",
        data={"username": "yeniuye", "password": "guclusifre123"},
    )
    assert token.status_code == 200
    assert "access_token" in token.json()
    assert token.json()["token_type"] == "bearer"


def test_ayni_kullanici_adi_409(client, kullanicilar):
    cevap = client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "uye1",
            "eposta": "baska@ktu.edu.tr",
            "sifre": "guclusifre123",
        },
    )
    assert cevap.status_code == 409


def test_hatali_sifre_401(client, kullanicilar):
    cevap = client.post(
        "/auth/token",
        data={"username": "uye1", "password": "yanlis-sifre"},
    )
    assert cevap.status_code == 401


def test_tokensiz_ben_rotasi_401(client):
    cevap = client.get("/auth/ben")
    assert cevap.status_code == 401


def test_gecerli_token_ben_rotasi_200(client, uye1_header):
    cevap = client.get("/auth/ben", headers=uye1_header)
    assert cevap.status_code == 200
    assert cevap.json()["kullaniciAdi"] == "uye1"
    assert "sifreOzeti" not in cevap.json()
