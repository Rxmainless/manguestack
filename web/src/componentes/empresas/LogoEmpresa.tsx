import { useState } from 'react';
import { iniciais } from '../../lib/empresas';

interface Props {
  nome: string;
  logo: string | null;
  tamanho?: 'pequeno' | 'medio' | 'grande';
}

export function LogoEmpresa({ nome, logo, tamanho = 'medio' }: Props) {
  const [falhou, setFalhou] = useState(false);
  const classe = `logo-empresa logo-empresa--${tamanho}`;

  if (!logo || falhou) {
    return (
      <span className={`${classe} logo-empresa--iniciais`} aria-hidden="true">
        {iniciais(nome)}
      </span>
    );
  }

  return (
    <img
      className={classe}
      src={logo}
      alt=""
      loading={tamanho === 'grande' ? 'eager' : 'lazy'}
      decoding="async"
      referrerPolicy="no-referrer"
      onError={() => setFalhou(true)}
    />
  );
}
