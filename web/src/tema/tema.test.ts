import { describe, expect, it } from 'vitest';
import { alternar, ehTema, temaInicial } from './tema';

describe('temaInicial', () => {
  it('respeita a escolha salva, mesmo contra a preferência do sistema', () => {
    expect(temaInicial('light', true)).toBe('light');
    expect(temaInicial('dark', false)).toBe('dark');
  });

  it('segue o sistema quando não há escolha salva', () => {
    expect(temaInicial(null, true)).toBe('dark');
    expect(temaInicial(null, false)).toBe('light');
  });

  it('ignora valores salvos inválidos', () => {
    expect(temaInicial('azul', false)).toBe('light');
    expect(temaInicial('', true)).toBe('dark');
  });
});

describe('alternar e ehTema', () => {
  it('alterna entre claro e escuro', () => {
    expect(alternar('light')).toBe('dark');
    expect(alternar('dark')).toBe('light');
  });

  it('reconhece só os dois temas', () => {
    expect(ehTema('dark')).toBe(true);
    expect(ehTema('Dark')).toBe(false);
    expect(ehTema(undefined)).toBe(false);
  });
});
