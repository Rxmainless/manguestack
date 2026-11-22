import { useRef } from 'react';
import marcoZero from '../../assets/img/marco-zero.webp';
import ponteNoite from '../../assets/img/ponte-noite.webp';
import recifeAntigo from '../../assets/img/recife-antigo-aereo.webp';
import { useMenosMovimento } from '../../hooks/useMenosMovimento';
import { ScrollTrigger, useGSAP } from '../../lib/gsap';
import { quadroDaPonte } from '../../lib/ponte';

const FOTOS = [
  {
    src: recifeAntigo,
    alt: 'Vista aérea do Recife Antigo, com o Marco Zero, o casario colorido e o rio Capibaribe',
    lugar: 'Recife Antigo, onde fica o polo',
    credito: 'Foto: Portal da Copa/ME, CC BY 3.0 BR',
    peca: 'Recife Antigo',
  },
  {
    src: marcoZero,
    alt: 'Prédios históricos no entorno do Marco Zero, no Recife Antigo, sob céu azul',
    lugar: 'Entorno do Marco Zero',
    credito: 'Foto: Wilfredor, CC0',
    peca: 'Marco Zero',
  },
  {
    src: ponteNoite,
    alt: 'Ponte Maurício de Nassau iluminada à noite sobre o rio Capibaribe',
    lugar: 'Ponte Maurício de Nassau, sobre o Capibaribe',
    credito: 'Foto: Elvis Boaventura, CC BY 3.0',
    peca: 'Capibaribe à noite',
  },
] as const;

function Cabecalho() {
  return (
    <>
      <p className="sobretitulo">Cidade das pontes</p>
      <h2 id="ponte-titulo" className="ponte__titulo">A ponte entre quem procura e quem faz.</h2>
      <p className="ponte__sub">
        O Recife cresceu sobre pontes. A MangueStack quer ser mais uma, entre quem chega ao setor, quem já trabalha nele e as
        empresas que movem a cidade.
      </p>
    </>
  );
}

function PonteEstatica() {
  return (
    <section id="recife" className="ponte ponte--estatica" aria-labelledby="ponte-titulo">
      <div className="conteudo ponte__cabeca">
        <Cabecalho />
      </div>
      {FOTOS.map((foto) => (
        <figure key={foto.src} className="ponte__figura">
          <img src={foto.src} alt={foto.alt} loading="lazy" decoding="async" />
          <figcaption className="conteudo">
            <strong>{foto.lugar}</strong> · {foto.credito}
          </figcaption>
        </figure>
      ))}
    </section>
  );
}

interface Props {
  aoFixar?: ((fixada: boolean) => void) | undefined;
}

function PonteAnimada({ aoFixar }: Props) {
  const secao = useRef<HTMLElement>(null);
  const cabeca = useRef<HTMLDivElement>(null);
  const camadas = useRef<(HTMLDivElement | null)[]>([]);
  const imagens = useRef<(HTMLImageElement | null)[]>([]);
  const tinta = useRef<HTMLDivElement>(null);
  const simbolo = useRef<SVGSVGElement>(null);
  const borda = useRef<HTMLDivElement>(null);
  const linhaMare = useRef<SVGSVGElement>(null);
  const caminhoMare = useRef<SVGPathElement>(null);
  const legendas = useRef<HTMLDivElement>(null);
  const capsulas = useRef<(HTMLDivElement | null)[]>([]);
  const numeroPeca = useRef<HTMLSpanElement>(null);
  const nomePeca = useRef<HTMLElement>(null);

  useGSAP(
    () => {
      const el = secao.current;
      const [l1, l2, l3] = camadas.current;
      const [img1, img2, img3] = imagens.current;
      if (!el || !l1 || !l2 || !l3 || !img1 || !img2 || !img3) return;
      let ultimaLegenda = -1;

      const aplicar = (progresso: number) => {
        const W = el.clientWidth;
        const H = el.clientHeight;
        const q = quadroDaPonte(progresso, W, H);

        l1.style.clipPath = q.janela.clip;
        img1.style.transform = `scale(${q.janela.escala})`;
        if (tinta.current) tinta.current.style.opacity = String(q.tinta);
        if (simbolo.current) {
          simbolo.current.style.width = `${q.simbolo.lado}px`;
          simbolo.current.style.height = `${q.simbolo.lado}px`;
          simbolo.current.style.top = `${q.simbolo.centro}px`;
          simbolo.current.style.opacity = String(q.simbolo.opacidade);
        }
        if (cabeca.current) {
          cabeca.current.style.opacity = String(q.cabecalho.opacidade);
          cabeca.current.style.transform = `translateY(${q.cabecalho.deslocamento}px)`;
        }

        l2.style.visibility = q.arco.visivel ? 'visible' : 'hidden';
        l2.style.clipPath = q.arco.clip;
        img2.style.transform = `scale(${q.arco.escala})`;
        if (borda.current) {
          borda.current.style.visibility = q.arco.bordaVisivel ? 'visible' : 'hidden';
          borda.current.style.clipPath = q.arco.borda;
        }

        l3.style.visibility = q.mare.visivel ? 'visible' : 'hidden';
        l3.style.clipPath = q.mare.clip;
        img3.style.transform = `scale(${q.mare.escala}) translateX(${q.mare.deslocamento}%)`;
        if (linhaMare.current && caminhoMare.current) {
          linhaMare.current.setAttribute('viewBox', `0 0 ${W} ${H}`);
          caminhoMare.current.setAttribute('d', q.mare.linha);
          caminhoMare.current.style.opacity = q.mare.linhaVisivel ? '1' : '0';
        }

        if (legendas.current) legendas.current.style.opacity = String(q.legendasOpacidade);
        capsulas.current.forEach((capsula, i) => {
          if (capsula) capsula.style.opacity = i === q.legenda ? '1' : '0';
        });
        if (q.legenda !== ultimaLegenda) {
          ultimaLegenda = q.legenda;
          if (numeroPeca.current) numeroPeca.current.textContent = `0${q.legenda + 1} / 03`;
          if (nomePeca.current) nomePeca.current.textContent = FOTOS[q.legenda].peca;
        }
      };

      aplicar(0);
      ScrollTrigger.create({
        trigger: el,
        start: 'top top',
        end: '+=420%',
        pin: true,
        scrub: 0.8,
        onUpdate: ({ progress }) => aplicar(progress),
        onRefresh: ({ progress }) => aplicar(progress),
        onToggle: ({ isActive }) => aoFixar?.(isActive),
      });
    },
    { scope: secao },
  );

  return (
    <section ref={secao} id="recife" className="ponte" aria-labelledby="ponte-titulo">
      <div ref={cabeca} className="ponte__cabeca">
        <Cabecalho />
      </div>
      <div ref={(no) => { camadas.current[0] = no; }} className="ponte__camada ponte__camada--1">
        <img ref={(no) => { imagens.current[0] = no; }} src={FOTOS[0].src} alt={FOTOS[0].alt} decoding="async" />
        <div ref={tinta} className="ponte__tinta" />
      </div>
      <svg ref={simbolo} className="ponte__simbolo" viewBox="0 0 64 64" aria-hidden="true" focusable="false">
        <path d="M10 34H54" stroke="#FAF6EF" strokeWidth="4" strokeLinecap="round" fill="none" />
        <path d="M14 34Q23 18 32 34Q41 18 50 34" stroke="#FAF6EF" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
        <path d="M20 34V40M32 34V40M44 34V40" stroke="#FAF6EF" strokeWidth="3" strokeLinecap="round" fill="none" />
        <path d="M12 47C18 43 24 43 32 47C40 51 46 51 52 47" stroke="#F2C566" strokeWidth="3.5" strokeLinecap="round" fill="none" />
      </svg>
      <div ref={borda} className="ponte__borda" />
      {FOTOS.slice(1).map((foto, i) => (
        <div key={foto.src} ref={(no) => { camadas.current[i + 1] = no; }} className={`ponte__camada ponte__camada--${i + 2}`}>
          <img ref={(no) => { imagens.current[i + 1] = no; }} src={foto.src} alt={foto.alt} loading="lazy" decoding="async" />
        </div>
      ))}
      <svg ref={linhaMare} className="ponte__linha-mare" aria-hidden="true" focusable="false">
        <path ref={caminhoMare} fill="none" stroke="#F2C566" strokeWidth="4" strokeLinecap="round" />
      </svg>
      <div ref={legendas} className="ponte__legendas">
        <div className="ponte__pilha">
          {FOTOS.map((foto, i) => (
            <div key={foto.src} ref={(no) => { capsulas.current[i] = no; }} className="ponte__legenda">
              <span className="ponte__regua" />
              <span className="ponte__lugar">{foto.lugar}</span>
              <span className="ponte__credito">{foto.credito}</span>
            </div>
          ))}
        </div>
        <div className="ponte__peca" aria-hidden="true">
          <span ref={numeroPeca}>01 / 03</span>
          <b ref={nomePeca}>{FOTOS[0].peca}</b>
        </div>
      </div>
    </section>
  );
}

export function Ponte({ aoFixar }: Props) {
  const menosMovimento = useMenosMovimento();
  return menosMovimento ? <PonteEstatica /> : <PonteAnimada aoFixar={aoFixar} />;
}
