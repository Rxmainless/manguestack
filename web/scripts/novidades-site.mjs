// Gera public/data/novidades-site.json com as novidades do site (Proposta 002, seção 7.1).
// Lê do git os commits "feat(web): …" e "feat(dados): …"; um commit com "[interno]" no título fica de fora.
// Entregas anteriores à convenção ficam em novidades-manuais.json. Sem git, gera só as manuais.
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const destino = resolve(aqui, '../public/data/novidades-site.json');
const manuais = resolve(aqui, '../novidades-manuais.json');

const TITULO = /^feat\((web|dados)\):\s*(.+)$/;

export function novidadesDosCommits(log) {
  const vistas = new Set();
  const lista = [];
  for (const linha of log.split('\n')) {
    const [data, ...resto] = linha.split('|');
    const assunto = resto.join('|').trim();
    const encontrado = TITULO.exec(assunto);
    if (!data || !encontrado || /\[interno\]/i.test(assunto)) continue;
    const texto = encontrado[2].trim().replace(/\.$/, '');
    const frase = texto.charAt(0).toUpperCase() + texto.slice(1);
    if (vistas.has(frase)) continue;
    vistas.add(frase);
    lista.push({ data, texto: frase });
  }
  return lista;
}

export function juntar(automaticas, manuais) {
  return [...automaticas, ...manuais].sort((a, b) => b.data.localeCompare(a.data));
}

async function principal() {
  let log = '';
  try {
    log = execFileSync('git', ['log', '--no-merges', '--date=short', '--format=%ad|%s'], {
      cwd: aqui,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    });
  } catch {
    console.warn('git indisponível: as novidades do site terão só as entradas manuais.');
  }
  const extras = JSON.parse(await readFile(manuais, 'utf8'));
  const novidades = juntar(novidadesDosCommits(log), extras);
  await mkdir(dirname(destino), { recursive: true });
  await writeFile(destino, `${JSON.stringify(novidades, null, 2)}\n`, 'utf8');
  console.log(`Novidades do site: ${novidades.length}.`);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await principal();
}
