export const URL_EMPRESAS = '/data/empresas.json';
export const PERFIL_PORTO_DIGITAL = 'https://embarcadas.portodigital.org/embarcadas/';

export interface OrigemDoDado {
  fonte: string;
  data: string;
}

export interface Verificacao {
  situacao: string;
  municipio: string;
  uf: string;
  cadastroMunicipal: boolean;
  data: string;
}

export interface LinksDaEmpresa {
  site?: string;
  linkedin?: string;
  vagas?: string;
}

export type Origem = 'porto-digital' | 'curadoria' | 'registro';
export type FiltroDeOrigem = '' | 'porto-digital' | 'registro';

export interface Empresa {
  id: string;
  origem: Origem;
  atividade: string | null;
  bairro: string | null;
  abertura: number | null;
  nome: string;
  logo: string | null;
  descricao: string;
  areaPrincipal: string;
  areaSecundaria: string | null;
  tipo: string;
  tecnologias: string[];
  pendencias: string[];
  perfilOficial: string | null;
  fontes: Record<string, OrigemDoDado>;
  links: LinksDaEmpresa;
  verificacao: Verificacao | null;
}

export type Ordenacao = 'nome' | 'area' | 'tipo';
export type Direcao = 'asc' | 'desc';
export type Visao = 'tabela' | 'cartoes';

export type Completude = '' | 'completas' | 'parciais';

export interface Filtros {
  busca: string;
  area: string;
  tecnologia: string;
  comVagas: boolean;
  completude?: Completude;
  origem?: FiltroDeOrigem;
}

export interface ExplicacaoPendencia {
  rotulo: string;
  texto: string;
}

const PENDENCIAS: Record<string, ExplicacaoPendencia> = {
  sem_site: { rotulo: 'Sem site', texto: 'O diretório do Porto Digital não informa o site desta empresa.' },
  site_fora_do_ar: { rotulo: 'Site fora do ar', texto: 'O site informado pela empresa não respondeu na última coleta.' },
  sem_tecnologias: { rotulo: 'Sem tecnologias', texto: 'A empresa não informou ao diretório as tecnologias que usa.' },
  sem_link_direto: {
    rotulo: 'Sem link direto',
    texto: 'A empresa não publica LinkedIn nem página de vagas no site oficial. Use o site para conhecer a empresa.',
  },
  links_nao_revisados: {
    rotulo: 'Links não revisados',
    texto: 'O LinkedIn e a página de vagas desta empresa ainda não passaram pela curadoria.',
  },
  registro_sem_site: {
    rotulo: 'Sem site',
    texto:
      'O cadastro oficial não informa o site desta empresa. Se ela for sua, envie o site oficial e ela passa a aparecer com LinkedIn e vagas.',
  },
  cadastro_nao_verificado: {
    rotulo: 'Cadastro não verificado',
    texto: 'A empresa não publica o CNPJ, então ainda não foi possível conferir o cadastro na Receita Federal.',
  },
};

const SEM_PREJUIZO = new Set(['site_sem_https']);

export interface ContagemArea {
  area: string;
  total: number;
}

export interface ContagemTecnologia {
  tecnologia: string;
  total: number;
}

type Registro = Record<string, unknown>;

function registro(valor: unknown): Registro | null {
  return typeof valor === 'object' && valor !== null && !Array.isArray(valor) ? (valor as Registro) : null;
}

function texto(valor: unknown): string | null {
  return typeof valor === 'string' && valor.trim() !== '' ? valor.trim() : null;
}

const LOGO_LOCAL = /^\/data\/logos\/[\w-]+\.webp$/;

export function enderecoDoLogo(valor: unknown): string | null {
  const endereco = texto(valor);
  if (endereco && LOGO_LOCAL.test(endereco)) return endereco;
  return linkSeguro(valor);
}

export function linkSeguro(valor: unknown): string | null {
  const endereco = texto(valor);
  if (!endereco) return null;
  try {
    return new URL(endereco).protocol === 'https:' ? endereco : null;
  } catch {
    return null;
  }
}

function lerTecnologias(valor: unknown): string[] {
  if (!Array.isArray(valor)) return [];
  return valor.map(texto).filter((nome): nome is string => nome !== null);
}

function lerFontes(valor: unknown): Record<string, OrigemDoDado> {
  const bruto = registro(valor) ?? {};
  const fontes: Record<string, OrigemDoDado> = {};
  for (const [campo, origem] of Object.entries(bruto)) {
    const r = registro(origem);
    const fonte = texto(r?.fonte);
    const data = texto(r?.data);
    if (fonte && data) fontes[campo] = { fonte, data };
  }
  return fontes;
}

export function linkWeb(valor: unknown): string | null {
  const endereco = texto(valor);
  if (!endereco) return null;
  try {
    const { protocol } = new URL(endereco);
    return protocol === 'https:' || protocol === 'http:' ? endereco : null;
  } catch {
    return null;
  }
}

function lerLinks(valor: unknown): LinksDaEmpresa {
  const bruto = registro(valor) ?? {};
  const links: LinksDaEmpresa = {};
  const site = linkWeb(bruto.site);
  if (site) links.site = site;
  for (const chave of ['linkedin', 'vagas'] as const) {
    const endereco = linkSeguro(bruto[chave]);
    if (endereco) links[chave] = endereco;
  }
  return links;
}

function lerPendencias(valor: unknown): string[] {
  if (!Array.isArray(valor)) return [];
  return valor.filter((codigo): codigo is string => typeof codigo === 'string' && codigo.trim() !== '');
}

function lerVerificacao(valor: unknown): Verificacao | null {
  const r = registro(valor);
  const situacao = texto(r?.situacao);
  const municipio = texto(r?.municipio);
  const uf = texto(r?.uf);
  const data = texto(r?.data);
  if (!r || !situacao || !municipio || !uf || !data) return null;
  return { situacao, municipio, uf, data, cadastroMunicipal: r.cadastro_municipal === true };
}

function lerEmpresa(valor: unknown): Empresa | null {
  const r = registro(valor);
  if (!r) return null;
  const id = typeof r.id === 'number' && Number.isInteger(r.id) ? String(r.id) : texto(r.id);
  const nome = texto(r.nome);
  const areaPrincipal = texto(r.area_principal);
  if (!id || !nome || !areaPrincipal) return null;
  const origem: Origem = r.origem === 'registro' || r.origem === 'curadoria' ? r.origem : 'porto-digital';
  return {
    id,
    origem,
    atividade: texto(r.atividade),
    bairro: texto(r.bairro),
    abertura: typeof r.abertura === 'number' && Number.isInteger(r.abertura) ? r.abertura : null,
    nome,
    logo: enderecoDoLogo(r.logo),
    descricao: texto(r.descricao) ?? '',
    areaPrincipal,
    areaSecundaria: texto(r.area_secundaria),
    tipo: texto(r.tipo) ?? 'Empresa',
    tecnologias: lerTecnologias(r.tecnologias),
    pendencias: lerPendencias(r.pendencias),
    perfilOficial: r.origem === 'porto-digital' && /^\d+$/.test(id) ? `${PERFIL_PORTO_DIGITAL}${id}` : null,
    fontes: lerFontes(r.fontes),
    links: lerLinks(r.links),
    verificacao: lerVerificacao(r.verificacao),
  };
}

export function lerEmpresas(dados: unknown): Empresa[] | null {
  if (!Array.isArray(dados)) return null;
  return dados.map(lerEmpresa).filter((empresa): empresa is Empresa => empresa !== null);
}

export function normalizar(valor: string): string {
  return valor.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim();
}

export function filtrarEmpresas(empresas: readonly Empresa[], filtros: Filtros): Empresa[] {
  const termos = normalizar(filtros.busca).split(/\s+/).filter(Boolean);
  return empresas.filter((empresa) => {
    if (filtros.area && empresa.areaPrincipal !== filtros.area && empresa.areaSecundaria !== filtros.area) return false;
    if (filtros.tecnologia && !empresa.tecnologias.includes(filtros.tecnologia)) return false;
    if (filtros.comVagas && !empresa.links.vagas) return false;
    if (filtros.completude === 'completas' && temDadosParciais(empresa)) return false;
    if (filtros.completude === 'parciais' && !temDadosParciais(empresa)) return false;
    if (filtros.origem === 'registro' && empresa.origem !== 'registro') return false;
    if (filtros.origem === 'porto-digital' && empresa.origem === 'registro') return false;
    if (termos.length === 0) return true;
    const alvo = normalizar(
      `${empresa.nome} ${empresa.descricao} ${empresa.areaPrincipal} ${empresa.areaSecundaria ?? ''} ${empresa.tecnologias.join(' ')} ${empresa.atividade ?? ''} ${empresa.bairro ?? ''}`,
    );
    return termos.every((termo) => alvo.includes(termo));
  });
}

const comparador = new Intl.Collator('pt-BR', { sensitivity: 'base', numeric: true });

const CAMPO_DA_ORDENACAO: Record<Ordenacao, (empresa: Empresa) => string> = {
  nome: (empresa) => empresa.nome,
  area: (empresa) => empresa.areaPrincipal,
  tipo: (empresa) => empresa.tipo,
};

export function ordenarEmpresas(empresas: readonly Empresa[], ordenacao: Ordenacao = 'nome', direcao: Direcao = 'asc'): Empresa[] {
  const campo = CAMPO_DA_ORDENACAO[ordenacao];
  const sinal = direcao === 'asc' ? 1 : -1;
  return [...empresas].sort((a, b) => sinal * comparador.compare(campo(a), campo(b)) || comparador.compare(a.nome, b.nome));
}

export function ordenarPorNome(empresas: readonly Empresa[]): Empresa[] {
  return ordenarEmpresas(empresas, 'nome', 'asc');
}

export function contarAreas(empresas: readonly Empresa[]): ContagemArea[] {
  const contagem = new Map<string, number>();
  for (const empresa of empresas) contagem.set(empresa.areaPrincipal, (contagem.get(empresa.areaPrincipal) ?? 0) + 1);
  return [...contagem.entries()]
    .map(([area, total]) => ({ area, total }))
    .sort((a, b) => b.total - a.total || a.area.localeCompare(b.area, 'pt-BR'));
}

export function ordenacaoDaUrl(parametros: URLSearchParams): { ordenacao: Ordenacao; direcao: Direcao; visao: Visao } {
  const ordem = parametros.get('ordem');
  const ordenacao: Ordenacao = ordem === 'area' || ordem === 'tipo' ? ordem : 'nome';
  const direcao: Direcao = parametros.get('direcao') === 'desc' ? 'desc' : 'asc';
  const visao: Visao = parametros.get('visao') === 'tabela' ? 'tabela' : 'cartoes';
  return { ordenacao, direcao, visao };
}

export function contarTecnologias(empresas: readonly Empresa[]): ContagemTecnologia[] {
  const contagem = new Map<string, number>();
  for (const empresa of empresas) {
    for (const tecnologia of empresa.tecnologias) contagem.set(tecnologia, (contagem.get(tecnologia) ?? 0) + 1);
  }
  return [...contagem.entries()]
    .map(([tecnologia, total]) => ({ tecnologia, total }))
    .sort((a, b) => b.total - a.total || a.tecnologia.localeCompare(b.tecnologia, 'pt-BR'));
}

export function filtrosDaUrl(parametros: URLSearchParams): Filtros {
  return {
    busca: parametros.get('busca') ?? '',
    area: parametros.get('area') ?? '',
    tecnologia: parametros.get('tecnologia') ?? '',
    comVagas: parametros.get('vagas') === '1',
    completude: lerCompletude(parametros.get('completude')),
    origem: lerOrigem(parametros.get('origem')),
  };
}

function lerOrigem(valor: string | null): FiltroDeOrigem {
  return valor === 'porto-digital' || valor === 'registro' ? valor : '';
}

export function contarRegistradas(empresas: readonly Empresa[]): number {
  return empresas.filter((empresa) => empresa.origem === 'registro').length;
}

function lerCompletude(valor: string | null): Completude {
  return valor === 'completas' || valor === 'parciais' ? valor : '';
}

export function urlDosFiltros(filtros: Filtros): URLSearchParams {
  const parametros = new URLSearchParams();
  if (filtros.busca.trim()) parametros.set('busca', filtros.busca);
  if (filtros.area) parametros.set('area', filtros.area);
  if (filtros.tecnologia) parametros.set('tecnologia', filtros.tecnologia);
  if (filtros.comVagas) parametros.set('vagas', '1');
  if (filtros.completude) parametros.set('completude', filtros.completude);
  if (filtros.origem) parametros.set('origem', filtros.origem);
  return parametros;
}

export function verificadaAtiva(empresa: Empresa): boolean {
  return empresa.verificacao?.situacao === 'ATIVA';
}

export function dataBrasileira(iso: string): string {
  const [ano, mes, dia] = iso.split('-');
  return ano && mes && dia ? `${dia}/${mes}/${ano}` : iso;
}

export function iniciais(nome: string): string {
  const palavras = nome.split(/\s+/).filter((p) => /[\p{L}\p{N}]/u.test(p));
  return palavras
    .slice(0, 2)
    .map((p) => p.match(/[\p{L}\p{N}]/u)?.[0] ?? '')
    .join('')
    .toUpperCase();
}

export function pendenciasExplicadas(empresa: Empresa): ExplicacaoPendencia[] {
  return empresa.pendencias
    .filter((codigo) => !SEM_PREJUIZO.has(codigo))
    .map((codigo) => PENDENCIAS[codigo])
    .filter((explicacao): explicacao is ExplicacaoPendencia => explicacao !== undefined);
}

export function temDadosParciais(empresa: Empresa): boolean {
  return pendenciasExplicadas(empresa).length > 0;
}

export function siteSemConexaoSegura(empresa: Empresa): boolean {
  return empresa.pendencias.includes('site_sem_https');
}

export const SITE_PUBLICO = 'https://manguestack.pages.dev';

/** HTML do selo "Estamos no MangueStack", com link para o perfil da empresa. */
export function codigoDoSelo(id: string, origem: string = SITE_PUBLICO): string {
  const base = /^https:\/\//.test(origem) ? origem.replace(/\/$/, '') : SITE_PUBLICO;
  const perfil = `${base}/empresas/${encodeURIComponent(id)}`;
  return `<a href="${perfil}" target="_blank" rel="noopener"><img src="${base}/selo.svg" alt="Estamos no MangueStack" width="220" height="44"></a>`;
}

/** Os links vieram do site oficial da própria empresa (curadoria automática). */
export function linksDaPropriaEmpresa(empresa: Empresa): boolean {
  return 'links_automaticos' in empresa.fontes;
}

