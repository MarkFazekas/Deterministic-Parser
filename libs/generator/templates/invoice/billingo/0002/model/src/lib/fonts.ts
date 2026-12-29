import type { FontFace } from '@generator/shared';
import { dejaVuSans } from '@generator/shared/dejavu-sans';

import bold from '../fonts/invoice-serif/invoice-serif-bold.woff2';
import italic from '../fonts/invoice-serif/invoice-serif-italic.woff2';
import regular from '../fonts/invoice-serif/invoice-serif-regular.woff2';

/** The fonts of the two looks of the original. They are free, so they stand in for no other font. */
export const fonts: readonly FontFace[] = [
  ...dejaVuSans,
  { family: 'Invoice Serif', weight: 400, woff2: regular },
  { family: 'Invoice Serif', weight: 700, woff2: bold },
  { family: 'Invoice Serif Italic', weight: 400, woff2: italic },
];
