import { Esqueleto } from '../componentes/Esqueleto';

export function Empresas() {
  return (
    <section className="conteudo pagina">
      <p className="sobretitulo">Conhecer</p>
      <h1 className="pagina__titulo">Empresas</h1>
      <p className="pagina__texto">
        Diretório das empresas do ecossistema, com busca por nome, área e bairro. Disponível em breve.
      </p>
      <ul className="lista-esqueleto" aria-label="Carregando empresas">
        {Array.from({ length: 6 }, (_, i) => (
          <li key={i} className="cartao">
            <Esqueleto altura="48px" largura="48px" />
            <Esqueleto altura="1.3rem" largura="70%" />
            <Esqueleto altura="1rem" largura="90%" />
          </li>
        ))}
      </ul>
    </section>
  );
}
