import { useEffect, useRef, useState } from 'react';
import { useMenosMovimento } from '../hooks/useMenosMovimento';
import { valorNaContagem } from '../lib/animacao';

interface Props {
  valor: number;
  duracaoMs?: number;
  formato?: Intl.NumberFormatOptions;
}

/**
 * Número que conta de 0 até o valor quando aparece na tela.
 * Trazido do dash-digital, com duas correções: cancela a animação ao sair da tela
 * (antes atualizava estado de componente desmontado) e reage a mudanças do valor.
 */
export function NumeroAnimado({ valor, duracaoMs = 1800, formato }: Props) {
  const menosMovimento = useMenosMovimento();
  const [exibido, setExibido] = useState(0);
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || menosMovimento) return;

    let quadro = 0;
    const observador = new IntersectionObserver(
      ([entrada]) => {
        if (!entrada?.isIntersecting) return;
        observador.disconnect();
        const inicio = performance.now();
        const passo = (agora: number) => {
          const decorrido = agora - inicio;
          setExibido(valorNaContagem(valor, decorrido, duracaoMs));
          if (decorrido < duracaoMs) quadro = requestAnimationFrame(passo);
        };
        quadro = requestAnimationFrame(passo);
      },
      { threshold: 0.4 },
    );
    observador.observe(el);

    return () => {
      observador.disconnect();
      cancelAnimationFrame(quadro);
    };
  }, [valor, duracaoMs, menosMovimento]);

  const mostrado = menosMovimento ? valor : exibido;
  return (
    <span ref={ref} className="numero" aria-label={valor.toLocaleString('pt-BR', formato)}>
      <span aria-hidden="true">{mostrado.toLocaleString('pt-BR', formato)}</span>
    </span>
  );
}
