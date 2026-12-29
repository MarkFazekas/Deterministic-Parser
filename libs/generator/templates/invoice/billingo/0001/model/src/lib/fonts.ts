import type { FontFace } from '@generator/shared';

import glegooBold from '../fonts/glegoo/glegoo-bold.woff2';
import bold from '../fonts/invoice-sans/invoice-sans-bold.woff2';
import italic from '../fonts/invoice-sans/invoice-sans-italic.woff2';
import light from '../fonts/invoice-sans/invoice-sans-light.woff2';
import regular from '../fonts/invoice-sans/invoice-sans-regular.woff2';

/** The fonts of the original. They are free, so they stand in for no other font. */
export const fonts: readonly FontFace[] = [
  { family: 'Glegoo', weight: 700, woff2: glegooBold },
  { family: 'Invoice Sans', weight: 400, woff2: regular },
  { family: 'Invoice Sans', weight: 700, woff2: bold },
  { family: 'Invoice Sans Italic', weight: 400, woff2: italic },
  { family: 'Invoice Sans Light', weight: 400, woff2: light },
];
