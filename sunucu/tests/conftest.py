"""Ortak pytest fixture'ları — her test izole `:memory:` SQLite veritabanı kullanır."""

import os
from datetime import datetime
from pathlib import Path

os.environ.setdefault("SECRET_KEY", "test-icin-guclu-rastgele-anahtar-1234567890")
os.environ.setdefault("HIZ_SINIRI_MAX_DENEME", "5")
os.environ.setdefault("HIZ_SINIRI_PENCERE_SANIYE", "60")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

_DB_YOLU = Path("kutuphane.db")
_DB_ONCEDEN_VARDI = _DB_YOLU.exists()

from app.guvenlik import sifre_ozetle, token_uret
from app.hiz_siniri import hiz_siniri_deposu
from app.main import app
from app.orm_modeller import KullaniciDB
from app.veritabani import Base, engine as uretim_engine, get_db, sqlite_yazma_kilidi_uygula


@pytest.fixture(scope="session", autouse=True)
def _uretim_db_temizle():
    yield
    uretim_engine.dispose()
    if not _DB_ONCEDEN_VARDI and _DB_YOLU.exists():
        try:
            _DB_YOLU.unlink()
        except PermissionError:
            pass


@pytest.fixture(autouse=True)
def _hiz_siniri_sifirla():
    hiz_siniri_deposu.clear()
    yield
    hiz_siniri_deposu.clear()


@pytest.fixture
def test_db_session_fabrikasi():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    sqlite_yazma_kilidi_uygula(engine)
    Base.metadata.create_all(engine)
    session_fabrikasi = sessionmaker(bind=engine)
    yield session_fabrikasi
    Base.metadata.drop_all(engine)


@pytest.fixture
def client(test_db_session_fabrikasi):
    def get_db_gecersiz_kil():
        db = test_db_session_fabrikasi()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_db_gecersiz_kil
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def kullanicilar(test_db_session_fabrikasi):
    db = test_db_session_fabrikasi()
    try:
        simdi = datetime.now().isoformat()
        kutuphaneci = KullaniciDB(
            kullanici_adi="kutuphaneci",
            eposta="kutuphaneci@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("kutuphane123"),
            rol="kutuphaneci",
            olusturma_zamani=simdi,
        )
        uye1 = KullaniciDB(
            kullanici_adi="uye1",
            eposta="uye1@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("uye12345"),
            rol="uye",
            olusturma_zamani=simdi,
        )
        uye2 = KullaniciDB(
            kullanici_adi="uye2",
            eposta="uye2@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("uye12345"),
            rol="uye",
            olusturma_zamani=simdi,
        )
        db.add_all([kutuphaneci, uye1, uye2])
        db.commit()
        for k in (kutuphaneci, uye1, uye2):
            db.refresh(k)
        return kutuphaneci, uye1, uye2
    finally:
        db.close()


@pytest.fixture
def kutuphaneci_header(kullanicilar):
    return {"Authorization": f"Bearer {token_uret(kullanicilar[0])}"}


@pytest.fixture
def uye1_header(kullanicilar):
    return {"Authorization": f"Bearer {token_uret(kullanicilar[1])}"}


@pytest.fixture
def uye2_header(kullanicilar):
    return {"Authorization": f"Bearer {token_uret(kullanicilar[2])}"}
