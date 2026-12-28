import { Link, NavLink, Outlet, useNavigate } from 'react-router';
import { useOturum } from '../context/OturumContext';

export function Duzen() {
  const { kullanici, oturumKapat } = useOturum();
  const navigate = useNavigate();

  function cikisYap() {
    oturumKapat();
    navigate('/');
  }

  return (
    <div className="uygulama">
      <header className="ust-menu">
        <div className="kapsayici menu-ic">
          <Link to="/" className="marka">
            Kampüs Kütüphanesi
          </Link>
          <nav className="menu-linkler">
            <NavLink to="/" end>
              Katalog
            </NavLink>
            {kullanici && <NavLink to="/hesabim">Hesabım</NavLink>}
            {kullanici?.rol === 'kutuphaneci' && (
              <NavLink to="/kutuphaneci">Kütüphaneci Paneli</NavLink>
            )}
          </nav>
          <div className="menu-sag">
            {kullanici ? (
              <>
                <span className="kullanici-etiketi">
                  {kullanici.kullaniciAdi} ({kullanici.rol === 'kutuphaneci' ? 'Kütüphaneci' : 'Üye'})
                </span>
                <button type="button" className="dugme ikincil" onClick={cikisYap}>
                  Çıkış Yap
                </button>
              </>
            ) : (
              <>
                <Link to="/giris" className="dugme ikincil">
                  Giriş
                </Link>
                <Link to="/kayit" className="dugme">
                  Kayıt Ol
                </Link>
              </>
            )}
          </div>
        </div>
      </header>
      <main className="kapsayici ana-icerik">
        <Outlet />
      </main>
      <footer className="alt-bilgi">
        <div className="kapsayici">
          KTÜ IST4017 Web Programlama Dönem Projesi — Kampüs Kütüphanesi
        </div>
      </footer>
    </div>
  );
}
