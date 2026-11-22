import { useRef } from 'react';
import { useMenosMovimento } from '../../hooks/useMenosMovimento';
import { ScrollTrigger, gsap, useGSAP } from '../../lib/gsap';

const TEXTO =
  'Conhecer o que existe. Aprender como o setor cresce. Descobrir quem está contratando. Conectar-se com quem faz a tecnologia do Recife acontecer.';
const VERBOS = new Set(['Conhecer', 'Aprender', 'Descobrir', 'Conectar-se']);

export function Manifesto() {
  const raiz = useRef<HTMLElement>(null);
  const menosMovimento = useMenosMovimento();

  useGSAP(
    () => {
      if (menosMovimento) return;
      const palavras = gsap.utils.toArray<HTMLElement>('.manifesto__palavra');
      ScrollTrigger.create({
        trigger: raiz.current,
        start: 'top 70%',
        end: 'bottom 45%',
        scrub: true,
        onUpdate: ({ progress }) => {
          const acesas = Math.round(progress * palavras.length);
          palavras.forEach((palavra, i) => palavra.classList.toggle('acesa', i < acesas));
        },
      });
    },
    { scope: raiz, dependencies: [menosMovimento], revertOnUpdate: true },
  );

  return (
    <section ref={raiz} id="proposta" className="manifesto" aria-labelledby="manifesto-rotulo">
      <div className="conteudo">
        <p id="manifesto-rotulo" className="sobretitulo">A proposta</p>
        <p className="manifesto__texto">
          <span className="visualmente-oculto">{TEXTO}</span>
          <span aria-hidden="true">
            {TEXTO.split(' ').map((palavra, i) => (
              <span key={i} className={VERBOS.has(palavra) ? 'manifesto__palavra manifesto__palavra--verbo' : 'manifesto__palavra'}>
                {palavra}{' '}
              </span>
            ))}
          </span>
        </p>
      </div>
    </section>
  );
}
