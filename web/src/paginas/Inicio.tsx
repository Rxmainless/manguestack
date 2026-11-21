import { Link } from 'react-router';
import { NumeroAnimado } from '../componentes/NumeroAnimado';

/**
 * Início provisório da etapa 1: valida tokens, tipografia, tema e componentes.
 * A home completa (abertura do logo, manifesto e sequência das fotos) chega na etapa 3.
 */
export function Inicio() {
  return (
    <>
      <section className="conteudo heroi">
        <span className="selo">Feito no Recife, para o Recife</span>
        <h1 className="heroi__titulo">Todo o ecossistema de tecnologia do Recife, num só lugar.</h1>
        <p className="heroi__texto">
          As empresas de tecnologia da cidade e os dados abertos sobre elas, reunidos num hub para{' '}
          <strong>conhecer, aprender, descobrir e se conectar</strong>.
        </p>
        <div className="heroi__acoes">
          <Link to="/empresas" className="botao botao--primario">Explorar empresas</Link>
          <Link to="/sobre" className="botao botao--secundario">Conhecer a proposta</Link>
        </div>
      </section>

      <section className="faixa" aria-labelledby="numeros-titulo">
        <div className="conteudo">
          <h2 id="numeros-titulo" className="faixa__titulo">O ecossistema em números</h2>
          <dl className="numeros">
            <div className="numeros__item">
              <dt>empresas de TI ativas no Recife (CNAE 62 e 63)</dt>
              <dd><NumeroAnimado valor={3747} /></dd>
              <dd className="numeros__fonte">Fonte: Dados Abertos do Recife, nov/2026 · valor fixo até a etapa 2</dd>
            </div>
            <div className="numeros__item">
              <dt>empresas no diretório de embarcadas do Porto Digital</dt>
              <dd><NumeroAnimado valor={438} /></dd>
              <dd className="numeros__fonte">Fonte: diretório do Porto Digital, nov/2026 · valor fixo até a etapa 2</dd>
            </div>
          </dl>
        </div>
      </section>
    </>
  );
}
