import { Link } from 'react-router';

interface Props {
  recolhida: boolean;
}

export function Atalhos({ recolhida }: Props) {
  return (
    <nav className={recolhida ? 'atalhos atalhos--recolhida' : 'atalhos'} aria-label="Atalhos" inert={recolhida}>
      <Link to="/empresas" className="atalhos__link atalhos__link--principal">Buscar empresas</Link>
      <Link to="/empresas?vagas=1" className="atalhos__link">Ver vagas</Link>
    </nav>
  );
}
