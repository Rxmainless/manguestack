import { gravar, ler } from './armazenamento';

const CHAVE = 'ms-intro';

type Sessao = Pick<Storage, 'getItem' | 'setItem'>;

export function obterSessao(): Sessao | null {
  try {
    return typeof window !== 'undefined' ? window.sessionStorage : null;
  } catch {
    return null;
  }
}

export function deveTocarAbertura(menosMovimento: boolean, sessao = obterSessao()): boolean {
  if (menosMovimento) return false;
  return ler(CHAVE, sessao) !== '1';
}

export function marcarAberturaVista(sessao = obterSessao()): void {
  gravar(CHAVE, '1', sessao);
}
