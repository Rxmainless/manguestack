/**
 * Acesso ao armazenamento do navegador que nunca derruba a página.
 * Em janela anônima, com cookies bloqueados ou em alguns navegadores embutidos,
 * o localStorage pode não existir ou lançar erro ao ser lido. Nesses casos,
 * a leitura devolve null e a gravação é ignorada.
 */
type ArmazenamentoSimples = Pick<Storage, 'getItem' | 'setItem'>;

export function obterArmazenamento(): ArmazenamentoSimples | null {
  try {
    return typeof window !== 'undefined' ? window.localStorage : null;
  } catch {
    return null;
  }
}

export function ler(chave: string, armazenamento = obterArmazenamento()): string | null {
  if (!armazenamento) return null;
  try {
    return armazenamento.getItem(chave);
  } catch {
    return null;
  }
}

export function gravar(chave: string, valor: string, armazenamento = obterArmazenamento()): boolean {
  if (!armazenamento) return false;
  try {
    armazenamento.setItem(chave, valor);
    return true;
  } catch {
    return false;
  }
}
