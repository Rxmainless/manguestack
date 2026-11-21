// Transforma o JSON exportado do Figma em CSS com tema claro e escuro.
// Funções puras, sem acesso a arquivos, para poderem ser testadas isoladamente.

const NOME_VALIDO = /^[a-z][a-z0-9-]*$/;
const HEX_VALIDO = /^#[0-9A-F]{6}$/i;

/** Valida a estrutura do JSON e lança um erro claro se algo estiver fora do formato. */
export function validarTokens(tokens) {
  if (!tokens || typeof tokens !== 'object') throw new Error('Tokens ausentes ou em formato inválido.');
  const { cores, dimensoes } = tokens;
  if (!cores || !dimensoes) throw new Error('O JSON precisa ter as chaves "cores" e "dimensoes".');

  for (const [nome, valor] of Object.entries(cores)) {
    if (!NOME_VALIDO.test(nome)) throw new Error(`Nome de cor inválido: "${nome}".`);
    for (const modo of ['claro', 'escuro']) {
      if (!HEX_VALIDO.test(valor?.[modo] ?? '')) throw new Error(`Cor "${nome}" sem valor hexadecimal válido no modo ${modo}.`);
    }
  }
  for (const [nome, valor] of Object.entries(dimensoes)) {
    if (!NOME_VALIDO.test(nome)) throw new Error(`Nome de dimensão inválido: "${nome}".`);
    if (!Number.isFinite(valor) || valor < 0) throw new Error(`Dimensão "${nome}" precisa ser um número não negativo.`);
  }
  return tokens;
}

function declaracoes(pares, recuo = '  ') {
  return pares.map(([nome, valor]) => `${recuo}--${nome}: ${valor};`).join('\n');
}

/** Gera o CSS: valores claros em :root, escuros na preferência do sistema e no tema escolhido. */
export function gerarCss(tokens) {
  validarTokens(tokens);
  const nomesOrdenados = Object.keys(tokens.cores).sort();
  const claros = nomesOrdenados.map((n) => [n, tokens.cores[n].claro.toUpperCase()]);
  const escuros = nomesOrdenados.map((n) => [n, tokens.cores[n].escuro.toUpperCase()]);
  const dims = Object.keys(tokens.dimensoes).sort().map((n) => [n, `${tokens.dimensoes[n]}px`]);

  return [
    '/* Gerado por scripts/gerar-tokens.mjs a partir de design/tokens.figma.json. Não edite à mão. */',
    ':root {',
    declaracoes(claros),
    declaracoes(dims),
    '  color-scheme: light;',
    '}',
    '@media (prefers-color-scheme: dark) {',
    '  :root:not([data-theme="light"]) {',
    declaracoes(escuros, '    '),
    '    color-scheme: dark;',
    '  }',
    '}',
    ':root[data-theme="dark"] {',
    declaracoes(escuros),
    '  color-scheme: dark;',
    '}',
    '',
  ].join('\n');
}
