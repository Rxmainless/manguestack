import qrcode from 'qrcode-generator';
import { useMemo, useState } from 'react';
import { CHAVE_PIX, CODIGO_PIX } from '../lib/pix';

function desenhoDoQr(texto: string): { lado: number; caminho: string } {
  const qr = qrcode(0, 'M');
  qr.addData(texto);
  qr.make();
  const total = qr.getModuleCount();
  const partes: string[] = [];
  for (let linha = 0; linha < total; linha += 1) {
    for (let coluna = 0; coluna < total; coluna += 1) {
      if (qr.isDark(linha, coluna)) partes.push(`M${coluna + 4} ${linha + 4}h1v1h-1z`);
    }
  }
  return { lado: total + 8, caminho: partes.join('') };
}

export function ApoioPix({ naPagina = false }: { naPagina?: boolean }) {
  const { lado, caminho } = useMemo(() => desenhoDoQr(CODIGO_PIX), []);
  const [copiado, setCopiado] = useState(false);

  async function copiar() {
    try {
      await navigator.clipboard.writeText(CODIGO_PIX);
      setCopiado(true);
    } catch {
      setCopiado(false);
    }
  }

  return (
    <section className={naPagina ? 'apoio apoio--pagina' : 'apoio'} aria-labelledby={naPagina ? 'apoie-titulo' : 'apoio-titulo'}>
      <svg className="apoio__qr" viewBox={`0 0 ${lado} ${lado}`} role="img" aria-label="QR Code do Pix para apoiar a MangueStack" shapeRendering="crispEdges">
        <rect width={lado} height={lado} fill="#fff" />
        <path d={caminho} fill="#000" />
      </svg>
      <div className="apoio__texto">
        {!naPagina && <h2 id="apoio-titulo" className="apoio__titulo">Apoie o projeto</h2>}
        <p>A MangueStack é gratuita e independente. Se ela foi útil para você, um Pix de qualquer valor ajuda a manter o projeto.</p>
        <p className="apoio__chave">
          Chave aleatória: <code>{CHAVE_PIX}</code>
        </p>
        <button type="button" className="apoio__copiar" onClick={copiar}>
          {copiado ? 'Código copiado' : 'Copiar Pix copia e cola'}
        </button>
        <span className="visualmente-oculto" aria-live="polite">{copiado ? 'Código Pix copiado.' : ''}</span>
        <p className="apoio__aviso">Apoiar não dá prioridade nem muda o que aparece no site.</p>
      </div>
    </section>
  );
}
