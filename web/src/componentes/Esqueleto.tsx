interface Props {
  altura?: string;
  largura?: string;
}

export function Esqueleto({ altura = '1rem', largura = '100%' }: Props) {
  return <span className="esqueleto" style={{ height: altura, width: largura }} aria-hidden="true" />;
}
