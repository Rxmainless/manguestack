import { copyFile, mkdir, access } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const origem = resolve(aqui, '../dados-exemplo/panorama.json');
const destino = resolve(aqui, '../public/data/panorama.json');

try {
  await access(destino);
  console.log('Dados locais já existem em public/data.');
} catch {
  await mkdir(dirname(destino), { recursive: true });
  await copyFile(origem, destino);
  console.log('Dados de exemplo copiados para public/data.');
}
