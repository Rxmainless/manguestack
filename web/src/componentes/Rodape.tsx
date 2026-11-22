import { Link, useLocation } from 'react-router';
import { FONTES } from '../lib/fontes';
import { linkDePedido } from '../lib/pedidos';
import { ApoioPix } from './ApoioPix';

export function Rodape() {
  const { pathname } = useLocation();

  return (
    <footer className="rodape">
      <div className="conteudo rodape__grade">
        <p className="rodape__marca">MangueStack · feito no Recife, com dados abertos</p>
        <p>Projeto independente: usa dados públicos e oficiais, mas não fala em nome do Porto Digital nem da Prefeitura do Recife.</p>
        <ul className="rodape__fontes" aria-label="Fontes de dados">
          {FONTES.map((f) => (
            <li key={f.url}>
              <a href={f.url} target="_blank" rel="noreferrer">{f.nome}</a>
              {f.licenca && <span> · {f.licenca}</span>}
            </li>
          ))}
        </ul>
        <p className="rodape__links">
          <Link to="/dados">Como usamos os dados</Link>
          <a href={linkDePedido()} target="_blank" rel="noopener noreferrer">
            Pedir correção ou remoção
            <span className="visualmente-oculto"> (abre em nova aba)</span>
          </a>
        </p>
        {pathname !== '/apoie' && <ApoioPix />}
      </div>
    </footer>
  );
}
