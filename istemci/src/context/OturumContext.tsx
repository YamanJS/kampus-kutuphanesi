import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react';
import { girisYap, mevcutKullaniciGetir } from '../api/auth';
import type { Kullanici } from '../tipler';

const TOKEN_ANAHTARI = 'kutuphane-token';

interface OturumDegeri {
  token: string | null;
  kullanici: Kullanici | null;
  hazir: boolean;
  oturumAc: (kullaniciAdi: string, sifre: string) => Promise<Kullanici>;
  oturumKapat: () => void;
}

const OturumContext = createContext<OturumDegeri | null>(null);

export function OturumProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(TOKEN_ANAHTARI),
  );
  const [kullanici, setKullanici] = useState<Kullanici | null>(null);
  const [hazir, setHazir] = useState<boolean>(() => !token);

  useEffect(() => {
    if (!token) {
      setKullanici(null);
      setHazir(true);
      return;
    }

    const controller = new AbortController();
    mevcutKullaniciGetir(token, controller.signal)
      .then((k) => {
        if (!controller.signal.aborted) {
          setKullanici(k);
          setHazir(true);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          localStorage.removeItem(TOKEN_ANAHTARI);
          setToken(null);
          setKullanici(null);
          setHazir(true);
        }
      });

    return () => controller.abort();
  }, [token]);

  const oturumAc = useCallback(async (kullaniciAdi: string, sifre: string) => {
    const yanit = await girisYap(kullaniciAdi, sifre);
    const k = await mevcutKullaniciGetir(yanit.access_token);
    localStorage.setItem(TOKEN_ANAHTARI, yanit.access_token);
    setToken(yanit.access_token);
    setKullanici(k);
    setHazir(true);
    return k;
  }, []);

  const oturumKapat = useCallback(() => {
    localStorage.removeItem(TOKEN_ANAHTARI);
    setToken(null);
    setKullanici(null);
  }, []);

  return (
    <OturumContext.Provider
      value={{ token, kullanici, hazir, oturumAc, oturumKapat }}
    >
      {children}
    </OturumContext.Provider>
  );
}

export function useOturum(): OturumDegeri {
  const deger = useContext(OturumContext);
  if (!deger) {
    throw new Error('useOturum, OturumProvider içinde kullanılmalıdır.');
  }
  return deger;
}
