import { nameOf, type Part, type Shipped } from './shipped.ts';

/** The packages of one product. */
export interface Product {
  readonly title: string;
  readonly packages: readonly Shipped[];
}

const style = `
      body { max-width: 50rem; padding: 2rem 1rem; margin: 0 auto; font-family: system-ui, sans-serif; line-height: 1.5; }
      h3 { margin-bottom: 0; overflow-wrap: anywhere; }
      p { margin: 0.25rem 0; overflow-wrap: anywhere; }
      pre { white-space: pre-wrap; overflow-wrap: anywhere; }`;

/** Writes the web page with the licence and the notices of every package. */
export function writePage(products: readonly Product[]): string {
  return `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Open-source licences</title>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="color-scheme" content="light dark" />
    <link rel="icon" type="image/svg+xml" href="generator/favicon.svg" />
    <style>${style}
    </style>
  </head>
  <body>
    <main>
      <h1>Open-source licences</h1>
      <p>These packages and fonts are part of the Document Generator and the PDF Parser. The list is generated from the packages' own files.</p>
${products.map((product) => writeProduct(product)).join('\n')}
    </main>
  </body>
</html>
`;
}

function writeProduct({ title, packages }: Product): string {
  return `<h2>${escapeHtml(title)}</h2>\n${packages.map((shipped) => writePackage(shipped)).join('\n')}`;
}

function writePackage(shipped: Shipped): string {
  const { licence, parts } = shipped;
  const named = parts.filter(({ text }) => text === undefined).map((part) => `${part.name} (${part.licence})`);
  return [
    `<h3>${escapeHtml(nameOf(shipped))}</h3>`,
    `<p>${escapeHtml(licence)}</p>`,
    ...parts.map((part) => writeNotice(part)),
    ...(named.length === 0 ? [] : [`<p>Also contains: ${escapeHtml(named.join(', '))}</p>`]),
  ].join('\n');
}

function writeNotice({ name, text }: Part): string {
  // The line break after `<pre>` is not shown.
  return text === undefined
    ? ''
    : `<details><summary>${escapeHtml(name)}</summary><pre>\n${escapeHtml(text.trim())}</pre></details>`;
}

function escapeHtml(text: string): string {
  return text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}
