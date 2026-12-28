import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { ApiHatasi } from '../api/istemci';
import { kitapDetayGetir } from '../api/kitaplar';
import { rezervasyonYap } from '../api/rezervasyonlar';
import { useOturum } from '../context/OturumContext';
import { useYukle } from '../hooks/useYukle';
import type { NushaDurumu } from '../tipler';

const DURUM_ETIKETLERI: Record<NushaDurumu, string> = {
  rafta: 'Rafta',
  oduncte: 'Ödünçte',
  kayip: 'Kayıp',
};

export function KitapDetaySayfasi() {
  const { id } = useParams();
  const kitapId = Number(id);
  const { token, kullanici } = useOturum();

  const [islemMesaji, setIslemMesaji] = useState<string | null>(null);
  const [hataMesaji, setHataMesaji] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(false);

  const durum = useYukle(
    (signal) => kitapDetayGetir(kitapId, signal),
    [kitapId],
  );

  async function rezerveEt() {
    if (!token) return;
    setIslemMesaji(null);
    setHataMesaji(null);
    setYukleniyor(true);
    try {
      await rezervasyonYap(kitapId, token);
      setIslemMesaji(
        'Rezervasyonunuz oluşturuldu. Kitap iade edildiğinde Hesabım sayfasında görünecektir.',
      );
    } catch (hata) {
      setHataMesaji(
        hata instanceof ApiHatasi
          ? hata.message
          : 'Rezervasyon sırasında bir hata oluştu.',
      );
    } finally {
      setYukleniyor(false);
    }
  }

  return (
    <section>
      <p className="geri-baglanti">
        <Link to="/">← Kataloğa Dön</Link>
      </p>

      {durum.asama === 'yukleniyor' && (
        <p className="bilgi-kutusu">Kitap bilgileri yükleniyor...</p>
      )}
      {durum.asama === 'hata' && (
        <p className="hata-kutusu">{durum.mesaj}</p>
      )}
      {durum.asama === 'basarili' && (
        <div className="kart detay-karti">
          <div className="kitap-karti-ust">
            <span className="rozet kategori-rozeti">
              {durum.veri.kategori}
            </span>
            <span
              className={`rozet ${durum.veri.raftaSayisi > 0 ? 'yesil' : 'kirmizi'}`}
            >
              {durum.veri.raftaSayisi > 0
                ? `${durum.veri.raftaSayisi} nüsha rafta`
                : 'Rafta müsait nüsha yok'}
            </span>
          </div>

          <h1>{durum.veri.baslik}</h1>
          <p className="detay-yazar">{durum.veri.yazar}</p>
          <p className="soluk">
            Yayın Yılı: {durum.veri.yayinYili} · ISBN: {durum.veri.isbn}
          </p>

          {islemMesaji && <p className="basari-kutusu">{islemMesaji}</p>}
          {hataMesaji && <p className="hata-kutusu">{hataMesaji}</p>}

          <div className="detay-islem">
            {!kullanici ? (
              <p className="bilgi-kutusu">
                Rezervasyon yapmak için lütfen <Link to="/giris">giriş yapın</Link>.
              </p>
            ) : durum.veri.raftaSayisi > 0 ? (
              <p className="bilgi-kutusu">
                Bu kitabın rafta müsait nüshası var; kütüphaneden doğrudan ödünç
                alabilirsiniz (rezervasyon gerekmez).
              </p>
            ) : (
              <button
                type="button"
                className="dugme"
                disabled={yukleniyor}
                onClick={rezerveEt}
              >
                {yukleniyor ? 'Rezerve ediliyor...' : 'Kitabı Rezerve Et'}
              </button>
            )}
          </div>

          <h2>Nüsha Durumları</h2>
          {durum.veri.nushalar.length === 0 ? (
            <p className="bilgi-kutusu">Bu kitaba henüz nüsha eklenmemiş.</p>
          ) : (
            <div className="tablo-kapsayici">
              <table className="tablo">
                <thead>
                  <tr>
                    <th>Nüsha ID</th>
                    <th>Barkod</th>
                    <th>Durum</th>
                  </tr>
                </thead>
                <tbody>
                  {durum.veri.nushalar.map((nusha) => (
                    <tr key={nusha.id}>
                      <td>#{nusha.id}</td>
                      <td>
                        <code>{nusha.barkod}</code>
                      </td>
                      <td>
                        <span
                          className={`rozet ${
                            nusha.durum === 'rafta'
                              ? 'yesil'
                              : nusha.durum === 'oduncte'
                                ? 'turuncu'
                                : 'kirmizi'
                          }`}
                        >
                          {DURUM_ETIKETLERI[nusha.durum]}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
