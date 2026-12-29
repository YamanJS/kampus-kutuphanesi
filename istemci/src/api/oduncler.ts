import type { Odunc } from '../tipler';
import { apiGet, apiPost } from './istemci';

export async function benimOdunclerimGetir(
  token: string,
  signal?: AbortSignal,
): Promise<Odunc[]> {
  return apiGet<Odunc[]>('/oduncler/benim', { token, signal });
}

export async function oduncleriGetir(
  token: string,
  gecikmis = false,
  signal?: AbortSignal,
): Promise<Odunc[]> {
  const qs = gecikmis ? '?gecikmis=true' : '';
  return apiGet<Odunc[]>(`/oduncler${qs}`, { token, signal });
}

export async function oduncVer(
  nushaId: number,
  kullaniciId: number,
  token: string,
): Promise<Odunc> {
  return apiPost<{ nushaId: number; kullaniciId: number }, Odunc>(
    '/oduncler',
    { nushaId, kullaniciId },
    { token },
  );
}

export async function iadeAl(oduncId: number, token: string): Promise<Odunc> {
  return apiPost<Record<string, never>, Odunc>(
    `/oduncler/${oduncId}/iade`,
    {},
    { token },
  );
}

export async function oduncUzat(oduncId: number, token: string): Promise<Odunc> {
  return apiPost<Record<string, never>, Odunc>(
    `/oduncler/${oduncId}/uzat`,
    {},
    { token },
  );
}
