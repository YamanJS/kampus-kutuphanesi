import { useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { ApiHatasi } from '../api/istemci';
import { useOturum } from '../context/OturumContext';

export function GirisSayfasi() {
  const { oturumAc } = useOturum();
  const navigate = useNavigate();
  const location = useLocation();
  const hedef = (location.state as { from?: string } | null)?.from ?? '/';

  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(false);

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setYukleniyor(true);
    try {
      const kullanici = await oturumAc(kullaniciAdi.trim(), sifre);
      if (hedef !== '/') {
        navigate(hedef, { replace: true });
      } else if (kullanici.rol === 'kutuphaneci') {
        navigate('/kutuphaneci', { replace: true });
      } else {
        navigate('/hesabim', { replace: true });
      }
    } catch (err) {
      setHata(
        err instanceof ApiHatasi
          ? err.message
          : 'Giriş sırasında bir hata oluştu.',
      );
    } finally {
      setYukleniyor(false);
    }
  }

  return (
    <section className="kart auth-karti">
      <h1>Giriş Yap</h1>
      <p className="soluk">Kütüphane hesabınızla oturum açın.</p>
      {hata && <p className="hata-kutusu">{hata}</p>}
      <form className="form-karti" onSubmit={gonder}>
        <label>
          Kullanıcı Adı
          <input
            type="text"
            required
            autoComplete="username"
            value={kullaniciAdi}
            onChange={(e) => setKullaniciAdi(e.target.value)}
          />
        </label>
        <label>
          Şifre
          <input
            type="password"
            required
            autoComplete="current-password"
            value={sifre}
            onChange={(e) => setSifre(e.target.value)}
          />
        </label>
        <button type="submit" className="dugme" disabled={yukleniyor}>
          {yukleniyor ? 'Giriş yapılıyor...' : 'Giriş Yap'}
        </button>
      </form>
      <p className="auth-alt">
        Hesabınız yok mu? <Link to="/kayit">Kayıt olun</Link>
      </p>
    </section>
  );
}
