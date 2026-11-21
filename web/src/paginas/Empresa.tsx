import { Link, useParams } from 'react-router';

export function Empresa() {
  const { id } = useParams();
  return (
    <section className="conteudo pagina">
      <Link to="/empresas" className="voltar">← Todas as empresas</Link>
      <h1 className="pagina__titulo">Empresa {id}</h1>
      <p className="pagina__texto">
        Perfil da empresa disponível em breve.
      </p>
    </section>
  );
}
