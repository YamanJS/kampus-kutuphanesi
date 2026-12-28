import { BrowserRouter, Route, Routes } from 'react-router';
import { Duzen } from './bilesenler/Duzen';
import { KorunanRota } from './bilesenler/KorunanRota';
import { OturumProvider } from './context/OturumContext';
import { GirisSayfasi } from './sayfalar/GirisSayfasi';
import { HesabimSayfasi } from './sayfalar/HesabimSayfasi';
import { KatalogSayfasi } from './sayfalar/KatalogSayfasi';
import { KayitSayfasi } from './sayfalar/KayitSayfasi';
import { KitapDetaySayfasi } from './sayfalar/KitapDetaySayfasi';
import { KutuphaneciPaneli } from './sayfalar/KutuphaneciPaneli';

export function App() {
  return (
    <OturumProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Duzen />}>
            <Route path="/" element={<KatalogSayfasi />} />
            <Route path="/kitaplar/:id" element={<KitapDetaySayfasi />} />
            <Route path="/giris" element={<GirisSayfasi />} />
            <Route path="/kayit" element={<KayitSayfasi />} />
            <Route
              path="/hesabim"
              element={
                <KorunanRota>
                  <HesabimSayfasi />
                </KorunanRota>
              }
            />
            <Route
              path="/kutuphaneci"
              element={
                <KorunanRota roller={['kutuphaneci']}>
                  <KutuphaneciPaneli />
                </KorunanRota>
              }
            />
          </Route>
        </Routes>
      </BrowserRouter>
    </OturumProvider>
  );
}

export default App;
