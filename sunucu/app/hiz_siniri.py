"""Sabit pencere (fixed window) hız sınırlayıcı (E3)."""

import time

from fastapi import HTTPException, Request, status

from app.ayarlar import get_ayarlar

# anahtar: istemci IP'si; değer: (başarısız/toplam deneme sayısı, pencere başlangıç zamanı)
hiz_siniri_deposu: dict[str, tuple[int, float]] = {}


def _istemci_anahtari(request: Request) -> str:
    return request.client.host if request.client else "bilinmeyen"


def hiz_sinirlayici(request: Request) -> None:
    """`/auth/token` rotasına `Depends(hiz_sinirlayici)` ile bağlanır."""
    ayarlar = get_ayarlar()
    anahtar = _istemci_anahtari(request)
    simdi = time.time()

    sayac, pencere_baslangici = hiz_siniri_deposu.get(anahtar, (0, simdi))
    if simdi - pencere_baslangici >= ayarlar.hiz_siniri_pencere_saniye:
        sayac, pencere_baslangici = 0, simdi

    sayac += 1
    hiz_siniri_deposu[anahtar] = (sayac, pencere_baslangici)

    if sayac > ayarlar.hiz_siniri_max_deneme:
        kalan_saniye = ayarlar.hiz_siniri_pencere_saniye - (
            simdi - pencere_baslangici
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Çok fazla deneme yapıldı, lütfen daha sonra tekrar deneyin",
            headers={"Retry-After": str(max(int(kalan_saniye), 1))},
        )


def hiz_siniri_basarili_giris_sifirla(request: Request) -> None:
    """Geçerli kimlik bilgileriyle giriş yapıldığında o IP'nin sayacını sıfırlar.

    Sınır zaten aşılmışsa `Depends(hiz_sinirlayici)` rota çalışmadan önce 429
    fırlattığı için kaba kuvvet koruması tam güçte kalır; normal kullanımda ise
    farklı hesaplar arasında geçiş yapılırken yanlış pozitif kilitlenme önlenir.
    """
    hiz_siniri_deposu.pop(_istemci_anahtari(request), None)
