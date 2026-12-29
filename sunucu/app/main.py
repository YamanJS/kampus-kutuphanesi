"""Uygulama giriş noktası — Kampüs Kütüphanesi Ödünç ve Rezervasyon Sistemi API."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import orm_modeller  # noqa: F401
from app.ayarlar import get_ayarlar
from app.govde_siniri import GovdeSiniriMiddleware
from app.gunluk import IstekGunlukMiddleware
from app.guvenlik_basliklari import GuvenlikBasliklariMiddleware
from app.hata_isleyici import genel_500_isleyici
from app.rotalar import (
    auth,
    kitaplar,
    kullanicilar,
    nushalar,
    oduncler,
    rezervasyonlar,
)
from app.veritabani import Base, eksik_sutunlari_tamamla, engine

app = FastAPI(
    title="Kampüs Kütüphanesi Ödünç ve Rezervasyon Sistemi API",
    version="1.0.0",
)

Base.metadata.create_all(engine)
eksik_sutunlari_tamamla(engine)

# Middleware sırası (Starlette'te son eklenen EN DIŞTADIR):
# 1. CORSMiddleware (en içte)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_ayarlar().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Toplam-Kayit", "X-Request-Id"],
)
# 2. Güvenlik başlıkları (CORS reddi dahil tüm cevaplara uygulanır)
app.add_middleware(GuvenlikBasliklariMiddleware)
# 3. İstek gövdesi boyut sınırı (413 erken red)
app.add_middleware(GovdeSiniriMiddleware)
# 4. Yapılandırılmış günlükleme ve X-Request-Id (en dışta)
app.add_middleware(IstekGunlukMiddleware)

app.add_exception_handler(Exception, genel_500_isleyici)


@app.get("/")
def kok_rota() -> dict[str, str]:
    return {"mesaj": "Kampüs Kütüphanesi API çalışıyor"}


app.include_router(auth.router)
app.include_router(kitaplar.router)
app.include_router(nushalar.router)
app.include_router(oduncler.router)
app.include_router(rezervasyonlar.router)
app.include_router(kullanicilar.router)
