import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';

const raiz = resolve(__dirname, '..');
const html = readFileSync(resolve(raiz, 'index.html'), 'utf8');
const cabecalhos = readFileSync(resolve(raiz, 'public/_headers'), 'utf8');
const politica = cabecalhos.match(/Content-Security-Policy: (.+)/)?.[1] ?? '';

describe('política de segurança do site', () => {
  it('autoriza cada script embutido do index.html pelo hash', () => {
    const embutidos = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1] ?? '');
    expect(embutidos.length).toBeGreaterThan(0);
    for (const codigo of embutidos) {
      const hash = createHash('sha256').update(codigo).digest('base64');
      expect(politica).toContain(`'sha256-${hash}'`);
    }
  });

  it('não libera scripts embutidos nem eval de forma ampla', () => {
    expect(politica).not.toContain("'unsafe-inline'");
    expect(politica).not.toContain("'unsafe-eval'");
    expect(politica).toContain("frame-ancestors 'none'");
    expect(politica).toContain("object-src 'none'");
  });

  it('carrega as fontes só do Google Fonts, como o index.html pede', () => {
    expect(html).toContain('https://fonts.googleapis.com');
    expect(politica).toContain('style-src \'self\' https://fonts.googleapis.com');
    expect(politica).toContain('font-src https://fonts.gstatic.com');
  });
});
