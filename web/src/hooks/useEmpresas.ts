import { useMemo } from 'react';
import { URL_EMPRESAS, lerEmpresas, type Empresa } from '../lib/empresas';
import { useFetchJSON } from './useFetchJSON';

interface EstadoEmpresas {
  empresas: Empresa[] | null;
  carregando: boolean;
  erro: string | null;
}

export function useEmpresas(): EstadoEmpresas {
  const { dados, carregando, erro } = useFetchJSON<unknown>(URL_EMPRESAS);
  const empresas = useMemo(() => (dados === null ? null : lerEmpresas(dados)), [dados]);
  if (!carregando && !erro && empresas === null) {
    return { empresas: null, carregando: false, erro: 'O arquivo de empresas está em um formato inesperado.' };
  }
  return { empresas, carregando, erro };
}
