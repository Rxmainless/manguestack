import { createContext } from 'react';
import type { Tema } from './tema';

export interface ValorContextoTema {
  tema: Tema;
  alternarTema: () => void;
}

export const ContextoTema = createContext<ValorContextoTema | undefined>(undefined);
