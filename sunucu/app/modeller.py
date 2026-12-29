"""Pydantic 2 girdi ve çıktı modelleri (camelCase JSON sözleşmesi)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

RolTipi = Literal["uye", "kutuphaneci"]
NushaDurumu = Literal["rafta", "oduncte", "kayip"]
NushaDuzenleDurumu = Literal["rafta", "kayip"]
OduncDurumu = Literal["aktif", "iade_edildi"]
RezervasyonDurumu = Literal["bekliyor", "hazir", "iptal", "tamamlandi"]


class KamelModel(BaseModel):
    """snake_case Python alanlarını camelCase JSON'a bağlayan taban sınıf."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        str_strip_whitespace=True,
    )


# --- Kimlik doğrulama ve kullanıcı ---


class KullaniciKayit(KamelModel):
    kullanici_adi: str = Field(min_length=3, max_length=50)
    eposta: str = Field(min_length=3, max_length=120)
    sifre: str = Field(min_length=8, max_length=72)


class KullaniciCikti(KamelModel):
    id: int
    kullanici_adi: str
    eposta: str
    rol: RolTipi
    olusturma_zamani: str


class UyeOzetCikti(KullaniciCikti):
    """Kütüphaneci panelinde üyeleri ödünç/rezervasyon özetleriyle listeler."""

    aktif_odunc_sayisi: int = 0
    gecikmis_odunc_sayisi: int = 0
    aktif_rezervasyon_sayisi: int = 0


class Token(BaseModel):
    """OAuth2 / RFC 6749 standardı gereği snake_case döner."""

    access_token: str
    token_type: str = "bearer"


# --- Kitap ve Nüsha ---


class NushaOlustur(KamelModel):
    barkod: str = Field(min_length=3, max_length=50)
    durum: NushaDuzenleDurumu = "rafta"


class NushaGuncelle(KamelModel):
    barkod: str | None = Field(default=None, min_length=3, max_length=50)
    durum: NushaDuzenleDurumu | None = None


class NushaCikti(KamelModel):
    id: int
    kitap_id: int
    barkod: str
    durum: NushaDurumu
    kitap_baslik: str | None = None


class KitapGirdi(KamelModel):
    baslik: str = Field(min_length=1, max_length=200)
    yazar: str = Field(min_length=1, max_length=150)
    isbn: str = Field(min_length=10, max_length=20)
    yayin_yili: int = Field(ge=1450, le=2100)
    kategori: str = Field(min_length=1, max_length=80)


class KitapCikti(KitapGirdi):
    id: int
    toplam_nusha: int = 0
    rafta_sayisi: int = 0
    serbest_rafta_sayisi: int = 0
    aktif_rezervasyon_sayisi: int = 0


class KitapDetayCikti(KitapCikti):
    nushalar: list[NushaCikti] = []


# --- Ödünç ---


class OduncGirdi(KamelModel):
    nusha_id: int = Field(gt=0)
    kullanici_id: int = Field(gt=0)


class OduncCikti(KamelModel):
    id: int
    nusha_id: int
    kullanici_id: int
    alis_tarihi: str
    son_iade_tarihi: str
    iade_tarihi: str | None = None
    durum: OduncDurumu
    uzatildi: bool = False
    # Arayüz kolaylığı için ek okuma alanları
    barkod: str | None = None
    kitap_id: int | None = None
    kitap_baslik: str | None = None
    kullanici_adi: str | None = None


# --- Rezervasyon ---


class RezervasyonGirdi(KamelModel):
    kitap_id: int = Field(gt=0)


class RezervasyonCikti(KamelModel):
    id: int
    kitap_id: int
    kullanici_id: int
    olusturma_zamani: str
    durum: RezervasyonDurumu
    sira: int | None = None
    uygun_nusha_id: int | None = None
    uygun_nusha_barkod: str | None = None
    kitap_baslik: str | None = None
    kitap_yazar: str | None = None
    kullanici_adi: str | None = None
