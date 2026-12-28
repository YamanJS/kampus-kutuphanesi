import { Link } from 'react-router';
import type { Kitap } from '../tipler';

interface KitapKartiProps {
  kitap: Kitap;
}

export function KitapKarti({ kitap }: KitapKartiProps) {
  const musait = kitap.raftaSayisi > 0;
  return (
    <article className="kart kitap-karti">
      <div className="kitap-karti-ust">
        <span className="rozet kategori-rozeti">{kitap.kategori}</span>
        <span className={`rozet ${musait ? 'yesil' : 'kirmizi'}`}>
          {musait ? `${kitap.raftaSayisi} rafta` : 'Rafta yok'}
        </span>
      </div>
      <h3 className="kitap-baslik">
        <Link to={`/kitaplar/${kitap.id}`}>{kitap.baslik}</Link>
      </h3>
      <p className="kitap-yazar">{kitap.yazar}</p>
      <div className="kitap-meta">
        <span>{kitap.yayinYili}</span>
        <span>ISBN: {kitap.isbn}</span>
      </div>
      <Link to={`/kitaplar/${kitap.id}`} className="dugme ikincil tam-genislik">
        Ayrıntıları Gör ({kitap.toplamNusha} nüsha)
      </Link>
    </article>
  );
}
