import { describe, expect, it } from 'vitest';
import exemplo from '../../dados-exemplo/panorama.json';
import { mesAno, resumirPanorama } from './panorama';

describe('resumirPanorama', () => {
  it('extrai as contagens e a data do arquivo publicado pelo pipeline', () => {
    expect(resumirPanorama(exemplo)).toEqual({
      geradoEm: '2026-11-21',
      empresasAtivas: 3747,
      embarcadas: 438,
      aviso: null,
    });
  });

  it('mantém o aviso quando a coleta usou a API de reserva', () => {
    const comAviso = { ...exemplo, coleta_prefeitura: { ...exemplo.coleta_prefeitura, aviso: 'Dados da API de consulta.' } };
    expect(resumirPanorama(comAviso)?.aviso).toBe('Dados da API de consulta.');
  });

  it.each([
    ['nulo', null],
    ['lista', []],
    ['sem empresas_ti', { ...exemplo, empresas_ti: undefined }],
    ['contagem negativa', { ...exemplo, empresas_ti: { ...exemplo.empresas_ti, ativas: -1 } }],
    ['contagem fracionada', { ...exemplo, ecossistema: { ...exemplo.ecossistema, embarcadas_no_diretorio: 4.5 } }],
    ['contagem em texto', { ...exemplo, empresas_ti: { ...exemplo.empresas_ti, ativas: '3747' } }],
    ['data inválida', { ...exemplo, gerado_em: '21/11/2026' }],
  ])('recusa arquivo com %s', (_caso, dados) => {
    expect(resumirPanorama(dados)).toBeNull();
  });
});

describe('mesAno', () => {
  it('formata a data como mês abreviado e ano', () => {
    expect(mesAno('2026-11-21')).toBe('nov/2026');
    expect(mesAno('2027-01-05')).toBe('jan/2027');
  });

  it('devolve o texto original quando o mês não existe', () => {
    expect(mesAno('2026-13-01')).toBe('2026-13-01');
  });
});
