import { useState } from 'react';
import { linkDePedido } from '../../lib/pedidos';
import { codigoDoSelo, type Empresa } from '../../lib/empresas';

export function SuaEmpresa({ empresa }: { empresa: Empresa }) {
  const [copiado, setCopiado] = useState(false);
  const codigo = codigoDoSelo(empresa.id, window.location.origin);

  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(codigo);
      setCopiado(true);
      window.setTimeout(() => setCopiado(false), 2500);
    } catch {
      setCopiado(false);
    }
  };

  return (
    <details className="empresa__sua">
      <summary>Esta é a sua empresa?</summary>
      <p>
        Confira os dados desta página e, se algo estiver errado ou faltando,{' '}
        <a
          href={linkDePedido({ tipo: 'Correção de dados', empresa: empresa.nome, perfil: window.location.href })}
          target="_blank"
          rel="noopener noreferrer"
        >
          peça uma correção
          <span className="visualmente-oculto"> (abre em nova aba)</span>
        </a>
        . Também é possível pedir para a empresa não ser citada nas novidades do MangueStack.
      </p>
      <p>Use o selo no site ou na página de carreiras da empresa, com link para este perfil:</p>
      <img src="/selo.svg" alt="Estamos no MangueStack" width={220} height={44} />
      <label className="empresa__selo-codigo">
        <span className="visualmente-oculto">Código do selo</span>
        <textarea readOnly rows={3} value={codigo} onFocus={(evento) => evento.currentTarget.select()} />
      </label>
      <button type="button" className="botao botao--secundario" onClick={copiar}>
        {copiado ? 'Código copiado' : 'Copiar o código do selo'}
      </button>
      <p className="empresa__selo-nota" aria-live="polite">
        O selo diz só que a empresa está no MangueStack: não é aval nem parceria.
      </p>
    </details>
  );
}
