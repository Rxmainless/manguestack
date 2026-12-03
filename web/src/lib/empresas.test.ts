import { describe, expect, it } from 'vitest';
import exemplo from '../../dados-exemplo/empresas.json';
import {
  contarAreas,
  contarRegistradas,
  codigoDoSelo,
  linksDaPropriaEmpresa,
  contarTecnologias,
  dataBrasileira,
  enderecoDoLogo,
  filtrarEmpresas,
  filtrosDaUrl,
  iniciais,
  lerEmpresas,
  linkSeguro,
  normalizar,
  ordenacaoDaUrl,
  ordenarEmpresas,
  ordenarPorNome,
  pendenciasExplicadas,
  siteSemConexaoSegura,
  temDadosParciais,
  urlDosFiltros,
  verificadaAtiva,
  type Empresa,
} from './empresas';

const empresas = lerEmpresas(exemplo) as Empresa[];
const semFiltro = { busca: '', area: '', tecnologia: '', comVagas: false };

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
    expect(filtrarEmpresas(empresas, { busca: 'plataforma', area: 'Educação', tecnologia: '', comVagas: true }).map((e) => e.id)).toEqual([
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
    expect(filtros).toEqual({ busca: 'jogos', area: 'Saúde', tecnologia: '', comVagas: true, completude: '', origem: '' });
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

describe('perfil oficial', () => {
  it('liga empresas do diretório ao perfil no Porto Digital', () => {
    expect(empresas[0]?.perfilOficial).toBe('https://embarcadas.portodigital.org/embarcadas/1');
  });

  it('não cria link para empresas que vieram só da curadoria', () => {
    expect(empresas.at(-1)?.perfilOficial).toBeNull();
  });
});

describe('ordenação por coluna', () => {
  it('ordena por ramo e desempata pelo nome', () => {
    const porRamo = ordenarEmpresas(empresas, 'area', 'asc').map((e) => e.areaPrincipal);
    expect(porRamo[0]).toBe('Cidades Inteligentes');
    const educacao = ordenarEmpresas(empresas, 'area', 'asc').filter((e) => e.areaPrincipal === 'Educação');
    expect(educacao.map((e) => e.nome)).toEqual(['Exemplo Aprende', 'Exemplo Fora do Diretório']);
  });

  it('inverte a direção', () => {
    const asc = ordenarEmpresas(empresas, 'tipo', 'asc').map((e) => e.tipo);
    const desc = ordenarEmpresas(empresas, 'tipo', 'desc').map((e) => e.tipo);
    expect(desc[0]).toBe(asc.at(-1));
  });

  it('lê ordem, direção e visão da URL com padrões seguros', () => {
    expect(ordenacaoDaUrl(new URLSearchParams(''))).toEqual({ ordenacao: 'nome', direcao: 'asc', visao: 'cartoes' });
    expect(ordenacaoDaUrl(new URLSearchParams('ordem=area&direcao=desc&visao=tabela'))).toEqual({
      ordenacao: 'area',
      direcao: 'desc',
      visao: 'tabela',
    });
    expect(ordenacaoDaUrl(new URLSearchParams('ordem=hack&direcao=x&visao=y'))).toEqual({
      ordenacao: 'nome',
      direcao: 'asc',
      visao: 'cartoes',
    });
  });
});

describe('tecnologias', () => {
  it('lê a lista de tecnologias e ignora itens vazios', () => {
    expect(empresas[0]?.tecnologias).toEqual(['Inteligência Artificial (IA)', 'Mobile', 'Web']);
    const [semLista] = lerEmpresas([{ id: 9, nome: 'X', area_principal: 'Y', tecnologias: ['Web', '', 3] }]) as Empresa[];
    expect(semLista?.tecnologias).toEqual(['Web']);
  });

  it('filtra pela tecnologia exata e também encontra pela busca', () => {
    expect(filtrarEmpresas(empresas, { ...semFiltro, tecnologia: 'Mobile' }).map((e) => e.id)).toEqual(['1', '5']);
    expect(filtrarEmpresas(empresas, { ...semFiltro, busca: 'cloud' }).map((e) => e.id)).toEqual(['3']);
  });

  it('conta empresas por tecnologia, da mais comum para a menos comum', () => {
    expect(contarTecnologias(empresas)[0]).toEqual({ tecnologia: 'Mobile', total: 2 });
  });

  it('guarda a tecnologia na URL', () => {
    const filtros = { ...semFiltro, tecnologia: 'Cloud Computing' };
    expect(urlDosFiltros(filtros).toString()).toBe('tecnologia=Cloud+Computing');
    expect(filtrosDaUrl(urlDosFiltros(filtros)).tecnologia).toBe('Cloud Computing');
  });
});

describe('dados parciais', () => {
  it('explica as pendências e ignora o aviso de site sem https', () => {
    const [completa, semTecnologias, siteHttp] = empresas;
    expect(temDadosParciais(completa as Empresa)).toBe(false);
    expect(pendenciasExplicadas(semTecnologias as Empresa).map((p) => p.rotulo)).toEqual([
      'Sem tecnologias',
      'Links não revisados',
      'Cadastro não verificado',
    ]);
    expect(pendenciasExplicadas(siteHttp as Empresa).map((p) => p.rotulo)).toEqual(['Cadastro não verificado']);
    expect(siteSemConexaoSegura(siteHttp as Empresa)).toBe(true);
  });

  it('aceita site em http, mas exige https para LinkedIn e vagas', () => {
    expect(empresas[2]?.links.site).toBe('http://example.com');
    const [empresa] = lerEmpresas([
      { id: 9, nome: 'X', area_principal: 'Y', links: { site: 'http://x.test', vagas: 'http://x.test/v', linkedin: 'javascript:alert(1)' } },
    ]) as Empresa[];
    expect(empresa?.links).toEqual({ site: 'http://x.test' });
  });

  it('ignora códigos de pendência desconhecidos', () => {
    const [empresa] = lerEmpresas([{ id: 9, nome: 'X', area_principal: 'Y', pendencias: ['codigo_novo', '', 3] }]) as Empresa[];
    expect(empresa?.pendencias).toEqual(['codigo_novo']);
    expect(temDadosParciais(empresa as Empresa)).toBe(false);
  });

  it('filtra por completude e guarda a escolha na URL', () => {
    expect(filtrarEmpresas(empresas, { ...semFiltro, completude: 'completas' }).map((e) => e.id)).toEqual(['1']);
    expect(filtrarEmpresas(empresas, { ...semFiltro, completude: 'parciais' })).toHaveLength(5);
    expect(urlDosFiltros({ ...semFiltro, completude: 'parciais' }).toString()).toBe('completude=parciais');
    expect(filtrosDaUrl(new URLSearchParams('completude=outra')).completude).toBe('');
  });
});

describe('enderecoDoLogo', () => {
  it('aceita logos otimizados publicados com o site e endereços https', () => {
    expect(enderecoDoLogo('/data/logos/2112.webp')).toBe('/data/logos/2112.webp');
    expect(enderecoDoLogo('/data/logos/md-001.webp')).toBe('/data/logos/md-001.webp');
    expect(enderecoDoLogo('https://logos.test/a.png')).toBe('https://logos.test/a.png');
  });

  it('recusa caminhos fora da pasta de logos', () => {
    expect(enderecoDoLogo('/data/../segredo.webp')).toBeNull();
    expect(enderecoDoLogo('/outro/1.webp')).toBeNull();
    expect(enderecoDoLogo('javascript:alert(1)')).toBeNull();
  });
});

describe('empresas registradas', () => {
  const dados = [
    {
      id: 10,
      nome: 'Alfa Sistemas',
      area_principal: 'Consultoria e Desenvolvimento de Sistemas',
      origem: 'porto-digital',
    },
    {
      id: 'rg-0001',
      nome: 'Beta Software',
      area_principal: 'Consultoria e Desenvolvimento de Sistemas',
      origem: 'registro',
      atividade: 'Desenvolvimento de programas de computador sob encomenda',
      bairro: 'Boa Viagem',
      abertura: 2019,
      pendencias: ['registro_sem_site'],
    },
  ];

  it('lê a origem, a atividade, o bairro e o ano', () => {
    const [alfa, beta] = lerEmpresas(dados) ?? [];
    expect(alfa?.origem).toBe('porto-digital');
    expect(alfa?.atividade).toBeNull();
    expect(beta).toMatchObject({ origem: 'registro', bairro: 'Boa Viagem', abertura: 2019 });
  });

  it('filtra pela origem e acha pela atividade ou pelo bairro', () => {
    const empresas = lerEmpresas(dados) ?? [];
    const base = { busca: '', area: '', tecnologia: '', comVagas: false };
    expect(filtrarEmpresas(empresas, { ...base, origem: 'registro' }).map((e) => e.id)).toEqual(['rg-0001']);
    expect(filtrarEmpresas(empresas, { ...base, origem: 'porto-digital' }).map((e) => e.id)).toEqual(['10']);
    expect(filtrarEmpresas(empresas, { ...base, busca: 'sob encomenda' }).map((e) => e.id)).toEqual(['rg-0001']);
    expect(filtrarEmpresas(empresas, { ...base, busca: 'boa viagem' }).map((e) => e.id)).toEqual(['rg-0001']);
    expect(contarRegistradas(empresas)).toBe(1);
  });

  it('guarda o filtro de origem na URL', () => {
    const filtros = filtrosDaUrl(new URLSearchParams('origem=registro'));
    expect(filtros.origem).toBe('registro');
    expect(urlDosFiltros(filtros).get('origem')).toBe('registro');
    expect(filtrosDaUrl(new URLSearchParams('origem=outra')).origem).toBe('');
  });

  it('explica a falta de site sem citar o Porto Digital', () => {
    const [, beta] = lerEmpresas(dados) ?? [];
    const [pendencia] = pendenciasExplicadas(beta!);
    expect(pendencia?.texto).toContain('cadastro oficial');
    expect(pendencia?.texto).not.toContain('Porto Digital');
  });
});

describe('selo e crédito', () => {
  it('gera o código do selo com link para o perfil', () => {
    const codigo = codigoDoSelo('rg-0001', 'https://manguestack.pages.dev/');
    expect(codigo).toContain('href="https://manguestack.pages.dev/empresas/rg-0001"');
    expect(codigo).toContain('src="https://manguestack.pages.dev/selo.svg"');
    expect(codigoDoSelo('1', 'http://localhost:5173')).toContain('https://manguestack.pages.dev/empresas/1');
  });

  it('reconhece links que vieram do site oficial da própria empresa', () => {
    const [empresa] = lerEmpresas([
      {
        id: 1,
        nome: 'Alfa',
        area_principal: 'X',
        links: { linkedin: 'https://www.linkedin.com/company/alfa' },
        fontes: { links_automaticos: { fonte: 'Site oficial da empresa (verificação automática)', data: '2026-12-03' } },
      },
    ]) ?? [];
    expect(linksDaPropriaEmpresa(empresa!)).toBe(true);
  });
});
