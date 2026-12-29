"""Veritabanı bağlantısı: engine, oturum fabrikası, bildirimsel taban sınıf."""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


def tr_kucuk(metin: str | None) -> str:
    """Türkçe karakter duyarlı (`İ`->`i`, `I`->`ı`) küçük harfe çevirme."""
    if metin is None:
        return ""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def sqlite_yazma_kilidi_uygula(engine_nesnesi: Engine) -> None:
    """SQLite transaction'larını BEGIN IMMEDIATE ile başlatır ve Türkçe
    küçük harf fonksiyonunu (`tr_kucuk`) bağlantıya kaydeder.
    """

    @event.listens_for(engine_nesnesi, "connect")
    def _sqlite_ayarlari(dbapi_baglanti, _kayit):
        dbapi_baglanti.isolation_level = None
        dbapi_baglanti.create_function("tr_kucuk", 1, tr_kucuk)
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


def eksik_sutunlari_tamamla(engine_nesnesi: Engine) -> None:
    """Mevcut SQLite dosyasında yeni eklenen sütunlar eksikse güvenle ekler."""
    with engine_nesnesi.connect() as baglanti:
        tablo_var = baglanti.exec_driver_sql(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='oduncler'"
        ).fetchone()
        if not tablo_var:
            return
        sutunlar = {
            satir[1]
            for satir in baglanti.exec_driver_sql(
                "PRAGMA table_info(oduncler)"
            ).fetchall()
        }
        if "uzatildi" not in sutunlar:
            baglanti.exec_driver_sql(
                "ALTER TABLE oduncler ADD COLUMN uzatildi BOOLEAN NOT NULL DEFAULT 0"
            )
            baglanti.commit()


def get_db() -> Generator[Session, None, None]:
    """Her istek için yeni bir Session açar, bitince kapatır."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
