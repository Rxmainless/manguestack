import { describe, expect, it } from 'vitest';
import {
  agruparPorMes,
  diaCurto,
  diaDaSemana,
  filtroDaUrl,
  lerNovidadesDoSite,
  lerSemanas,
  linhaDoTempo,
  nomeDoMes,
  plural,
} from './novidades';

describe('novidades', () => {
  it('lê as semanas de dados e descarta o que está fora do formato', () => {
    const [semana, ...resto] = lerSemanas([
      {
        data: '2026-12-07',
        chegaram: [{ id: 12, nome: 'Alfa' }, { id: 13 }],
        registradas: 150,
        verificadas: [],
        vagas: [{ id: 'rg-0001', nome: 'Beta' }],
        linkedin: 'errado',
        sairam_empresas: -3,
        sairam_links: 2,
      },
      { data: 'ontem' },
    ]);
    expect(resto).toEqual([]);
    expect(semana).toMatchObject({
      tipo: 'dados',
      chegaram: [{ id: '12', nome: 'Alfa' }],
      registradas: 150,
      vagas: [{ id: 'rg-0001', nome: 'Beta' }],
      linkedin: [],
      sairamEmpresas: 0,
      sairamLinks: 2,
    });
    expect(lerSemanas(null)).toEqual([]);
  });

  it('junta site e dados numa linha do tempo, mais recente primeiro', () => {
    const site = lerNovidadesDoSite([
      { data: '2026-12-03', texto: 'Aba nova' },
      { data: '2026-12-10', texto: '  ' },
    ]);
    const dados = lerSemanas([{ data: '2026-12-07' }, { data: '2026-12-03' }]);
    expect(linhaDoTempo(site, dados).map((n) => `${n.data} ${n.tipo}`)).toEqual([
      '2026-12-07 dados',
      '2026-12-03 site',
      '2026-12-03 dados',
    ]);
  });

  it('escreve singular e plural', () => {
    expect(plural(1, 'empresa', 'empresas')).toBe('1 empresa');
    expect(plural(1500, 'empresa', 'empresas')).toBe('1.500 empresas');
  });
});

describe('agrupamento da linha do tempo', () => {
  const linha = linhaDoTempo(
    lerNovidadesDoSite([
      { data: '2026-12-03', texto: 'Aba nova' },
      { data: '2026-12-03', texto: 'Selo' },
      { data: '2026-11-22', texto: 'Apoio por Pix' },
    ]),
    lerSemanas([{ data: '2026-12-07', registradas: 150 }]),
  );

  it('agrupa por mês e por dia, mais recente primeiro', () => {
    const meses = agruparPorMes(linha);
    expect(meses.map((m) => m.mes)).toEqual(['2026-12', '2026-11']);
    expect(meses[0]?.dias.map((d) => [d.data, d.itens.length])).toEqual([
      ['2026-12-07', 1],
      ['2026-12-03', 2],
    ]);
  });

  it('filtra por tipo e lê o filtro da URL com padrão seguro', () => {
    expect(agruparPorMes(linha, 'dados').flatMap((m) => m.dias).length).toBe(1);
    expect(filtroDaUrl('site')).toBe('site');
    expect(filtroDaUrl('outro')).toBe('');
  });

  it('escreve mês e dia em português', () => {
    expect(nomeDoMes('2026-12')).toBe('Dezembro de 2026');
    expect(diaCurto('2026-12-03')).toBe('03 dez');
    expect(diaDaSemana('2026-12-03')).toBe('quinta-feira');
  });
});
