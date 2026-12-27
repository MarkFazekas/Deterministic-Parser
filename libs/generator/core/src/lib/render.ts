import type { FontFace, Presentation, Template } from '@generator/shared';
import { Liquid } from 'liquidjs';

const engine = new Liquid({
  outputEscape: 'escape',
  strictVariables: true,
  strictFilters: true,
  ownPropertyOnly: true,
  // Partials come from this empty list, never from the file system.
  templates: {},
  // Otherwise the engine asks the machine for its locale.
  locale: 'en-US',
});
// It would switch the escaping off; without it, a template that uses it fails.
delete engine.filters['raw'];

/** Fills the body of a template and puts it into an HTML document that loads nothing. */
export function renderDocument(
  { body, styles, fonts }: Pick<Template, 'body' | 'styles' | 'fonts'>,
  { title, values }: Presentation,
): string {
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>${fillLiquid('{{ title }}', { title })}</title>
<style>
${fonts.map((font) => fontFaceRule(font)).join('\n')}
${styles}</style>
</head>
<body>
${fillLiquid(body, values)}</body>
</html>
`;
}

function fillLiquid(source: string, values: object): string {
  return String(engine.parseAndRenderSync(source, values));
}

function fontFaceRule({ family, weight, woff2 }: FontFace): string {
  const source = `url("data:font/woff2;base64,${woff2}") format("woff2")`;
  return `@font-face { font-family: "${family}"; font-weight: ${String(weight)}; src: ${source}; }`;
}
