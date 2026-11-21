import { Esqueleto } from '../componentes/Esqueleto';

/** Estrutura do diretório. A busca e os dados reais chegam nas etapas 2 e 4. */
export function Empresas() {
  return (
    <section className="conteudo pagina">
      <p className="sobretitulo">Conhecer</p>
      <h1 className="pagina__titulo">Empresas</h1>
      <p className="pagina__texto">
        O diretório das empresas do ecossistema, com busca por nome, área e bairro, entra em funcionamento quando a camada de dados estiver pronta.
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
