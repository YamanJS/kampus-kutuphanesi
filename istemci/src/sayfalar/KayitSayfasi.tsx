import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { kayitOl } from '../api/auth';
import { ApiHatasi } from '../api/istemci';
import { useOturum } from '../context/OturumContext';

export function KayitSayfasi() {
  const { oturumAc } = useOturum();
  const navigate = useNavigate();

  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [eposta, setEposta] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(false);

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setYukleniyor(true);
    try {
      await kayitOl({
        kullaniciAdi: kullaniciAdi.trim(),
        eposta: eposta.trim(),
        sifre,
      });
      await oturumAc(kullaniciAdi.trim(), sifre);
      navigate('/hesabim', { replace: true });
    } catch (err) {
      setHata(
        err instanceof ApiHatasi
          ? err.message
          : 'Kayıt sırasında bir hata oluştu.',
      );
    } finally {
      setYukleniyor(false);
    }
  }

  return (
    <section className="kart auth-karti">
      <h1>Kayıt Ol</h1>
      <p className="soluk">Üye hesabı oluşturarak kitap rezerve edebilirsiniz.</p>
      {hata && <p className="hata-kutusu">{hata}</p>}
      <form className="form-karti" onSubmit={gonder}>
        <label>
          Kullanıcı Adı (en az 3 karakter)
          <input
            type="text"
            required
            minLength={3}
            maxLength={50}
            autoComplete="username"
            value={kullaniciAdi}
            onChange={(e) => setKullaniciAdi(e.target.value)}
          />
        </label>
        <label>
          E-posta
          <input
            type="email"
            required
            autoComplete="email"
            value={eposta}
            onChange={(e) => setEposta(e.target.value)}
          />
        </label>
        <label>
          Şifre (en az 8 karakter)
          <input
            type="password"
            required
            minLength={8}
            maxLength={72}
            autoComplete="new-password"
            value={sifre}
            onChange={(e) => setSifre(e.target.value)}
          />
        </label>
        <button type="submit" className="dugme" disabled={yukleniyor}>
          {yukleniyor ? 'Kaydediliyor...' : 'Kayıt Ol'}
        </button>
      </form>
      <p className="auth-alt">
        Zaten hesabınız var mı? <Link to="/giris">Giriş yapın</Link>
      </p>
    </section>
  );
}
