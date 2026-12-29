import type { Rol, UyeOzet } from '../tipler';
import { apiGet } from './istemci';

export async function kullanicilariGetir(
  token: string,
  filtre: { rol?: Rol; q?: string } = {},
  signal?: AbortSignal,
): Promise<UyeOzet[]> {
  const params = new URLSearchParams();
  if (filtre.rol) params.set('rol', filtre.rol);
  if (filtre.q && filtre.q.trim()) params.set('q', filtre.q.trim());
  const qs = params.toString() ? `?${params.toString()}` : '';
  return apiGet<UyeOzet[]>(`/kullanicilar${qs}`, { token, signal });
}
