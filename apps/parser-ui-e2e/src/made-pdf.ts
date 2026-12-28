/** Makes a PDF with one page that shows a text, or nothing for an empty text. */
export function makePdf(text: string): Buffer {
  const drawing = text === '' ? '' : `BT /F1 12 Tf 72 700 Td (${text}) Tj ET`;
  const font = '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>';
  const objects = [
    '<< /Type /Catalog /Pages 2 0 R >>',
    '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 ${font} >> >> /Contents 4 0 R >>`,
    `<< /Length ${String(drawing.length)} >>\nstream\n${drawing}\nendstream`,
  ];
  let pdf = '%PDF-1.7\n';
  const offsets: string[] = [];
  for (const [index, body] of objects.entries()) {
    offsets.push(`${String(pdf.length).padStart(10, '0')} 00000 n \n`);
    pdf += `${String(index + 1)} 0 obj\n${body}\nendobj\n`;
  }
  const table = `xref\n0 5\n0000000000 65535 f \n${offsets.join('')}`;
  return Buffer.from(`${pdf}${table}trailer << /Size 5 /Root 1 0 R >>\nstartxref\n${String(pdf.length)}\n%%EOF`);
}
