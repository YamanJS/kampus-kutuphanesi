import { useState, type FormEvent } from 'react';
import { ApiHatasi } from '../api/istemci';
import { kitapEkle, nushaEkle } from '../api/kitaplar';
import { iadeAl, oduncleriGetir, oduncVer } from '../api/oduncler';
import { useOturum } from '../context/OturumContext';
import { useYukle } from '../hooks/useYukle';

function tarihBicimle(iso: string | null): string {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('tr-TR');
}

export function KutuphaneciPaneli() {
  const { token } = useOturum();
  const [yenile, setYenile] = useState(0);
  const [yalnizGecikmis, setYalnizGecikmis] = useState(true);

  const [mesaj, setMesaj] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  // Ödünç ver formu
  const [nushaId, setNushaId] = useState('');
  const [kullaniciId, setKullaniciId] = useState('');

  // Kitap ekle formu
  const [baslik, setBaslik] = useState('');
  const [yazar, setYazar] = useState('');
  const [isbn, setIsbn] = useState('');
  const [yayinYili, setYayinYili] = useState('2024');
  const [kategori, setKategori] = useState('');

  // Nüsha ekle formu
  const [nushaKitapId, setNushaKitapId] = useState('');
  const [barkod, setBarkod] = useState('');

  const odunclerDurumu = useYukle(
    (signal) => oduncleriGetir(token ?? '', yalnizGecikmis, signal),
    [token, yalnizGecikmis, yenile],
  );

  function bildirimTemizle() {
    setMesaj(null);
    setHata(null);
  }

  async function oduncVerGonder(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    bildirimTemizle();
    try {
      const sonuc = await oduncVer(Number(nushaId), Number(kullaniciId), token);
      setMesaj(
        `Ödünç #${sonuc.id} verildi (Son iade: ${tarihBicimle(sonuc.sonIadeTarihi)}).`,
      );
      setNushaId('');
      setKullaniciId('');
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'Ödünç verilemedi.');
    }
  }

  async function iadeYap(oduncId: number) {
    if (!token) return;
    bildirimTemizle();
    try {
      await iadeAl(oduncId, token);
      setMesaj(`Ödünç #${oduncId} iade alındı; nüsha rafa döndü.`);
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'İade alınamadı.');
    }
  }

  async function kitapEkleGonder(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    bildirimTemizle();
    try {
      const eklenen = await kitapEkle(
        {
          baslik: baslik.trim(),
          yazar: yazar.trim(),
          isbn: isbn.trim(),
          yayinYili: Number(yayinYili),
          kategori: kategori.trim(),
        },
        token,
      );
      setMesaj(`"${eklenen.baslik}" (#${eklenen.id}) kataloğa eklendi.`);
      setNushaKitapId(String(eklenen.id));
      setBaslik('');
      setYazar('');
      setIsbn('');
      setKategori('');
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'Kitap eklenemedi.');
    }
  }

  async function nushaEkleGonder(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    bildirimTemizle();
    try {
      const eklenen = await nushaEkle(Number(nushaKitapId), barkod.trim(), token);
      setMesaj(`Nüsha #${eklenen.id} (${eklenen.barkod}) eklendi.`);
      setBarkod('');
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'Nüsha eklenemedi.');
    }
  }

  return (
    <section>
      <div className="sayfa-baslik">
        <div>
          <h1>Kütüphaneci Paneli</h1>
          <p className="soluk">
            Ödünç verin, iade alın, gecikmiş ödünçleri izleyin ve kataloğu yönetin.
          </p>
        </div>
      </div>

      {mesaj && <p className="basari-kutusu">{mesaj}</p>}
      {hata && <p className="hata-kutusu">{hata}</p>}

      <div className="panel-izgara">
        <form className="kart form-karti" onSubmit={oduncVerGonder}>
          <h2>Ödünç Ver</h2>
          <label>
            Nüsha ID
            <input
              type="number"
              min={1}
              required
              value={nushaId}
              onChange={(e) => setNushaId(e.target.value)}
              placeholder="Ör. 1"
            />
          </label>
          <label>
            Üye Kullanıcı ID
            <input
              type="number"
              min={1}
              required
              value={kullaniciId}
              onChange={(e) => setKullaniciId(e.target.value)}
              placeholder="Ör. 2"
            />
          </label>
          <button type="submit" className="dugme">
            14 Günlüğüne Ödünç Ver
          </button>
        </form>

        <form className="kart form-karti" onSubmit={nushaEkleGonder}>
          <h2>Nüsha Ekle</h2>
          <label>
            Kitap ID
            <input
              type="number"
              min={1}
              required
              value={nushaKitapId}
              onChange={(e) => setNushaKitapId(e.target.value)}
              placeholder="Ör. 1"
            />
          </label>
          <label>
            Barkod
            <input
              type="text"
              required
              minLength={3}
              maxLength={50}
              value={barkod}
              onChange={(e) => setBarkod(e.target.value)}
              placeholder="Ör. KTU-0099"
            />
          </label>
          <button type="submit" className="dugme">
            Nüsha Ekle
          </button>
        </form>
      </div>

      <form className="kart bolum-karti form-karti" onSubmit={kitapEkleGonder}>
        <h2>Yeni Kitap Ekle</h2>
        <div className="form-iki-sutun">
          <label>
            Başlık
            <input
              type="text"
              required
              value={baslik}
              onChange={(e) => setBaslik(e.target.value)}
            />
          </label>
          <label>
            Yazar
            <input
              type="text"
              required
              value={yazar}
              onChange={(e) => setYazar(e.target.value)}
            />
          </label>
          <label>
            ISBN (10–20 karakter)
            <input
              type="text"
              required
              minLength={10}
              maxLength={20}
              value={isbn}
              onChange={(e) => setIsbn(e.target.value)}
            />
          </label>
          <label>
            Yayın Yılı
            <input
              type="number"
              required
              min={1450}
              max={2100}
              value={yayinYili}
              onChange={(e) => setYayinYili(e.target.value)}
            />
          </label>
          <label>
            Kategori
            <input
              type="text"
              required
              value={kategori}
              onChange={(e) => setKategori(e.target.value)}
              placeholder="Ör. Bilgisayar & Yazılım"
            />
          </label>
        </div>
        <button type="submit" className="dugme">
          Kitap Ekle
        </button>
      </form>

      <div className="kart bolum-karti">
        <div className="bolum-baslik">
          <h2>{yalnizGecikmis ? 'Gecikmiş Ödünçler' : 'Tüm Ödünçler'}</h2>
          <label className="onay-kutusu">
            <input
              type="checkbox"
              checked={yalnizGecikmis}
              onChange={(e) => setYalnizGecikmis(e.target.checked)}
            />
            Yalnızca gecikmiş olanları göster
          </label>
        </div>

        {odunclerDurumu.asama === 'yukleniyor' && (
          <p className="bilgi-kutusu">Ödünç listesi yükleniyor...</p>
        )}
        {odunclerDurumu.asama === 'hata' && (
          <p className="hata-kutusu">{odunclerDurumu.mesaj}</p>
        )}
        {odunclerDurumu.asama === 'basarili' &&
          (odunclerDurumu.veri.length === 0 ? (
            <p className="bilgi-kutusu">Listelenecek ödünç kaydı yok.</p>
          ) : (
            <div className="tablo-kapsayici">
              <table className="tablo">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Kitap</th>
                    <th>Barkod</th>
                    <th>Üye</th>
                    <th>Son İade</th>
                    <th>Durum</th>
                    <th>İşlem</th>
                  </tr>
                </thead>
                <tbody>
                  {odunclerDurumu.veri.map((odunc) => {
                    const gecikti =
                      odunc.durum === 'aktif' &&
                      new Date(odunc.sonIadeTarihi) < new Date();
                    return (
                      <tr
                        key={odunc.id}
                        className={gecikti ? 'satir-gecikmis' : undefined}
                      >
                        <td>#{odunc.id}</td>
                        <td>{odunc.kitapBaslik ?? `#${odunc.kitapId}`}</td>
                        <td>
                          <code>{odunc.barkod ?? odunc.nushaId}</code>
                        </td>
                        <td>
                          {odunc.kullaniciAdi ?? `#${odunc.kullaniciId}`}
                        </td>
                        <td>{tarihBicimle(odunc.sonIadeTarihi)}</td>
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
                          {odunc.durum === 'aktif' && (
                            <button
                              type="button"
                              className="dugme kucuk"
                              onClick={() => iadeYap(odunc.id)}
                            >
                              İade Al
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
    </section>
  );
}
