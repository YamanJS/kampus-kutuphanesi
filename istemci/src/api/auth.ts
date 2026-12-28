import type { Kullanici, TokenYaniti } from '../tipler';
import { ApiHatasi, apiGet, apiPost, TABAN_URL } from './istemci';

export interface KayitVerisi {
  kullaniciAdi: string;
  eposta: string;
  sifre: string;
}

export async function kayitOl(veri: KayitVerisi): Promise<Kullanici> {
  return apiPost<KayitVerisi, Kullanici>('/auth/kayit', veri);
}

export async function girisYap(
  kullaniciAdi: string,
  sifre: string,
): Promise<TokenYaniti> {
  const form = new URLSearchParams({
    username: kullaniciAdi,
    password: sifre,
  });
  const response = await fetch(`${TABAN_URL}/auth/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form.toString(),
  });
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
  return (await response.json()) as TokenYaniti;
}

export async function mevcutKullaniciGetir(
  token: string,
  signal?: AbortSignal,
): Promise<Kullanici> {
  return apiGet<Kullanici>('/auth/ben', { token, signal });
}
