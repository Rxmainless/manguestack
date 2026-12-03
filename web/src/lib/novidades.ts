export const URL_NOVIDADES_DADOS = '/data/novidades.json';
export const URL_NOVIDADES_SITE = '/data/novidades-site.json';

export interface Citacao {
  id: string;
  nome: string;
}

export interface SemanaDeDados {
  tipo: 'dados';
  data: string;
  chegaram: Citacao[];
  registradas: number;
  verificadas: Citacao[];
  vagas: Citacao[];
  linkedin: Citacao[];
  sairamEmpresas: number;
  sairamLinks: number;
}

export interface NovidadeDoSite {
  tipo: 'site';
  data: string;
  texto: string;
}

export type Novidade = SemanaDeDados | NovidadeDoSite;

type Registro = Record<string, unknown>;

const DATA = /^\d{4}-\d{2}-\d{2}$/;

function registro(valor: unknown): Registro | null {
  return typeof valor === 'object' && valor !== null && !Array.isArray(valor) ? (valor as Registro) : null;
}

function inteiro(valor: unknown): number {
  return typeof valor === 'number' && Number.isInteger(valor) && valor > 0 ? valor : 0;
}

function citacoes(valor: unknown): Citacao[] {
  if (!Array.isArray(valor)) return [];
  return valor.flatMap((item) => {
    const r = registro(item);
    const id = typeof r?.id === 'number' ? String(r.id) : typeof r?.id === 'string' ? r.id : '';
    const nome = typeof r?.nome === 'string' ? r.nome.trim() : '';
    return id && nome ? [{ id, nome }] : [];
  });
}

export function lerSemanas(dados: unknown): SemanaDeDados[] {
  if (!Array.isArray(dados)) return [];
  return dados.flatMap((item) => {
    const r = registro(item);
    if (!r || typeof r.data !== 'string' || !DATA.test(r.data)) return [];
    return [
      {
        tipo: 'dados' as const,
        data: r.data,
        chegaram: citacoes(r.chegaram),
        registradas: inteiro(r.registradas),
        verificadas: citacoes(r.verificadas),
        vagas: citacoes(r.vagas),
        linkedin: citacoes(r.linkedin),
        sairamEmpresas: inteiro(r.sairam_empresas),
        sairamLinks: inteiro(r.sairam_links),
      },
    ];
  });
}

export function lerNovidadesDoSite(dados: unknown): NovidadeDoSite[] {
  if (!Array.isArray(dados)) return [];
  return dados.flatMap((item) => {
    const r = registro(item);
    if (!r || typeof r.data !== 'string' || !DATA.test(r.data) || typeof r.texto !== 'string' || !r.texto.trim()) return [];
    return [{ tipo: 'site' as const, data: r.data, texto: r.texto.trim() }];
  });
}

/** Linha do tempo única, da mais recente para a mais antiga; no mesmo dia, o site vem antes dos dados. */
export function linhaDoTempo(site: readonly NovidadeDoSite[], dados: readonly SemanaDeDados[]): Novidade[] {
  return [...site, ...dados].sort((a, b) => b.data.localeCompare(a.data) || (a.tipo === b.tipo ? 0 : a.tipo === 'site' ? -1 : 1));
}

export function plural(total: number, singular: string, varias: string): string {
  return `${total.toLocaleString('pt-BR')} ${total === 1 ? singular : varias}`;
}
