import type { Nusha, NushaDuzenleDurumu } from '../tipler';
import { apiDelete, apiGet, apiPatch } from './istemci';

export async function nushalariGetir(
  token: string,
  filtre: { kitapId?: number; durum?: string } = {},
  signal?: AbortSignal,
): Promise<Nusha[]> {
  const params = new URLSearchParams();
  if (filtre.kitapId) params.set('kitapId', String(filtre.kitapId));
  if (filtre.durum) params.set('durum', filtre.durum);
  const qs = params.toString() ? `?${params.toString()}` : '';
  return apiGet<Nusha[]>(`/nushalar${qs}`, { token, signal });
}

export async function sonrakiBarkodGetir(
  token: string,
  signal?: AbortSignal,
): Promise<string> {
  const yanit = await apiGet<{ barkod: string }>('/nushalar/sonraki-barkod', {
    token,
    signal,
  });
  return yanit.barkod;
}

export async function nushaGuncelle(
  nushaId: number,
  veri: { barkod?: string; durum?: NushaDuzenleDurumu },
  token: string,
): Promise<Nusha> {
  return apiPatch<{ barkod?: string; durum?: NushaDuzenleDurumu }, Nusha>(
    `/nushalar/${nushaId}`,
    veri,
    { token },
  );
}

export async function nushaSil(nushaId: number, token: string): Promise<void> {
  return apiDelete(`/nushalar/${nushaId}`, { token });
}
