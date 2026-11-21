export function easeOutCubic(t: number): number {
  const p = Math.min(1, Math.max(0, t));
  return 1 - Math.pow(1 - p, 3);
}

export function valorNaContagem(alvo: number, decorridoMs: number, duracaoMs: number): number {
  if (duracaoMs <= 0) return alvo;
  return Math.round(alvo * easeOutCubic(decorridoMs / duracaoMs));
}
