import { describe, expect, it } from 'vitest';
import { gravar, ler } from './armazenamento';

function memoria() {
  const dados = new Map<string, string>();
  return {
    getItem: (k: string) => dados.get(k) ?? null,
    setItem: (k: string, v: string) => void dados.set(k, v),
  };
}

const quebrado = {
  getItem: () => { throw new Error('SecurityError'); },
  setItem: () => { throw new Error('QuotaExceededError'); },
};

describe('armazenamento', () => {
  it('lê o que foi gravado', () => {
    const a = memoria();
    expect(gravar('ms-theme', 'dark', a)).toBe(true);
    expect(ler('ms-theme', a)).toBe('dark');
  });

  it('devolve null quando não há armazenamento disponível', () => {
    expect(ler('ms-theme', null)).toBeNull();
    expect(gravar('ms-theme', 'dark', null)).toBe(false);
  });

  it('não lança erro quando o navegador bloqueia o acesso', () => {
    expect(ler('ms-theme', quebrado)).toBeNull();
    expect(gravar('ms-theme', 'dark', quebrado)).toBe(false);
  });
});
