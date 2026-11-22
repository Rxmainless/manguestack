import { describe, expect, it } from 'vitest';
import { CHAVE_PIX, CODIGO_PIX, codigoPix, crc16 } from './pix';

describe('código Pix copia e cola', () => {
  it('calcula o CRC16 no padrão exigido pelo Pix', () => {
    expect(crc16('123456789')).toBe('29B1');
  });

  it('reproduz o exemplo do manual do Banco Central', () => {
    expect(codigoPix('123e4567-e12b-12d1-a456-426655440000', 'Fulano de Tal', 'BRASILIA')).toBe(
      '00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***63041D3D',
    );
  });

  it('usa a chave aleatória do projeto, sem valor fixo e sem nome de pessoa', () => {
    expect(CODIGO_PIX).toContain(`01${CHAVE_PIX.length}${CHAVE_PIX}`);
    expect(CODIGO_PIX).not.toMatch(/54\d{2}\d+\.\d{2}5802BR/);
    expect(CODIGO_PIX).toContain('5911MANGUESTACK6006RECIFE');
    expect(CODIGO_PIX.slice(-8, -4)).toBe('6304');
  });
});
