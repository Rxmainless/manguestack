import { FONTES } from '../lib/fontes';

export function Rodape() {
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
      </div>
    </footer>
  );
}
