import { useEffect } from 'react';

const MARCA = 'MangueStack';

export function useTituloDaPagina(titulo: string | null) {
  useEffect(() => {
    document.title = titulo ? `${titulo} · ${MARCA}` : MARCA;
    return () => {
      document.title = MARCA;
    };
  }, [titulo]);
}
