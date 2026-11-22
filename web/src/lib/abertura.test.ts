import { describe, expect, it } from 'vitest';
import { deveTocarAbertura, marcarAberturaVista } from './abertura';

function sessao() {
  const dados = new Map<string, string>();
  return {
    getItem: (k: string) => dados.get(k) ?? null,
    setItem: (k: string, v: string) => void dados.set(k, v),
  };
}

describe('abertura', () => {
  it('toca na primeira visita da sessão', () => {
    expect(deveTocarAbertura(false, sessao())).toBe(true);
  });

  it('não toca de novo depois de vista', () => {
    const s = sessao();
    marcarAberturaVista(s);
    expect(deveTocarAbertura(false, s)).toBe(false);
  });

  it('não toca quando o sistema pede menos movimento', () => {
    expect(deveTocarAbertura(true, sessao())).toBe(false);
  });

  it('toca quando o navegador não oferece armazenamento de sessão', () => {
    expect(deveTocarAbertura(false, null)).toBe(true);
    expect(() => marcarAberturaVista(null)).not.toThrow();
  });
});
