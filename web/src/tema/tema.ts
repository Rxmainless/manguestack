export type Tema = 'light' | 'dark';

export const CHAVE_TEMA = 'ms-theme';

export function ehTema(valor: unknown): valor is Tema {
  return valor === 'light' || valor === 'dark';
}

/** Tema inicial: a escolha salva da pessoa vence; sem ela, segue o sistema. */
export function temaInicial(salvo: string | null, sistemaPrefereEscuro: boolean): Tema {
  if (ehTema(salvo)) return salvo;
  return sistemaPrefereEscuro ? 'dark' : 'light';
}

export function alternar(tema: Tema): Tema {
  return tema === 'dark' ? 'light' : 'dark';
}
