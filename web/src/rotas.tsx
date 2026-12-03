import { createBrowserRouter } from 'react-router';
import { Layout } from './componentes/Layout';
import { Apoie } from './paginas/Apoie';
import { Dados } from './paginas/Dados';
import { Empresa } from './paginas/Empresa';
import { Empresas } from './paginas/Empresas';
import { Inicio } from './paginas/Inicio';
import { NaoEncontrada } from './paginas/NaoEncontrada';
import { Novidades } from './paginas/Novidades';
import { Sobre } from './paginas/Sobre';

export const rotas = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: '/', element: <Inicio /> },
      { path: '/empresas', element: <Empresas /> },
      { path: '/empresas/:id', element: <Empresa /> },
      { path: '/novidades', element: <Novidades /> },
      { path: '/sobre', element: <Sobre /> },
      { path: '/dados', element: <Dados /> },
      { path: '/apoie', element: <Apoie /> },
      { path: '*', element: <NaoEncontrada /> },
    ],
  },
]);
