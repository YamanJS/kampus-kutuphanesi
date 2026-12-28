"""İstek gövdesi boyut sınırı middleware'i (E3)."""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.ayarlar import get_ayarlar


class GovdeSiniriMiddleware(BaseHTTPMiddleware):
    """`Content-Length` sınırını aşan istekleri gövde okunmadan 413 ile reddeder."""

    async def dispatch(self, request: Request, call_next) -> Response:
        ayarlar = get_ayarlar()
        icerik_uzunlugu = request.headers.get("content-length")
        if icerik_uzunlugu is not None:
            try:
                boyut = int(icerik_uzunlugu)
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Geçersiz Content-Length başlığı"},
                )
            if boyut > ayarlar.govde_boyutu_limiti_bayt:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "İstek gövdesi izin verilen azami boyutu aşıyor"},
                )
        return await call_next(request)
