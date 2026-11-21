export type Tema = 'light' | 'dark';

export const CHAVE_TEMA = 'ms-theme';

export function ehTema(valor: unknown): valor is Tema {
  return valor === 'light' || valor === 'dark';
}

export function temaInicial(salvo: string | null, sistemaPrefereEscuro: boolean): Tema {
  if (ehTema(salvo)) return salvo;
  return sistemaPrefereEscuro ? 'dark' : 'light';
}

export function alternar(tema: Tema): Tema {
  return tema === 'dark' ? 'light' : 'dark';
}
