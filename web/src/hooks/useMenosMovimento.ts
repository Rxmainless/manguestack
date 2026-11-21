import { useSyncExternalStore } from 'react';

const CONSULTA = '(prefers-reduced-motion: reduce)';

function inscrever(aoMudar: () => void) {
  const mq = window.matchMedia(CONSULTA);
  mq.addEventListener('change', aoMudar);
  return () => mq.removeEventListener('change', aoMudar);
}

/** true quando a pessoa pediu ao sistema para reduzir animações. Reage se ela mudar a configuração. */
export function useMenosMovimento(): boolean {
  return useSyncExternalStore(
    inscrever,
    () => window.matchMedia(CONSULTA).matches,
    () => false,
  );
}
