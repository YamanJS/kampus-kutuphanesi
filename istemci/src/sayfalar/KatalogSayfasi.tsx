import { useEffect, useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router';
import { kategorileriGetir, kitaplariGetir } from '../api/kitaplar';
import { KitapKarti } from '../bilesenler/KitapKarti';
import { useYukle } from '../hooks/useYukle';

const SAYFA_BOYUTU = 8;

export function KatalogSayfasi() {
  const [parametreler, setParametreler] = useSearchParams();
  const kategori = parametreler.get('kategori') ?? '';
  const q = parametreler.get('q') ?? '';
  const sayfa = Math.max(1, Number(parametreler.get('sayfa') ?? '1') || 1);

  const [aramaGirdisi, setAramaGirdisi] = useState(q);

  useEffect(() => {
    setAramaGirdisi(q);
  }, [q]);

  const kategorilerDurumu = useYukle((signal) => kategorileriGetir(signal), []);
  const kitaplarDurumu = useYukle(
    (signal) =>
      kitaplariGetir({ kategori, q, sayfa, boyut: SAYFA_BOYUTU }, signal),
    [kategori, q, sayfa],
  );

  function parametreGuncelle(yeni: {
    kategori?: string;
    q?: string;
    sayfa?: number;
  }) {
    const sonraki = new URLSearchParams();
    const k = yeni.kategori ?? kategori;
    const ar = yeni.q ?? q;
    const s = yeni.sayfa ?? 1;
    if (k) sonraki.set('kategori', k);
    if (ar) sonraki.set('q', ar);
    if (s > 1) sonraki.set('sayfa', String(s));
    setParametreler(sonraki);
  }

  function aramaGonder(e: FormEvent) {
    e.preventDefault();
    parametreGuncelle({ q: aramaGirdisi.trim(), sayfa: 1 });
  }

  function filtreleriTemizle() {
    setAramaGirdisi('');
    setParametreler({});
  }

  const toplam =
    kitaplarDurumu.asama === 'basarili' ? kitaplarDurumu.veri.toplam : 0;
  const toplamSayfa = Math.max(1, Math.ceil(toplam / SAYFA_BOYUTU));

  return (
    <section>
      <div className="sayfa-baslik">
        <div>
          <h1>Kitap Kataloğu</h1>
          <p className="soluk">
            Başlık veya yazara göre arayın, kategoriye göre filtreleyin ve nüsha
            durumlarını inceleyin.
          </p>
        </div>
      </div>

      <div className="kart filtre-cubugu">
        <form className="arama-formu" onSubmit={aramaGonder}>
          <input
            type="search"
            value={aramaGirdisi}
            onChange={(e) => setAramaGirdisi(e.target.value)}
            placeholder="Başlık veya yazar ara..."
            maxLength={100}
            aria-label="Başlık veya yazar ara"
          />
          <button type="submit" className="dugme">
            Ara
          </button>
        </form>

        <div className="kategori-secici">
          <label htmlFor="kategori-sec">Kategori:</label>
          <select
            id="kategori-sec"
            value={kategori}
            onChange={(e) =>
              parametreGuncelle({ kategori: e.target.value, sayfa: 1 })
            }
          >
            <option value="">Tümü</option>
            {kategorilerDurumu.asama === 'basarili' &&
              kategorilerDurumu.veri.map((kat) => (
                <option key={kat} value={kat}>
                  {kat}
                </option>
              ))}
          </select>
          {(kategori || q) && (
            <button
              type="button"
              className="dugme ikincil"
              onClick={filtreleriTemizle}
            >
              Temizle
            </button>
          )}
        </div>
      </div>

      {kitaplarDurumu.asama === 'yukleniyor' && (
        <p className="bilgi-kutusu">Kitaplar yükleniyor...</p>
      )}
      {kitaplarDurumu.asama === 'hata' && (
        <p className="hata-kutusu">{kitaplarDurumu.mesaj}</p>
      )}
      {kitaplarDurumu.asama === 'basarili' && (
        <>
          <p className="sonuc-ozeti soluk">
            Toplam <strong>{kitaplarDurumu.veri.toplam}</strong> kitap bulundu
            (Sayfa {sayfa} / {toplamSayfa}).
          </p>

          {kitaplarDurumu.veri.ogeler.length === 0 ? (
            <p className="bilgi-kutusu">
              Arama ölçütlerinize uyan kitap bulunamadı.
            </p>
          ) : (
            <div className="kitap-izgara">
              {kitaplarDurumu.veri.ogeler.map((kitap) => (
                <KitapKarti key={kitap.id} kitap={kitap} />
              ))}
            </div>
          )}

          <div className="sayfalama">
            <button
              type="button"
              className="dugme ikincil"
              disabled={sayfa <= 1}
              onClick={() => parametreGuncelle({ sayfa: sayfa - 1 })}
            >
              Önceki
            </button>
            <span>
              {sayfa} / {toplamSayfa}
            </span>
            <button
              type="button"
              className="dugme ikincil"
              disabled={sayfa >= toplamSayfa}
              onClick={() => parametreGuncelle({ sayfa: sayfa + 1 })}
            >
              Sonraki
            </button>
          </div>
        </>
      )}
    </section>
  );
}
