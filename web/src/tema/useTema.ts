import { useContext } from 'react';
import { ContextoTema } from './ContextoTema';

export function useTema() {
  const contexto = useContext(ContextoTema);
  if (!contexto) throw new Error('useTema precisa estar dentro de um ProvedorTema.');
  return contexto;
}
