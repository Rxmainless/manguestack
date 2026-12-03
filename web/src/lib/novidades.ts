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

export type FiltroDeNovidade = '' | 'site' | 'dados';

export interface DiaDeNovidades {
  data: string;
  itens: Novidade[];
}

export interface MesDeNovidades {
  mes: string;
  dias: DiaDeNovidades[];
}

export function filtroDaUrl(valor: string | null): FiltroDeNovidade {
  return valor === 'site' || valor === 'dados' ? valor : '';
}

/** Agrupa a linha do tempo por mês e, dentro do mês, por dia, mantendo a ordem recebida. */
export function agruparPorMes(linha: readonly Novidade[], filtro: FiltroDeNovidade = ''): MesDeNovidades[] {
  const meses: MesDeNovidades[] = [];
  for (const novidade of linha) {
    if (filtro && novidade.tipo !== filtro) continue;
    const mes = novidade.data.slice(0, 7);
    let grupo = meses.at(-1);
    if (!grupo || grupo.mes !== mes) {
      grupo = { mes, dias: [] };
      meses.push(grupo);
    }
    let dia = grupo.dias.at(-1);
    if (!dia || dia.data !== novidade.data) {
      dia = { data: novidade.data, itens: [] };
      grupo.dias.push(dia);
    }
    dia.itens.push(novidade);
  }
  return meses;
}

const NOME_DO_MES = new Intl.DateTimeFormat('pt-BR', { month: 'long', year: 'numeric', timeZone: 'UTC' });
const DIA_E_MES = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: 'short', timeZone: 'UTC' });
const DIA_DA_SEMANA = new Intl.DateTimeFormat('pt-BR', { weekday: 'long', timeZone: 'UTC' });

function emUtc(iso: string): Date {
  return new Date(`${iso.length === 7 ? `${iso}-01` : iso}T12:00:00Z`);
}

export function nomeDoMes(mes: string): string {
  const texto = NOME_DO_MES.format(emUtc(mes));
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

export function diaCurto(data: string): string {
  return DIA_E_MES.format(emUtc(data)).replace('.', '').replace(' de ', ' ');
}

export function diaDaSemana(data: string): string {
  return DIA_DA_SEMANA.format(emUtc(data));
}
