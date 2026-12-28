import type { Rezervasyon } from '../tipler';
import { apiDelete, apiGet, apiPost } from './istemci';

export async function benimRezervasyonlarimGetir(
  token: string,
  signal?: AbortSignal,
): Promise<Rezervasyon[]> {
  return apiGet<Rezervasyon[]>('/rezervasyonlar/benim', { token, signal });
}

export async function rezervasyonYap(
  kitapId: number,
  token: string,
): Promise<Rezervasyon> {
  return apiPost<{ kitapId: number }, Rezervasyon>(
    '/rezervasyonlar',
    { kitapId },
    { token },
  );
}

export async function rezervasyonIptal(
  rezId: number,
  token: string,
): Promise<void> {
  return apiDelete(`/rezervasyonlar/${rezId}`, { token });
}
