import { useEffect, useState } from 'react';
import { Link } from 'react-router';

interface Props {
  recolhida: boolean;
}

function useVisivel(seletor: string, inicial: boolean): boolean {
  const [visivel, setVisivel] = useState(inicial);

  useEffect(() => {
    const alvo = document.querySelector(seletor);
    if (!alvo) return;
    const observador = new IntersectionObserver(([entrada]) => setVisivel(entrada?.isIntersecting ?? false));
    observador.observe(alvo);
    return () => observador.disconnect();
  }, [seletor]);

  return visivel;
}

export function Atalhos({ recolhida }: Props) {
  const botoesDaHomeVisiveis = useVisivel('.heroi__acoes', true);
  const rodapeVisivel = useVisivel('.rodape', false);
  const escondida = recolhida || botoesDaHomeVisiveis || rodapeVisivel;

  return (
    <nav className={escondida ? 'atalhos atalhos--recolhida' : 'atalhos'} aria-label="Atalhos" inert={escondida}>
      <Link to="/empresas" className="atalhos__link atalhos__link--principal">Buscar empresas</Link>
      <Link to="/empresas?vagas=1" className="atalhos__link">Ver vagas</Link>
    </nav>
  );
}
