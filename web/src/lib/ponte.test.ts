import { describe, expect, it } from 'vitest';
import { cubicaInOut, quadroDaPonte, trecho } from './ponte';

const W = 1200;
const H = 800;

describe('curvas', () => {
  it('a cúbica começa em 0, passa por 0,5 no meio e termina em 1', () => {
    expect(cubicaInOut(0)).toBe(0);
    expect(cubicaInOut(0.5)).toBe(0.5);
    expect(cubicaInOut(1)).toBe(1);
  });

  it('o trecho fica limitado entre 0 e 1', () => {
    expect(trecho(-1, 0, 0.5)).toBe(0);
    expect(trecho(0.25, 0, 0.5)).toBe(0.5);
    expect(trecho(2, 0, 0.5)).toBe(1);
  });
});

describe('quadroDaPonte', () => {
  it('começa com a janela pequena e arredondada, o símbolo visível e as outras fotos escondidas', () => {
    const q = quadroDaPonte(0, W, H);
    expect(q.janela.clip).toBe('inset(370px 490px 210px 490px round 55px)');
    expect(q.simbolo.opacidade).toBe(1);
    expect(q.tinta).toBe(1);
    expect(q.arco.visivel).toBe(false);
    expect(q.mare.visivel).toBe(false);
    expect(q.legenda).toBe(0);
    expect(q.legendasOpacidade).toBe(0);
  });

  it('abre a janela na tela inteira antes do arco', () => {
    const q = quadroDaPonte(0.35, W, H);
    expect(q.janela.clip).toBe('inset(0px 0px 0px 0px round 0px)');
    expect(q.janela.escala).toBe(1);
    expect(q.simbolo.opacidade).toBe(0);
    expect(q.cabecalho.opacidade).toBe(0);
    expect(q.legendasOpacidade).toBe(1);
  });

  it('mostra a borda dourada só enquanto o arco se abre', () => {
    expect(quadroDaPonte(0.5, W, H).arco.bordaVisivel).toBe(true);
    expect(quadroDaPonte(0.7, W, H).arco.bordaVisivel).toBe(false);
    expect(quadroDaPonte(0.7, W, H).arco.clip).toBe('inset(0px 0px 0px 0px round 0px 0px 0px 0px)');
  });

  it('troca a legenda conforme cada foto domina a tela', () => {
    expect(quadroDaPonte(0.2, W, H).legenda).toBe(0);
    expect(quadroDaPonte(0.6, W, H).legenda).toBe(1);
    expect(quadroDaPonte(0.9, W, H).legenda).toBe(2);
  });

  it('termina com a maré cobrindo a tela e a linha dourada escondida', () => {
    const q = quadroDaPonte(1, W, H);
    expect(q.mare.visivel).toBe(true);
    expect(q.mare.linhaVisivel).toBe(false);
    expect(q.mare.clip.startsWith('polygon(0px 0px, 1344px 0px')).toBe(true);
    expect(q.mare.clip.endsWith('0px 800px)')).toBe(true);
    expect(q.mare.escala).toBe(1);
  });
});
