/** Fontes citadas no site. A camada de dados (etapa 2) vai acrescentar a data de cada coleta. */
export interface Fonte {
  nome: string;
  url: string;
  licenca?: string;
}

export const FONTES: readonly Fonte[] = [
  { nome: 'Portal de Dados Abertos do Recife', url: 'https://dados.recife.pe.gov.br', licenca: 'ODbL' },
  { nome: 'Diretório de embarcadas do Porto Digital', url: 'https://embarcadas.portodigital.org' },
  { nome: 'Fotos: Wikimedia Commons (CC0 e CC BY)', url: 'https://commons.wikimedia.org' },
];
