import { Outlet } from 'react-router';
import { Cabecalho } from './Cabecalho';
import { Rodape } from './Rodape';

export function Layout() {
  return (
    <>
      <a href="#conteudo" className="pular-para-conteudo">Pular para o conteúdo</a>
      <Cabecalho />
      <main id="conteudo" tabIndex={-1}>
        <Outlet />
      </main>
      <Rodape />
    </>
  );
}
