import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import { ApiHatasi } from '../api/istemci';
import {
  kitapEkle,
  kitapGuncelle,
  kitaplariGetir,
  kitapSil,
  nushaEkle,
} from '../api/kitaplar';
import { kullanicilariGetir } from '../api/kullanicilar';
import {
  nushaGuncelle,
  nushalariGetir,
  nushaSil,
  sonrakiBarkodGetir,
} from '../api/nushalar';
import { iadeAl, oduncleriGetir, oduncUzat, oduncVer } from '../api/oduncler';
import { tumRezervasyonlariGetir } from '../api/rezervasyonlar';
import { useOturum } from '../context/OturumContext';
import { useYukle } from '../hooks/useYukle';
import type {
  Kitap,
  NushaDurumu,
  NushaDuzenleDurumu,
  RezervasyonDurumu,
} from '../tipler';

type Sekme = 'oduncler' | 'rezervasyonlar' | 'uyeler' | 'katalog';

const NUSHA_DURUM_ETIKETLERI: Record<NushaDurumu, string> = {
  rafta: 'Rafta',
  oduncte: 'Ödünçte',
  kayip: 'Kayıp',
};

const REZ_DURUM_ETIKETLERI: Record<RezervasyonDurumu, string> = {
  bekliyor: 'Sırada Bekliyor',
  hazir: 'Teslime Hazır!',
  tamamlandi: 'Ödünç Verildi',
  iptal: 'İptal Edildi',
};

function tarihBicimle(iso: string | null): string {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('tr-TR');
}

export function KutuphaneciPaneli() {
  const { token } = useOturum();
  const [sekme, setSekme] = useState<Sekme>('oduncler');
  const [yenile, setYenile] = useState(0);

  const [yalnizGecikmis, setYalnizGecikmis] = useState(false);
  const [yalnizAktifRez, setYalnizAktifRez] = useState(true);
  const [uyeArama, setUyeArama] = useState('');

  const [mesaj, setMesaj] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  // Ödünç ver formu
  const [seciliNushaId, setSeciliNushaId] = useState('');
  const [seciliUyeId, setSeciliUyeId] = useState('');

  // Nüsha yönetimi formu
  const [nushaKitapId, setNushaKitapId] = useState('');
  const [barkod, setBarkod] = useState('');
  const [nushaDurum, setNushaDurum] = useState<NushaDuzenleDurumu>('rafta');

  // Kitap ekle / düzenle formu
  const [duzenlenenKitapId, setDuzenlenenKitapId] = useState<number | null>(
    null,
  );
  const [baslik, setBaslik] = useState('');
  const [yazar, setYazar] = useState('');
  const [isbn, setIsbn] = useState('');
  const [yayinYili, setYayinYili] = useState('2024');
  const [kategori, setKategori] = useState('');

  // Veriler
  const odunclerDurumu = useYukle(
    (signal) => oduncleriGetir(token ?? '', yalnizGecikmis, signal),
    [token, yalnizGecikmis, yenile],
  );

  const rezlerDurumu = useYukle(
    (signal) => tumRezervasyonlariGetir(token ?? '', yalnizAktifRez, signal),
    [token, yalnizAktifRez, yenile],
  );

  const uyelerDurumu = useYukle(
    (signal) => kullanicilariGetir(token ?? '', { rol: 'uye' }, signal),
    [token, yenile],
  );

  const kitaplarDurumu = useYukle(
    (signal) => kitaplariGetir({ sayfa: 1, boyut: 50 }, signal),
    [yenile],
  );

  const nushalarDurumu = useYukle(
    (signal) => nushalariGetir(token ?? '', {}, signal),
    [token, yenile],
  );

  // İlk kitap seçimi ve otomatik barkod önerisi
  useEffect(() => {
    if (
      !nushaKitapId &&
      kitaplarDurumu.asama === 'basarili' &&
      kitaplarDurumu.veri.ogeler.length > 0
    ) {
      setNushaKitapId(String(kitaplarDurumu.veri.ogeler[0].id));
    }
  }, [kitaplarDurumu, nushaKitapId]);

  function bildirimTemizle() {
    setMesaj(null);
    setHata(null);
  }

  async function barkodOner() {
    if (!token) return;
    try {
      const onerilen = await sonrakiBarkodGetir(token);
      setBarkod(onerilen);
    } catch (err) {
      setHata(
        err instanceof ApiHatasi ? err.message : 'Barkod önerisi alınamadı.',
      );
    }
  }

  async function oduncVerGonder(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    bildirimTemizle();
    try {
      const sonuc = await oduncVer(
        Number(seciliNushaId),
        Number(seciliUyeId),
        token,
      );
      setMesaj(
        `Ödünç #${sonuc.id} oluşturuldu: ${sonuc.kitapBaslik ?? ''} (${sonuc.barkod ?? ''}) → ${sonuc.kullaniciAdi ?? ''} (Son iade: ${tarihBicimle(sonuc.sonIadeTarihi)}).`,
      );
      setSeciliNushaId('');
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'Ödünç verilemedi.');
    }
  }

  async function hazirRezervasyonuTeslimEt(
    nushaId: number,
    kullaniciId: number,
  ) {
    if (!token) return;
    bildirimTemizle();
    try {
      const sonuc = await oduncVer(nushaId, kullaniciId, token);
      setMesaj(
        `Rezervasyon karşılandı! ${sonuc.kitapBaslik ?? ''} (${sonuc.barkod ?? ''}) nüshası ${sonuc.kullaniciAdi ?? ''} üyesine ödünç verildi.`,
      );
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(
        err instanceof ApiHatasi
          ? err.message
          : 'Rezervasyon ödünce dönüştürülemedi.',
      );
    }
  }

  async function iadeYap(oduncId: number) {
    if (!token) return;
    bildirimTemizle();
    try {
      await iadeAl(oduncId, token);
      setMesaj(
        `Ödünç #${oduncId} iade alındı; nüsha rafa döndü (bekleyen rezervasyon varsa hazır duruma geçirildi).`,
      );
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'İade alınamadı.');
    }
  }

  async function sureUzat(oduncId: number) {
    if (!token) return;
    bildirimTemizle();
    try {
      const guncel = await oduncUzat(oduncId, token);
      setMesaj(
        `Ödünç #${oduncId} süresi 7 gün uzatıldı (Yeni son iade: ${tarihBicimle(guncel.sonIadeTarihi)}).`,
      );
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'Süre uzatılamadı.');
    }
  }

  async function nushaEkleGonder(e: FormEvent) {
    e.preventDefault();
    if (!token || !nushaKitapId) return;
    bildirimTemizle();
    try {
      const eklenen = await nushaEkle(
        Number(nushaKitapId),
        barkod.trim(),
        token,
        nushaDurum,
      );
      setMesaj(
        `Nüsha #${eklenen.id} (${eklenen.barkod}) "${eklenen.kitapBaslik ?? `Kitap #${eklenen.kitapId}`}" için eklendi.`,
      );
      setBarkod('');
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'Nüsha eklenemedi.');
    }
  }

  async function nushaDurumDegistir(
    nushaId: number,
    hedef: NushaDuzenleDurumu,
  ) {
    if (!token) return;
    bildirimTemizle();
    try {
      const guncel = await nushaGuncelle(nushaId, { durum: hedef }, token);
      setMesaj(
        `Nüsha #${guncel.id} (${guncel.barkod}) durumu "${NUSHA_DURUM_ETIKETLERI[guncel.durum]}" olarak güncellendi.`,
      );
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'Nüsha güncellenemedi.');
    }
  }

  async function nushaSilIslem(nushaId: number) {
    if (!token) return;
    bildirimTemizle();
    try {
      await nushaSil(nushaId, token);
      setMesaj(`Nüsha #${nushaId} silindi.`);
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'Nüsha silinemedi.');
    }
  }

  function kitapDuzenlemeyeBasla(kitap: Kitap) {
    bildirimTemizle();
    setDuzenlenenKitapId(kitap.id);
    setBaslik(kitap.baslik);
    setYazar(kitap.yazar);
    setIsbn(kitap.isbn);
    setYayinYili(String(kitap.yayinYili));
    setKategori(kitap.kategori);
    setSekme('katalog');
  }

  function kitapFormunuSifirla() {
    setDuzenlenenKitapId(null);
    setBaslik('');
    setYazar('');
    setIsbn('');
    setYayinYili('2024');
    setKategori('');
  }

  async function kitapFormuGonder(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    bildirimTemizle();
    const veri = {
      baslik: baslik.trim(),
      yazar: yazar.trim(),
      isbn: isbn.trim(),
      yayinYili: Number(yayinYili),
      kategori: kategori.trim(),
    };
    try {
      if (duzenlenenKitapId !== null) {
        const guncel = await kitapGuncelle(duzenlenenKitapId, veri, token);
        setMesaj(`"${guncel.baslik}" (#${guncel.id}) güncellendi.`);
      } else {
        const eklenen = await kitapEkle(veri, token);
        setMesaj(
          `"${eklenen.baslik}" (#${eklenen.id}) kataloğa eklendi. Şimdi aşağıdan nüsha ekleyebilirsiniz.`,
        );
        setNushaKitapId(String(eklenen.id));
      }
      kitapFormunuSifirla();
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(
        err instanceof ApiHatasi ? err.message : 'Kitap kaydedilemedi.',
      );
    }
  }

  async function kitapSilIslem(kitap: Kitap) {
    if (!token) return;
    bildirimTemizle();
    try {
      await kitapSil(kitap.id, token);
      setMesaj(`"${kitap.baslik}" (#${kitap.id}) katalogdan silindi.`);
      if (nushaKitapId === String(kitap.id)) {
        setNushaKitapId('');
      }
      if (duzenlenenKitapId === kitap.id) {
        kitapFormunuSifirla();
      }
      setYenile((y) => y + 1);
    } catch (err) {
      setHata(err instanceof ApiHatasi ? err.message : 'Kitap silinemedi.');
    }
  }

  function uyeyiOduncFormunaSec(uyeId: number) {
    bildirimTemizle();
    setSeciliUyeId(String(uyeId));
    setSekme('oduncler');
  }

  const raftakiNushalar =
    nushalarDurumu.asama === 'basarili'
      ? nushalarDurumu.veri.filter((n) => n.durum === 'rafta')
      : [];

  const seciliKitapNushalari =
    nushalarDurumu.asama === 'basarili' && nushaKitapId
      ? nushalarDurumu.veri.filter((n) => n.kitapId === Number(nushaKitapId))
      : [];

  const suzulenUyeler =
    uyelerDurumu.asama === 'basarili'
      ? uyelerDurumu.veri.filter((u) => {
          if (!uyeArama.trim()) return true;
          const ar = uyeArama.trim().toLocaleLowerCase('tr-TR');
          return (
            u.kullaniciAdi.toLocaleLowerCase('tr-TR').includes(ar) ||
            u.eposta.toLocaleLowerCase('tr-TR').includes(ar) ||
            String(u.id) === ar
          );
        })
      : [];

  const gecikmisSayisi =
    odunclerDurumu.asama === 'basarili'
      ? odunclerDurumu.veri.filter(
          (o) =>
            o.durum === 'aktif' && new Date(o.sonIadeTarihi) < new Date(),
        ).length
      : 0;

  const aktifRezSayisi =
    rezlerDurumu.asama === 'basarili'
      ? rezlerDurumu.veri.filter(
          (r) => r.durum === 'bekliyor' || r.durum === 'hazir',
        ).length
      : 0;

  const uyeSayisi =
    uyelerDurumu.asama === 'basarili' ? uyelerDurumu.veri.length : 0;

  return (
    <section>
      <div className="sayfa-baslik">
        <div>
          <h1>Kütüphaneci Paneli</h1>
          <p className="soluk">
            Ödünç ve iade işlemlerini, rezervasyon kuyruğunu, kayıtlı üyeleri ve
            kitap/nüsha kataloğunu tek yerden yönetin.
          </p>
        </div>
      </div>

      <div className="sekme-cubugu" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={sekme === 'oduncler'}
          className={`sekme-dugme ${sekme === 'oduncler' ? 'aktif' : ''}`}
          onClick={() => {
            bildirimTemizle();
            setSekme('oduncler');
          }}
        >
          Ödünç & İade
          {gecikmisSayisi > 0 && (
            <span className="rozet kirmizi">{gecikmisSayisi} gecikmiş</span>
          )}
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={sekme === 'rezervasyonlar'}
          className={`sekme-dugme ${sekme === 'rezervasyonlar' ? 'aktif' : ''}`}
          onClick={() => {
            bildirimTemizle();
            setSekme('rezervasyonlar');
          }}
        >
          Rezervasyonlar
          {aktifRezSayisi > 0 && (
            <span className="rozet turuncu">{aktifRezSayisi}</span>
          )}
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={sekme === 'uyeler'}
          className={`sekme-dugme ${sekme === 'uyeler' ? 'aktif' : ''}`}
          onClick={() => {
            bildirimTemizle();
            setSekme('uyeler');
          }}
        >
          Üyeler ({uyeSayisi})
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={sekme === 'katalog'}
          className={`sekme-dugme ${sekme === 'katalog' ? 'aktif' : ''}`}
          onClick={() => {
            bildirimTemizle();
            setSekme('katalog');
          }}
        >
          Katalog & Nüshalar
        </button>
      </div>

      {mesaj && (
        <div className="basari-kutusu satir-ici-kutu">
          <span>{mesaj}</span>
          <button
            type="button"
            className="dugme ikincil kucuk"
            onClick={() => setMesaj(null)}
          >
            Kapat
          </button>
        </div>
      )}
      {hata && (
        <div className="hata-kutusu satir-ici-kutu">
          <span>{hata}</span>
          <button
            type="button"
            className="dugme ikincil kucuk"
            onClick={() => setHata(null)}
          >
            Kapat
          </button>
        </div>
      )}

      {sekme === 'oduncler' && (
        <>
          <form className="kart form-karti" onSubmit={oduncVerGonder}>
            <h2>14 Günlüğüne Ödünç Ver</h2>
            <div className="form-iki-sutun">
              <label>
                Raftaki Nüsha Seçin
                <select
                  required
                  value={seciliNushaId}
                  onChange={(e) => setSeciliNushaId(e.target.value)}
                >
                  <option value="">— Raftaki bir nüsha seçin —</option>
                  {raftakiNushalar.map((n) => (
                    <option key={n.id} value={n.id}>
                      #{n.id} — {n.barkod} · {n.kitapBaslik ?? `Kitap #${n.kitapId}`}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Üye Seçin
                <select
                  required
                  value={seciliUyeId}
                  onChange={(e) => setSeciliUyeId(e.target.value)}
                >
                  <option value="">— Bir üye seçin —</option>
                  {uyelerDurumu.asama === 'basarili' &&
                    uyelerDurumu.veri.map((u) => (
                      <option key={u.id} value={u.id}>
                        #{u.id} — {u.kullaniciAdi} ({u.eposta}) · Aktif ödünç:{' '}
                        {u.aktifOduncSayisi}/3
                      </option>
                    ))}
                </select>
              </label>
            </div>
            <div>
              <button
                type="submit"
                className="dugme"
                disabled={!seciliNushaId || !seciliUyeId}
              >
                Ödünç Ver
              </button>
            </div>
          </form>

          <div className="kart bolum-karti">
            <div className="bolum-baslik">
              <h2>
                {yalnizGecikmis
                  ? 'Gecikmiş Ödünçler'
                  : 'Aktif ve Geçmiş Ödünçler'}
              </h2>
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
                        <th>Alış</th>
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
                            <td>
                              {odunc.kitapId ? (
                                <Link to={`/kitaplar/${odunc.kitapId}`}>
                                  {odunc.kitapBaslik ?? `#${odunc.kitapId}`}
                                </Link>
                              ) : (
                                '—'
                              )}
                            </td>
                            <td>
                              <code>{odunc.barkod ?? `#${odunc.nushaId}`}</code>
                            </td>
                            <td>
                              {odunc.kullaniciAdi ?? `#${odunc.kullaniciId}`}{' '}
                              <span className="soluk">
                                (#{odunc.kullaniciId})
                              </span>
                            </td>
                            <td>{tarihBicimle(odunc.alisTarihi)}</td>
                            <td>
                              {tarihBicimle(odunc.sonIadeTarihi)}
                              {odunc.uzatildi && (
                                <>
                                  {' '}
                                  <span className="rozet kategori-rozeti">
                                    +7g
                                  </span>
                                </>
                              )}
                            </td>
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
                                <div className="dugme-grubu">
                                  {!odunc.uzatildi && !gecikti && (
                                    <button
                                      type="button"
                                      className="dugme ikincil kucuk"
                                      onClick={() => sureUzat(odunc.id)}
                                    >
                                      +7 Gün Uzat
                                    </button>
                                  )}
                                  <button
                                    type="button"
                                    className="dugme kucuk"
                                    onClick={() => iadeYap(odunc.id)}
                                  >
                                    İade Al
                                  </button>
                                </div>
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
        </>
      )}

      {sekme === 'rezervasyonlar' && (
        <div className="kart">
          <div className="bolum-baslik">
            <h2>
              {yalnizAktifRez
                ? 'Aktif Rezervasyon Kuyruğu'
                : 'Tüm Rezervasyon Kayıtları'}
            </h2>
            <label className="onay-kutusu">
              <input
                type="checkbox"
                checked={yalnizAktifRez}
                onChange={(e) => setYalnizAktifRez(e.target.checked)}
              />
              Yalnızca aktif (hazır/bekleyen) rezervasyonları göster
            </label>
          </div>

          {rezlerDurumu.asama === 'yukleniyor' && (
            <p className="bilgi-kutusu">Rezervasyonlar yükleniyor...</p>
          )}
          {rezlerDurumu.asama === 'hata' && (
            <p className="hata-kutusu">{rezlerDurumu.mesaj}</p>
          )}
          {rezlerDurumu.asama === 'basarili' &&
            (rezlerDurumu.veri.length === 0 ? (
              <p className="bilgi-kutusu">
                Listelenecek rezervasyon kaydı bulunmuyor.
              </p>
            ) : (
              <div className="tablo-kapsayici">
                <table className="tablo">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Kitap</th>
                      <th>Üye</th>
                      <th>Sıra</th>
                      <th>Tarih</th>
                      <th>Durum</th>
                      <th>İşlem</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rezlerDurumu.veri.map((rez) => (
                      <tr
                        key={rez.id}
                        className={
                          rez.durum === 'hazir' ? 'satir-hazir' : undefined
                        }
                      >
                        <td>#{rez.id}</td>
                        <td>
                          <Link to={`/kitaplar/${rez.kitapId}`}>
                            {rez.kitapBaslik ?? `Kitap #${rez.kitapId}`}
                          </Link>
                        </td>
                        <td>
                          <strong>
                            {rez.kullaniciAdi ?? `#${rez.kullaniciId}`}
                          </strong>{' '}
                          <span className="soluk">(#{rez.kullaniciId})</span>
                        </td>
                        <td>{rez.sira ? `#${rez.sira}` : '—'}</td>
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
                            {REZ_DURUM_ETIKETLERI[rez.durum]}
                          </span>
                        </td>
                        <td>
                          {rez.durum === 'hazir' && rez.uygunNushaId ? (
                            <button
                              type="button"
                              className="dugme kucuk"
                              onClick={() =>
                                hazirRezervasyonuTeslimEt(
                                  rez.uygunNushaId!,
                                  rez.kullaniciId,
                                )
                              }
                            >
                              Ödünç Ver ({rez.uygunNushaBarkod})
                            </button>
                          ) : rez.durum === 'bekliyor' ? (
                            <span className="soluk">İade bekleniyor</span>
                          ) : (
                            '—'
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ))}
        </div>
      )}

      {sekme === 'uyeler' && (
        <div className="kart">
          <div className="bolum-baslik">
            <h2>Kayıtlı Üyeler</h2>
            <input
              type="search"
              value={uyeArama}
              onChange={(e) => setUyeArama(e.target.value)}
              placeholder="Üye adı, e-posta veya ID ara..."
              aria-label="Üye ara"
            />
          </div>

          {uyelerDurumu.asama === 'yukleniyor' && (
            <p className="bilgi-kutusu">Üyeler yükleniyor...</p>
          )}
          {uyelerDurumu.asama === 'hata' && (
            <p className="hata-kutusu">{uyelerDurumu.mesaj}</p>
          )}
          {uyelerDurumu.asama === 'basarili' &&
            (suzulenUyeler.length === 0 ? (
              <p className="bilgi-kutusu">Eşleşen üye bulunamadı.</p>
            ) : (
              <div className="tablo-kapsayici">
                <table className="tablo">
                  <thead>
                    <tr>
                      <th>Üye ID</th>
                      <th>Kullanıcı Adı</th>
                      <th>E-posta</th>
                      <th>Aktif Ödünç</th>
                      <th>Gecikmiş</th>
                      <th>Aktif Rezervasyon</th>
                      <th>Kayıt Tarihi</th>
                      <th>Hızlı İşlem</th>
                    </tr>
                  </thead>
                  <tbody>
                    {suzulenUyeler.map((uye) => (
                      <tr
                        key={uye.id}
                        className={
                          uye.gecikmisOduncSayisi > 0
                            ? 'satir-gecikmis'
                            : undefined
                        }
                      >
                        <td>#{uye.id}</td>
                        <td>
                          <strong>{uye.kullaniciAdi}</strong>
                        </td>
                        <td>{uye.eposta}</td>
                        <td>
                          <span
                            className={`rozet ${
                              uye.aktifOduncSayisi >= 3
                                ? 'kirmizi'
                                : uye.aktifOduncSayisi > 0
                                  ? 'turuncu'
                                  : 'yesil'
                            }`}
                          >
                            {uye.aktifOduncSayisi} / 3
                          </span>
                        </td>
                        <td>
                          {uye.gecikmisOduncSayisi > 0 ? (
                            <span className="rozet kirmizi">
                              {uye.gecikmisOduncSayisi} gecikmiş
                            </span>
                          ) : (
                            <span className="soluk">Yok</span>
                          )}
                        </td>
                        <td>
                          {uye.aktifRezervasyonSayisi > 0 ? (
                            <span className="rozet kategori-rozeti">
                              {uye.aktifRezervasyonSayisi}
                            </span>
                          ) : (
                            <span className="soluk">0</span>
                          )}
                        </td>
                        <td>{tarihBicimle(uye.olusturmaZamani)}</td>
                        <td>
                          <button
                            type="button"
                            className="dugme ikincil kucuk"
                            disabled={uye.aktifOduncSayisi >= 3}
                            onClick={() => uyeyiOduncFormunaSec(uye.id)}
                          >
                            {uye.aktifOduncSayisi >= 3
                              ? 'Limit Dolu'
                              : 'Ödünç Ver'}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ))}
        </div>
      )}

      {sekme === 'katalog' && (
        <>
          <div className="panel-izgara">
            <form className="kart form-karti" onSubmit={nushaEkleGonder}>
              <h2>Nüsha Ekle ve Yönet</h2>
              <label>
                Kitap Seçin
                <select
                  required
                  value={nushaKitapId}
                  onChange={(e) => setNushaKitapId(e.target.value)}
                >
                  <option value="">— Bir kitap seçin —</option>
                  {kitaplarDurumu.asama === 'basarili' &&
                    kitaplarDurumu.veri.ogeler.map((k) => (
                      <option key={k.id} value={k.id}>
                        #{k.id} — {k.baslik} ({k.toplamNusha} nüsha,{' '}
                        {k.raftaSayisi} rafta)
                      </option>
                    ))}
                </select>
              </label>

              <label>
                Barkod (en az 3 karakter)
                <div className="girdi-satiri">
                  <input
                    type="text"
                    required
                    minLength={3}
                    maxLength={50}
                    value={barkod}
                    onChange={(e) => setBarkod(e.target.value)}
                    placeholder="Ör. KTU-0030"
                  />
                  <button
                    type="button"
                    className="dugme ikincil"
                    onClick={barkodOner}
                  >
                    Barkod Öner
                  </button>
                </div>
              </label>

              <label>
                Başlangıç Durumu
                <select
                  value={nushaDurum}
                  onChange={(e) =>
                    setNushaDurum(e.target.value as NushaDuzenleDurumu)
                  }
                >
                  <option value="rafta">Rafta</option>
                  <option value="kayip">Kayıp</option>
                </select>
              </label>

              <button
                type="submit"
                className="dugme"
                disabled={!nushaKitapId || !barkod.trim()}
              >
                Seçili Kitaba Nüsha Ekle
              </button>

              {nushaKitapId && (
                <div className="nusha-mini-liste">
                  <h3>
                    Seçili Kitabın Mevcut Nüshaları (
                    {seciliKitapNushalari.length})
                  </h3>
                  {seciliKitapNushalari.length === 0 ? (
                    <p className="soluk">Bu kitaba henüz nüsha eklenmemiş.</p>
                  ) : (
                    <table className="tablo">
                      <thead>
                        <tr>
                          <th>ID</th>
                          <th>Barkod</th>
                          <th>Durum</th>
                          <th>İşlem</th>
                        </tr>
                      </thead>
                      <tbody>
                        {seciliKitapNushalari.map((n) => (
                          <tr key={n.id}>
                            <td>#{n.id}</td>
                            <td>
                              <code>{n.barkod}</code>
                            </td>
                            <td>
                              <span
                                className={`rozet ${
                                  n.durum === 'rafta'
                                    ? 'yesil'
                                    : n.durum === 'oduncte'
                                      ? 'turuncu'
                                      : 'kirmizi'
                                }`}
                              >
                                {NUSHA_DURUM_ETIKETLERI[n.durum]}
                              </span>
                            </td>
                            <td>
                              {n.durum === 'oduncte' ? (
                                <span className="soluk">Ödünçte</span>
                              ) : (
                                <div className="dugme-grubu">
                                  {n.durum === 'rafta' ? (
                                    <button
                                      type="button"
                                      className="dugme ikincil kucuk"
                                      onClick={() =>
                                        nushaDurumDegistir(n.id, 'kayip')
                                      }
                                    >
                                      Kayıp
                                    </button>
                                  ) : (
                                    <button
                                      type="button"
                                      className="dugme ikincil kucuk"
                                      onClick={() =>
                                        nushaDurumDegistir(n.id, 'rafta')
                                      }
                                    >
                                      Rafta
                                    </button>
                                  )}
                                  <button
                                    type="button"
                                    className="dugme tehlike kucuk"
                                    onClick={() => nushaSilIslem(n.id)}
                                  >
                                    Sil
                                  </button>
                                </div>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              )}
            </form>

            <form className="kart form-karti" onSubmit={kitapFormuGonder}>
              <h2>
                {duzenlenenKitapId !== null
                  ? `Kitap Düzenle (#${duzenlenenKitapId})`
                  : 'Yeni Kitap Ekle'}
              </h2>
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
              <div className="dugme-grubu">
                <button type="submit" className="dugme">
                  {duzenlenenKitapId !== null
                    ? 'Değişiklikleri Kaydet'
                    : 'Kitap Ekle'}
                </button>
                {duzenlenenKitapId !== null && (
                  <button
                    type="button"
                    className="dugme ikincil"
                    onClick={kitapFormunuSifirla}
                  >
                    Vazgeç
                  </button>
                )}
              </div>
            </form>
          </div>

          <div className="kart bolum-karti">
            <h2>Katalogdaki Kitaplar</h2>
            {kitaplarDurumu.asama === 'yukleniyor' && (
              <p className="bilgi-kutusu">Kitaplar yükleniyor...</p>
            )}
            {kitaplarDurumu.asama === 'hata' && (
              <p className="hata-kutusu">{kitaplarDurumu.mesaj}</p>
            )}
            {kitaplarDurumu.asama === 'basarili' && (
              <div className="tablo-kapsayici">
                <table className="tablo">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Başlık</th>
                      <th>Yazar</th>
                      <th>Kategori</th>
                      <th>ISBN</th>
                      <th>Nüsha (Rafta/Toplam)</th>
                      <th>İşlemler</th>
                    </tr>
                  </thead>
                  <tbody>
                    {kitaplarDurumu.veri.ogeler.map((k) => (
                      <tr key={k.id}>
                        <td>#{k.id}</td>
                        <td>
                          <Link to={`/kitaplar/${k.id}`}>{k.baslik}</Link>
                        </td>
                        <td>{k.yazar}</td>
                        <td>{k.kategori}</td>
                        <td>
                          <code>{k.isbn}</code>
                        </td>
                        <td>
                          {k.raftaSayisi} / {k.toplamNusha}
                        </td>
                        <td>
                          <div className="dugme-grubu">
                            <button
                              type="button"
                              className="dugme ikincil kucuk"
                              onClick={() => setNushaKitapId(String(k.id))}
                            >
                              Nüshalar
                            </button>
                            <button
                              type="button"
                              className="dugme ikincil kucuk"
                              onClick={() => kitapDuzenlemeyeBasla(k)}
                            >
                              Düzenle
                            </button>
                            <button
                              type="button"
                              className="dugme tehlike kucuk"
                              onClick={() => kitapSilIslem(k)}
                            >
                              Sil
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </section>
  );
}
