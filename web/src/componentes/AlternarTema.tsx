import { useTema } from '../tema/useTema';

/** Botão de tema (componente "Alternar tema" do Figma). Mostra a lua no claro e o sol no escuro. */
export function AlternarTema() {
  const { tema, alternarTema } = useTema();
  const escuro = tema === 'dark';
  const rotulo = escuro ? 'Mudar para o tema claro' : 'Mudar para o tema escuro';

  return (
    <button type="button" className="alternar-tema" onClick={alternarTema} aria-label={rotulo} title={rotulo}>
      {escuro ? (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
          <circle cx="12" cy="12" r="4.5" />
          <path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
        </svg>
      ) : (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />
        </svg>
      )}
    </button>
  );
}
