import type {
  Kitap,
  KitapDetay,
  KitapGirdi,
  Nusha,
  NushaDuzenleDurumu,
  SayfaliSonuc,
} from '../tipler';
import { apiDelete, apiGet, apiGetBaslikla, apiPost, apiPut } from './istemci';

export interface KitapSorgu {
  kategori?: string;
  q?: string;
  sayfa?: number;
  boyut?: number;
}

export async function kitaplariGetir(
  sorgu: KitapSorgu,
  signal?: AbortSignal,
): Promise<SayfaliSonuc<Kitap>> {
  const params = new URLSearchParams();
  if (sorgu.kategori) params.set('kategori', sorgu.kategori);
  if (sorgu.q) params.set('q', sorgu.q);
  params.set('sayfa', String(sorgu.sayfa ?? 1));
  params.set('boyut', String(sorgu.boyut ?? 8));

  const { veri, headers } = await apiGetBaslikla<Kitap[]>(
    `/kitaplar?${params.toString()}`,
    { signal },
  );
  const toplam = Number(headers.get('X-Toplam-Kayit') ?? veri.length);
  return { ogeler: veri, toplam };
}

export async function kategorileriGetir(signal?: AbortSignal): Promise<string[]> {
  return apiGet<string[]>('/kitaplar/kategoriler', { signal });
}

export async function kitapDetayGetir(
  kitapId: number,
  signal?: AbortSignal,
): Promise<KitapDetay> {
  return apiGet<KitapDetay>(`/kitaplar/${kitapId}`, { signal });
}

export async function kitapEkle(
  veri: KitapGirdi,
  token: string,
): Promise<KitapDetay> {
  return apiPost<KitapGirdi, KitapDetay>('/kitaplar', veri, { token });
}

export async function kitapGuncelle(
  kitapId: number,
  veri: KitapGirdi,
  token: string,
): Promise<KitapDetay> {
  return apiPut<KitapGirdi, KitapDetay>(`/kitaplar/${kitapId}`, veri, { token });
}

export async function kitapSil(kitapId: number, token: string): Promise<void> {
  return apiDelete(`/kitaplar/${kitapId}`, { token });
}

export async function nushaEkle(
  kitapId: number,
  barkod: string,
  token: string,
  durum: NushaDuzenleDurumu = 'rafta',
): Promise<Nusha> {
  return apiPost<{ barkod: string; durum: NushaDuzenleDurumu }, Nusha>(
    `/kitaplar/${kitapId}/nushalar`,
    { barkod, durum },
    { token },
  );
}
