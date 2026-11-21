import { Link } from 'react-router';

export function NaoEncontrada() {
  return (
    <section className="conteudo pagina">
      <p className="sobretitulo">Erro 404</p>
      <h1 className="pagina__titulo">Essa ponte ainda não foi construída.</h1>
      <p className="pagina__texto">A página que você procurou não existe ou mudou de endereço.</p>
      <Link to="/" className="botao botao--primario">Voltar ao início</Link>
    </section>
  );
}
