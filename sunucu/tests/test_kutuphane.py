"""Katalog, nüsha, ödünç, rezervasyon ve yetki testleri."""

from datetime import datetime, timedelta

from app.orm_modeller import OduncDB


def _kitap_olustur(client, header, **ozel):
    govde = {
        "baslik": "Temiz Kod",
        "yazar": "Robert C. Martin",
        "isbn": "9780132350884",
        "yayinYili": 2008,
        "kategori": "Bilgisayar & Yazılım",
        **ozel,
    }
    cevap = client.post("/kitaplar", json=govde, headers=header)
    assert cevap.status_code == 201
    return cevap.json()


def _nusha_ekle(client, header, kitap_id: int, barkod: str):
    cevap = client.post(
        f"/kitaplar/{kitap_id}/nushalar",
        json={"barkod": barkod},
        headers=header,
    )
    assert cevap.status_code == 201
    return cevap.json()


def test_ziyaretci_katalogu_gorur(client, kutuphaneci_header):
    _kitap_olustur(client, kutuphaneci_header)
    cevap = client.get("/kitaplar")
    assert cevap.status_code == 200
    assert len(cevap.json()) == 1
    assert cevap.headers["x-toplam-kayit"] == "1"


def test_kategori_filtresi_arama_ve_sayfalama(client, kutuphaneci_header):
    _kitap_olustur(
        client,
        kutuphaneci_header,
        baslik="Temiz Kod",
        yazar="Robert Martin",
        isbn="9780132350884",
        kategori="Bilgisayar & Yazılım",
    )
    _kitap_olustur(
        client,
        kutuphaneci_header,
        baslik="Suç ve Ceza",
        yazar="Dostoyevski",
        isbn="9789750719387",
        kategori="Edebiyat",
    )
    _kitap_olustur(
        client,
        kutuphaneci_header,
        baslik="Kodlama Sanatı",
        yazar="Ali Yılmaz",
        isbn="9789750000001",
        kategori="Bilgisayar & Yazılım",
    )

    # Kategori filtresi (& içeren kategori dahil)
    kat = client.get("/kitaplar", params={"kategori": "Bilgisayar & Yazılım"})
    assert kat.status_code == 200
    assert kat.headers["x-toplam-kayit"] == "2"

    # E4 metin araması (?q=)
    arama = client.get("/kitaplar", params={"q": "Dostoyev"})
    assert arama.status_code == 200
    assert len(arama.json()) == 1
    assert arama.json()[0]["baslik"] == "Suç ve Ceza"

    # Sayfalama
    s1 = client.get("/kitaplar", params={"sayfa": 1, "boyut": 2})
    s2 = client.get("/kitaplar", params={"sayfa": 2, "boyut": 2})
    assert len(s1.json()) == 2
    assert len(s2.json()) == 1
    assert s1.headers["x-toplam-kayit"] == "3"


def test_uye_kitap_ekleyemez_403(client, uye1_header):
    cevap = client.post(
        "/kitaplar",
        json={
            "baslik": "Deneme",
            "yazar": "Yazar",
            "isbn": "9781234567890",
            "yayinYili": 2024,
            "kategori": "Bilim",
        },
        headers=uye1_header,
    )
    assert cevap.status_code == 403


def test_ayni_nusha_iki_kez_odunc_409(
    client, kutuphaneci_header, kullanicilar
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    nusha = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-001")
    uye1_id = kullanicilar[1].id
    uye2_id = kullanicilar[2].id

    ilk = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye1_id},
        headers=kutuphaneci_header,
    )
    assert ilk.status_code == 201

    ikinci = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye2_id},
        headers=kutuphaneci_header,
    )
    assert ikinci.status_code == 409


def test_dorduncu_odunc_limit_409(client, kutuphaneci_header, kullanicilar):
    uye1_id = kullanicilar[1].id
    kitap = _kitap_olustur(client, kutuphaneci_header)
    for i in range(4):
        nusha = _nusha_ekle(
            client, kutuphaneci_header, kitap["id"], f"KTU-LIM-{i}"
        )
        cevap = client.post(
            "/oduncler",
            json={"nushaId": nusha["id"], "kullaniciId": uye1_id},
            headers=kutuphaneci_header,
        )
        if i < 3:
            assert cevap.status_code == 201
        else:
            assert cevap.status_code == 409


def test_iade_sonrasi_nusha_rafta_ve_gecmis_korunur(
    client, kutuphaneci_header, uye1_header, kullanicilar
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    nusha = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-IADE-1")
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kullanicilar[1].id},
        headers=kutuphaneci_header,
    ).json()

    iade = client.post(
        f"/oduncler/{odunc['id']}/iade", headers=kutuphaneci_header
    )
    assert iade.status_code == 200
    assert iade.json()["durum"] == "iade_edildi"
    assert iade.json()["iadeTarihi"] is not None

    detay = client.get(f"/kitaplar/{kitap['id']}").json()
    assert detay["raftaSayisi"] == 1

    # /oduncler/benim sabit rotası 422 değil 200 döner ve kaydı korur
    benim = client.get("/oduncler/benim", headers=uye1_header)
    assert benim.status_code == 200
    assert len(benim.json()) == 1
    assert benim.json()[0]["durum"] == "iade_edildi"


def test_rafta_nusha_varken_rezervasyon_409(
    client, kutuphaneci_header, uye1_header
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-REZ-1")
    cevap = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=uye1_header,
    )
    assert cevap.status_code == 409


def test_rezervasyon_tekilligi_ve_baskasinin_iptali_403(
    client, kutuphaneci_header, uye1_header, uye2_header, kullanicilar
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    nusha = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-REZ-2")
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kullanicilar[1].id},
        headers=kutuphaneci_header,
    )

    # Tokensiz rezervasyon 401
    assert (
        client.post("/rezervasyonlar", json={"kitapId": kitap["id"]}).status_code
        == 401
    )

    # İlk rezervasyon başarılı
    rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=uye2_header,
    )
    assert rez.status_code == 201
    rez_id = rez.json()["id"]

    # Aynı kitap için ikinci rezervasyon 409
    tekrar = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=uye2_header,
    )
    assert tekrar.status_code == 409

    # Başkasının rezervasyonunu iptal 403
    yetkisiz = client.delete(f"/rezervasyonlar/{rez_id}", headers=uye1_header)
    assert yetkisiz.status_code == 403

    # Sahibi iptal edebilir 204
    iptal = client.delete(f"/rezervasyonlar/{rez_id}", headers=uye2_header)
    assert iptal.status_code == 204


def test_gecikmis_oduncler_listesi_ve_yetki(
    client,
    test_db_session_fabrikasi,
    kutuphaneci_header,
    uye1_header,
    kullanicilar,
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    nusha = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-GEC-1")

    db = test_db_session_fabrikasi()
    try:
        db.add(
            OduncDB(
                nusha_id=nusha["id"],
                kullanici_id=kullanicilar[1].id,
                alis_tarihi=(datetime.now() - timedelta(days=20)).isoformat(),
                son_iade_tarihi=(datetime.now() - timedelta(days=6)).isoformat(),
                durum="aktif",
            )
        )
        db.commit()
    finally:
        db.close()

    # Üye tüm/gecikmiş listesini göremez
    assert client.get("/oduncler?gecikmis=true", headers=uye1_header).status_code == 403

    # Kütüphaneci gecikmiş kaydı görür
    cevap = client.get("/oduncler?gecikmis=true", headers=kutuphaneci_header)
    assert cevap.status_code == 200
    assert len(cevap.json()) == 1


def test_aktif_oduncu_olan_kitap_silinemez_409(
    client, kutuphaneci_header, kullanicilar
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    nusha = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-SIL-1")
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kullanicilar[1].id},
        headers=kutuphaneci_header,
    )
    assert (
        client.delete(f"/kitaplar/{kitap['id']}", headers=kutuphaneci_header).status_code
        == 409
    )
