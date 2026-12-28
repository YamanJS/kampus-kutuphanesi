"""Veritabanı bağlantısı: engine, oturum fabrikası, bildirimsel taban sınıf."""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


def sqlite_yazma_kilidi_uygula(engine_nesnesi: Engine) -> None:
    """SQLite transaction'larını BEGIN IMMEDIATE ile başlatır.

    Eşzamanlı ödünç/rezervasyon işlemlerinde yazma kilidini transaction
    başında alarak yarış koşullarını önler.
    """

    @event.listens_for(engine_nesnesi, "connect")
    def _sqlite_ayarlari(dbapi_baglanti, _kayit):
        dbapi_baglanti.isolation_level = None
        imlec = dbapi_baglanti.cursor()
        imlec.execute("PRAGMA foreign_keys=ON")
        imlec.close()

    @event.listens_for(engine_nesnesi, "begin")
    def _begin_immediate_gonder(baglanti):
        baglanti.exec_driver_sql("BEGIN IMMEDIATE")


engine = create_engine("sqlite:///kutuphane.db", echo=False)
sqlite_yazma_kilidi_uygula(engine)


class Base(DeclarativeBase):
    """Tüm ORM modellerinin miras aldığı taban sınıf."""


SessionLocal = sessionmaker(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Her istek için yeni bir Session açar, bitince kapatır."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
