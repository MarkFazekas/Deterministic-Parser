import type { FontFace } from '@generator/shared';

import regular from '../fonts/measured-humanist/measured-humanist-regular.woff2';
import title from '../fonts/measured-humanist/measured-humanist-title.woff2';

/** A free font with the letter widths of the original's. The light one holds only the letters of the page's name. */
export const measuredHumanist: readonly FontFace[] = [
  { family: 'Measured Humanist', weight: 400, woff2: regular },
  { family: 'Measured Humanist Title', weight: 400, woff2: title },
];
