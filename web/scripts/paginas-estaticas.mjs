// Depois do build: uma página estática por empresa, com título, descrição e imagem próprios
// (Proposta 002, seção 8.2). O robô do LinkedIn, do WhatsApp e dos buscadores não roda
// JavaScript e só lê o HTML; quem visita continua recebendo o mesmo site.
import { access, mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const dist = resolve(aqui, '../dist');
const SITE = (process.env.SITE_URL || 'https://manguestack.pages.dev').replace(/\/$/, '');

export function escapar(texto) {
  return String(texto)
    .replaceAll('&', '&amp;')
    .replaceAll('"', '&quot;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;');
}

export function resumir(texto, limite = 160) {
  const limpo = String(texto ?? '').replace(/\s+/g, ' ').trim();
  if (limpo.length <= limite) return limpo;
  return `${limpo.slice(0, limite - 1).replace(/\s+\S*$/, '')}…`;
}

export function comMeta(html, { titulo, descricao, imagem, url }) {
  const t = escapar(titulo);
  const d = escapar(descricao);
  const extras = [
    `<meta property="og:image" content="${escapar(imagem)}" />`,
    '<meta property="og:image:width" content="1200" />',
    '<meta property="og:image:height" content="627" />',
    `<meta property="og:url" content="${escapar(url)}" />`,
    '<meta property="og:site_name" content="MangueStack" />',
    '<meta name="twitter:card" content="summary_large_image" />',
    `<link rel="canonical" href="${escapar(url)}" />`,
  ].join('\n    ');
  return html
    .replace(/<title>[^<]*<\/title>/, `<title>${t}</title>`)
    .replace(/<meta name="description" content="[^"]*" \/>/, `<meta name="description" content="${d}" />`)
    .replace(/<meta property="og:title" content="[^"]*" \/>/, `<meta property="og:title" content="${t}" />`)
    .replace(/<meta property="og:description" content="[^"]*" \/>/, `<meta property="og:description" content="${d}" />`)
    .replace('</head>', `    ${extras}\n  </head>`);
}

export function metaDaEmpresa(empresa, temImagem) {
  const sobre = empresa.descricao || empresa.atividade || empresa.area_principal || '';
  return {
    titulo: `${empresa.nome} no MangueStack`,
    descricao: resumir(sobre ? `${sobre} Conheça a empresa no hub de tecnologia do Recife.` : 'Conheça a empresa no hub de tecnologia do Recife.'),
    imagem: `${SITE}/data/og/${temImagem ? encodeURIComponent(String(empresa.id)) : 'padrao'}.png`,
    url: `${SITE}/empresas/${encodeURIComponent(String(empresa.id))}`,
  };
}

async function existe(caminho) {
  try {
    await access(caminho);
    return true;
  } catch {
    return false;
  }
}

async function principal() {
  const base = await readFile(resolve(dist, 'index.html'), 'utf8');
  const arquivo = resolve(dist, 'data/empresas.json');
  if (!(await existe(arquivo))) {
    console.warn('Sem data/empresas.json no build: páginas de compartilhamento não geradas.');
    return;
  }
  const empresas = JSON.parse(await readFile(arquivo, 'utf8'));
  await mkdir(resolve(dist, 'empresas'), { recursive: true });
  let geradas = 0;
  for (const empresa of empresas) {
    if (empresa?.id === undefined || !empresa.nome) continue;
    const id = String(empresa.id);
    if (!/^[\w-]+$/.test(id)) continue;
    const temImagem = await existe(resolve(dist, `data/og/${id}.png`));
    await writeFile(resolve(dist, `empresas/${id}.html`), comMeta(base, metaDaEmpresa(empresa, temImagem)), 'utf8');
    geradas += 1;
  }
  const temPadrao = await existe(resolve(dist, 'data/og/padrao.png'));
  // A lista também ganha um arquivo próprio, para /empresas nunca virar a pasta empresas/.
  await writeFile(
    resolve(dist, 'empresas.html'),
    comMeta(base, {
      titulo: 'Empresas de tecnologia do Recife · MangueStack',
      descricao: `${empresas.length.toLocaleString('pt-BR')} empresas de tecnologia do Recife, com o que fazem, links oficiais e a fonte de cada dado.`,
      imagem: `${SITE}/data/og/${temPadrao ? 'padrao' : 'novidades'}.png`,
      url: `${SITE}/empresas`,
    }),
    'utf8',
  );
  const imagemPadrao = `${SITE}/data/og/${temPadrao ? 'padrao' : 'novidades'}.png`;
  await writeFile(
    resolve(dist, 'novidades.html'),
    comMeta(base, {
      titulo: 'O que há de novo no MangueStack',
      descricao: 'O que mudou no site e nos dados do hub de tecnologia do Recife, semana a semana.',
      imagem: `${SITE}/data/og/novidades.png`,
      url: `${SITE}/novidades`,
    }),
    'utf8',
  );
  await writeFile(
    resolve(dist, 'index.html'),
    comMeta(base, {
      titulo: 'MangueStack',
      descricao: 'Todo o ecossistema de tecnologia do Recife, num só lugar: empresas, vagas e dados abertos.',
      imagem: imagemPadrao,
      url: `${SITE}/`,
    }),
    'utf8',
  );
  console.log(`Páginas de compartilhamento: ${geradas} empresas, novidades e início.`);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await principal();
}
