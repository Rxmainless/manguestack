import { useEffect, useRef } from 'react';
import { Link } from 'react-router';
import { useFetchJSON } from '../../hooks/useFetchJSON';
import { useMenosMovimento } from '../../hooks/useMenosMovimento';
import { CURVA_ENTRADA, ScrollTrigger, gsap, useGSAP } from '../../lib/gsap';
import { URL_PANORAMA, mesAno, resumirPanorama, type ResumoPanorama } from '../../lib/panorama';
import { Esqueleto } from '../Esqueleto';
import { NumeroAnimado } from '../NumeroAnimado';

const MARCOS = [
  {
    ano: 'Anos 90',
    titulo: 'Uma antena parabólica fincada na lama',
    texto:
      'O manguebeat junta maracatu, rock e tecnologia e dá ao Recife a imagem do mangue conectado ao mundo. A ideia de misturar raiz e futuro vem daí.',
  },
  {
    ano: '2000',
    titulo: 'O Recife Antigo vira polo de tecnologia',
    texto:
      'O Porto Digital nasce no bairro histórico e passa a ocupar os casarões do Recife Antigo com empresas de software, inovação e economia criativa.',
  },
];

function Hoje({ carregando, resumo }: { carregando: boolean; resumo: ResumoPanorama | null }) {
  if (carregando) {
    return (
      <div className="marco__corpo" aria-busy="true">
        <Esqueleto altura="1.6rem" largura="80%" />
        <Esqueleto altura="1rem" />
        <Esqueleto altura="1rem" largura="60%" />
      </div>
    );
  }

  if (!resumo) {
    return (
      <div className="marco__corpo">
        <h3>Um ecossistema inteiro para organizar</h3>
        <p>
          A MangueStack reúne as empresas de tecnologia da cidade para quem quer fazer parte desse ecossistema.{' '}
          <Link to="/empresas">Explorar o diretório</Link>
        </p>
      </div>
    );
  }

  return (
    <div className="marco__corpo">
      <h3>
        <NumeroAnimado valor={resumo.empresasAtivas} /> empresas de tecnologia ativas
      </h3>
      <p>
        É o que mostram os dados abertos da Prefeitura do Recife ({mesAno(resumo.geradoEm)}). No diretório do Porto Digital, são{' '}
        {resumo.embarcadas.toLocaleString('pt-BR')} empresas embarcadas, de todas as áreas. A MangueStack organiza esse
        ecossistema para quem quer fazer parte dele. <Link to="/empresas">Explorar o diretório</Link>
      </p>
      {resumo.aviso && <p className="marco__aviso">{resumo.aviso}</p>}
    </div>
  );
}

export function Origem() {
  const raiz = useRef<HTMLElement>(null);
  const linha = useRef<HTMLDivElement>(null);
  const fio = useRef<SVGLineElement>(null);
  const menosMovimento = useMenosMovimento();
  const { dados, carregando } = useFetchJSON<unknown>(URL_PANORAMA);
  const resumo = dados === null ? null : resumirPanorama(dados);

  useGSAP(
    () => {
      if (menosMovimento || !fio.current) return;
      const traco = fio.current;
      traco.setAttribute('stroke-dashoffset', '100');
      ScrollTrigger.create({
        trigger: linha.current,
        start: 'top 70%',
        end: 'bottom 60%',
        scrub: true,
        onUpdate: ({ progress }) => traco.setAttribute('stroke-dashoffset', String(100 - progress * 100)),
      });
      gsap.utils.toArray<HTMLElement>('.marco').forEach((marco) => {
        gsap.fromTo(
          marco,
          { y: 40 },
          { y: 0, duration: 1.1, ease: CURVA_ENTRADA, scrollTrigger: { trigger: marco, start: 'top 82%' } },
        );
      });
    },
    { scope: raiz, dependencies: [menosMovimento], revertOnUpdate: true },
  );

  useEffect(() => {
    if (!carregando) ScrollTrigger.refresh();
  }, [carregando]);

  return (
    <section ref={raiz} id="origem" className="origem" aria-labelledby="origem-titulo">
      <div className="conteudo">
        <p className="sobretitulo">Do mangue ao código</p>
        <h2 id="origem-titulo" className="origem__titulo">O Recife sempre misturou o que é daqui com o que vem do mundo.</h2>
        <div ref={linha} className="linha-do-tempo">
          <svg className="linha-do-tempo__fio" aria-hidden="true" focusable="false" preserveAspectRatio="none" viewBox="0 0 4 100">
            <line x1="2" y1="0" x2="2" y2="100" stroke="var(--border-default)" strokeWidth="4" vectorEffect="non-scaling-stroke" />
            <line ref={fio} x1="2" y1="0" x2="2" y2="100" stroke="var(--accent-ochre)" strokeWidth="4" vectorEffect="non-scaling-stroke" pathLength="100" strokeDasharray="100" strokeDashoffset="0" />
          </svg>
          {MARCOS.map((marco) => (
            <article key={marco.ano} className="marco">
              <p className="marco__ano">{marco.ano}</p>
              <div className="marco__corpo">
                <h3>{marco.titulo}</h3>
                <p>{marco.texto}</p>
              </div>
            </article>
          ))}
          <article className="marco marco--hoje">
            <p className="marco__ano">Hoje</p>
            <Hoje carregando={carregando} resumo={resumo} />
          </article>
        </div>
      </div>
    </section>
  );
}
