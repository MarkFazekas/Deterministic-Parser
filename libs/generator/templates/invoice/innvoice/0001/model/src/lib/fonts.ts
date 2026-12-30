import type { FontFace } from '@generator/shared';

import bold from '../fonts/invoice-serif/invoice-serif-bold.woff2';
import italic from '../fonts/invoice-serif/invoice-serif-italic.woff2';
import regular from '../fonts/invoice-serif/invoice-serif-regular.woff2';
import sans from '../fonts/ubuntu-derivative/ubuntu-derivative-regular.woff2';

/** The two fonts of the original, under the names that their licences ask for. They stand in for no other font. */
export const fonts: readonly FontFace[] = [
  { family: 'Invoice Serif', weight: 400, woff2: regular },
  { family: 'Invoice Serif', weight: 700, woff2: bold },
  { family: 'Invoice Serif Italic', weight: 400, woff2: italic },
  { family: 'Ubuntu derivative Invoice', weight: 400, woff2: sans },
];
