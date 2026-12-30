import type { FontFace } from '@generator/shared';

import bold from '../fonts/dejavu-serif-condensed/dejavu-serif-condensed-bold.woff2';
import italic from '../fonts/dejavu-serif-condensed/dejavu-serif-condensed-italic.woff2';
import regular from '../fonts/dejavu-serif-condensed/dejavu-serif-condensed-regular.woff2';

const family = 'DejaVu Serif Condensed';

/** The font of the original. It is free, so it stands in for no other font. */
export const dejaVuSerifCondensed: readonly FontFace[] = [
  { family, weight: 400, woff2: regular },
  { family, weight: 700, woff2: bold },
  // A template knows no slanted style, so it is a family of its own.
  { family: `${family} Italic`, weight: 400, woff2: italic },
];
