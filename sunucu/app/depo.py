"""Veri erişim ve iş kuralları katmanı (`KutuphaneServisi`).

Tüm veritabanı sorguları SQLAlchemy 2 `select()` API'siyle yazılır.
Çakışma ve bütünlük hataları `rollback()` + `HTTP 409` olarak çevrilir.
"""

from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.modeller import (
    KitapCikti,
    KitapDetayCikti,
    KitapGirdi,
    NushaCikti,
    NushaOlustur,
    OduncCikti,
    OduncGirdi,
    RezervasyonCikti,
)
from app.orm_modeller import (
    KitapDB,
    KullaniciDB,
    NushaDB,
    OduncDB,
    RezervasyonDB,
)

AKTIF_ODUNC_LIMITI = 3
ODUNC_SURESI_GUN = 14


def _kitap_cikti(kitap: KitapDB) -> KitapCikti:
    toplam = len(kitap.nushalar)
    rafta = sum(1 for n in kitap.nushalar if n.durum == "rafta")
    return KitapCikti(
        id=kitap.id,
        baslik=kitap.baslik,
        yazar=kitap.yazar,
        isbn=kitap.isbn,
        yayin_yili=kitap.yayin_yili,
        kategori=kitap.kategori,
        toplam_nusha=toplam,
        rafta_sayisi=rafta,
    )


def _kitap_detay_cikti(kitap: KitapDB) -> KitapDetayCikti:
    temel = _kitap_cikti(kitap)
    nushalar = [
        NushaCikti.model_validate(n, from_attributes=True)
        for n in sorted(kitap.nushalar, key=lambda x: x.id)
    ]
    return KitapDetayCikti(**temel.model_dump(), nushalar=nushalar)


def _odunc_cikti(odunc: OduncDB) -> OduncCikti:
    return OduncCikti(
        id=odunc.id,
        nusha_id=odunc.nusha_id,
        kullanici_id=odunc.kullanici_id,
        alis_tarihi=odunc.alis_tarihi,
        son_iade_tarihi=odunc.son_iade_tarihi,
        iade_tarihi=odunc.iade_tarihi,
        durum=odunc.durum,  # type: ignore[arg-type]
        barkod=odunc.nusha.barkod if odunc.nusha else None,
        kitap_id=odunc.nusha.kitap_id if odunc.nusha else None,
        kitap_baslik=(
            odunc.nusha.kitap.baslik
            if odunc.nusha and odunc.nusha.kitap
            else None
        ),
        kullanici_adi=odunc.kullanici.kullanici_adi if odunc.kullanici else None,
    )


def _rezervasyon_cikti(rez: RezervasyonDB) -> RezervasyonCikti:
    return RezervasyonCikti(
        id=rez.id,
        kitap_id=rez.kitap_id,
        kullanici_id=rez.kullanici_id,
        olusturma_zamani=rez.olusturma_zamani,
        durum=rez.durum,  # type: ignore[arg-type]
        kitap_baslik=rez.kitap.baslik if rez.kitap else None,
        kitap_yazar=rez.kitap.yazar if rez.kitap else None,
        kullanici_adi=rez.kullanici.kullanici_adi if rez.kullanici else None,
    )


class KutuphaneServisi:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Kitap ve kategori ---

    def kategorileri_getir(self) -> list[str]:
        stmt = select(KitapDB.kategori).distinct().order_by(KitapDB.kategori)
        return list(self.db.execute(stmt).scalars().all())

    def kitaplari_listele(
        self,
        kategori: str | None = None,
        q: str | None = None,
        sayfa: int = 1,
        boyut: int = 12,
    ) -> tuple[list[KitapCikti], int]:
        kosullar = []
        if kategori and kategori.strip():
            kosullar.append(KitapDB.kategori == kategori.strip())
        if q and q.strip():
            terim = q.strip()
            kosullar.append(
                or_(
                    KitapDB.baslik.contains(terim, autoescape=True),
                    KitapDB.yazar.contains(terim, autoescape=True),
                )
            )

        sayim_stmt = select(func.count()).select_from(KitapDB)
        liste_stmt = select(KitapDB).options(selectinload(KitapDB.nushalar))
        for kosul in kosullar:
            sayim_stmt = sayim_stmt.where(kosul)
            liste_stmt = liste_stmt.where(kosul)

        toplam = int(self.db.scalar(sayim_stmt) or 0)
        liste_stmt = (
            liste_stmt.order_by(KitapDB.id)
            .limit(boyut)
            .offset((sayfa - 1) * boyut)
        )
        kitaplar = self.db.execute(liste_stmt).scalars().all()
        return [_kitap_cikti(k) for k in kitaplar], toplam

    def kitap_getir(self, kitap_id: int) -> KitapDetayCikti:
        stmt = (
            select(KitapDB)
            .where(KitapDB.id == kitap_id)
            .options(selectinload(KitapDB.nushalar))
        )
        kitap = self.db.execute(stmt).scalar_one_or_none()
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        return _kitap_detay_cikti(kitap)

    def kitap_ekle(self, veri: KitapGirdi) -> KitapDetayCikti:
        kitap = KitapDB(**veri.model_dump())
        self.db.add(kitap)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu ISBN zaten kayıtlı",
            ) from None
        return self.kitap_getir(kitap.id)

    def kitap_guncelle(self, kitap_id: int, veri: KitapGirdi) -> KitapDetayCikti:
        kitap = self.db.get(KitapDB, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        for alan, deger in veri.model_dump().items():
            setattr(kitap, alan, deger)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu ISBN başka bir kitaba ait",
            ) from None
        return self.kitap_getir(kitap.id)

    def kitap_sil(self, kitap_id: int) -> None:
        kitap = self.db.get(KitapDB, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")

        aktif_odunc_stmt = (
            select(func.count())
            .select_from(OduncDB)
            .join(NushaDB, OduncDB.nusha_id == NushaDB.id)
            .where(NushaDB.kitap_id == kitap_id, OduncDB.durum == "aktif")
        )
        if (self.db.scalar(aktif_odunc_stmt) or 0) > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Aktif ödüncü olan kitap silinemez",
            )

        self.db.delete(kitap)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="İlişkili ödünç kayıtları bulunduğu için kitap silinemez",
            ) from None

    # --- Nüsha ---

    def nusha_ekle(self, kitap_id: int, veri: NushaOlustur) -> NushaCikti:
        kitap = self.db.get(KitapDB, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        nusha = NushaDB(kitap_id=kitap_id, barkod=veri.barkod, durum=veri.durum)
        self.db.add(nusha)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu barkod zaten kayıtlı",
            ) from None
        self.db.refresh(nusha)
        return NushaCikti.model_validate(nusha, from_attributes=True)

    # --- Ödünç ---

    def aktif_odunc_sayisi(self, kullanici_id: int) -> int:
        stmt = (
            select(func.count())
            .select_from(OduncDB)
            .where(
                OduncDB.kullanici_id == kullanici_id,
                OduncDB.durum == "aktif",
            )
        )
        return int(self.db.scalar(stmt) or 0)

    def _odunc_yukle(self, odunc_id: int) -> OduncDB:
        stmt = (
            select(OduncDB)
            .where(OduncDB.id == odunc_id)
            .options(
                selectinload(OduncDB.nusha).selectinload(NushaDB.kitap),
                selectinload(OduncDB.kullanici),
            )
        )
        odunc = self.db.execute(stmt).scalar_one_or_none()
        if odunc is None:
            raise HTTPException(status_code=404, detail="Ödünç kaydı bulunamadı")
        return odunc

    def odunc_ver(self, veri: OduncGirdi) -> OduncCikti:
        nusha = self.db.get(NushaDB, veri.nusha_id)
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        kullanici = self.db.get(KullaniciDB, veri.kullanici_id)
        if kullanici is None:
            raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı")
        if nusha.durum != "rafta":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Nüsha rafta değil",
            )
        if self.aktif_odunc_sayisi(veri.kullanici_id) >= AKTIF_ODUNC_LIMITI:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ödünç limiti dolu (en fazla 3 aktif ödünç)",
            )

        simdi = datetime.now()
        nusha.durum = "oduncte"
        odunc = OduncDB(
            nusha_id=veri.nusha_id,
            kullanici_id=veri.kullanici_id,
            alis_tarihi=simdi.isoformat(),
            son_iade_tarihi=(simdi + timedelta(days=ODUNC_SURESI_GUN)).isoformat(),
            durum="aktif",
        )
        self.db.add(odunc)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu nüsha zaten aktif bir ödünçte",
            ) from None
        return _odunc_cikti(self._odunc_yukle(odunc.id))

    def iade_al(self, odunc_id: int) -> OduncCikti:
        odunc = self._odunc_yukle(odunc_id)
        if odunc.durum != "aktif":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu ödünç zaten iade edilmiş",
            )

        simdi = datetime.now().isoformat()
        odunc.durum = "iade_edildi"
        odunc.iade_tarihi = simdi
        if odunc.nusha is not None:
            odunc.nusha.durum = "rafta"
            # Sırada bekleyen ilk rezervasyon varsa hazır olarak işaretle
            rez_stmt = (
                select(RezervasyonDB)
                .where(
                    RezervasyonDB.kitap_id == odunc.nusha.kitap_id,
                    RezervasyonDB.durum == "bekliyor",
                )
                .order_by(RezervasyonDB.olusturma_zamani, RezervasyonDB.id)
            )
            siradaki = self.db.execute(rez_stmt).scalars().first()
            if siradaki is not None:
                siradaki.durum = "hazir"

        self.db.commit()
        return _odunc_cikti(self._odunc_yukle(odunc.id))

    def oduncleri_listele(self, gecikmis: bool = False) -> list[OduncCikti]:
        stmt = select(OduncDB).options(
            selectinload(OduncDB.nusha).selectinload(NushaDB.kitap),
            selectinload(OduncDB.kullanici),
        )
        if gecikmis:
            simdi = datetime.now().isoformat()
            stmt = stmt.where(
                OduncDB.durum == "aktif",
                OduncDB.son_iade_tarihi < simdi,
            )
        stmt = stmt.order_by(OduncDB.son_iade_tarihi, OduncDB.id)
        return [_odunc_cikti(o) for o in self.db.execute(stmt).scalars().all()]

    def kullanici_oduncleri(self, kullanici_id: int) -> list[OduncCikti]:
        stmt = (
            select(OduncDB)
            .where(OduncDB.kullanici_id == kullanici_id)
            .options(
                selectinload(OduncDB.nusha).selectinload(NushaDB.kitap),
                selectinload(OduncDB.kullanici),
            )
            .order_by(OduncDB.durum, OduncDB.son_iade_tarihi)
        )
        return [_odunc_cikti(o) for o in self.db.execute(stmt).scalars().all()]

    # --- Rezervasyon ---

    def _rezervasyon_yukle(self, rez_id: int) -> RezervasyonDB:
        stmt = (
            select(RezervasyonDB)
            .where(RezervasyonDB.id == rez_id)
            .options(
                selectinload(RezervasyonDB.kitap),
                selectinload(RezervasyonDB.kullanici),
            )
        )
        rez = self.db.execute(stmt).scalar_one_or_none()
        if rez is None:
            raise HTTPException(status_code=404, detail="Rezervasyon bulunamadı")
        return rez

    def rezervasyon_ekle(
        self, kitap_id: int, kullanici_id: int
    ) -> RezervasyonCikti:
        kitap = self.db.get(KitapDB, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")

        rafta_stmt = (
            select(func.count())
            .select_from(NushaDB)
            .where(NushaDB.kitap_id == kitap_id, NushaDB.durum == "rafta")
        )
        if (self.db.scalar(rafta_stmt) or 0) > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Rafta müsait nüsha varken rezervasyon yapılamaz",
            )

        mevcut_stmt = select(RezervasyonDB).where(
            RezervasyonDB.kitap_id == kitap_id,
            RezervasyonDB.kullanici_id == kullanici_id,
            RezervasyonDB.durum.in_(["bekliyor", "hazir"]),
        )
        if self.db.execute(mevcut_stmt).scalars().first() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu kitap için zaten aktif bir rezervasyonunuz var",
            )

        rez = RezervasyonDB(
            kitap_id=kitap_id,
            kullanici_id=kullanici_id,
            olusturma_zamani=datetime.now().isoformat(),
            durum="bekliyor",
        )
        self.db.add(rez)
        self.db.commit()
        return _rezervasyon_cikti(self._rezervasyon_yukle(rez.id))

    def rezervasyon_iptal(self, rez_id: int, kullanici_id: int) -> None:
        rez = self.db.get(RezervasyonDB, rez_id)
        if rez is None:
            raise HTTPException(status_code=404, detail="Rezervasyon bulunamadı")
        if rez.kullanici_id != kullanici_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Yalnızca kendi rezervasyonunuzu iptal edebilirsiniz",
            )
        if rez.durum not in ("bekliyor", "hazir"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu rezervasyon artık iptal edilemez",
            )
        rez.durum = "iptal"
        self.db.commit()

    def kullanici_rezervasyonlari(
        self, kullanici_id: int
    ) -> list[RezervasyonCikti]:
        stmt = (
            select(RezervasyonDB)
            .where(RezervasyonDB.kullanici_id == kullanici_id)
            .options(
                selectinload(RezervasyonDB.kitap),
                selectinload(RezervasyonDB.kullanici),
            )
            .order_by(RezervasyonDB.olusturma_zamani.desc(), RezervasyonDB.id.desc())
        )
        return [
            _rezervasyon_cikti(r) for r in self.db.execute(stmt).scalars().all()
        ]
