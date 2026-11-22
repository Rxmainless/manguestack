import { useRef } from 'react';
import { CURVA_ENTRADA, gsap, useGSAP } from '../../lib/gsap';

interface Props {
  aoLiberarHeroi: () => void;
  aoTerminar: () => void;
}

const NOME = 'MangueStack';

export function Abertura({ aoLiberarHeroi, aoTerminar }: Props) {
  const raiz = useRef<HTMLDivElement>(null);
  const conjunto = useRef<HTMLDivElement>(null);
  const simbolo = useRef<SVGSVGElement>(null);

  useGSAP(
    (_contexto, contextSafe) => {
      if (!raiz.current || !conjunto.current || !simbolo.current || !contextSafe) return;
      const fundo = raiz.current;
      const lockup = conjunto.current;
      const origem = simbolo.current;
      const marca = document.querySelector<HTMLElement>('[data-marca-cabecalho]');
      const alvo = marca?.querySelector('svg') ?? null;

      window.scrollTo(0, 0);
      if (marca) gsap.set(marca, { opacity: 0 });
      gsap.utils.toArray<SVGPathElement>('.abertura__traco', fundo).forEach((traco) => {
        const comprimento = traco.getTotalLength();
        gsap.set(traco, { strokeDasharray: comprimento, strokeDashoffset: comprimento });
      });

      const voar = contextSafe(() => {
        const voo = gsap.timeline({ onComplete: aoTerminar });
        if (alvo) {
          const de = origem.getBoundingClientRect();
          const para = alvo.getBoundingClientRect();
          voo.to(
            lockup,
            {
              x: para.left - de.left,
              y: para.top - de.top,
              scale: para.width / de.width,
              transformOrigin: '0 0',
              duration: 0.9,
              ease: 'expo.inOut',
            },
            0,
          );
        }
        voo.to(fundo, { backgroundColor: 'rgba(0, 0, 0, 0)', duration: 0.9, ease: 'expo.inOut' }, 0);
        voo.call(aoLiberarHeroi, [], 0.6);
        if (marca) voo.to(marca, { opacity: 1, duration: 0.2 }, 0.85);
        voo.to(fundo, { opacity: 0, duration: 0.2 }, 0.9);
      });

      gsap
        .timeline({ defaults: { ease: CURVA_ENTRADA } })
        .fromTo(
          '.abertura__quadrado',
          { scale: 0.4, opacity: 0, transformOrigin: '50% 50%', attr: { rx: 32 } },
          { scale: 1, opacity: 1, attr: { rx: 16 }, duration: 0.7 },
        )
        .to('.abertura__tabuleiro', { strokeDashoffset: 0, duration: 0.45, ease: 'power2.inOut' }, '-=0.25')
        .to('.abertura__arcos', { strokeDashoffset: 0, duration: 0.7, ease: 'power2.inOut' }, '-=0.1')
        .to('.abertura__pilares', { strokeDashoffset: 0, duration: 0.3 }, '-=0.35')
        .to('.abertura__mare', { strokeDashoffset: 0, duration: 0.6, ease: 'sine.inOut' }, '-=0.2')
        .fromTo('.abertura__letra', { yPercent: 110 }, { yPercent: 0, duration: 0.7, stagger: 0.025 }, '-=0.45')
        .add(voar, '+=0.35');
    },
    { scope: raiz },
  );

  return (
    <div ref={raiz} className="abertura" aria-hidden="true">
      <div ref={conjunto} className="abertura__conjunto">
        <svg ref={simbolo} viewBox="0 0 64 64" className="abertura__simbolo" focusable="false">
          <rect className="abertura__quadrado" width="64" height="64" rx="16" fill="var(--action-primary)" />
          <path className="abertura__traco abertura__tabuleiro" d="M10 34H54" stroke="var(--bg-page)" strokeWidth="4" strokeLinecap="round" fill="none" />
          <path className="abertura__traco abertura__arcos" d="M14 34Q23 18 32 34Q41 18 50 34" stroke="var(--bg-page)" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
          <path className="abertura__traco abertura__pilares" d="M20 34V40M32 34V40M44 34V40" stroke="var(--bg-page)" strokeWidth="3" strokeLinecap="round" fill="none" />
          <path className="abertura__traco abertura__mare" d="M12 47C18 43 24 43 32 47C40 51 46 51 52 47" stroke="var(--brand-gold)" strokeWidth="3.5" strokeLinecap="round" fill="none" />
        </svg>
        <span className="abertura__nome">
          {NOME.split('').map((letra, i) => (
            <span key={i} className="abertura__letra">{letra}</span>
          ))}
        </span>
      </div>
    </div>
  );
}
