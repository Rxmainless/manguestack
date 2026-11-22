import { describe, expect, it } from 'vitest';
import exemplo from '../../dados-exemplo/empresas.json';
import {
  contarAreas,
  dataBrasileira,
  filtrarEmpresas,
  filtrosDaUrl,
  iniciais,
  lerEmpresas,
  linkSeguro,
  normalizar,
  ordenarPorNome,
  urlDosFiltros,
  verificadaAtiva,
  type Empresa,
} from './empresas';

const empresas = lerEmpresas(exemplo) as Empresa[];
const semFiltro = { busca: '', area: '', comVagas: false };

describe('lerEmpresas', () => {
  it('lê o arquivo publicado pelo pipeline', () => {
    expect(empresas).toHaveLength(6);
    const [primeira] = empresas;
    expect(primeira?.id).toBe('1');
    expect(primeira?.links.vagas).toBe('https://example.com/carreiras');
    expect(primeira?.verificacao).toEqual({
      situacao: 'ATIVA',
      municipio: 'RECIFE',
      uf: 'PE',
      cadastroMunicipal: true,
      data: '2026-11-21',
    });
    expect(empresas.at(-1)?.id).toBe('md-001');
  });

  it('descarta itens sem id, nome ou área e devolve null para formatos inesperados', () => {
    expect(lerEmpresas([{ id: 1, nome: 'Sem área' }, { nome: 'Sem id', area_principal: 'X' }, null])).toEqual([]);
    expect(lerEmpresas({ empresas: [] })).toBeNull();
  });

  it('ignora links e logos que não usam https', () => {
    const [empresa] = lerEmpresas([
      {
        id: 9,
        nome: 'Teste',
        area_principal: 'Educação',
        logo: 'http://inseguro.test/logo.png',
        links: { site: 'javascript:alert(1)', vagas: 'https://seguro.test/vagas', linkedin: 'ftp://x.test' },
      },
    ]) as Empresa[];
    expect(empresa?.logo).toBeNull();
    expect(empresa?.links).toEqual({ vagas: 'https://seguro.test/vagas' });
  });
});

describe('linkSeguro', () => {
  it('aceita apenas endereços https válidos', () => {
    expect(linkSeguro('https://empresa.test')).toBe('https://empresa.test');
    expect(linkSeguro('http://empresa.test')).toBeNull();
    expect(linkSeguro('não é link')).toBeNull();
    expect(linkSeguro(42)).toBeNull();
  });
});

describe('filtrarEmpresas', () => {
  it('busca sem diferenciar acentos e maiúsculas, em nome, descrição e área', () => {
    expect(filtrarEmpresas(empresas, { ...semFiltro, busca: 'SAUDE' }).map((e) => e.id)).toEqual(['2']);
    expect(filtrarEmpresas(empresas, { ...semFiltro, busca: 'conciliação' }).map((e) => e.id)).toEqual(['3']);
    expect(filtrarEmpresas(empresas, { ...semFiltro, busca: 'jogos celular' }).map((e) => e.id)).toEqual(['5']);
  });

  it('filtra pela área principal ou secundária', () => {
    expect(filtrarEmpresas(empresas, { ...semFiltro, area: 'Educação' }).map((e) => e.id)).toEqual(['1', '5', 'md-001']);
  });

  it('mostra só quem tem página de vagas', () => {
    expect(filtrarEmpresas(empresas, { ...semFiltro, comVagas: true }).map((e) => e.id)).toEqual(['1', '3']);
  });

  it('combina os filtros', () => {
    expect(filtrarEmpresas(empresas, { busca: 'plataforma', area: 'Educação', comVagas: true }).map((e) => e.id)).toEqual([
      '1',
    ]);
  });
});

describe('ordenação e contagem', () => {
  it('ordena por nome no alfabeto brasileiro', () => {
    const nomes = ordenarPorNome(empresas).map((e) => e.nome);
    expect(nomes).toEqual([...nomes].sort((a, b) => a.localeCompare(b, 'pt-BR')));
  });

  it('conta empresas pela área principal, da maior para a menor', () => {
    expect(contarAreas(empresas)[0]).toEqual({ area: 'Educação', total: 2 });
  });
});

describe('filtros na URL', () => {
  it('lê e escreve os filtros sem parâmetros vazios', () => {
    const filtros = filtrosDaUrl(new URLSearchParams('busca=jogos&area=Sa%C3%BAde&vagas=1'));
    expect(filtros).toEqual({ busca: 'jogos', area: 'Saúde', comVagas: true });
    expect(urlDosFiltros(filtros).toString()).toBe('busca=jogos&area=Sa%C3%BAde&vagas=1');
    expect(urlDosFiltros(semFiltro).toString()).toBe('');
  });
});

describe('apoios de exibição', () => {
  it('marca como verificada só a situação ativa', () => {
    expect(verificadaAtiva(empresas[0] as Empresa)).toBe(true);
    expect(verificadaAtiva(empresas[1] as Empresa)).toBe(false);
  });

  it('formata datas e iniciais', () => {
    expect(dataBrasileira('2026-11-21')).toBe('21/11/2026');
    expect(iniciais('Exemplo Saúde Digital')).toBe('ES');
    expect(iniciais('  ágil  ')).toBe('Á');
    expect(normalizar('  Ação ')).toBe('acao');
  });
});
