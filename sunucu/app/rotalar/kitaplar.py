"""Kitap kataloğu ve nüsha yönetimi rotaları."""

from fastapi import APIRouter, Depends, Query, Response, status

from app.bagimliliklar import get_servis, kutuphaneci_gerekli
from app.depo import KutuphaneServisi
from app.modeller import (
    KitapCikti,
    KitapDetayCikti,
    KitapGirdi,
    NushaCikti,
    NushaOlustur,
)
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/kitaplar", tags=["kitaplar"])


@router.get("/kategoriler", response_model=list[str])
def kategorileri_listele(
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[str]:
    """Katalogda mevcut benzersiz kategorileri döner."""
    return servis.kategorileri_getir()


@router.get("", response_model=list[KitapCikti])
def kitaplari_listele(
    response: Response,
    kategori: str | None = Query(default=None, max_length=80),
    q: str | None = Query(default=None, max_length=100),
    sayfa: int = Query(default=1, ge=1),
    boyut: int = Query(default=12, ge=1, le=50),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[KitapCikti]:
    """Katalog listesi: kategori filtresi, metin araması (`?q=`, E4) ve sayfalama."""
    kitaplar, toplam = servis.kitaplari_listele(
        kategori=kategori, q=q, sayfa=sayfa, boyut=boyut
    )
    response.headers["X-Toplam-Kayit"] = str(toplam)
    return kitaplar


@router.get("/{kitap_id}", response_model=KitapDetayCikti)
def kitap_detay(
    kitap_id: int,
    servis: KutuphaneServisi = Depends(get_servis),
) -> KitapDetayCikti:
    """Kitap ayrıntıları ve tüm nüshaların güncel durumunu döner."""
    return servis.kitap_getir(kitap_id)


@router.post("", response_model=KitapDetayCikti, status_code=201)
def kitap_ekle(
    veri: KitapGirdi,
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> KitapDetayCikti:
    return servis.kitap_ekle(veri)


@router.put("/{kitap_id}", response_model=KitapDetayCikti)
def kitap_guncelle(
    kitap_id: int,
    veri: KitapGirdi,
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> KitapDetayCikti:
    return servis.kitap_guncelle(kitap_id, veri)


@router.delete("/{kitap_id}", status_code=status.HTTP_204_NO_CONTENT)
def kitap_sil(
    kitap_id: int,
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> Response:
    servis.kitap_sil(kitap_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{kitap_id}/nushalar",
    response_model=NushaCikti,
    status_code=201,
)
def nusha_ekle(
    kitap_id: int,
    veri: NushaOlustur,
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> NushaCikti:
    return servis.nusha_ekle(kitap_id, veri)
