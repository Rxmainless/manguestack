interface Props {
  tamanho?: number;
  comNome?: boolean;
}

/** Símbolo da MangueStack (a ponte sobre a maré), igual ao componente Logo do Figma. As cores vêm dos tokens. */
export function Logo({ tamanho = 34, comNome = true }: Props) {
  return (
    <span className="logo">
      <svg width={tamanho} height={tamanho} viewBox="0 0 64 64" aria-hidden="true" focusable="false">
        <rect width="64" height="64" rx="16" fill="var(--action-primary)" />
        <path d="M10 34H54" stroke="var(--bg-page)" strokeWidth="4" strokeLinecap="round" fill="none" />
        <path d="M14 34Q23 18 32 34Q41 18 50 34" stroke="var(--bg-page)" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
        <path d="M20 34V40M32 34V40M44 34V40" stroke="var(--bg-page)" strokeWidth="3" strokeLinecap="round" />
        <path d="M12 47C18 43 24 43 32 47C40 51 46 51 52 47" stroke="var(--brand-gold)" strokeWidth="3.5" strokeLinecap="round" fill="none" />
      </svg>
      {comNome && <span className="logo__nome">MangueStack</span>}
    </span>
  );
}
