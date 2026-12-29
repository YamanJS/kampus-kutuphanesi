"""Katalog, nüsha, ödünç, rezervasyon, üye listesi ve yetki testleri."""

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


def test_kategori_filtresi_turkce_arama_ve_sayfalama(
    client, kutuphaneci_header
):
    _kitap_olustur(
        client,
        kutuphaneci_header,
        baslik="Tasarım Örüntüleri",
        yazar="Erich Gamma",
        isbn="9780201633610",
        kategori="Bilgisayar & Yazılım",
    )
    _kitap_olustur(
        client,
        kutuphaneci_header,
        baslik="İnsanların Kısa Tarihi",
        yazar="Yuval Noah Harari",
        isbn="9786050925074",
        kategori="Tarih",
    )
    _kitap_olustur(
        client,
        kutuphaneci_header,
        baslik="Kodlama Sanatı",
        yazar="Oğuz Yılmaz",
        isbn="9789750000001",
        kategori="Bilgisayar & Yazılım",
    )

    # Kategori filtresi (& içeren kategori dahil)
    kat = client.get("/kitaplar", params={"kategori": "Bilgisayar & Yazılım"})
    assert kat.status_code == 200
    assert kat.headers["x-toplam-kayit"] == "2"

    # E4 Türkçe karakter duyarsız metin araması (?q=)
    arama_oruntu = client.get("/kitaplar", params={"q": "örüntü"})
    assert arama_oruntu.status_code == 200
    assert len(arama_oruntu.json()) == 1
    assert arama_oruntu.json()[0]["baslik"] == "Tasarım Örüntüleri"

    arama_insan = client.get("/kitaplar", params={"q": "insanların"})
    assert arama_insan.status_code == 200
    assert len(arama_insan.json()) == 1
    assert arama_insan.json()[0]["baslik"] == "İnsanların Kısa Tarihi"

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

    benim = client.get("/oduncler/benim", headers=uye1_header)
    assert benim.status_code == 200
    assert len(benim.json()) == 1
    assert benim.json()[0]["durum"] == "iade_edildi"


def test_rafta_nusha_varken_veya_nushasiz_kitaba_rezervasyon_409(
    client, kutuphaneci_header, uye1_header
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    # Nüshasız kitaba rezervasyon 409
    nushasiz = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=uye1_header,
    )
    assert nushasiz.status_code == 409

    # Rafta nüsha varken rezervasyon 409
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
        client.post(
            "/rezervasyonlar", json={"kitapId": kitap["id"]}
        ).status_code
        == 401
    )

    # Kitabı zaten ödünçte tutan üye kendi elindeki kitabı rezerve edemez (409)
    kendi_elinde = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=uye1_header,
    )
    assert kendi_elinde.status_code == 409

    # İlk rezervasyon başarılı
    rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=uye2_header,
    )
    assert rez.status_code == 201
    rez_id = rez.json()["id"]
    assert rez.json()["sira"] == 1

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


def test_rezervasyon_onceligi_ve_tamamlanma_akisi(
    client, kutuphaneci_header, uye1_header, uye2_header, kullanicilar
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    nusha = _nusha_ekle(
        client, kutuphaneci_header, kitap["id"], "KTU-KUYRUK-1"
    )

    # uye1 ödünç alır, uye2 rezerve eder (bekliyor)
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kullanicilar[1].id},
        headers=kutuphaneci_header,
    ).json()
    rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=uye2_header,
    ).json()
    assert rez["durum"] == "bekliyor"

    # uye1 iade edince uye2'nin rezervasyonu 'hazir' olur ve serbestRaftaSayisi 0 kalır
    client.post(f"/oduncler/{odunc['id']}/iade", headers=kutuphaneci_header)
    kutuphaneci_rez = client.get(
        "/rezervasyonlar?aktif=true", headers=kutuphaneci_header
    )
    assert kutuphaneci_rez.status_code == 200
    assert len(kutuphaneci_rez.json()) == 1
    assert kutuphaneci_rez.json()[0]["durum"] == "hazir"
    assert kutuphaneci_rez.json()[0]["uygunNushaId"] == nusha["id"]

    # Sırası olmayan uye1'e ödünç verilmek istenirse 409 döner
    engellenen = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kullanicilar[1].id},
        headers=kutuphaneci_header,
    )
    assert engellenen.status_code == 409

    # Sıradaki uye2'ye ödünç verildiğinde 201 döner ve rezervasyon 'tamamlandi' olur
    teslim = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kullanicilar[2].id},
        headers=kutuphaneci_header,
    )
    assert teslim.status_code == 201

    uye2_rezler = client.get(
        "/rezervasyonlar/benim", headers=uye2_header
    ).json()
    assert uye2_rezler[0]["durum"] == "tamamlandi"


def test_yeni_nusha_eklenince_bekleyen_rezervasyon_hazir_olur(
    client, kutuphaneci_header, uye2_header, kullanicilar
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    n1 = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-YENI-1")
    client.post(
        "/oduncler",
        json={"nushaId": n1["id"], "kullaniciId": kullanicilar[1].id},
        headers=kutuphaneci_header,
    )
    rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=uye2_header,
    ).json()
    assert rez["durum"] == "bekliyor"

    # Kütüphaneci aynı kitaba yeni bir rafta nüsha eklediğinde uye2'nin rezervasyonu hazir olur
    _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-YENI-2")
    guncel = client.get("/rezervasyonlar/benim", headers=uye2_header).json()
    assert guncel[0]["durum"] == "hazir"


def test_nusha_guncelleme_silme_ve_barkod_onerisi(
    client, kutuphaneci_header, uye1_header, kullanicilar
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    nusha = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-0010")

    oneri = client.get(
        "/nushalar/sonraki-barkod", headers=kutuphaneci_header
    )
    assert oneri.status_code == 200
    assert oneri.json()["barkod"] == "KTU-0011"

    # Üye nüsha güncelleyemez / silemez (403)
    assert (
        client.patch(
            f"/nushalar/{nusha['id']}",
            json={"durum": "kayip"},
            headers=uye1_header,
        ).status_code
        == 403
    )

    # Kütüphaneci durumu kayip yapabilir
    kayip = client.patch(
        f"/nushalar/{nusha['id']}",
        json={"durum": "kayip"},
        headers=kutuphaneci_header,
    )
    assert kayip.status_code == 200
    assert kayip.json()["durum"] == "kayip"

    # Tekrar rafta yapıp ödünç verelim; ödünçteyken durum değiştirilemez ve silinemez (409)
    client.patch(
        f"/nushalar/{nusha['id']}",
        json={"durum": "rafta"},
        headers=kutuphaneci_header,
    )
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kullanicilar[1].id},
        headers=kutuphaneci_header,
    )
    assert (
        client.patch(
            f"/nushalar/{nusha['id']}",
            json={"durum": "kayip"},
            headers=kutuphaneci_header,
        ).status_code
        == 409
    )
    assert (
        client.delete(
            f"/nushalar/{nusha['id']}", headers=kutuphaneci_header
        ).status_code
        == 409
    )

    # Hiç ödünç verilmemiş ikinci bir nüsha silinebilir (204)
    n2 = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-0011")
    sil = client.delete(f"/nushalar/{n2['id']}", headers=kutuphaneci_header)
    assert sil.status_code == 204


def test_kutuphaneci_uyeleri_gorur_uye_goremez(
    client, kutuphaneci_header, uye1_header
):
    assert client.get("/kullanicilar").status_code == 401
    assert (
        client.get("/kullanicilar", headers=uye1_header).status_code == 403
    )

    liste = client.get(
        "/kullanicilar?rol=uye", headers=kutuphaneci_header
    )
    assert liste.status_code == 200
    veriler = liste.json()
    assert len(veriler) == 2
    assert all(u["rol"] == "uye" for u in veriler)
    assert all("sifreOzeti" not in u for u in veriler)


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
                son_iade_tarihi=(
                    datetime.now() - timedelta(days=6)
                ).isoformat(),
                durum="aktif",
            )
        )
        db.commit()
    finally:
        db.close()

    assert (
        client.get("/oduncler?gecikmis=true", headers=uye1_header).status_code
        == 403
    )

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
        client.delete(
            f"/kitaplar/{kitap['id']}", headers=kutuphaneci_header
        ).status_code
        == 409
    )


def test_odunc_uzatma_kurallari_e5(
    client, kutuphaneci_header, uye1_header, uye2_header, kullanicilar
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    nusha = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-UZAT-1")
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kullanicilar[1].id},
        headers=kutuphaneci_header,
    ).json()
    eski_son_iade = datetime.fromisoformat(odunc["sonIadeTarihi"])

    # Başka bir üye başkasının ödüncünü uzatamaz (403)
    assert (
        client.post(
            f"/oduncler/{odunc['id']}/uzat", headers=uye2_header
        ).status_code
        == 403
    )

    # Rezervasyon yokken sahibi bir kez 7 gün uzatabilir (200)
    uzat = client.post(f"/oduncler/{odunc['id']}/uzat", headers=uye1_header)
    assert uzat.status_code == 200
    assert uzat.json()["uzatildi"] is True
    yeni_son_iade = datetime.fromisoformat(uzat.json()["sonIadeTarihi"])
    assert (yeni_son_iade - eski_son_iade).days == 7

    # İkinci kez uzatma denemesi 409 döner
    ikinci = client.post(f"/oduncler/{odunc['id']}/uzat", headers=uye1_header)
    assert ikinci.status_code == 409


def test_rezervasyonlu_kitapta_odunc_uzatilamaz_409(
    client, kutuphaneci_header, uye1_header, uye2_header, kullanicilar
):
    kitap = _kitap_olustur(client, kutuphaneci_header)
    nusha = _nusha_ekle(client, kutuphaneci_header, kitap["id"], "KTU-UZAT-2")
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kullanicilar[1].id},
        headers=kutuphaneci_header,
    ).json()

    # uye2 kitabı rezerve eder
    rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=uye2_header,
    )
    assert rez.status_code == 201

    # Rezervasyon varken süre uzatma 409 döner
    uzat = client.post(f"/oduncler/{odunc['id']}/uzat", headers=uye1_header)
    assert uzat.status_code == 409
