export interface QuadroPonte {
  janela: { clip: string; escala: number };
  simbolo: { lado: number; centro: number; opacidade: number };
  tinta: number;
  cabecalho: { opacidade: number; deslocamento: number };
  arco: { visivel: boolean; clip: string; borda: string; bordaVisivel: boolean; escala: number };
  mare: { visivel: boolean; clip: string; linha: string; linhaVisivel: boolean; escala: number; deslocamento: number };
  legenda: 0 | 1 | 2;
  legendasOpacidade: number;
}

const PONTOS_DA_MARE = 28;
const BORDA_DO_ARCO = 5;

export function limitar01(x: number): number {
  return Math.min(1, Math.max(0, x));
}

export function trecho(p: number, inicio: number, fim: number): number {
  return limitar01((p - inicio) / (fim - inicio));
}

export function cubicaInOut(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

function suave(t: number): number {
  return t * t * (3 - 2 * t);
}

function px(n: number): string {
  return `${Math.round(n * 10) / 10}px`;
}

export function quadroDaPonte(progresso: number, largura: number, altura: number): QuadroPonte {
  const W = largura;
  const H = altura;

  const e1 = cubicaInOut(trecho(progresso, 0, 0.32));
  const lado0 = Math.min(W * 0.34, 220);
  const w = lado0 + (W - lado0) * e1;
  const h = lado0 + (H - lado0) * e1;
  const cy = H * (0.6 - 0.1 * e1);
  const topo = Math.max(0, cy - h / 2);
  const base = Math.max(0, H - (cy + h / 2));
  const margem = (W - w) / 2;
  const raio = lado0 * 0.25 * (1 - e1);

  const e2 = cubicaInOut(trecho(progresso, 0.4, 0.66));
  const arco0 = Math.min(W * 0.22, 180);
  const arcoW = arco0 + (W - arco0) * e2;
  const arcoH = arco0 * 1.3 + (H - arco0 * 1.3) * e2;
  const raioArco = (arcoW / 2) * (1 - suave(trecho(e2, 0.55, 1)));
  const arcoMargem = Math.max(0, (W - arcoW) / 2);
  const arcoTopo = Math.max(0, H - arcoH);
  const b = BORDA_DO_ARCO;

  const e3 = cubicaInOut(trecho(progresso, 0.74, 0.96));
  const frente = -0.12 * W + 1.24 * W * e3;
  const amplitude = 0.05 * W * Math.sin(Math.PI * e3);
  const fase = e3 * 7;
  const pontos: string[] = [];
  let linha = '';
  for (let k = 0; k <= PONTOS_DA_MARE; k += 1) {
    const y = (H * k) / PONTOS_DA_MARE;
    const x = frente + amplitude * Math.sin((y / H) * Math.PI * 2.4 + fase);
    pontos.push(`${px(x)} ${px(y)}`);
    linha += `${k ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`;
  }

  const legenda = e3 > 0.5 ? 2 : e2 > 0.5 ? 1 : 0;

  return {
    janela: {
      clip: `inset(${px(topo)} ${px(margem)} ${px(base)} ${px(margem)} round ${px(raio)})`,
      escala: 1.35 - 0.35 * e1,
    },
    simbolo: { lado: Math.min(w, h), centro: cy, opacidade: 1 - limitar01(e1 * 1.6) },
    tinta: 1 - suave(limitar01(e1 / 0.38)),
    cabecalho: { opacidade: 1 - limitar01(e1 * 2.2), deslocamento: -40 * e1 },
    arco: {
      visivel: e2 > 0.001,
      clip: `inset(${px(arcoTopo)} ${px(arcoMargem)} 0px ${px(arcoMargem)} round ${px(raioArco)} ${px(raioArco)} 0px 0px)`,
      borda: `inset(${px(Math.max(0, arcoTopo - b))} ${px(Math.max(0, arcoMargem - b))} 0px ${px(Math.max(0, arcoMargem - b))} round ${px(raioArco + b)} ${px(raioArco + b)} 0px 0px)`,
      bordaVisivel: e2 > 0.001 && e2 < 0.999,
      escala: 1.18 - 0.18 * e2,
    },
    mare: {
      visivel: e3 > 0.001,
      clip: `polygon(0px 0px, ${pontos.join(', ')}, 0px ${px(H)})`,
      linha,
      linhaVisivel: e3 > 0.001 && e3 < 0.999,
      escala: 1.12 - 0.12 * e3,
      deslocamento: 3 * (1 - e3),
    },
    legenda,
    legendasOpacidade: limitar01((e1 - 0.7) / 0.3),
  };
}
