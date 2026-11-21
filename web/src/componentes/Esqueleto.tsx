interface Props {
  altura?: string;
  largura?: string;
}

/** Bloco de carregamento. Trazido do dash-digital; o brilho respeita "reduzir movimento" no CSS. */
export function Esqueleto({ altura = '1rem', largura = '100%' }: Props) {
  return <span className="esqueleto" style={{ height: altura, width: largura }} aria-hidden="true" />;
}
