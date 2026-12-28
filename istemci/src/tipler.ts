export type Rol = 'uye' | 'kutuphaneci';
export type NushaDurumu = 'rafta' | 'oduncte' | 'kayip';
export type OduncDurumu = 'aktif' | 'iade_edildi';
export type RezervasyonDurumu = 'bekliyor' | 'hazir' | 'iptal' | 'tamamlandi';

export interface Kullanici {
  id: number;
  kullaniciAdi: string;
  eposta: string;
  rol: Rol;
  olusturmaZamani: string;
}

export interface TokenYaniti {
  access_token: string;
  token_type: string;
}

export interface Nusha {
  id: number;
  kitapId: number;
  barkod: string;
  durum: NushaDurumu;
}

export interface Kitap {
  id: number;
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: number;
  kategori: string;
  toplamNusha: number;
  raftaSayisi: number;
}

export interface KitapDetay extends Kitap {
  nushalar: Nusha[];
}

export interface KitapGirdi {
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: number;
  kategori: string;
}

export interface Odunc {
  id: number;
  nushaId: number;
  kullaniciId: number;
  alisTarihi: string;
  sonIadeTarihi: string;
  iadeTarihi: string | null;
  durum: OduncDurumu;
  barkod: string | null;
  kitapId: number | null;
  kitapBaslik: string | null;
  kullaniciAdi: string | null;
}

export interface Rezervasyon {
  id: number;
  kitapId: number;
  kullaniciId: number;
  olusturmaZamani: string;
  durum: RezervasyonDurumu;
  kitapBaslik: string | null;
  kitapYazar: string | null;
  kullaniciAdi: string | null;
}

export interface SayfaliSonuc<T> {
  ogeler: T[];
  toplam: number;
}
