"""Kütüphaneci için üye/kullanıcı listeleme rotaları."""

from fastapi import APIRouter, Depends, Query

from app.bagimliliklar import get_servis, kutuphaneci_gerekli
from app.depo import KutuphaneServisi
from app.modeller import UyeOzetCikti
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/kullanicilar", tags=["kullanicilar"])


@router.get("", response_model=list[UyeOzetCikti])
def kullanicilari_listele(
    rol: str | None = Query(default=None, max_length=20),
    q: str | None = Query(default=None, max_length=100),
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[UyeOzetCikti]:
    """Kütüphaneci için kayıtlı üyeleri ödünç ve rezervasyon sayılarıyla listeler."""
    return servis.kullanicilari_listele(rol=rol, q=q)
