import { Link } from 'react-router';
import type { Kitap } from '../tipler';

interface KitapKartiProps {
  kitap: Kitap;
}

export function KitapKarti({ kitap }: KitapKartiProps) {
  let rozetSinifi = 'kirmizi';
  let rozetMetni = 'Rafta yok';

  if (kitap.toplamNusha === 0) {
    rozetSinifi = 'gri';
    rozetMetni = 'Nüsha yok';
  } else if (kitap.serbestRaftaSayisi > 0) {
    rozetSinifi = 'yesil';
    rozetMetni = `${kitap.serbestRaftaSayisi} rafta`;
  } else if (kitap.raftaSayisi > 0) {
    rozetSinifi = 'turuncu';
    rozetMetni = 'Rezerveli';
  }

  return (
    <article className="kart kitap-karti">
      <div className="kitap-karti-ust">
        <span className="rozet kategori-rozeti">{kitap.kategori}</span>
        <span className={`rozet ${rozetSinifi}`}>{rozetMetni}</span>
      </div>
      <h3 className="kitap-baslik">
        <Link to={`/kitaplar/${kitap.id}`}>{kitap.baslik}</Link>
      </h3>
      <p className="kitap-yazar">{kitap.yazar}</p>
      <div className="kitap-meta">
        <span>#{kitap.id} · {kitap.yayinYili}</span>
        <span>ISBN: {kitap.isbn}</span>
      </div>
      <Link to={`/kitaplar/${kitap.id}`} className="dugme ikincil tam-genislik">
        Ayrıntıları Gör ({kitap.toplamNusha} nüsha)
      </Link>
    </article>
  );
}
