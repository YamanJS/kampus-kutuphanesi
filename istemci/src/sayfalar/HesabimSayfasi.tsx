import { useState } from 'react';
import { Link } from 'react-router';
import { ApiHatasi } from '../api/istemci';
import { benimOdunclerimGetir, oduncUzat } from '../api/oduncler';
import {
  benimRezervasyonlarimGetir,
  rezervasyonIptal,
} from '../api/rezervasyonlar';
import { useOturum } from '../context/OturumContext';
import { useYukle } from '../hooks/useYukle';
import type { Odunc, Rezervasyon, RezervasyonDurumu } from '../tipler';

const REZ_DURUM_ETIKETLERI: Record<RezervasyonDurumu, string> = {
  bekliyor: 'Sırada Bekliyor',
  hazir: 'Teslime Hazır!',
  tamamlandi: 'Ödünç Alındı',
  iptal: 'İptal Edildi',
};

function gecikmisMi(odunc: Odunc): boolean {
  return (
    odunc.durum === 'aktif' && new Date(odunc.sonIadeTarihi) < new Date()
  );
}

function tarihBicimle(iso: string | null): string {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('tr-TR');
}

function rezEtiketi(rez: Rezervasyon): string {
  if (rez.durum === 'bekliyor' && rez.sira) {
    return `Sırada Bekliyor (#${rez.sira})`;
  }
  return REZ_DURUM_ETIKETLERI[rez.durum];
}

export function HesabimSayfasi() {
  const { token, kullanici } = useOturum();
  const [yenile, setYenile] = useState(0);
  const [mesaj, setMesaj] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  const odunclerDurumu = useYukle(
    (signal) => benimOdunclerimGetir(token ?? '', signal),
    [token, yenile],
  );
  const rezDurumu = useYukle(
    (signal) => benimRezervasyonlarimGetir(token ?? '', signal),
    [token, yenile],
  );

  async function iptalEt(rezId: number) {
    if (!token) return;
    setMesaj(null);
    setHata(null);
    try {
      await rezervasyonIptal(rezId, token);
      setMesaj('Rezervasyon iptal edildi.');
      setYenile((y) => y + 1);
    } catch (e) {
      setHata(e instanceof ApiHatasi ? e.message : 'İptal işlemi başarısız.');
    }
  }

  async function sureUzat(oduncId: number) {
    if (!token) return;
    setMesaj(null);
    setHata(null);
    try {
      const guncel = await oduncUzat(oduncId, token);
      setMesaj(
        `Ödünç süresi 7 gün uzatıldı (Yeni son iade tarihi: ${tarihBicimle(guncel.sonIadeTarihi)}).`,
      );
      setYenile((y) => y + 1);
    } catch (e) {
      setHata(
        e instanceof ApiHatasi ? e.message : 'Süre uzatma işlemi başarısız.',
      );
    }
  }

  const hazirRezervasyonlar =
    rezDurumu.asama === 'basarili'
      ? rezDurumu.veri.filter((r) => r.durum === 'hazir')
      : [];

  return (
    <section>
      <div className="sayfa-baslik">
        <div>
          <h1>Hesabım</h1>
          <p className="soluk">
            Hoş geldiniz, <strong>{kullanici?.kullaniciAdi}</strong> (Üye No: #
            {kullanici?.id})
          </p>
        </div>
      </div>

      {hazirRezervasyonlar.length > 0 && (
        <div className="basari-kutusu">
          <strong>Teslime Hazır Rezervasyonunuz Var:</strong>{' '}
          {hazirRezervasyonlar
            .map((r) => r.kitapBaslik ?? `Kitap #${r.kitapId}`)
            .join(', ')}{' '}
          şu anda sizin için rafta ayrılmış durumda; kütüphaneden ödünç
          alabilirsiniz.
        </div>
      )}

      {mesaj && <p className="basari-kutusu">{mesaj}</p>}
      {hata && <p className="hata-kutusu">{hata}</p>}

      <div className="kart bolum-karti">
        <h2>Ödünçlerim</h2>
        {odunclerDurumu.asama === 'yukleniyor' && (
          <p className="bilgi-kutusu">Ödünçler yükleniyor...</p>
        )}
        {odunclerDurumu.asama === 'hata' && (
          <p className="hata-kutusu">{odunclerDurumu.mesaj}</p>
        )}
        {odunclerDurumu.asama === 'basarili' &&
          (odunclerDurumu.veri.length === 0 ? (
            <p className="bilgi-kutusu">Henüz ödünç kaydınız bulunmuyor.</p>
          ) : (
            <div className="tablo-kapsayici">
              <table className="tablo">
                <thead>
                  <tr>
                    <th>Kitap</th>
                    <th>Barkod</th>
                    <th>Alış Tarihi</th>
                    <th>Son İade</th>
                    <th>İade Tarihi</th>
                    <th>Durum</th>
                    <th>İşlem</th>
                  </tr>
                </thead>
                <tbody>
                  {odunclerDurumu.veri.map((odunc) => {
                    const gecikti = gecikmisMi(odunc);
                    return (
                      <tr
                        key={odunc.id}
                        className={gecikti ? 'satir-gecikmis' : undefined}
                      >
                        <td>
                          {odunc.kitapId ? (
                            <Link to={`/kitaplar/${odunc.kitapId}`}>
                              {odunc.kitapBaslik ?? `Kitap #${odunc.kitapId}`}
                            </Link>
                          ) : (
                            '—'
                          )}
                        </td>
                        <td>
                          <code>{odunc.barkod ?? odunc.nushaId}</code>
                        </td>
                        <td>{tarihBicimle(odunc.alisTarihi)}</td>
                        <td>
                          {tarihBicimle(odunc.sonIadeTarihi)}
                          {odunc.uzatildi && (
                            <>
                              {' '}
                              <span className="rozet kategori-rozeti">
                                +7g uzatıldı
                              </span>
                            </>
                          )}
                        </td>
                        <td>{tarihBicimle(odunc.iadeTarihi)}</td>
                        <td>
                          {gecikti ? (
                            <span className="rozet kirmizi">Gecikmiş</span>
                          ) : odunc.durum === 'aktif' ? (
                            <span className="rozet turuncu">Aktif</span>
                          ) : (
                            <span className="rozet yesil">İade edildi</span>
                          )}
                        </td>
                        <td>
                          {odunc.durum !== 'aktif' ? (
                            '—'
                          ) : odunc.uzatildi ? (
                            <span className="soluk">Uzatma kullanıldı</span>
                          ) : gecikti ? (
                            <span className="soluk">Süresi geçti</span>
                          ) : (
                            <button
                              type="button"
                              className="dugme ikincil kucuk"
                              onClick={() => sureUzat(odunc.id)}
                            >
                              +7 Gün Uzat
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ))}
      </div>

      <div className="kart bolum-karti">
        <h2>Rezervasyonlarım</h2>
        {rezDurumu.asama === 'yukleniyor' && (
          <p className="bilgi-kutusu">Rezervasyonlar yükleniyor...</p>
        )}
        {rezDurumu.asama === 'hata' && (
          <p className="hata-kutusu">{rezDurumu.mesaj}</p>
        )}
        {rezDurumu.asama === 'basarili' &&
          (rezDurumu.veri.length === 0 ? (
            <p className="bilgi-kutusu">Henüz rezervasyonunuz bulunmuyor.</p>
          ) : (
            <div className="tablo-kapsayici">
              <table className="tablo">
                <thead>
                  <tr>
                    <th>Kitap</th>
                    <th>Yazar</th>
                    <th>Tarih</th>
                    <th>Durum</th>
                    <th>İşlem</th>
                  </tr>
                </thead>
                <tbody>
                  {rezDurumu.veri.map((rez) => (
                    <tr
                      key={rez.id}
                      className={
                        rez.durum === 'hazir' ? 'satir-hazir' : undefined
                      }
                    >
                      <td>
                        <Link to={`/kitaplar/${rez.kitapId}`}>
                          {rez.kitapBaslik ?? `Kitap #${rez.kitapId}`}
                        </Link>
                      </td>
                      <td>{rez.kitapYazar ?? '—'}</td>
                      <td>{tarihBicimle(rez.olusturmaZamani)}</td>
                      <td>
                        <span
                          className={`rozet ${
                            rez.durum === 'hazir'
                              ? 'yesil'
                              : rez.durum === 'bekliyor'
                                ? 'turuncu'
                                : rez.durum === 'tamamlandi'
                                  ? 'kategori-rozeti'
                                  : 'gri'
                          }`}
                        >
                          {rezEtiketi(rez)}
                        </span>
                      </td>
                      <td>
                        {(rez.durum === 'bekliyor' ||
                          rez.durum === 'hazir') && (
                          <button
                            type="button"
                            className="dugme ikincil kucuk"
                            onClick={() => iptalEt(rez.id)}
                          >
                            İptal Et
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
      </div>
    </section>
  );
}
