import { describe, expect, it } from 'vitest';
import { lerNovidadesDoSite, lerSemanas, linhaDoTempo, plural } from './novidades';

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
