import { describe, expect, it } from 'vitest';
import { easeOutCubic, valorNaContagem } from './animacao';

describe('easeOutCubic', () => {
  it('começa em 0, termina em 1 e limita valores fora do intervalo', () => {
    expect(easeOutCubic(0)).toBe(0);
    expect(easeOutCubic(1)).toBe(1);
    expect(easeOutCubic(-1)).toBe(0);
    expect(easeOutCubic(2)).toBe(1);
  });

  it('é crescente', () => {
    expect(easeOutCubic(0.3)).toBeLessThan(easeOutCubic(0.6));
  });
});

describe('valorNaContagem', () => {
  it('chega exatamente ao alvo no fim e nunca passa dele', () => {
    expect(valorNaContagem(3747, 1800, 1800)).toBe(3747);
    expect(valorNaContagem(3747, 5000, 1800)).toBe(3747);
  });

  it('mostra o alvo direto quando a duração é zero', () => {
    expect(valorNaContagem(438, 0, 0)).toBe(438);
  });
});
