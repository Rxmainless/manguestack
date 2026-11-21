import { useEffect, useState } from 'react';

interface EstadoBusca<T> {
  dados: T | null;
  erro: string | null;
  carregando: boolean;
}

interface Resultado<T> {
  url: string;
  dados: T | null;
  erro: string | null;
}

/**
 * Busca um JSON publicado junto com o site.
 * Trazido do dash-digital, com melhorias: aborta a requisição quando o componente sai
 * da tela ou a URL muda, e deriva "carregando" da URL em vez de reiniciar o estado
 * dentro do efeito (o que causava uma renderização extra).
 */
export function useFetchJSON<T>(url: string): EstadoBusca<T> {
  const [resultado, setResultado] = useState<Resultado<T> | null>(null);

  useEffect(() => {
    const controle = new AbortController();

    fetch(url, { signal: controle.signal })
      .then((resposta) => {
        if (!resposta.ok) throw new Error(`Não foi possível carregar os dados (${resposta.status}).`);
        return resposta.json() as Promise<T>;
      })
      .then((dados) => setResultado({ url, dados, erro: null }))
      .catch((erro: unknown) => {
        if (controle.signal.aborted) return;
        const mensagem = erro instanceof Error ? erro.message : 'Erro desconhecido ao carregar os dados.';
        setResultado({ url, dados: null, erro: mensagem });
      });

    return () => controle.abort();
  }, [url]);

  // Resultado de outra URL (anterior) não vale para a atual: ainda está carregando.
  if (!resultado || resultado.url !== url) return { dados: null, erro: null, carregando: true };
  return { dados: resultado.dados, erro: resultado.erro, carregando: false };
}
