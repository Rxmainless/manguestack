import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { RouterProvider } from 'react-router';
import { rotas } from './rotas';
import { ProvedorTema } from './tema/ProvedorTema';
import './styles/tokens.css';
import './styles/base.css';
import './styles/componentes.css';

const raiz = document.getElementById('root');
if (!raiz) throw new Error('Elemento #root não encontrado em index.html.');

createRoot(raiz).render(
  <StrictMode>
    <ProvedorTema>
      <RouterProvider router={rotas} />
    </ProvedorTema>
  </StrictMode>,
);
