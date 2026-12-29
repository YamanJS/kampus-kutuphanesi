"""Rezervasyon oluşturma, listeleme ve iptal rotaları."""

from fastapi import APIRouter, Depends, Query, Response, status

from app.bagimliliklar import get_servis, kutuphaneci_gerekli, mevcut_kullanici
from app.depo import KutuphaneServisi
from app.modeller import RezervasyonCikti, RezervasyonGirdi
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/rezervasyonlar", tags=["rezervasyonlar"])


# Sabit yol parametreli yoldan ÖNCE tanımlanmalıdır.
@router.get("/benim", response_model=list[RezervasyonCikti])
def benim_rezervasyonlarim(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[RezervasyonCikti]:
    return servis.kullanici_rezervasyonlari(kullanici.id)


@router.get("", response_model=list[RezervasyonCikti])
def rezervasyonlari_listele(
    aktif: bool = Query(default=False),
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[RezervasyonCikti]:
    """Kütüphaneci için tüm veya yalnızca aktif rezervasyon kuyruğunu listeler."""
    return servis.rezervasyonlari_listele(yalniz_aktif=aktif)


@router.post("", response_model=RezervasyonCikti, status_code=201)
def rezervasyon_olustur(
    veri: RezervasyonGirdi,
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> RezervasyonCikti:
    return servis.rezervasyon_ekle(veri.kitap_id, kullanici.id)


@router.delete("/{rez_id}", status_code=status.HTTP_204_NO_CONTENT)
def rezervasyon_iptal(
    rez_id: int,
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> Response:
    servis.rezervasyon_iptal(rez_id, kullanici.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
