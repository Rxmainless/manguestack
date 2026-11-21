// Lê design/tokens.figma.json e escreve src/styles/tokens.css.
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gerarCss } from './tokens.mjs';

const aqui = dirname(fileURLToPath(import.meta.url));
const origem = resolve(aqui, '../../design/tokens.figma.json');
const destino = resolve(aqui, '../src/styles/tokens.css');

const tokens = JSON.parse(await readFile(origem, 'utf8'));
await mkdir(dirname(destino), { recursive: true });
await writeFile(destino, gerarCss(tokens), 'utf8');
console.log(`Tokens gerados: ${Object.keys(tokens.cores).length} cores e ${Object.keys(tokens.dimensoes).length} dimensões.`);
