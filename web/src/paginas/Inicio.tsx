import { useCallback, useEffect, useState } from 'react';
import { Abertura } from '../componentes/inicio/Abertura';
import { Atalhos } from '../componentes/inicio/Atalhos';
import { Caminhos } from '../componentes/inicio/Caminhos';
import { Heroi } from '../componentes/inicio/Heroi';
import { Manifesto } from '../componentes/inicio/Manifesto';
import { Origem } from '../componentes/inicio/Origem';
import { Ponte } from '../componentes/inicio/Ponte';
import { useMenosMovimento } from '../hooks/useMenosMovimento';
import { deveTocarAbertura, marcarAberturaVista } from '../lib/abertura';
import '../styles/inicio.css';

interface EstadoAbertura {
  ativa: boolean;
  rodada: number;
  heroiLiberado: boolean;
}

export function Inicio() {
  const menosMovimento = useMenosMovimento();
  const [abertura, setAbertura] = useState<EstadoAbertura>(() => {
    const tocar = deveTocarAbertura(menosMovimento);
    return { ativa: tocar, rodada: 0, heroiLiberado: !tocar };
  });

  const [ponteFixada, setPonteFixada] = useState(false);

  useEffect(() => {
    marcarAberturaVista();
  }, []);

  const liberarHeroi = useCallback(() => setAbertura((a) => ({ ...a, heroiLiberado: true })), []);
  const terminar = useCallback(() => setAbertura((a) => ({ ...a, ativa: false, heroiLiberado: true })), []);
  const rever = () => setAbertura((a) => ({ ativa: true, rodada: a.rodada + 1, heroiLiberado: false }));

  return (
    <div className={menosMovimento ? 'inicio inicio--estatico' : 'inicio'}>
      {abertura.ativa && !menosMovimento && (
        <Abertura key={abertura.rodada} aoLiberarHeroi={liberarHeroi} aoTerminar={terminar} />
      )}
      <Heroi liberado={abertura.heroiLiberado || menosMovimento} />
      <Manifesto />
      <Ponte aoFixar={setPonteFixada} />
      <Origem />
      <Caminhos />
      {!menosMovimento && (
        <div className="conteudo inicio__rever">
          <button type="button" onClick={rever}>Rever a abertura</button>
        </div>
      )}
      <Atalhos recolhida={abertura.ativa || ponteFixada} />
    </div>
  );
}
