import { useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router';
import { ApiHatasi } from '../api/istemci';
import { kitapDetayGetir, nushaEkle } from '../api/kitaplar';
import {
  nushaGuncelle,
  nushaSil,
  sonrakiBarkodGetir,
} from '../api/nushalar';
import { benimOdunclerimGetir } from '../api/oduncler';
import {
  benimRezervasyonlarimGetir,
  rezervasyonIptal,
  rezervasyonYap,
} from '../api/rezervasyonlar';
import { useOturum } from '../context/OturumContext';
import { useYukle } from '../hooks/useYukle';
import type { NushaDurumu, NushaDuzenleDurumu } from '../tipler';

const DURUM_ETIKETLERI: Record<NushaDurumu, string> = {
  rafta: 'Rafta',
  oduncte: 'Ödünçte',
  kayip: 'Kayıp',
};

export function KitapDetaySayfasi() {
  const { id } = useParams();
  const kitapId = Number(id);
  const gecerliId = Number.isInteger(kitapId) && kitapId > 0;
  const { token, kullanici } = useOturum();

  const [yenile, setYenile] = useState(0);
  const [islemMesaji, setIslemMesaji] = useState<string | null>(null);
  const [hataMesaji, setHataMesaji] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(false);

  // Kütüphaneci hızlı nüsha ekleme alanları
  const [yeniBarkod, setYeniBarkod] = useState('');
  const [yeniDurum, setYeniDurum] = useState<NushaDuzenleDurumu>('rafta');

  const durum = useYukle(
    (signal) =>
      gecerliId
        ? kitapDetayGetir(kitapId, signal)
        : Promise.reject(new ApiHatasi(404, 'Geçersiz kitap numarası.')),
    [kitapId, yenile],
  );

  const kullaniciBaglami = useYukle(
    async (signal) => {
      if (!token || !kullanici || kullanici.rol !== 'uye') {
        return { oduncler: [], rezervasyonlar: [] };
      }
      const [oduncler, rezervasyonlar] = await Promise.all([
        benimOdunclerimGetir(token, signal),
        benimRezervasyonlarimGetir(token, signal),
      ]);
      return { oduncler, rezervasyonlar };
    },
    [token, kullanici?.id, kullanici?.rol, yenile],
  );

  async function rezerveEt() {
    if (!token) return;
    setIslemMesaji(null);
    setHataMesaji(null);
    setYukleniyor(true);
    try {
      const rez = await rezervasyonYap(kitapId, token);
      setIslemMesaji(
        rez.durum === 'hazir'
          ? 'Rezervasyonunuz oluşturuldu ve nüsha sizin için teslime hazır!'
          : `Rezervasyon sırasına eklendiniz (Sıranız: #${rez.sira ?? 1}). Kitap iade edildiğinde durumunuz "Teslime Hazır" olacaktır.`,
      );
      setYenile((y) => y + 1);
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

  async function aktifRezervasyonuIptalEt(rezId: number) {
    if (!token) return;
    setIslemMesaji(null);
    setHataMesaji(null);
    setYukleniyor(true);
    try {
      await rezervasyonIptal(rezId, token);
      setIslemMesaji('Rezervasyonunuz iptal edildi.');
      setYenile((y) => y + 1);
    } catch (hata) {
      setHataMesaji(
        hata instanceof ApiHatasi
          ? hata.message
          : 'İptal işlemi sırasında bir hata oluştu.',
      );
    } finally {
      setYukleniyor(false);
    }
  }

  async function barkodOner() {
    if (!token) return;
    setHataMesaji(null);
    try {
      const onerilen = await sonrakiBarkodGetir(token);
      setYeniBarkod(onerilen);
    } catch (hata) {
      setHataMesaji(
        hata instanceof ApiHatasi ? hata.message : 'Barkod önerisi alınamadı.',
      );
    }
  }

  async function hizliNushaEkle(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    setIslemMesaji(null);
    setHataMesaji(null);
    setYukleniyor(true);
    try {
      const eklenen = await nushaEkle(
        kitapId,
        yeniBarkod.trim(),
        token,
        yeniDurum,
      );
      setIslemMesaji(
        `Nüsha #${eklenen.id} (${eklenen.barkod}) başarıyla eklendi.`,
      );
      setYeniBarkod('');
      setYenile((y) => y + 1);
    } catch (hata) {
      setHataMesaji(
        hata instanceof ApiHatasi ? hata.message : 'Nüsha eklenemedi.',
      );
    } finally {
      setYukleniyor(false);
    }
  }

  async function nushaDurumDegistir(
    nushaId: number,
    hedefDurum: NushaDuzenleDurumu,
  ) {
    if (!token) return;
    setIslemMesaji(null);
    setHataMesaji(null);
    try {
      await nushaGuncelle(nushaId, { durum: hedefDurum }, token);
      setIslemMesaji(`Nüsha #${nushaId} durumu "${DURUM_ETIKETLERI[hedefDurum]}" olarak güncellendi.`);
      setYenile((y) => y + 1);
    } catch (hata) {
      setHataMesaji(
        hata instanceof ApiHatasi ? hata.message : 'Nüsha güncellenemedi.',
      );
    }
  }

  async function nushaSilIslem(nushaId: number) {
    if (!token) return;
    setIslemMesaji(null);
    setHataMesaji(null);
    try {
      await nushaSil(nushaId, token);
      setIslemMesaji(`Nüsha #${nushaId} silindi.`);
      setYenile((y) => y + 1);
    } catch (hata) {
      setHataMesaji(
        hata instanceof ApiHatasi ? hata.message : 'Nüsha silinemedi.',
      );
    }
  }

  const aktifRezervasyon =
    kullaniciBaglami.asama === 'basarili'
      ? kullaniciBaglami.veri.rezervasyonlar.find(
          (r) =>
            r.kitapId === kitapId &&
            (r.durum === 'bekliyor' || r.durum === 'hazir'),
        )
      : undefined;

  const aktifOdunc =
    kullaniciBaglami.asama === 'basarili'
      ? kullaniciBaglami.veri.oduncler.find(
          (o) => o.kitapId === kitapId && o.durum === 'aktif',
        )
      : undefined;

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
            <div className="etiket-grubu">
              {durum.veri.aktifRezervasyonSayisi > 0 && (
                <span className="rozet turuncu">
                  {durum.veri.aktifRezervasyonSayisi} aktif rezervasyon
                </span>
              )}
              <span
                className={`rozet ${
                  durum.veri.serbestRaftaSayisi > 0
                    ? 'yesil'
                    : durum.veri.raftaSayisi > 0
                      ? 'turuncu'
                      : 'kirmizi'
                }`}
              >
                {durum.veri.serbestRaftaSayisi > 0
                  ? `${durum.veri.serbestRaftaSayisi} serbest nüsha rafta`
                  : durum.veri.raftaSayisi > 0
                    ? `${durum.veri.raftaSayisi} nüsha rafta (rezerveli)`
                    : 'Rafta müsait nüsha yok'}
              </span>
            </div>
          </div>

          <h1>{durum.veri.baslik}</h1>
          <p className="detay-yazar">{durum.veri.yazar}</p>
          <p className="soluk">
            Kitap No: #{durum.veri.id} · Yayın Yılı: {durum.veri.yayinYili} ·
            ISBN: {durum.veri.isbn}
          </p>

          {islemMesaji && <p className="basari-kutusu">{islemMesaji}</p>}
          {hataMesaji && <p className="hata-kutusu">{hataMesaji}</p>}

          <div className="detay-islem">
            {!kullanici ? (
              <p className="bilgi-kutusu">
                Rezervasyon yapmak için lütfen{' '}
                <Link to="/giris">giriş yapın</Link>.
              </p>
            ) : kullanici.rol === 'kutuphaneci' ? (
              <form className="satir-form" onSubmit={hizliNushaEkle}>
                <strong>Bu Kitaba Nüsha Ekle:</strong>
                <input
                  type="text"
                  required
                  minLength={3}
                  maxLength={50}
                  value={yeniBarkod}
                  onChange={(e) => setYeniBarkod(e.target.value)}
                  placeholder="Barkod (ör. KTU-0030)"
                />
                <button
                  type="button"
                  className="dugme ikincil"
                  onClick={barkodOner}
                >
                  Barkod Öner
                </button>
                <select
                  value={yeniDurum}
                  onChange={(e) =>
                    setYeniDurum(e.target.value as NushaDuzenleDurumu)
                  }
                  aria-label="Nüsha durumu"
                >
                  <option value="rafta">Rafta</option>
                  <option value="kayip">Kayıp</option>
                </select>
                <button type="submit" className="dugme" disabled={yukleniyor}>
                  {yukleniyor ? 'Ekleniyor...' : 'Nüsha Ekle'}
                </button>
              </form>
            ) : aktifOdunc ? (
              <p className="bilgi-kutusu">
                Bu kitabın bir nüshası (<code>{aktifOdunc.barkod}</code>) şu
                anda aktif ödüncünüzde. Ayrıntıları{' '}
                <Link to="/hesabim">Hesabım</Link> sayfasından görebilirsiniz.
              </p>
            ) : aktifRezervasyon ? (
              <div
                className={
                  aktifRezervasyon.durum === 'hazir'
                    ? 'basari-kutusu satir-ici-kutu'
                    : 'bilgi-kutusu satir-ici-kutu'
                }
              >
                <span>
                  {aktifRezervasyon.durum === 'hazir'
                    ? 'Rezervasyonunuz teslime hazır! Kütüphaneden ödünç alabilirsiniz.'
                    : `Bu kitap için rezervasyon sırasındasınız (Sıranız: #${aktifRezervasyon.sira ?? 1}).`}
                </span>
                <button
                  type="button"
                  className="dugme ikincil kucuk"
                  disabled={yukleniyor}
                  onClick={() => aktifRezervasyonuIptalEt(aktifRezervasyon.id)}
                >
                  Rezervasyonu İptal Et
                </button>
              </div>
            ) : durum.veri.nushalar.filter((n) => n.durum !== 'kayip')
                .length === 0 ? (
              <p className="bilgi-kutusu">
                Bu kitaba ait ödünç verilebilir nüsha bulunmadığından şu an
                rezervasyon yapılamaz.
              </p>
            ) : durum.veri.serbestRaftaSayisi > 0 ? (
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

          <h2>Nüsha Durumları ({durum.veri.nushalar.length})</h2>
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
                    {kullanici?.rol === 'kutuphaneci' && <th>Yönetim</th>}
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
                      {kullanici?.rol === 'kutuphaneci' && (
                        <td>
                          {nusha.durum === 'oduncte' ? (
                            <span className="soluk">Ödünçte</span>
                          ) : (
                            <div className="dugme-grubu">
                              {nusha.durum === 'rafta' ? (
                                <button
                                  type="button"
                                  className="dugme ikincil kucuk"
                                  onClick={() =>
                                    nushaDurumDegistir(nusha.id, 'kayip')
                                  }
                                >
                                  Kayıp İşaretle
                                </button>
                              ) : (
                                <button
                                  type="button"
                                  className="dugme ikincil kucuk"
                                  onClick={() =>
                                    nushaDurumDegistir(nusha.id, 'rafta')
                                  }
                                >
                                  Rafa Döndür
                                </button>
                              )}
                              <button
                                type="button"
                                className="dugme tehlike kucuk"
                                onClick={() => nushaSilIslem(nusha.id)}
                              >
                                Sil
                              </button>
                            </div>
                          )}
                        </td>
                      )}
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
