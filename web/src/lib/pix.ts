export const CHAVE_PIX = '5024695d-0939-4480-b267-862d30dd1a0c';

const RECEBEDOR = 'MANGUESTACK';
const CIDADE = 'RECIFE';

function campo(id: string, valor: string): string {
  return `${id}${valor.length.toString().padStart(2, '0')}${valor}`;
}

export function crc16(texto: string): string {
  let crc = 0xffff;
  for (let i = 0; i < texto.length; i += 1) {
    crc ^= texto.charCodeAt(i) << 8;
    for (let bit = 0; bit < 8; bit += 1) {
      crc = crc & 0x8000 ? ((crc << 1) ^ 0x1021) & 0xffff : (crc << 1) & 0xffff;
    }
  }
  return crc.toString(16).toUpperCase().padStart(4, '0');
}

export function codigoPix(chave: string, recebedor: string, cidade: string): string {
  const conta = campo('00', 'br.gov.bcb.pix') + campo('01', chave);
  const corpo =
    campo('00', '01') +
    campo('26', conta) +
    campo('52', '0000') +
    campo('53', '986') +
    campo('58', 'BR') +
    campo('59', recebedor.slice(0, 25)) +
    campo('60', cidade.slice(0, 15)) +
    campo('62', campo('05', '***')) +
    '6304';
  return corpo + crc16(corpo);
}

export const CODIGO_PIX = codigoPix(CHAVE_PIX, RECEBEDOR, CIDADE);
