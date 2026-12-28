import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router';
import { useOturum } from '../context/OturumContext';
import type { Rol } from '../tipler';

interface KorunanRotaProps {
  children: ReactNode;
  roller?: Rol[];
}

export function KorunanRota({ children, roller }: KorunanRotaProps) {
  const { kullanici, hazir } = useOturum();
  const location = useLocation();

  if (!hazir) {
    return <p className="bilgi-kutusu">Oturum kontrol ediliyor...</p>;
  }

  if (!kullanici) {
    return <Navigate to="/giris" state={{ from: location.pathname }} replace />;
  }

  if (roller && !roller.includes(kullanici.rol)) {
    return (
      <section className="kart hata-kutusu">
        <h2>Erişim Yetkiniz Yok</h2>
        <p>Bu sayfayı görüntülemek için gerekli role sahip değilsiniz.</p>
      </section>
    );
  }

  return <>{children}</>;
}
