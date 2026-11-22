export const REPOSITORIO_DE_PEDIDOS = 'https://github.com/Rxmainless/manguestack-pedidos';

export type TipoDePedido = 'Correção de dados' | 'Remoção da empresa' | 'Inclusão de uma empresa';

interface Pedido {
  tipo?: TipoDePedido;
  empresa?: string;
  perfil?: string;
}

export const PRAZOS = [
  { pedido: 'Remoção de uma empresa', prazo: 'até 2 dias úteis' },
  { pedido: 'Correção de dados', prazo: 'até 7 dias, no próximo lote da curadoria' },
  { pedido: 'Inclusão de uma empresa', prazo: 'entra na fila da curadoria' },
] as const;

export function linkDePedido({ tipo, empresa, perfil }: Pedido = {}): string {
  const parametros = new URLSearchParams({ template: 'pedido.yml' });
  if (empresa) {
    parametros.set('title', `[Pedido] ${empresa}`);
    parametros.set('empresa', empresa);
  }
  if (tipo) parametros.set('tipo', tipo);
  if (perfil) parametros.set('perfil', perfil);
  return `${REPOSITORIO_DE_PEDIDOS}/issues/new?${parametros.toString()}`;
}
