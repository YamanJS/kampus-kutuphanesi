"""Genel istisna işleyici: beklenmeyen hatalarda traceback sızıntısını önler (E3)."""

import traceback

from fastapi import Request
from fastapi.responses import JSONResponse

from app.gunluk import logger


async def genel_500_isleyici(request: Request, exc: Exception) -> JSONResponse:
    """İstemciye sabit 500 mesajı döner; ayrıntıyı yalnızca sunucu günlüğüne yazar."""
    logger.error(
        "beklenmeyen hata",
        extra={
            "yol": request.url.path,
            "metot": request.method,
            "hata_turu": type(exc).__name__,
            "iz": traceback.format_exc(),
        },
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Beklenmeyen bir hata oluştu"},
    )
