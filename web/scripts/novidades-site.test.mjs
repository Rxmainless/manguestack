import { describe, expect, it } from 'vitest';
import { juntar, novidadesDosCommits } from './novidades-site.mjs';

describe('novidades do site', () => {
  it('pega só feat(web) e feat(dados), sem [interno] e sem repetir', () => {
    const log = [
      '2026-12-10|feat(web): aba O que há de novo.',
      '2026-12-09|feat(curadoria): ajuste interno do bot',
      '2026-12-08|fix(web): corrige contraste',
      '2026-12-07|feat(dados): empresas registradas no diretório',
      '2026-12-06|feat(web): [interno] refatora o cabeçalho',
      '2026-12-05|feat(web): aba O que há de novo',
    ].join('\n');
    expect(novidadesDosCommits(log)).toEqual([
      { data: '2026-12-10', texto: 'Aba O que há de novo' },
      { data: '2026-12-07', texto: 'Empresas registradas no diretório' },
    ]);
  });

  it('junta com as entradas manuais, da mais recente para a mais antiga', () => {
    const lista = juntar([{ data: '2026-12-01', texto: 'A' }], [{ data: '2026-12-05', texto: 'B' }]);
    expect(lista.map((n) => n.texto)).toEqual(['B', 'A']);
  });
});
