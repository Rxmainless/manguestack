import { Link, useParams } from 'react-router';

/** Estrutura da página de uma empresa. Os dados e as fontes de cada campo chegam na etapa 4. */
export function Empresa() {
  const { id } = useParams();
  return (
    <section className="conteudo pagina">
      <Link to="/empresas" className="voltar">← Todas as empresas</Link>
      <h1 className="pagina__titulo">Empresa {id}</h1>
      <p className="pagina__texto">
        Aqui vão aparecer nome, área, descrição e, quando houver curadoria, o site e o LinkedIn da empresa, com a fonte e a data de cada informação.
      </p>
    </section>
  );
}
