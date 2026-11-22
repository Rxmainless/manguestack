export const URL_PANORAMA = '/data/panorama.json';

export interface ResumoPanorama {
  geradoEm: string;
  empresasAtivas: number;
  embarcadas: number;
  aviso: string | null;
}

const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

function objeto(valor: unknown): Record<string, unknown> | null {
  return typeof valor === 'object' && valor !== null && !Array.isArray(valor)
    ? (valor as Record<string, unknown>)
    : null;
}

function contagem(valor: unknown): number | null {
  return typeof valor === 'number' && Number.isInteger(valor) && valor >= 0 ? valor : null;
}

function dataIso(valor: unknown): string | null {
  return typeof valor === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(valor) ? valor : null;
}

export function resumirPanorama(dados: unknown): ResumoPanorama | null {
  const raiz = objeto(dados);
  if (!raiz) return null;

  const geradoEm = dataIso(raiz.gerado_em);
  const empresasAtivas = contagem(objeto(raiz.empresas_ti)?.ativas);
  const embarcadas = contagem(objeto(raiz.ecossistema)?.embarcadas_no_diretorio);
  if (geradoEm === null || empresasAtivas === null || embarcadas === null) return null;

  const aviso = objeto(raiz.coleta_prefeitura)?.aviso;
  return {
    geradoEm,
    empresasAtivas,
    embarcadas,
    aviso: typeof aviso === 'string' && aviso.trim() !== '' ? aviso : null,
  };
}

export function mesAno(iso: string): string {
  const [ano, mes] = iso.split('-');
  const indice = Number(mes) - 1;
  const nome = MESES[indice];
  return nome && ano ? `${nome}/${ano}` : iso;
}
