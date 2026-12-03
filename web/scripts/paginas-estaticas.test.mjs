import { describe, expect, it } from 'vitest';
import { comMeta, escapar, metaDaEmpresa, resumir } from './paginas-estaticas.mjs';

const BASE = `<!doctype html><html><head>
    <title>MangueStack</title>
    <meta name="description" content="Genérica" />
    <meta property="og:title" content="MangueStack" />
    <meta property="og:description" content="Genérica" />
  </head><body><div id="root"></div></body></html>`;

describe('páginas de compartilhamento', () => {
  it('troca título e descrição e acrescenta imagem e endereço', () => {
    const html = comMeta(BASE, {
      titulo: 'Alfa & Beta no MangueStack',
      descricao: 'Faz "software"',
      imagem: 'https://x.test/data/og/1.png',
      url: 'https://x.test/empresas/1',
    });
    expect(html).toContain('<title>Alfa &amp; Beta no MangueStack</title>');
    expect(html).toContain('<meta property="og:title" content="Alfa &amp; Beta no MangueStack" />');
    expect(html).toContain('<meta name="description" content="Faz &quot;software&quot;" />');
    expect(html).toContain('<meta property="og:image" content="https://x.test/data/og/1.png" />');
    expect(html).toContain('<meta name="twitter:card" content="summary_large_image" />');
    expect(html).toContain('<div id="root"></div>');
    expect(html).not.toContain('Genérica');
  });

  it('descreve a empresa pela descrição, pela atividade ou pela área', () => {
    const registrada = metaDaEmpresa({ id: 'rg-0001', nome: 'Nuvem Alfa', atividade: 'Consultoria em TI' }, true);
    expect(registrada.titulo).toBe('Nuvem Alfa no MangueStack');
    expect(registrada.descricao).toContain('Consultoria em TI');
    expect(registrada.imagem).toMatch(/\/data\/og\/rg-0001\.png$/);
    expect(metaDaEmpresa({ id: 2, nome: 'Beta' }, false).imagem).toMatch(/\/data\/og\/padrao\.png$/);
  });

  it('corta descrições longas numa palavra inteira', () => {
    const texto = resumir('palavra '.repeat(40), 30);
    expect(texto.length).toBeLessThanOrEqual(30);
    expect(texto.endsWith('…')).toBe(true);
    expect(escapar('<a>')).toBe('&lt;a&gt;');
  });
});
