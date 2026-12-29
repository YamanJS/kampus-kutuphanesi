"""Ödünç verme, iade alma ve gecikmiş ödünç rotaları."""

from fastapi import APIRouter, Depends, Query

from app.bagimliliklar import get_servis, kutuphaneci_gerekli, mevcut_kullanici
from app.depo import KutuphaneServisi
from app.modeller import OduncCikti, OduncGirdi
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/oduncler", tags=["oduncler"])


# Sabit yol parametreli yoldan (/oduncler/{odunc_id}) ÖNCE tanımlanmalıdır.
@router.get("/benim", response_model=list[OduncCikti])
def benim_odunclerim(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[OduncCikti]:
    """Oturum açmış kullanıcının kendi ödünç geçmişini döner."""
    return servis.kullanici_oduncleri(kullanici.id)


@router.get("", response_model=list[OduncCikti])
def oduncleri_listele(
    gecikmis: bool = Query(default=False),
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[OduncCikti]:
    """Kütüphaneci için tüm veya yalnızca gecikmiş ödünçleri listeler."""
    return servis.oduncleri_listele(gecikmis=gecikmis)


@router.post("", response_model=OduncCikti, status_code=201)
def odunc_ver(
    veri: OduncGirdi,
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> OduncCikti:
    """Bir nüshayı bir üyeye 14 günlüğüne ödünç verir."""
    return servis.odunc_ver(veri)


@router.post("/{odunc_id}/iade", response_model=OduncCikti)
def iade_al(
    odunc_id: int,
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> OduncCikti:
    """Aktif ödüncü iade alır; kayıt silinmez, nüsha `rafta` durumuna döner."""
    return servis.iade_al(odunc_id)


@router.post("/{odunc_id}/uzat", response_model=OduncCikti)
def odunc_uzat(
    odunc_id: int,
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> OduncCikti:
    """E5: Rezervasyonu olmayan aktif bir ödüncü bir kez 7 gün uzatır."""
    return servis.odunc_uzat(odunc_id, kullanici)
