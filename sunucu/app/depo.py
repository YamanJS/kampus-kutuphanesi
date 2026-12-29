"""Veri erişim ve iş kuralları katmanı (`KutuphaneServisi`).

Tüm veritabanı sorguları SQLAlchemy 2 `select()` API'siyle yazılır.
Çakışma ve bütünlük hataları `rollback()` + `HTTP 409` olarak çevrilir.
"""

import re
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
    NushaGuncelle,
    NushaOlustur,
    OduncCikti,
    OduncGirdi,
    RezervasyonCikti,
    UyeOzetCikti,
)
from app.orm_modeller import (
    KitapDB,
    KullaniciDB,
    NushaDB,
    OduncDB,
    RezervasyonDB,
)
from app.veritabani import tr_kucuk

AKTIF_ODUNC_LIMITI = 3
ODUNC_SURESI_GUN = 14
UZATMA_SURESI_GUN = 7
AKTIF_REZ_DURUMLARI = ("bekliyor", "hazir")


def _nusha_cikti(nusha: NushaDB, kitap_baslik: str | None = None) -> NushaCikti:
    baslik = kitap_baslik
    if baslik is None and "kitap" in nusha.__dict__ and nusha.kitap is not None:
        baslik = nusha.kitap.baslik
    return NushaCikti(
        id=nusha.id,
        kitap_id=nusha.kitap_id,
        barkod=nusha.barkod,
        durum=nusha.durum,  # type: ignore[arg-type]
        kitap_baslik=baslik,
    )


def _kitap_cikti(kitap: KitapDB) -> KitapCikti:
    toplam = len(kitap.nushalar)
    rafta = sum(1 for n in kitap.nushalar if n.durum == "rafta")
    rezervasyonlar = (
        kitap.rezervasyonlar if "rezervasyonlar" in kitap.__dict__ else []
    )
    hazir_rez = sum(1 for r in rezervasyonlar if r.durum == "hazir")
    aktif_rez = sum(1 for r in rezervasyonlar if r.durum in AKTIF_REZ_DURUMLARI)
    serbest_rafta = max(0, rafta - hazir_rez)
    return KitapCikti(
        id=kitap.id,
        baslik=kitap.baslik,
        yazar=kitap.yazar,
        isbn=kitap.isbn,
        yayin_yili=kitap.yayin_yili,
        kategori=kitap.kategori,
        toplam_nusha=toplam,
        rafta_sayisi=rafta,
        serbest_rafta_sayisi=serbest_rafta,
        aktif_rezervasyon_sayisi=aktif_rez,
    )


def _kitap_detay_cikti(kitap: KitapDB) -> KitapDetayCikti:
    temel = _kitap_cikti(kitap)
    nushalar = [
        _nusha_cikti(n, kitap_baslik=kitap.baslik)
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
        uzatildi=bool(odunc.uzatildi),
        barkod=odunc.nusha.barkod if odunc.nusha else None,
        kitap_id=odunc.nusha.kitap_id if odunc.nusha else None,
        kitap_baslik=(
            odunc.nusha.kitap.baslik
            if odunc.nusha and odunc.nusha.kitap
            else None
        ),
        kullanici_adi=(
            odunc.kullanici.kullanici_adi if odunc.kullanici else None
        ),
    )


class KutuphaneServisi:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Rezervasyon kuyruğu senkronizasyonu ---

    def _rezervasyon_sirasini_guncelle(self, kitap_id: int) -> None:
        """Kitabın `rafta` nüsha sayısıyla `hazir` rezervasyon sayısını dengeler.

        Değişmez kural:
          hazir_sayisi == min(rafta_sayisi, aktif_rezervasyon_sayisi)
        """
        rafta_stmt = (
            select(func.count())
            .select_from(NushaDB)
            .where(NushaDB.kitap_id == kitap_id, NushaDB.durum == "rafta")
        )
        rafta_sayisi = int(self.db.scalar(rafta_stmt) or 0)

        aktif_stmt = (
            select(RezervasyonDB)
            .where(
                RezervasyonDB.kitap_id == kitap_id,
                RezervasyonDB.durum.in_(AKTIF_REZ_DURUMLARI),
            )
            .order_by(RezervasyonDB.olusturma_zamani, RezervasyonDB.id)
        )
        aktif_rezervasyonlar = list(self.db.execute(aktif_stmt).scalars().all())

        for indeks, rez in enumerate(aktif_rezervasyonlar):
            hedef_durum = "hazir" if indeks < rafta_sayisi else "bekliyor"
            if rez.durum != hedef_durum:
                rez.durum = hedef_durum

    def _rezervasyon_cikti_olustur(
        self, rez: RezervasyonDB
    ) -> RezervasyonCikti:
        sira: int | None = None
        uygun_nusha_id: int | None = None
        uygun_nusha_barkod: str | None = None

        if rez.durum in AKTIF_REZ_DURUMLARI:
            kuyruk_stmt = (
                select(RezervasyonDB.id)
                .where(
                    RezervasyonDB.kitap_id == rez.kitap_id,
                    RezervasyonDB.durum.in_(AKTIF_REZ_DURUMLARI),
                )
                .order_by(RezervasyonDB.olusturma_zamani, RezervasyonDB.id)
            )
            kuyruk_idler = list(self.db.execute(kuyruk_stmt).scalars().all())
            if rez.id in kuyruk_idler:
                sira = kuyruk_idler.index(rez.id) + 1

        if rez.durum == "hazir":
            nusha_stmt = (
                select(NushaDB)
                .where(
                    NushaDB.kitap_id == rez.kitap_id,
                    NushaDB.durum == "rafta",
                )
                .order_by(NushaDB.id)
            )
            uygun_nusha = self.db.execute(nusha_stmt).scalars().first()
            if uygun_nusha is not None:
                uygun_nusha_id = uygun_nusha.id
                uygun_nusha_barkod = uygun_nusha.barkod

        return RezervasyonCikti(
            id=rez.id,
            kitap_id=rez.kitap_id,
            kullanici_id=rez.kullanici_id,
            olusturma_zamani=rez.olusturma_zamani,
            durum=rez.durum,  # type: ignore[arg-type]
            sira=sira,
            uygun_nusha_id=uygun_nusha_id,
            uygun_nusha_barkod=uygun_nusha_barkod,
            kitap_baslik=rez.kitap.baslik if rez.kitap else None,
            kitap_yazar=rez.kitap.yazar if rez.kitap else None,
            kullanici_adi=(
                rez.kullanici.kullanici_adi if rez.kullanici else None
            ),
        )

    # --- Kullanıcı / Üye listesi (Kütüphaneci için) ---

    def kullanicilari_listele(
        self,
        rol: str | None = None,
        q: str | None = None,
    ) -> list[UyeOzetCikti]:
        stmt = (
            select(KullaniciDB)
            .options(
                selectinload(KullaniciDB.oduncler),
                selectinload(KullaniciDB.rezervasyonlar),
            )
            .order_by(KullaniciDB.id)
        )
        if rol and rol.strip():
            stmt = stmt.where(KullaniciDB.rol == rol.strip())
        if q and q.strip():
            terim = tr_kucuk(q.strip())
            stmt = stmt.where(
                or_(
                    func.tr_kucuk(KullaniciDB.kullanici_adi).contains(
                        terim, autoescape=True
                    ),
                    func.tr_kucuk(KullaniciDB.eposta).contains(
                        terim, autoescape=True
                    ),
                )
            )

        simdi = datetime.now().isoformat()
        sonuc: list[UyeOzetCikti] = []
        for k in self.db.execute(stmt).scalars().all():
            aktif_oduncler = [o for o in k.oduncler if o.durum == "aktif"]
            gecikmis = sum(
                1 for o in aktif_oduncler if o.son_iade_tarihi < simdi
            )
            aktif_rez = sum(
                1 for r in k.rezervasyonlar if r.durum in AKTIF_REZ_DURUMLARI
            )
            sonuc.append(
                UyeOzetCikti(
                    id=k.id,
                    kullanici_adi=k.kullanici_adi,
                    eposta=k.eposta,
                    rol=k.rol,  # type: ignore[arg-type]
                    olusturma_zamani=k.olusturma_zamani,
                    aktif_odunc_sayisi=len(aktif_oduncler),
                    gecikmis_odunc_sayisi=gecikmis,
                    aktif_rezervasyon_sayisi=aktif_rez,
                )
            )
        return sonuc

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
            terim = tr_kucuk(q.strip())
            kosullar.append(
                or_(
                    func.tr_kucuk(KitapDB.baslik).contains(
                        terim, autoescape=True
                    ),
                    func.tr_kucuk(KitapDB.yazar).contains(
                        terim, autoescape=True
                    ),
                )
            )

        sayim_stmt = select(func.count()).select_from(KitapDB)
        liste_stmt = select(KitapDB).options(
            selectinload(KitapDB.nushalar),
            selectinload(KitapDB.rezervasyonlar),
        )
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
            .options(
                selectinload(KitapDB.nushalar),
                selectinload(KitapDB.rezervasyonlar),
            )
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

    def kitap_guncelle(
        self, kitap_id: int, veri: KitapGirdi
    ) -> KitapDetayCikti:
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

        gecmis_odunc_stmt = (
            select(func.count())
            .select_from(OduncDB)
            .join(NushaDB, OduncDB.nusha_id == NushaDB.id)
            .where(NushaDB.kitap_id == kitap_id)
        )
        if (self.db.scalar(gecmis_odunc_stmt) or 0) > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ödünç geçmişi bulunan kitap silinemez",
            )

        self.db.delete(kitap)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="İlişkili kayıtlar bulunduğu için kitap silinemez",
            ) from None

    # --- Nüsha ---

    def nushalari_listele(
        self,
        kitap_id: int | None = None,
        durum: str | None = None,
    ) -> list[NushaCikti]:
        stmt = (
            select(NushaDB)
            .options(selectinload(NushaDB.kitap))
            .order_by(NushaDB.kitap_id, NushaDB.id)
        )
        if kitap_id is not None:
            stmt = stmt.where(NushaDB.kitap_id == kitap_id)
        if durum and durum.strip():
            stmt = stmt.where(NushaDB.durum == durum.strip())
        return [_nusha_cikti(n) for n in self.db.execute(stmt).scalars().all()]

    def sonraki_barkod_oner(self) -> str:
        barkodlar = self.db.execute(select(NushaDB.barkod)).scalars().all()
        en_buyuk = 0
        desen = re.compile(r"^KTU-(\d+)$", re.IGNORECASE)
        mevcut_kume = {b.upper() for b in barkodlar}
        for b in barkodlar:
            eslesme = desen.match(b.strip())
            if eslesme:
                en_buyuk = max(en_buyuk, int(eslesme.group(1)))
        aday_no = en_buyuk + 1
        while f"KTU-{aday_no:04d}" in mevcut_kume:
            aday_no += 1
        return f"KTU-{aday_no:04d}"

    def nusha_ekle(self, kitap_id: int, veri: NushaOlustur) -> NushaCikti:
        kitap = self.db.get(KitapDB, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        nusha = NushaDB(
            kitap_id=kitap_id, barkod=veri.barkod, durum=veri.durum
        )
        self.db.add(nusha)
        try:
            self.db.flush()
            self._rezervasyon_sirasini_guncelle(kitap_id)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu barkod zaten kayıtlı",
            ) from None
        self.db.refresh(nusha)
        return _nusha_cikti(nusha, kitap_baslik=kitap.baslik)

    def nusha_guncelle(
        self, nusha_id: int, veri: NushaGuncelle
    ) -> NushaCikti:
        stmt = (
            select(NushaDB)
            .where(NushaDB.id == nusha_id)
            .options(selectinload(NushaDB.kitap))
        )
        nusha = self.db.execute(stmt).scalar_one_or_none()
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")

        if veri.durum is not None and veri.durum != nusha.durum:
            if nusha.durum == "oduncte":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Ödünçteki nüshanın durumu doğrudan değiştirilemez; önce iade alın",
                )
            nusha.durum = veri.durum

        if veri.barkod is not None:
            nusha.barkod = veri.barkod

        try:
            self.db.flush()
            self._rezervasyon_sirasini_guncelle(nusha.kitap_id)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu barkod zaten kayıtlı",
            ) from None
        self.db.refresh(nusha)
        return _nusha_cikti(
            nusha,
            kitap_baslik=nusha.kitap.baslik if nusha.kitap else None,
        )

    def nusha_sil(self, nusha_id: int) -> None:
        nusha = self.db.get(NushaDB, nusha_id)
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        if nusha.durum == "oduncte":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Aktif ödüncü olan nüsha silinemez",
            )
        odunc_sayisi = int(
            self.db.scalar(
                select(func.count())
                .select_from(OduncDB)
                .where(OduncDB.nusha_id == nusha_id)
            )
            or 0
        )
        if odunc_sayisi > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ödünç geçmişi bulunan nüsha silinemez; durumunu 'kayip' yapabilirsiniz",
            )

        kitap_id = nusha.kitap_id
        self.db.delete(nusha)
        self.db.flush()
        self._rezervasyon_sirasini_guncelle(kitap_id)
        self.db.commit()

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
            raise HTTPException(
                status_code=404, detail="Ödünç kaydı bulunamadı"
            )
        return odunc

    def odunc_ver(self, veri: OduncGirdi) -> OduncCikti:
        nusha = self.db.get(NushaDB, veri.nusha_id)
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        kullanici = self.db.get(KullaniciDB, veri.kullanici_id)
        if kullanici is None:
            raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı")
        if kullanici.rol != "uye":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Yalnızca üye hesaplarına ödünç verilebilir",
            )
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

        # Rezervasyon önceliğini denetle ve üyenin rezervasyonu varsa tamamla
        self._rezervasyon_sirasini_guncelle(nusha.kitap_id)
        rafta_sayisi = int(
            self.db.scalar(
                select(func.count())
                .select_from(NushaDB)
                .where(
                    NushaDB.kitap_id == nusha.kitap_id,
                    NushaDB.durum == "rafta",
                )
            )
            or 0
        )
        hazir_sayisi = int(
            self.db.scalar(
                select(func.count())
                .select_from(RezervasyonDB)
                .where(
                    RezervasyonDB.kitap_id == nusha.kitap_id,
                    RezervasyonDB.durum == "hazir",
                )
            )
            or 0
        )
        kullanici_rez = (
            self.db.execute(
                select(RezervasyonDB)
                .where(
                    RezervasyonDB.kitap_id == nusha.kitap_id,
                    RezervasyonDB.kullanici_id == veri.kullanici_id,
                    RezervasyonDB.durum.in_(AKTIF_REZ_DURUMLARI),
                )
                .order_by(RezervasyonDB.olusturma_zamani, RezervasyonDB.id)
            )
            .scalars()
            .first()
        )

        if (
            rafta_sayisi <= hazir_sayisi
            and (kullanici_rez is None or kullanici_rez.durum != "hazir")
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu kitabın raftaki nüshası rezervasyon sırasındaki üye için ayrılmıştır",
            )

        if kullanici_rez is not None:
            kullanici_rez.durum = "tamamlandi"

        simdi = datetime.now()
        nusha.durum = "oduncte"
        odunc = OduncDB(
            nusha_id=veri.nusha_id,
            kullanici_id=veri.kullanici_id,
            alis_tarihi=simdi.isoformat(),
            son_iade_tarihi=(
                simdi + timedelta(days=ODUNC_SURESI_GUN)
            ).isoformat(),
            durum="aktif",
        )
        self.db.add(odunc)
        try:
            self.db.flush()
            self._rezervasyon_sirasini_guncelle(nusha.kitap_id)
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
            self.db.flush()
            self._rezervasyon_sirasini_guncelle(odunc.nusha.kitap_id)

        self.db.commit()
        return _odunc_cikti(self._odunc_yukle(odunc.id))

    def odunc_uzat(
        self, odunc_id: int, istek_yapan: KullaniciDB
    ) -> OduncCikti:
        """E5: Rezervasyonu olmayan aktif bir ödüncü bir kez 7 gün uzatır."""
        odunc = self._odunc_yukle(odunc_id)

        if (
            istek_yapan.rol != "kutuphaneci"
            and odunc.kullanici_id != istek_yapan.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Yalnızca kendi ödüncünüzün süresini uzatabilirsiniz",
            )

        if odunc.durum != "aktif":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="İade edilmiş ödüncün süresi uzatılamaz",
            )

        if odunc.uzatildi:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu ödünç daha önce uzatılmış; yalnızca bir kez uzatılabilir",
            )

        simdi = datetime.now().isoformat()
        if odunc.son_iade_tarihi < simdi:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="İade süresi geçmiş (gecikmiş) ödünç uzatılamaz",
            )

        if odunc.nusha is not None:
            aktif_rez_sayisi = int(
                self.db.scalar(
                    select(func.count())
                    .select_from(RezervasyonDB)
                    .where(
                        RezervasyonDB.kitap_id == odunc.nusha.kitap_id,
                        RezervasyonDB.durum.in_(AKTIF_REZ_DURUMLARI),
                    )
                )
                or 0
            )
            if aktif_rez_sayisi > 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Bu kitap için bekleyen rezervasyon bulunduğundan süre uzatılamaz",
                )

        mevcut_son_iade = datetime.fromisoformat(odunc.son_iade_tarihi)
        odunc.son_iade_tarihi = (
            mevcut_son_iade + timedelta(days=UZATMA_SURESI_GUN)
        ).isoformat()
        odunc.uzatildi = True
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
        stmt = stmt.order_by(OduncDB.durum, OduncDB.son_iade_tarihi, OduncDB.id)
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
            raise HTTPException(
                status_code=404, detail="Rezervasyon bulunamadı"
            )
        return rez

    def rezervasyon_ekle(
        self, kitap_id: int, kullanici_id: int
    ) -> RezervasyonCikti:
        kitap = self.db.get(KitapDB, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")

        kullanici = self.db.get(KullaniciDB, kullanici_id)
        if kullanici is None:
            raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı")

        # Kayıtlı (kayıp olmayan) hiç nüsha yoksa rezervasyon açılamaz
        gecerli_nusha_sayisi = int(
            self.db.scalar(
                select(func.count())
                .select_from(NushaDB)
                .where(
                    NushaDB.kitap_id == kitap_id,
                    NushaDB.durum.in_(("rafta", "oduncte")),
                )
            )
            or 0
        )
        if gecerli_nusha_sayisi == 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu kitabın ödünç verilebilir nüshası bulunmadığından rezervasyon yapılamaz",
            )

        # Üyenin bu kitapta zaten aktif bir rezervasyonu varsa 409
        mevcut_stmt = select(RezervasyonDB).where(
            RezervasyonDB.kitap_id == kitap_id,
            RezervasyonDB.kullanici_id == kullanici_id,
            RezervasyonDB.durum.in_(AKTIF_REZ_DURUMLARI),
        )
        if self.db.execute(mevcut_stmt).scalars().first() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu kitap için zaten aktif bir rezervasyonunuz var",
            )

        # Üye bu kitabın bir nüshasını zaten ödünçte tutuyorsa 409
        eldeki_odunc_stmt = (
            select(func.count())
            .select_from(OduncDB)
            .join(NushaDB, OduncDB.nusha_id == NushaDB.id)
            .where(
                NushaDB.kitap_id == kitap_id,
                OduncDB.kullanici_id == kullanici_id,
                OduncDB.durum == "aktif",
            )
        )
        if (self.db.scalar(eldeki_odunc_stmt) or 0) > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu kitabın bir nüshası zaten aktif ödüncünüzde",
            )

        self._rezervasyon_sirasini_guncelle(kitap_id)
        rafta_sayisi = int(
            self.db.scalar(
                select(func.count())
                .select_from(NushaDB)
                .where(NushaDB.kitap_id == kitap_id, NushaDB.durum == "rafta")
            )
            or 0
        )
        hazir_sayisi = int(
            self.db.scalar(
                select(func.count())
                .select_from(RezervasyonDB)
                .where(
                    RezervasyonDB.kitap_id == kitap_id,
                    RezervasyonDB.durum == "hazir",
                )
            )
            or 0
        )
        if rafta_sayisi - hazir_sayisi > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Rafta müsait nüsha varken rezervasyon yapılamaz",
            )

        rez = RezervasyonDB(
            kitap_id=kitap_id,
            kullanici_id=kullanici_id,
            olusturma_zamani=datetime.now().isoformat(),
            durum="bekliyor",
        )
        self.db.add(rez)
        self.db.flush()
        self._rezervasyon_sirasini_guncelle(kitap_id)
        self.db.commit()
        return self._rezervasyon_cikti_olustur(
            self._rezervasyon_yukle(rez.id)
        )

    def rezervasyon_iptal(self, rez_id: int, kullanici_id: int) -> None:
        rez = self.db.get(RezervasyonDB, rez_id)
        if rez is None:
            raise HTTPException(
                status_code=404, detail="Rezervasyon bulunamadı"
            )
        if rez.kullanici_id != kullanici_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Yalnızca kendi rezervasyonunuzu iptal edebilirsiniz",
            )
        if rez.durum not in AKTIF_REZ_DURUMLARI:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu rezervasyon artık iptal edilemez",
            )
        kitap_id = rez.kitap_id
        rez.durum = "iptal"
        self.db.flush()
        self._rezervasyon_sirasini_guncelle(kitap_id)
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
            .order_by(
                RezervasyonDB.olusturma_zamani.desc(),
                RezervasyonDB.id.desc(),
            )
        )
        return [
            self._rezervasyon_cikti_olustur(r)
            for r in self.db.execute(stmt).scalars().all()
        ]

    def rezervasyonlari_listele(
        self, yalniz_aktif: bool = False
    ) -> list[RezervasyonCikti]:
        stmt = select(RezervasyonDB).options(
            selectinload(RezervasyonDB.kitap),
            selectinload(RezervasyonDB.kullanici),
        )
        if yalniz_aktif:
            stmt = stmt.where(RezervasyonDB.durum.in_(AKTIF_REZ_DURUMLARI))
        stmt = stmt.order_by(
            RezervasyonDB.olusturma_zamani, RezervasyonDB.id
        )
        return [
            self._rezervasyon_cikti_olustur(r)
            for r in self.db.execute(stmt).scalars().all()
        ]
