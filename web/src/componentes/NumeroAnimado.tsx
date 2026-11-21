import { useEffect, useRef, useState } from 'react';
import { useMenosMovimento } from '../hooks/useMenosMovimento';
import { valorNaContagem } from '../lib/animacao';

interface Props {
  valor: number;
  duracaoMs?: number;
  formato?: Intl.NumberFormatOptions;
}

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

  const formatar = (n: number) => n.toLocaleString('pt-BR', formato);

  return (
    <span ref={ref} className="numero">
      <span aria-hidden="true">{formatar(menosMovimento ? valor : exibido)}</span>
      <span className="visualmente-oculto">{formatar(valor)}</span>
    </span>
  );
}
