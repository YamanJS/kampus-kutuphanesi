export const TABAN_URL = 'http://127.0.0.1:8000';

export class ApiHatasi extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown, mesaj?: string) {
    super(mesaj ?? hataMesajiCikar(detail, status));
    this.name = 'ApiHatasi';
    this.status = status;
    this.detail = detail;
  }
}

export function hataMesajiCikar(detail: unknown, status?: number): string {
  if (typeof detail === 'string' && detail.trim()) {
    return detail;
  }
  if (detail && typeof detail === 'object' && 'detail' in detail) {
    const ic = (detail as { detail: unknown }).detail;
    if (typeof ic === 'string' && ic.trim()) {
      return ic;
    }
    if (Array.isArray(ic) && ic.length > 0) {
      const ilk = ic[0];
      if (ilk && typeof ilk === 'object' && 'msg' in ilk && typeof ilk.msg === 'string') {
        const alan =
          'loc' in ilk && Array.isArray(ilk.loc) && ilk.loc.length > 0
            ? String(ilk.loc[ilk.loc.length - 1])
            : '';
        return alan ? `Geçersiz alan (${alan}): ${ilk.msg}` : ilk.msg;
      }
    }
  }
  return status ? `API hatası (${status})` : 'Beklenmeyen bir hata oluştu.';
}

async function cevabiIsle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const govde = await response.json().catch(() => null);
    if (response.status === 429) {
      const bekle = response.headers.get('Retry-After');
      const mesaj = bekle
        ? `Çok fazla deneme yaptınız, ${bekle} saniye sonra tekrar deneyin.`
        : 'Çok fazla deneme yaptınız, lütfen biraz sonra tekrar deneyin.';
      throw new ApiHatasi(response.status, govde, mesaj);
    }
    throw new ApiHatasi(response.status, govde);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export interface IstekSecenekleri {
  signal?: AbortSignal;
  token?: string | null;
}

function yetkiBasligi(token?: string | null): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function apiGet<T>(
  yol: string,
  { signal, token }: IstekSecenekleri = {},
): Promise<T> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    signal,
    headers: yetkiBasligi(token),
  });
  return cevabiIsle<T>(response);
}

export async function apiGetBaslikla<T>(
  yol: string,
  { signal, token }: IstekSecenekleri = {},
): Promise<{ veri: T; headers: Headers }> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    signal,
    headers: yetkiBasligi(token),
  });
  const veri = await cevabiIsle<T>(response);
  return { veri, headers: response.headers };
}

export async function apiPost<TIn, TOut>(
  yol: string,
  govde: TIn,
  { signal, token }: IstekSecenekleri = {},
): Promise<TOut> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...yetkiBasligi(token) },
    body: JSON.stringify(govde),
    signal,
  });
  return cevabiIsle<TOut>(response);
}

export async function apiPut<TIn, TOut>(
  yol: string,
  govde: TIn,
  { signal, token }: IstekSecenekleri = {},
): Promise<TOut> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json', ...yetkiBasligi(token) },
    body: JSON.stringify(govde),
    signal,
  });
  return cevabiIsle<TOut>(response);
}

export async function apiPatch<TIn, TOut>(
  yol: string,
  govde: TIn,
  { signal, token }: IstekSecenekleri = {},
): Promise<TOut> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json', ...yetkiBasligi(token) },
    body: JSON.stringify(govde),
    signal,
  });
  return cevabiIsle<TOut>(response);
}

export async function apiDelete(
  yol: string,
  { signal, token }: IstekSecenekleri = {},
): Promise<void> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    method: 'DELETE',
    signal,
    headers: yetkiBasligi(token),
  });
  await cevabiIsle<void>(response);
}
