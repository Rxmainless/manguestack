import { Link, NavLink } from 'react-router';
import { AlternarTema } from './AlternarTema';
import { Logo } from './Logo';

const LINKS = [
  { para: '/empresas', rotulo: 'Empresas' },
  { para: '/novidades', rotulo: 'Novidades' },
  { para: '/sobre', rotulo: 'Sobre' },
];

export function Cabecalho() {
  return (
    <header className="cabecalho">
      <div className="conteudo cabecalho__linha">
        <Link to="/" className="cabecalho__marca" aria-label="MangueStack, página inicial" data-marca-cabecalho>
          <Logo />
        </Link>
        <nav aria-label="Principal" className="cabecalho__nav">
          {LINKS.map((l) => (
            <NavLink key={l.para} to={l.para} className="cabecalho__link">
              {l.rotulo}
            </NavLink>
          ))}
          <AlternarTema />
        </nav>
      </div>
    </header>
  );
}
