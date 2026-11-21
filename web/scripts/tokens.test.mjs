import { describe, expect, it } from 'vitest';
import { gerarCss, validarTokens } from './tokens.mjs';

const base = {
  cores: { 'bg-page': { claro: '#faf6ef', escuro: '#141C18' }, 'action-primary': { claro: '#1F7A5A', escuro: '#5BC596' } },
  dimensoes: { 'spacing-md': 16, 'radius-sm': 10 },
};

describe('gerarCss', () => {
  it('escreve os valores claros em :root e os escuros nos dois seletores de tema escuro', () => {
    const css = gerarCss(base);
    expect(css).toContain(':root {\n  --action-primary: #1F7A5A;');
    expect(css).toContain(':root:not([data-theme="light"])');
    expect(css).toContain(':root[data-theme="dark"] {\n  --action-primary: #5BC596;');
  });

  it('normaliza hexadecimais para maiúsculas e dimensões para px', () => {
    const css = gerarCss(base);
    expect(css).toContain('--bg-page: #FAF6EF;');
    expect(css).toContain('--spacing-md: 16px;');
  });

  it('gera sempre a mesma saída para a mesma entrada (ordem estável)', () => {
    const invertido = { cores: Object.fromEntries(Object.entries(base.cores).reverse()), dimensoes: base.dimensoes };
    expect(gerarCss(invertido)).toBe(gerarCss(base));
  });
});

describe('validarTokens', () => {
  it('recusa cor sem valor no modo escuro', () => {
    expect(() => validarTokens({ cores: { x: { claro: '#FFFFFF' } }, dimensoes: {} })).toThrow(/modo escuro/);
  });

  it('recusa nomes que não viram variáveis CSS válidas', () => {
    expect(() => validarTokens({ cores: { 'Cor Ruim': { claro: '#FFFFFF', escuro: '#000000' } }, dimensoes: {} })).toThrow(/inválido/);
  });

  it('recusa dimensão negativa', () => {
    expect(() => validarTokens({ cores: {}, dimensoes: { 'spacing-x': -4 } })).toThrow(/não negativo/);
  });
});
