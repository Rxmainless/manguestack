import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { gravar, ler } from '../lib/armazenamento';
import { ContextoTema } from './ContextoTema';
import { alternar, CHAVE_TEMA, temaInicial, type Tema } from './tema';

function sistemaPrefereEscuro(): boolean {
  return typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches;
}

export function ProvedorTema({ children }: { children: ReactNode }) {
  const [tema, setTema] = useState<Tema>(() => temaInicial(ler(CHAVE_TEMA), sistemaPrefereEscuro()));

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', tema);
  }, [tema]);

  // Grava só quando a pessoa escolhe; sem escolha, o site continua seguindo o sistema.
  const alternarTema = useCallback(() => {
    const proximo = alternar(tema);
    gravar(CHAVE_TEMA, proximo);
    setTema(proximo);
  }, [tema]);

  const valor = useMemo(() => ({ tema, alternarTema }), [tema, alternarTema]);
  return <ContextoTema.Provider value={valor}>{children}</ContextoTema.Provider>;
}
