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

/** How a document is put together. */
export interface RenderOptions {
  /**
   * What prints a text whose original font, such as Arial, is not free. `bundled` always takes the bundled font, so that
   * the document looks the same on every machine. `original` takes the original if it is really installed and the bundled
   * font otherwise. Without a choice the browser decides, which may take the substitute that Linux offers for a missing
   * original.
   */
  readonly fontSource?: 'bundled' | 'original';
}

/** Fills the body of a template and puts it into an HTML document that loads nothing. */
export function renderDocument(
  { body, styles, fonts }: Pick<Template, 'body' | 'styles' | 'fonts'>,
  { title, values }: Presentation,
  { fontSource }: RenderOptions = {},
): string {
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>${fillLiquid('{{ title }}', { title })}</title>
<style>
${fonts.map((font) => fontFaceRule(font, fontSource)).join('\n')}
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

function fontFaceRule(font: FontFace, fontSource: RenderOptions['fontSource']): string {
  const { standsInFor: original = font.family, weight, woff2 } = font;
  // Under the name of the original, the rule hides what the system has under this name.
  const family = fontSource === undefined ? font.family : original;
  const sources = [`url("data:font/woff2;base64,${woff2}") format("woff2")`];
  if (fontSource === 'original' && font.standsInFor !== undefined) {
    const fullName = weight === 700 ? `${original} Bold` : original;
    // Unlike a family name, `local` matches only a font whose own full name this is, never a substitute.
    sources.unshift(`local("${fullName}")`);
  }
  return `@font-face { font-family: "${family}"; font-weight: ${String(weight)}; src: ${sources.join(', ')}; }`;
}
