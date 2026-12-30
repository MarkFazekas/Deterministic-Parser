import { encode } from 'uqr';

/** What a QR code can hold: as many printable characters of ASCII as fit into the size of the originals. */
export const qrText = /^[ -~]{0,154}$/;

/** A QR code as an SVG path in which every module has the size 1. */
interface QrCode {
  /** The number of modules in a row, and of rows. */
  readonly size: number;
  readonly path: string;
}

/** Draws a QR code as the originals do: always with 45 modules in a row, and with the lowest error correction. */
export function drawQrCode(text: string): QrCode {
  const { size, data } = encode(text, { ecc: 'L', minVersion: 7, maxVersion: 7, border: 0 });
  // Modules side by side are one bar, so that no light line shows between them.
  const path = data
    .flatMap((modules, rowIndex) => {
      const row = modules.map((isDark) => (isDark ? '1' : '0')).join('');
      return Array.from(row.matchAll(/1+/g), ({ 0: { length }, index }) => {
        const width = String(length);
        return `M${String(index)} ${String(rowIndex)}h${width}v1h-${width}z`;
      });
    })
    .join('');
  return { size, path };
}
