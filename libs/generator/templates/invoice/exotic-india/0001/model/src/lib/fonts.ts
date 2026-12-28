import type { FontFace } from '@generator/shared';

import bold from '../fonts/open-sans/open-sans-bold.woff2';
import regular from '../fonts/open-sans/open-sans-regular.woff2';
import semibold from '../fonts/open-sans/open-sans-semibold.woff2';
import title from '../fonts/title/title-bold.woff2';

/** The fonts of the original. They are free, so they stand in for no other font. */
export const fonts: readonly FontFace[] = [
  { family: 'Open Sans', weight: 400, woff2: regular },
  { family: 'Open Sans', weight: 600, woff2: semibold },
  { family: 'Open Sans', weight: 700, woff2: bold },
  { family: 'Invoice Title', weight: 700, woff2: title },
];
