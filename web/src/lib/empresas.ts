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

export interface Empresa {
  id: string;
  nome: string;
  logo: string | null;
  descricao: string;
  areaPrincipal: string;
  areaSecundaria: string | null;
  tipo: string;
  tecnologias: string[];
  perfilOficial: string | null;
  fontes: Record<string, OrigemDoDado>;
  links: LinksDaEmpresa;
  verificacao: Verificacao | null;
}

export type Ordenacao = 'nome' | 'area' | 'tipo';
export type Direcao = 'asc' | 'desc';
export type Visao = 'tabela' | 'cartoes';

export interface Filtros {
  busca: string;
  area: string;
  tecnologia: string;
  comVagas: boolean;
}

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

function lerLinks(valor: unknown): LinksDaEmpresa {
  const bruto = registro(valor) ?? {};
  const links: LinksDaEmpresa = {};
  for (const chave of ['site', 'linkedin', 'vagas'] as const) {
    const endereco = linkSeguro(bruto[chave]);
    if (endereco) links[chave] = endereco;
  }
  return links;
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
  return {
    id,
    nome,
    logo: linkSeguro(r.logo),
    descricao: texto(r.descricao) ?? '',
    areaPrincipal,
    areaSecundaria: texto(r.area_secundaria),
    tipo: texto(r.tipo) ?? 'Empresa',
    tecnologias: lerTecnologias(r.tecnologias),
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
    if (termos.length === 0) return true;
    const alvo = normalizar(
      `${empresa.nome} ${empresa.descricao} ${empresa.areaPrincipal} ${empresa.areaSecundaria ?? ''} ${empresa.tecnologias.join(' ')}`,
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
  };
}

export function urlDosFiltros(filtros: Filtros): URLSearchParams {
  const parametros = new URLSearchParams();
  if (filtros.busca.trim()) parametros.set('busca', filtros.busca);
  if (filtros.area) parametros.set('area', filtros.area);
  if (filtros.tecnologia) parametros.set('tecnologia', filtros.tecnologia);
  if (filtros.comVagas) parametros.set('vagas', '1');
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
