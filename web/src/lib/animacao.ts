/** Curva de saída cúbica: começa rápido e desacelera. t entre 0 e 1. */
export function easeOutCubic(t: number): number {
  const p = Math.min(1, Math.max(0, t));
  return 1 - Math.pow(1 - p, 3);
}

/** Valor exibido numa contagem animada, dado o tempo decorrido. */
export function valorNaContagem(alvo: number, decorridoMs: number, duracaoMs: number): number {
  if (duracaoMs <= 0) return alvo;
  return Math.round(alvo * easeOutCubic(decorridoMs / duracaoMs));
}
