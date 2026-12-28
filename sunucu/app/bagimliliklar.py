"""FastAPI bağımlılıkları: kimlik doğrulama, rol denetimi ve servis enjeksiyonu."""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.depo import KutuphaneServisi
from app.guvenlik import token_dogrula
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def mevcut_kullanici(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> KullaniciDB:
    """`Authorization: Bearer <token>` başlığını doğrular; aksi hâlde 401 fırlatır."""
    kimlik_hatasi = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kimlik doğrulanamadı",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = token_dogrula(token)
        kullanici_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise kimlik_hatasi from None

    kullanici = db.get(KullaniciDB, kullanici_id)
    if kullanici is None:
        raise kimlik_hatasi
    return kullanici


def kutuphaneci_gerekli(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
) -> KullaniciDB:
    """Yalnızca `kutuphaneci` rolüne izin verir; diğer rollere 403 döner."""
    if kullanici.rol != "kutuphaneci":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işlem için kütüphaneci yetkisi gerekir",
        )
    return kullanici


def get_servis(db: Session = Depends(get_db)) -> KutuphaneServisi:
    """Her istek için izole veritabanı oturumuyla `KutuphaneServisi` üretir."""
    return KutuphaneServisi(db)
