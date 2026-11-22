import { access, copyFile, mkdir, readdir } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const origem = resolve(aqui, '../dados-exemplo');
const destino = resolve(aqui, '../public/data');

async function existe(caminho) {
  try {
    await access(caminho);
    return true;
  } catch {
    return false;
  }
}

await mkdir(destino, { recursive: true });
const copiados = [];
for (const nome of await readdir(origem)) {
  const alvo = resolve(destino, nome);
  if (await existe(alvo)) continue;
  await copyFile(resolve(origem, nome), alvo);
  copiados.push(nome);
}
console.log(copiados.length ? `Dados de exemplo copiados: ${copiados.join(', ')}.` : 'Dados locais já existem em public/data.');
