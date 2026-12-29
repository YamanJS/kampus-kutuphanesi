"""Nüsha listeleme, barkod önerisi, durum güncelleme ve silme rotaları."""

from fastapi import APIRouter, Depends, Query, Response, status

from app.bagimliliklar import get_servis, kutuphaneci_gerekli
from app.depo import KutuphaneServisi
from app.modeller import NushaCikti, NushaGuncelle
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/nushalar", tags=["nushalar"])


@router.get("/sonraki-barkod", response_model=dict[str, str])
def sonraki_barkod(
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> dict[str, str]:
    """Yeni eklenecek nüsha için çakışmayan bir sonraki barkodu önerir."""
    return {"barkod": servis.sonraki_barkod_oner()}


@router.get("", response_model=list[NushaCikti])
def nushalari_listele(
    kitap_id: int | None = Query(default=None, alias="kitapId", gt=0),
    durum: str | None = Query(default=None, max_length=20),
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[NushaCikti]:
    """Kütüphaneci için nüshaları (isteğe bağlı kitap ve durum filtresiyle) listeler."""
    return servis.nushalari_listele(kitap_id=kitap_id, durum=durum)


@router.patch("/{nusha_id}", response_model=NushaCikti)
def nusha_guncelle(
    nusha_id: int,
    veri: NushaGuncelle,
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> NushaCikti:
    """Nüshanın barkodunu veya durumunu (`rafta` / `kayip`) günceller."""
    return servis.nusha_guncelle(nusha_id, veri)


@router.delete("/{nusha_id}", status_code=status.HTTP_204_NO_CONTENT)
def nusha_sil(
    nusha_id: int,
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> Response:
    """Ödünç geçmişi bulunmayan bir nüshayı siler."""
    servis.nusha_sil(nusha_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
