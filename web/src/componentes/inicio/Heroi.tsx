import { Fragment, useRef } from 'react';
import { Link } from 'react-router';
import { useMenosMovimento } from '../../hooks/useMenosMovimento';
import { CURVA_ENTRADA, gsap, useGSAP } from '../../lib/gsap';

const LINHAS = ['Todo o ecossistema', 'tech do Recife,', 'num só lugar.'];

interface Props {
  liberado: boolean;
}

export function Heroi({ liberado }: Props) {
  const raiz = useRef<HTMLElement>(null);
  const menosMovimento = useMenosMovimento();

  useGSAP(
    () => {
      if (menosMovimento) return;
      if (!liberado) {
        gsap.set('.heroi__letra', { yPercent: 110 });
        gsap.set('.heroi__entra', { opacity: 0, y: 16 });
        return;
      }
      gsap.fromTo(
        '.heroi__letra',
        { yPercent: 110, rotate: 6 },
        { yPercent: 0, rotate: 0, duration: 0.9, ease: 'power4.out', stagger: 0.018, delay: 0.1 },
      );
      gsap.fromTo(
        '.heroi__entra',
        { opacity: 0, y: 16 },
        { opacity: 1, y: 0, duration: 0.8, ease: CURVA_ENTRADA, stagger: 0.12, delay: 0.4 },
      );
    },
    { scope: raiz, dependencies: [liberado, menosMovimento], revertOnUpdate: true },
  );

  return (
    <section ref={raiz} className="conteudo heroi" aria-labelledby="heroi-titulo">
      <span className="selo heroi__entra">Feito no Recife, para o Recife</span>
      <h1 id="heroi-titulo" className="heroi__titulo">
        <span className="visualmente-oculto">{LINHAS.join(' ')}</span>
        <span aria-hidden="true">
          {LINHAS.map((linha) => (
            <span key={linha} className="heroi__linha">
              {linha.split(' ').map((palavra, i) => (
                <Fragment key={i}>
                  {i > 0 && ' '}
                  <span className="heroi__palavra">
                    {palavra.split('').map((letra, j) => (
                      <span key={j} className="heroi__letra">{letra}</span>
                    ))}
                  </span>
                </Fragment>
              ))}
            </span>
          ))}
        </span>
      </h1>
      <p className="heroi__texto heroi__entra">
        As empresas de tecnologia da cidade e os dados abertos sobre elas, reunidos num hub para{' '}
        <strong>conhecer, aprender, descobrir e se conectar</strong>.
      </p>
      <div className="heroi__acoes heroi__entra">
        <Link to="/empresas" className="botao botao--primario">Explorar empresas</Link>
        <Link to="/sobre" className="botao botao--secundario">Conhecer a proposta</Link>
      </div>
    </section>
  );
}
