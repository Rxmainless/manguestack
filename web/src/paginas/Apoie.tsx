import { ApoioPix } from '../componentes/ApoioPix';
import { useTituloDaPagina } from '../hooks/useTituloDaPagina';

export function Apoie() {
  useTituloDaPagina('Apoie o projeto');

  return (
    <article className="conteudo pagina">
      <p className="sobretitulo">Apoio</p>
      <h1 id="apoie-titulo" className="pagina__titulo">Apoie o projeto</h1>
      <ApoioPix naPagina />
    </article>
  );
}
