import { describe, expect, it } from 'vitest';
import { REPOSITORIO_DE_PEDIDOS, linkDePedido } from './pedidos';

describe('linkDePedido', () => {
  it('abre o formulário de pedido sem campos preenchidos', () => {
    expect(linkDePedido()).toBe(`${REPOSITORIO_DE_PEDIDOS}/issues/new?template=pedido.yml`);
  });

  it('preenche empresa, título, tipo e perfil', () => {
    const url = new URL(
      linkDePedido({ tipo: 'Correção de dados', empresa: 'MV', perfil: 'https://manguestack.pages.dev/empresas/2112' }),
    );
    expect(url.pathname).toBe('/Rxmainless/manguestack-pedidos/issues/new');
    expect(url.searchParams.get('template')).toBe('pedido.yml');
    expect(url.searchParams.get('title')).toBe('[Pedido] MV');
    expect(url.searchParams.get('empresa')).toBe('MV');
    expect(url.searchParams.get('tipo')).toBe('Correção de dados');
    expect(url.searchParams.get('perfil')).toBe('https://manguestack.pages.dev/empresas/2112');
  });

  it('codifica nomes com acentos e símbolos', () => {
    const url = new URL(linkDePedido({ empresa: 'Saúde & Cia' }));
    expect(url.searchParams.get('empresa')).toBe('Saúde & Cia');
  });
});
