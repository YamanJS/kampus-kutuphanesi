import { useEffect, useState } from 'react';
import { ApiHatasi } from '../api/istemci';

export type YukleDurumu<T> =
  | { asama: 'yukleniyor' }
  | { asama: 'basarili'; veri: T }
  | { asama: 'hata'; mesaj: string };

export function useYukle<T>(
  yukleyici: (signal: AbortSignal) => Promise<T>,
  bagimliliklar: readonly unknown[],
): YukleDurumu<T> {
  const [durum, setDurum] = useState<YukleDurumu<T>>({ asama: 'yukleniyor' });

  useEffect(() => {
    const controller = new AbortController();
    setDurum({ asama: 'yukleniyor' });

    yukleyici(controller.signal)
      .then((veri) => {
        if (!controller.signal.aborted) {
          setDurum({ asama: 'basarili', veri });
        }
      })
      .catch((hata: unknown) => {
        if (controller.signal.aborted) return;
        const mesaj =
          hata instanceof ApiHatasi
            ? hata.message
            : 'Veriler yüklenirken bir hata oluştu.';
        setDurum({ asama: 'hata', mesaj });
      });

    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, bagimliliklar);

  return durum;
}
