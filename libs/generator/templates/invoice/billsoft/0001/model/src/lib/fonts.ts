import type { FontFace } from '@generator/shared';

import bold from '../fonts/dejavu-sans-condensed/dejavu-sans-condensed-bold.woff2';
import regular from '../fonts/dejavu-sans-condensed/dejavu-sans-condensed-regular.woff2';

const family = 'DejaVu Sans Condensed';

/** The font of the original. It is free, so it stands in for no other font. */
export const dejaVuSansCondensed: readonly FontFace[] = [
  { family, weight: 400, woff2: regular },
  { family, weight: 700, woff2: bold },
];
