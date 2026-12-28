"""Örnek veri (tohum) yükleme betiği: `python -m app.tohum`.

Her rolden en az bir hesap, çoklu kategorilerde kitaplar, nüshalar,
örnek bir aktif ödünç ve bir gecikmiş ödünç oluşturur.
Tekrar çalıştırıldığında aynı kayıtları çoğaltmaz (idempotent).
"""

from datetime import datetime, timedelta

from sqlalchemy import select

from app.guvenlik import sifre_ozetle
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB
from app.veritabani import Base, SessionLocal, engine

ORNEK_KITAPLAR = [
    ("Temiz Kod", "Robert C. Martin", "9780132350884", 2008, "Bilgisayar & Yazılım", 2),
    ("Tasarım Örüntüleri", "Erich Gamma", "9780201633610", 1994, "Bilgisayar & Yazılım", 1),
    ("Python ile Veri Bilimi", "Jake VanderPlas", "9781491912058", 2016, "Bilgisayar & Yazılım", 2),
    ("Algoritmalara Giriş", "Thomas H. Cormen", "9780262033848", 2009, "Bilgisayar & Yazılım", 2),
    ("Veritabanı Sistemleri", "Abraham Silberschatz", "9780078022159", 2019, "Bilgisayar & Yazılım", 1),
    ("Suç ve Ceza", "Fyodor Dostoyevski", "9789750719387", 1866, "Edebiyat", 2),
    ("Kürk Mantolu Madonna", "Sabahattin Ali", "9789753638029", 1943, "Edebiyat", 2),
    ("Tutunamayanlar", "Oğuz Atay", "9789754700114", 1972, "Edebiyat", 1),
    ("1984", "George Orwell", "9789750718533", 1949, "Edebiyat", 2),
    ("Nutuk", "Mustafa Kemal Atatürk", "9789751025616", 1927, "Tarih", 2),
    ("İnsanların Kısa Tarihi", "Yuval Noah Harari", "9786050925074", 2011, "Tarih", 2),
    ("Devlet", "Platon", "9789754587173", 1999, "Felsefe", 1),
    ("Lineer Cebir", "Gilbert Strang", "9780980232776", 2016, "Matematik", 2),
    ("Olasılık ve İstatistik", "Sheldon Ross", "9780123948113", 2014, "Matematik", 2),
    ("Evrenin Kısa Tarihi", "Stephen Hawking", "9789759960308", 1988, "Bilim", 2),
]


def tohumla() -> None:
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        if db.execute(select(KullaniciDB)).scalars().first() is not None:
            print("Veritabanında zaten veri var; tohumlama atlandı.")
            return

        simdi = datetime.now()
        kutuphaneci = KullaniciDB(
            kullanici_adi="kutuphaneci",
            eposta="kutuphaneci@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("kutuphane123"),
            rol="kutuphaneci",
            olusturma_zamani=simdi.isoformat(),
        )
        uye1 = KullaniciDB(
            kullanici_adi="ali",
            eposta="ali@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("uye12345"),
            rol="uye",
            olusturma_zamani=simdi.isoformat(),
        )
        uye2 = KullaniciDB(
            kullanici_adi="ayse",
            eposta="ayse@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("uye12345"),
            rol="uye",
            olusturma_zamani=simdi.isoformat(),
        )
        db.add_all([kutuphaneci, uye1, uye2])
        db.flush()

        nusha_sayac = 1
        eklenen_nushalar: dict[str, list[NushaDB]] = {}
        for baslik, yazar, isbn, yil, kategori, adet in ORNEK_KITAPLAR:
            kitap = KitapDB(
                baslik=baslik,
                yazar=yazar,
                isbn=isbn,
                yayin_yili=yil,
                kategori=kategori,
            )
            db.add(kitap)
            db.flush()
            kitap_nushalari: list[NushaDB] = []
            for _ in range(adet):
                nusha = NushaDB(
                    kitap_id=kitap.id,
                    barkod=f"KTU-{nusha_sayac:04d}",
                    durum="rafta",
                )
                nusha_sayac += 1
                db.add(nusha)
                kitap_nushalari.append(nusha)
            eklenen_nushalar[isbn] = kitap_nushalari

        db.flush()

        # Tek nüshalı "Tasarım Örüntüleri" kitabını ali'ye gecikmiş olarak ödünç ver:
        # Böylece ayse bu kitabı hemen rezerve edebilir ve kütüphaneci gecikmiş listede görür.
        gecikmis_nusha = eklenen_nushalar["9780201633610"][0]
        gecikmis_nusha.durum = "oduncte"
        db.add(
            OduncDB(
                nusha_id=gecikmis_nusha.id,
                kullanici_id=uye1.id,
                alis_tarihi=(simdi - timedelta(days=20)).isoformat(),
                son_iade_tarihi=(simdi - timedelta(days=6)).isoformat(),
                durum="aktif",
            )
        )

        # Aktif (süresi geçmemiş) bir ödünç daha ekle.
        aktif_nusha = eklenen_nushalar["9780132350884"][0]
        aktif_nusha.durum = "oduncte"
        db.add(
            OduncDB(
                nusha_id=aktif_nusha.id,
                kullanici_id=uye1.id,
                alis_tarihi=(simdi - timedelta(days=2)).isoformat(),
                son_iade_tarihi=(simdi + timedelta(days=12)).isoformat(),
                durum="aktif",
            )
        )

        db.commit()
        print("Tohum verisi başarıyla yüklendi.")
        print("Deneme hesapları:")
        print("  Kütüphaneci : kutuphaneci / kutuphane123")
        print("  Üye 1       : ali / uye12345")
        print("  Üye 2       : ayse / uye12345")
    finally:
        db.close()


if __name__ == "__main__":
    tohumla()
